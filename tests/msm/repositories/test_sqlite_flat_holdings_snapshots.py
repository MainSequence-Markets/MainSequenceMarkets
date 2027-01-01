"""An account that closed every position, and a holdings set whose rows were never written.

Both are an `AccountHoldingsSet` with no rows; `is_flat` tells them apart (issue 185).
Every read that picks a set skips the unfinished one and answers the close.
"""

from __future__ import annotations

import datetime as dt
import json
import uuid

import pytest
from pydantic import ValidationError

from msm.api.accounts import AccountHoldingsSet, AccountHoldingsSnapshots
from msm.api.remote import (
    decode_arguments,
    encode_result,
    registered_row_classes,
    remote_operations,
    runtime_backend_only,
    use_remote_backend,
    use_runtime_backend,
)
from msm.services import build_account_holdings_frame
from msm.services.accounts import (
    AccountHoldingsSnapshotExistsError,
    get_account_holdings_by_fund_response,
)
from msm.services.accounts.account_virtual_allocations import (
    plan_account_virtual_fund_allocations_in_context,
)
from msm.services.accounts.allocation_policies import AllocationError
from tests.support.account_registration import _record_operations
from tests.support.sqlite_markets import (
    WHEN,
    _account,
    _asset,
    _count,
    _insert,
    _portfolio,
    _portfolio_position,
    _rows,
    _write_target,
    serve_row_operations,
    table_reads,
)

DAYS = [WHEN + dt.timedelta(days=day) for day in range(6)]
EMPTY = {"holdings_set_uid": None, "holdings_date": None, "holdings": []}
OPEN = [{"asset_identifier": "AAPL", "quantity": "5"}]


@pytest.fixture
def markets(sqlite_markets, monkeypatch):
    serve_row_operations(monkeypatch, sqlite_markets)
    _asset(sqlite_markets.engine, "AAPL")
    _asset(sqlite_markets.engine, "MSFT")
    return sqlite_markets


def _publish(account, when, positions, **kwargs):
    return AccountHoldingsSnapshots.publish(
        account_uid=account, holdings_date=when, positions=positions, **kwargs
    )


def _get(account, **kwargs):
    return AccountHoldingsSnapshots.get(account_uid=account, **kwargs)


def _get_many(account, **kwargs):
    return AccountHoldingsSnapshots.get_many(account_uid=account, **kwargs)


def _by_fund(markets, account, **kwargs):
    answer = get_account_holdings_by_fund_response(
        markets.context, account_uid=str(account), **kwargs
    )
    return answer["source_account_holdings_set_uid"], answer["holdings_date"]


def _write_rows(markets, account, holdings_set, when) -> None:
    """Write one row to a set that exists, as the holdings updater does in its own run."""

    frame = build_account_holdings_frame(
        holdings_date=when, account_uid=account, holdings_set_uid=holdings_set, positions=OPEN
    ).reset_index()
    (row,) = frame.to_dict("records")
    _insert(
        markets.engine,
        "ms_markets__accountholdingsts",
        time_index=when,
        account_uid=account.hex,
        asset_identifier=row["asset_identifier"],
        holdings_set_uid=uuid.UUID(str(holdings_set)).hex,
        quantity=row["quantity"],
        direction=row["direction"],
    )


def test_open_flat_and_reopened_are_three_snapshots_every_read_sees(markets, monkeypatch) -> None:
    account = _account(markets.engine)
    opened = _publish(account, DAYS[0], OPEN)
    closed = _publish(account, DAYS[1], [])

    assert closed["holdings_date"] == DAYS[1]
    assert closed["holdings"] == []
    (stored,) = AccountHoldingsSet.filter(account_uid=account, time_index=DAYS[1])
    assert str(stored.uid) == closed["holdings_set_uid"]
    assert stored.is_flat is True
    operations = _record_operations(monkeypatch)
    assert _get(account) == closed
    assert _get(account, holdings_date=DAYS[1]) == closed
    assert _get(account, include_asset_detail=True) == closed
    assert operations == ["read"] * 3
    assert _get(account, order="asc") == opened
    assert _get_many(account) == [closed, opened]
    assert _get_many(account, holdings_dates=[DAYS[1], DAYS[3], DAYS[0]]) == [closed, opened]
    assert _by_fund(markets, account) == (closed["holdings_set_uid"], DAYS[1])

    reopened = _publish(account, DAYS[2], [{"asset_identifier": "MSFT", "quantity": "2"}])

    assert _get(account) == reopened
    assert _get_many(account) == [reopened, closed, opened]
    assert _by_fund(markets, account) == (reopened["holdings_set_uid"], DAYS[2])
    # A close is stored as a set alone: it writes no zero-quantity row.
    assert _rows(
        markets.engine, "SELECT quantity FROM ms_markets__accountholdingsts ORDER BY time_index"
    ) == [{"quantity": 5.0}, {"quantity": 2.0}]
    assert [
        holdings_set.is_flat for holdings_set in AccountHoldingsSet.filter(order_by="time_index")
    ] == [False, True, False]


