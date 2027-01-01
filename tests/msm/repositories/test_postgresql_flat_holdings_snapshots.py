"""Flat holdings snapshots on PostgreSQL: its write statements, its locks and its plans.

Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to run these tests; they are skipped
otherwise. What a snapshot is, and what each read answers, is tested on SQLite
(`test_sqlite_flat_holdings_snapshots.py`).
"""

from __future__ import annotations

import contextvars
import datetime as dt
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from metatables.api.backend.backends.restricted_sql import parameters_for
from msm.models import AccountHoldingsSetTable
from msm.repositories.account_snapshot_reads import (
    build_account_holdings_set_operation,
    build_account_holdings_snapshots_operation,
)
from msm.services import add_account_holdings_snapshot_response, register_account
from msm.services.accounts import (
    AccountHoldingsSnapshotExistsError,
    get_account_holdings_by_fund_response,
    get_account_holdings_snapshot_response,
    get_account_holdings_snapshots_response,
)
from msm.time_index.accounts.storage import AccountHoldingsStorage
from tests.support.postgresql_markets import WHEN, _insert, _scalar_rows

DAYS = [WHEN + dt.timedelta(days=day) for day in range(4)]
OPEN = [{"asset_identifier": "AAPL", "quantity": "5"}]
SETS = AccountHoldingsSetTable.__table__
HOLDINGS = AccountHoldingsStorage.__table__


@pytest.fixture
def account(postgresql_markets):
    engine, _context, _operations = postgresql_markets
    _insert(engine, "ms_markets__asset", unique_identifier="AAPL")
    return str(_insert(engine, "ms_markets__account")["uid"])


def test_open_flat_and_reopened_on_postgresql(postgresql_markets, account) -> None:
    engine, context, operations = postgresql_markets

    def publish(when, positions, **kwargs):
        return add_account_holdings_snapshot_response(
            context, account_uid=account, holdings_date=when, positions=positions, **kwargs
        )

    def latest():
        return get_account_holdings_snapshot_response(context, account_uid=account)

    def history(**kwargs):
        return get_account_holdings_snapshots_response(
            context, account_uid=account, include_asset_detail=True, **kwargs
        )

    opened = publish(DAYS[0], OPEN)
    operations.clear()
    closed = publish(DAYS[1], [])
    assert operations == ["read", "transaction"]
    _insert(engine, SETS.name, account_uid=uuid.UUID(account), time_index=DAYS[3])
    assert latest() == closed
    assert history(limit=1) == [closed]
    by_fund = get_account_holdings_by_fund_response(context, account_uid=account)
    assert by_fund["source_account_holdings_set_uid"] == closed["holdings_set_uid"]
    reopened = publish(DAYS[2], OPEN)
    assert latest() == reopened
    assert history() == [reopened, closed, opened]
    assert history(holdings_dates=DAYS) == [opened, closed, reopened]

    with pytest.raises(AccountHoldingsSnapshotExistsError):
        publish(DAYS[0], [])
    assert publish(DAYS[0], [], overwrite=True)["holdings_set_uid"] == opened["holdings_set_uid"]
    assert publish(DAYS[1], OPEN, overwrite=True)["holdings_set_uid"] == closed["holdings_set_uid"]
    assert _scalar_rows(
        engine,
        f"SELECT s.is_flat, count(h.asset_identifier) FROM {SETS.name} s "
        f"LEFT JOIN {HOLDINGS.name} h ON h.holdings_set_uid = s.uid "
        "GROUP BY s.uid ORDER BY s.time_index",
    ) == [(True, 0), (False, 1), (False, 1), (False, 0)]


def test_a_registration_records_a_close_on_postgresql(postgresql_markets) -> None:
    engine, context, operations = postgresql_markets

    def register(positions, **kwargs):
        return register_account(
            context,
            {
                "account": {"unique_identifier": "venue::account-1", "account_name": "Venue"},
                "holdings_date": DAYS[0].isoformat(),
                "positions": positions,
                **kwargs,
            },
        ).response

    closed = register([])
    operations.clear()
    repeat = register([])
    assert operations == ["read"]
    assert (repeat["holdings_set_uid"], repeat["asset_uids"]) == (closed["holdings_set_uid"], {})

    reopened = register(
        [{"asset_identifier": "USD", "quantity": "1"}], cash_currency="USD", overwrite=True
    )
    assert reopened["holdings_set_uid"] == closed["holdings_set_uid"]
    assert _scalar_rows(engine, f"SELECT is_flat FROM {SETS.name}") == [(False,)]
    register([], overwrite=True)
    assert _scalar_rows(engine, f"SELECT is_flat FROM {SETS.name}") == [(True,)]
    assert _scalar_rows(engine, f"SELECT count(*) FROM {HOLDINGS.name}") == [(0,)]


