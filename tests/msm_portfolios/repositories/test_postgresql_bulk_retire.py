"""Retiring several portfolios in one call, on PostgreSQL (issue 124, ADR 0049).

Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to an empty, disposable ``markets_*``
database on localhost to run this test; it is skipped otherwise. The update checks each
portfolio's current targets in a subquery correlated to the updated row, and the read
after it counts them per portfolio: SQL that SQLite compiles differently.
"""

from __future__ import annotations

import contextvars
import datetime as dt
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import sqlalchemy as sa

from metatables import MetaTable
from msm.models import AccountTable
from msm.repositories.accounts import replace_account_target_positions_snapshot
from msm.services import (
    add_account_target_positions_snapshot_response,
    bulk_retire_portfolio_records,
)
from msm.services.portfolio_lifecycle import PortfolioRetiredError
from tests.support.postgresql_markets import _scalar_rows, left_open, wait_until_blocked
from tests.support.postgresql_portfolios import _insert, _portfolio

WHEN = dt.datetime(2026, 11, 10, 15, 30, tzinfo=dt.UTC)


@pytest.fixture
def markets(postgresql_markets, monkeypatch):
    monkeypatch.setattr(AccountTable, "get_meta_table", classmethod(lambda cls: None))
    return postgresql_markets


def _retired_at(engine, portfolio: uuid.UUID):
    with engine.connect() as connection:
        return connection.execute(
            sa.text("SELECT retired_at FROM mainsequence_markets.portfolio WHERE uid = :uid"),
            {"uid": portfolio},
        ).scalar_one()


def test_the_selection_is_retired_in_one_update_and_one_read(markets) -> None:
    engine, context, operations = markets
    (live, _), (targeted, _) = _portfolio(engine), _portfolio(engine)
    account = _insert(engine, "account", is_paper=True, account_is_active=True)
    replace_account_target_positions_snapshot(
        context,
        account_allocation_model_uid=uuid.uuid4(),
        account_target_allocation_uid=uuid.uuid4(),
        position_set_uid=uuid.uuid4(),
        account_uid=account["uid"],
        account_name="PostgreSQL account",
        target_positions_date=WHEN,
        positions=[
            {
                "target_type": "portfolio",
                "target_uid": targeted,
                "portfolio_uid": targeted,
                "weight_notional_exposure": 0.4,
                "metadata_json": {},
            }
        ],
        overwrite=False,
    )
    operations.clear()

    result = bulk_retire_portfolio_records(context, uids=[live, targeted])

    assert operations == ["update", "read"]
    assert [str(uuid.UUID(str(row["uid"]))) for row in result["retired"]] == [str(live)]
    assert [item["uid"] for item in result["failed"]] == [str(targeted)]
    assert "1 account's current target names it" in result["failed"][0]["detail"]
    assert _retired_at(engine, live) is not None
    assert _retired_at(engine, targeted) is None


@pytest.mark.parametrize("first", ["retirement", "target"])
def test_a_target_and_a_retirement_at_the_same_time(markets, monkeypatch, first) -> None:
    """Whichever commits first decides; no current target names a retired portfolio."""

    engine, context, _operations = markets
    portfolio, _ = _portfolio(engine)
    account = _insert(engine, "account", is_paper=True, account_is_active=True)

    def target():
        return add_account_target_positions_snapshot_response(
            context,
            account_uid=account["uid"],
            target_positions_date=WHEN,
            positions=[
                {
                    "target_type": "portfolio",
                    "portfolio_uid": str(portfolio),
                    "weight_notional_exposure": 0.4,
                }
            ],
        )

    def retire():
        return bulk_retire_portfolio_records(context, uids=[portfolio])

    second = contextvars.copy_context()
    with engine.connect() as connection, ThreadPoolExecutor(1) as pool:
        if first == "retirement":
            connection.exec_driver_sql("UPDATE mainsequence_markets.portfolio SET retired_at = now()")
        else:
            with monkeypatch.context() as patch:
                patch.setattr(MetaTable, "execute_transaction", left_open(connection))
                target()
        waiting = pool.submit(second.run, target if first == "retirement" else retire)
        wait_until_blocked(engine, waiting)
        connection.commit()
        if first == "retirement":
            with pytest.raises(PortfolioRetiredError):
                waiting.result(timeout=30)
        else:
            assert [item["uid"] for item in waiting.result(timeout=30)["failed"]] == [str(portfolio)]

    written = 0 if first == "retirement" else 1
    for table in ("account_target_allocation", "position_set", "target_positions"):
        assert _scalar_rows(engine, f"SELECT count(*) FROM mainsequence_markets.{table}") == [(written,)]
    assert (_retired_at(engine, portfolio) is None) is (first == "target")