def test_consecutive_flat_snapshots_count_in_limits_and_order(markets) -> None:
    account = _account(markets.engine)
    snapshots = [
        _publish(account, when, positions)
        for when, positions in zip(DAYS[:5], ([], OPEN, [], [], OPEN), strict=True)
    ]

    assert _get_many(account, limit=3) == snapshots[:1:-1]
    assert _get_many(account, limit=4, order="asc") == snapshots[:4]
    assert _get(account, order="asc") == snapshots[0]
    assert _by_fund(markets, account, order="asc") == (snapshots[0]["holdings_set_uid"], DAYS[0])


@pytest.mark.parametrize("source", [None, uuid.uuid4()], ids=["rows pending", "external source"])
def test_a_set_whose_rows_were_never_written_is_no_snapshot(markets, source) -> None:
    account = _account(markets.engine)
    opened = _publish(account, DAYS[1], OPEN)
    values = {} if source is None else {"source_storage_table_uid": source}
    first, last = (
        AccountHoldingsSet.create(account_uid=account, time_index=when, **values)
        for when in (DAYS[0], DAYS[2])
    )

    assert (first.is_flat, last.is_flat) == (False, False)
    for order in ("desc", "asc"):
        assert _get(account, order=order) == opened
        assert _get_many(account, order=order, limit=1) == [opened]
        assert _by_fund(markets, account, order=order) == (opened["holdings_set_uid"], DAYS[1])
    assert _get(account, holdings_date=DAYS[2]) == EMPTY
    assert _get_many(account, holdings_dates=DAYS[:3]) == [opened]
    assert _by_fund(markets, account, holdings_date=DAYS[2]) == (None, None)

    _write_rows(markets, account, last.uid, DAYS[2])

    latest = _get(account)
    assert (uuid.UUID(latest["holdings_set_uid"]), latest["holdings_date"]) == (last.uid, DAYS[2])
    assert [row["quantity"] for row in latest["holdings"]] == ["5.0"]
    assert _get_many(account, limit=1) == [latest]
    assert _by_fund(markets, account) == (latest["holdings_set_uid"], DAYS[2])


def test_rows_written_to_a_flat_set_later_are_its_positions(markets) -> None:
    # The updater writes rows by set uid and does not read `is_flat`.
    account = _account(markets.engine)
    closed = _publish(account, DAYS[0], [])
    repeated = AccountHoldingsSet.upsert(account_uid=account, time_index=DAYS[0])
    assert (str(repeated.uid), repeated.is_flat) == (closed["holdings_set_uid"], True)

    _write_rows(markets, account, repeated.uid, DAYS[0])

    snapshot = _get(account)
    assert snapshot["holdings_set_uid"] == closed["holdings_set_uid"]
    assert [row["asset_identifier"] for row in snapshot["holdings"]] == ["AAPL"]
    assert _get_many(account) == [snapshot]
    by_fund = get_account_holdings_by_fund_response(markets.context, account_uid=str(account))
    assert [row["asset_identifier"] for row in by_fund["residuals"]] == ["AAPL"]


def test_a_flat_publish_without_overwrite_is_refused_over_any_set(markets) -> None:
    account = _account(markets.engine)
    opened = _publish(account, DAYS[0], OPEN)
    closed = _publish(account, DAYS[1], [])
    AccountHoldingsSet.create(account_uid=account, time_index=DAYS[2])

    for when in DAYS[:3]:
        with pytest.raises(AccountHoldingsSnapshotExistsError):
            _publish(account, when, [])

    assert _get(account, holdings_date=DAYS[0]) == opened
    assert _get(account, holdings_date=DAYS[1]) == closed
    assert _get(account, holdings_date=DAYS[2]) == EMPTY


def test_an_overwrite_sets_is_flat_to_what_it_writes_and_keeps_the_set(markets) -> None:
    account = _account(markets.engine)
    before, at, after = (_publish(account, when, OPEN) for when in DAYS[:3])

    closed = _publish(account, DAYS[1], [], overwrite=True)

    assert closed == {
        "holdings_set_uid": at["holdings_set_uid"],
        "holdings_date": DAYS[1],
        "holdings": [],
    }
    assert _get_many(account, order="asc") == [before, closed, after]
    assert _count(markets.engine, "ms_markets__accountholdingsts") == 2

    reopened = _publish(account, DAYS[1], OPEN, overwrite=True)

    assert reopened == at
    assert _get_many(account, order="asc") == [before, at, after]
    (stored,) = AccountHoldingsSet.filter(account_uid=account, time_index=DAYS[1])
    assert stored.is_flat is False