def test_a_flat_overwrite_removes_the_rows_of_the_write_it_waited_for(
    postgresql_markets, account
) -> None:
    engine, context, _operations = postgresql_markets
    holdings_set = _insert(engine, SETS.name, account_uid=uuid.UUID(account), time_index=DAYS[0])
    close = contextvars.copy_context()

    with engine.connect() as other, ThreadPoolExecutor(1) as pool:
        other.exec_driver_sql(f"UPDATE {SETS.name} SET is_flat = false")
        other.execute(
            HOLDINGS.insert(),
            {
                "time_index": DAYS[0],
                "account_uid": uuid.UUID(account),
                "asset_identifier": "AAPL",
                "holdings_set_uid": holdings_set["uid"],
                "quantity": 1.0,
                "direction": 1,
            },
        )
        closing = pool.submit(
            close.run,
            lambda: add_account_holdings_snapshot_response(
                context, account_uid=account, holdings_date=DAYS[0], positions=[], overwrite=True
            ),
        )
        for _attempt in range(200):
            if _scalar_rows(engine, "SELECT 1 FROM pg_locks WHERE NOT granted"):
                break
            time.sleep(0.05)
        else:
            pytest.fail("The close never waited for the other write")
        other.commit()
        closed = closing.result(timeout=30)

    assert _scalar_rows(engine, f"SELECT count(*) FROM {HOLDINGS.name}") == [(0,)]
    assert get_account_holdings_snapshot_response(context, account_uid=account) == closed


@pytest.mark.parametrize("analyzed", [False, True], ids=["no statistics", "analyzed"])
def test_the_snapshot_reads_scan_neither_the_sets_nor_the_rows(
    postgresql_markets, account, analyzed
) -> None:
    # Five accounts of 400 sets of 20 rows each; this account's two latest have no rows.
    engine, context, _operations = postgresql_markets
    with engine.begin() as connection:
        for table in (SETS.name, HOLDINGS.name):
            connection.exec_driver_sql(f"ALTER TABLE {table} SET (autovacuum_enabled = false)")
        connection.exec_driver_sql(
            "INSERT INTO ms_markets__asset SELECT (jsonb_populate_record(a, jsonb_build_object("
            "'uid', gen_random_uuid(), 'unique_identifier', 'A' || n))).* "
            "FROM ms_markets__asset a, generate_series(1, 20) n"
        )
        connection.exec_driver_sql(
            "INSERT INTO ms_markets__account SELECT (jsonb_populate_record(a, jsonb_build_object("
            "'uid', gen_random_uuid(), 'unique_identifier', 'other-' || n))).* "
            "FROM ms_markets__account a, generate_series(1, 4) n"
        )
        connection.exec_driver_sql(
            f"INSERT INTO {SETS.name} (uid, account_uid, time_index) "
            "SELECT gen_random_uuid(), a.uid, %s::timestamptz - n * interval '1 day' "
            "FROM ms_markets__account a, generate_series(1, 400) n",
            (DAYS[0],),
        )
        connection.exec_driver_sql(
            f"INSERT INTO {HOLDINGS.name} "
            "(time_index, account_uid, asset_identifier, holdings_set_uid, quantity, direction) "
            "SELECT s.time_index, s.account_uid, 'A' || n, s.uid, 1, 1 "
            f"FROM {SETS.name} s, generate_series(1, 20) n"
        )
    for when in DAYS[:2]:
        _insert(engine, SETS.name, account_uid=uuid.UUID(account), time_index=when)
    if analyzed:
        with engine.begin() as connection:
            connection.exec_driver_sql("ANALYZE")

    one = {"account_uid": account, "order": "desc", "include_asset_detail": False}
    for operation, sets_read in (
        (build_account_holdings_set_operation(context, holdings_date=None, **one), 3),
        (build_account_holdings_set_operation(context, holdings_date=DAYS[0], **one), 1),
        (
            build_account_holdings_snapshots_operation(context, account_uid=account, snapshots=10),
            12,
        ),
        (
            build_account_holdings_snapshots_operation(
                context, account_uid=account, holdings_dates=DAYS[:2]
            ),
            2,
        ),
    ):
        scans = list(_scans(_executed_plan(engine, operation)))
        assert {scan["Node Type"] for scan in scans} <= {
            "Index Scan",
            "Index Only Scan",
            "Bitmap Heap Scan",
        }, scans
        # With statistics it stops at the sets it answers, and looks one row up in each.
        lookups = [scan["Actual Loops"] for scan in scans if scan["Alias"] == "snapshot_rows"]
        assert lookups
        if analyzed:
            assert sum(lookups) <= sets_read, scans


def _executed_plan(engine, operation) -> dict:
    statement = operation.statement
    values = parameters_for(statement.parameters, statement.parameter_types, "postgresql")
    with engine.connect() as connection:
        explained = connection.exec_driver_sql(
            f"EXPLAIN (ANALYZE, TIMING OFF, FORMAT JSON) {statement.sql}", values or {}
        ).scalar_one()
    return explained[0]["Plan"]


def _scans(node: dict):
    if node.get("Relation Name") in (SETS.name, HOLDINGS.name):
        yield node
    for child in node.get("Plans", ()):
        yield from _scans(child)
