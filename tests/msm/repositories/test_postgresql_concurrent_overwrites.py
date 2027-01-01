"""Two writes of one account snapshot at the same time on PostgreSQL (#188).

Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to run these tests; they are skipped
otherwise. SQLite runs one write at a time, so only PostgreSQL can interleave them.
"""

from __future__ import annotations

import contextvars
import datetime as dt
from concurrent.futures import ThreadPoolExecutor

import pytest

from metatables import MetaTable
from msm.services import (
    add_account_holdings_snapshot_response,
    add_account_target_positions_snapshot_response,
)
from msm.time_index.accounts.storage import AccountHoldingsStorage, TargetPositionsStorage
from tests.support.postgresql_markets import (
    WHEN,
    _insert,
    _scalar_rows,
    left_open,
    wait_until_blocked,
)

CASES = {
    "another asset": (True, ["MSFT"], True),
    "the same asset": (True, ["AAPL"], True),
    "no positions": (True, [], True),
    "the first snapshot": (False, ["MSFT"], True),
    "without overwrite": (False, ["MSFT"], False),
}
"""Whether a snapshot is stored, the second write's assets, and its ``overwrite``."""


@pytest.mark.parametrize("kind", ["holdings", "target"])
def test_the_second_of_two_writes_replaces_the_first(postgresql_markets, monkeypatch, kind) -> None:
    engine, context, _operations = postgresql_markets
    assets = {
        name: str(_insert(engine, "ms_markets__asset", unique_identifier=name)["uid"])
        for name in ("AAPL", "MSFT")
    }
    account = str(_insert(engine, "ms_markets__account")["uid"])

    def write(when, names, quantity, overwrite=True):
        if kind == "holdings":
            return add_account_holdings_snapshot_response(
                context,
                account_uid=account,
                holdings_date=when,
                positions=[{"asset_identifier": name, "quantity": quantity} for name in names],
                overwrite=overwrite,
            )
        return add_account_target_positions_snapshot_response(
            context,
            account_uid=account,
            target_positions_date=when,
            positions=[
                {
                    "target_type": "asset",
                    "target_uid": assets[name],
                    "asset_uid": assets[name],
                    "single_asset_quantity": quantity,
                }
                for name in names
            ],
            overwrite=overwrite,
        )

    def stored(when):
        rows, asset, quantity = (
            (AccountHoldingsStorage, "r.asset_identifier = a.unique_identifier", "quantity")
            if kind == "holdings"
            else (TargetPositionsStorage, "r.asset_uid = a.uid", "single_asset_quantity")
        )
        return _scalar_rows(
            engine,
            f"SELECT a.unique_identifier, r.{quantity} FROM {rows.__table__.name} r "
            f"JOIN ms_markets__asset a ON {asset} "
            f"WHERE r.time_index = '{when.isoformat()}' ORDER BY 1",
        )

    outcomes = {}
    for day, (case, (exists, names, overwrite)) in enumerate(CASES.items(), start=1):
        when = WHEN + dt.timedelta(days=day)
        if exists:
            write(when, ["AAPL"], 1)
        second = contextvars.copy_context()
        with engine.connect() as first, ThreadPoolExecutor(1) as pool:
            with monkeypatch.context() as patch:
                patch.setattr(MetaTable, "execute_transaction", left_open(first))
                write(when, ["AAPL"], 2)
            waiting = pool.submit(second.run, write, when, names, 3, overwrite)
            wait_until_blocked(engine, waiting)
            first.commit()
            error = waiting.exception(timeout=30)
        outcomes[case] = type(error).__name__ if error else "written", stored(when)

    refused = {
        "holdings": "AccountHoldingsSnapshotExistsError",
        "target": "AccountTargetPositionsSnapshotExistsError",
    }[kind]
    assert outcomes == {
        "another asset": ("written", [("MSFT", 3.0)]),
        "the same asset": ("written", [("AAPL", 3.0)]),
        "no positions": ("written", []),
        "the first snapshot": ("written", [("MSFT", 3.0)]),
        "without overwrite": (refused, [("AAPL", 2.0)]),
    }