def test_a_flat_overwrite_finishes_a_set_without_rows(markets) -> None:
    # A close stored before `is_flat` existed is a set without rows, published again.
    account = _account(markets.engine)
    unfinished = AccountHoldingsSet.create(account_uid=account, time_index=DAYS[0])

    closed = _publish(account, DAYS[0], [], overwrite=True)

    assert closed["holdings_set_uid"] == str(unfinished.uid)
    assert _get(account) == closed


def test_a_missing_account_an_unobserved_one_and_missing_positions(markets) -> None:
    account = _account(markets.engine)

    assert _publish(uuid.uuid4(), DAYS[0], []) is None
    assert _get(uuid.uuid4()) is None
    assert _get_many(uuid.uuid4()) is None
    assert _get(account) == EMPTY
    assert _get_many(account) == []
    with pytest.raises(TypeError):
        AccountHoldingsSnapshots.publish(account_uid=account, holdings_date=DAYS[0])
    with pytest.raises(TypeError):
        _publish(account, DAYS[0], None)
    assert _count(markets.engine, "ms_markets__accountholdingsset") == 0


def test_the_row_api_does_not_accept_is_flat(markets) -> None:
    account = _account(markets.engine)
    closed = _publish(account, DAYS[0], [])
    values = {"account_uid": account, "time_index": DAYS[1], "is_flat": True}

    for write in (
        lambda: AccountHoldingsSet.create(**values),
        lambda: AccountHoldingsSet.upsert(**values),
        lambda: AccountHoldingsSet.upsert_many([values]),
        lambda: AccountHoldingsSet.update(closed["holdings_set_uid"], is_flat=False),
    ):
        with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
            write()
    assert _get_many(account) == [closed]


def test_the_allocation_takes_a_flat_set_and_refuses_an_unfinished_one(markets) -> None:
    engine = markets.engine
    account = _account(engine)
    portfolio = _portfolio(engine)
    target = _write_target(markets, account, [_portfolio_position(portfolio)])
    closed = _publish(account, DAYS[1], [])
    AccountHoldingsSet.create(account_uid=account, time_index=DAYS[2])

    def plan(when):
        return plan_account_virtual_fund_allocations_in_context(
            markets.context,
            account_uid=account,
            position_set_uid=target["rows"][0]["position_set_uid"],
            valuation_time=when,
            sized_targets=[
                {"target_type": "portfolio", "target_uid": str(portfolio), "positions": []}
            ],
        )

    flat = plan(DAYS[1])
    assert flat.source_account_holdings_set_uid == closed["holdings_set_uid"]
    assert flat.lines == ()
    with pytest.raises(AllocationError) as refused:
        plan(DAYS[2])
    assert (refused.value.code, refused.value.status_code) == ("not_found", 404)


def test_a_close_survives_the_remote_backend(markets) -> None:
    account = _account(markets.engine)

    class Backend:
        """The Markets API's row route: JSON in, the same method on the runtime, JSON out."""

        def call(self, resource, operation, arguments):
            cls = registered_row_classes()[resource]
            decoded = decode_arguments(cls, operation, json.loads(json.dumps(arguments)))
            with runtime_backend_only():
                result = remote_operations(cls)[operation](cls, **decoded)
            return json.loads(json.dumps(encode_result(result)))

    use_remote_backend(Backend())
    try:
        opened = _publish(account, DAYS[0], OPEN)
        closed = _publish(account, DAYS[1], [])
        latest, both = _get(account), _get_many(account)
    finally:
        use_runtime_backend()

    assert closed["holdings"] == []
    assert dt.datetime.fromisoformat(closed["holdings_date"]) == DAYS[1]
    assert latest == closed
    assert both == [closed, opened]


def test_the_snapshot_reads_search_the_sets_and_the_rows_by_index(markets) -> None:
    from msm.repositories.account_snapshot_reads import (
        build_account_holdings_set_operation,
        build_account_holdings_snapshots_operation,
    )

    account = _account(markets.engine)
    for operation in (
        build_account_holdings_set_operation(
            markets.context,
            account_uid=account,
            order="desc",
            holdings_date=None,
            include_asset_detail=False,
        ),
        build_account_holdings_snapshots_operation(
            markets.context, account_uid=account, snapshots=3
        ),
        build_account_holdings_snapshots_operation(
            markets.context, account_uid=account, holdings_dates=DAYS[:2]
        ),
    ):
        reads = table_reads(
            markets.engine,
            operation,
            ("ms_markets__accountholdingsset", "ms_markets__accountholdingsts", "snapshot_rows"),
        )
        for steps in reads.values():
            assert steps
            assert all(step.startswith("SEARCH") for step in steps), reads
