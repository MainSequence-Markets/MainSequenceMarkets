"""Composite rows and holdings snapshots read and write in batches (ADR 0047 remote parity)."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest

from msm.api import assets as assets_api
from msm.api.assets import CurrencySpot
from msm.api.derivatives import Future
from tests.support.markets_runtime import serve_runtime


@pytest.fixture
def runtime(monkeypatch):
    serve_runtime(
        monkeypatch, lambda **_kwargs: SimpleNamespace(context=SimpleNamespace(timeout=None))
    )


class _Tables:
    """Answer composite reads from memory and record each one."""

    def __init__(self, monkeypatch) -> None:
        self.statements: list[tuple[str, str]] = []
        self.assets: list[dict[str, Any]] = []
        self.details: list[dict[str, Any]] = []
        monkeypatch.setattr(assets_api, "search_model", self.search)

    def add(self, unique_identifier: str, asset_type: str, **details: Any) -> None:
        uid = str(uuid.uuid4())
        self.assets.append(
            {"uid": uid, "unique_identifier": unique_identifier, "asset_type": asset_type}
        )
        self.details.append({"asset_uid": uid, **details})

    def search(self, context, *, model, in_filters=None, limit=500, offset=0, order_by=None, **kwargs):
        self.statements.append(("search", model.__name__))
        filters = in_filters or {}
        if model.__name__ == "AssetTable":
            wanted = {str(uid) for uid in filters.get("uid", [])}
            return {"rows": [row for row in self.assets if row["uid"] in wanted]}
        rows = [
            row
            for row in self.details
            if all(str(row.get(column)) in {str(item) for item in items} for column, items in filters.items())
        ]
        return {"rows": sorted(rows, key=lambda row: row["asset_uid"])[offset : offset + limit]}


def test_currency_spot_filter_reads_each_table_once(monkeypatch, runtime) -> None:
    tables = _Tables(monkeypatch)
    usd, eur, gbp = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    tables.add("EUR/USD", "currency_spot", base_currency_uid=eur, quote_currency_uid=usd)
    tables.add("GBP/USD", "currency_spot", base_currency_uid=gbp, quote_currency_uid=usd)

    found = CurrencySpot.filter(base_currency_uids=[str(gbp)])

    assert [spot.unique_identifier for spot in found] == ["GBP/USD"]
    assert found[0].quote_currency_uid == usd
    assert tables.statements == [
        ("search", "CurrencySpotAssetDetailsTable"),
        ("search", "AssetTable"),
    ]


def test_future_filter_selects_by_kind_and_underlying_index(monkeypatch, runtime) -> None:
    tables = _Tables(monkeypatch)
    usdt = uuid.uuid4()
    tables.add(
        "BTCUSDT-PERP",
        "future",
        kind="PERPETUAL",
        underlying_index_uid=uuid.uuid4(),
        quote_unit="USDT",
        settlement_asset=usdt,
        margin_asset=usdt,
        settlement_model="LINEAR",
        settlement_method="CASH",
        contract_size="1",
        contract_unit="BTC",
    )

    (future,) = Future.filter(kinds=["perpetual"])

    assert (future.unique_identifier, future.contract_size) == ("BTCUSDT-PERP", Decimal("1"))
    assert Future.filter(underlying_index_uids=[uuid.uuid4()]) == []


def test_holdings_snapshots_are_one_complete_read(monkeypatch) -> None:
    from msm.services.accounts import core

    account_uid = str(uuid.uuid4())
    times = [dt.datetime(2026, 1, day, tzinfo=dt.UTC) for day in (3, 2, 1)]
    rows = [
        {"time_index": time, "account_uid": account_uid, "asset_identifier": f"A{index}",
         "holdings_set_uid": f"set-{time.day}", "quantity": 1, "direction": 1}
        for time in times
        for index in range(600)
    ]
    calls: list[dict[str, Any]] = []

    def read_snapshots(context, *, account_uid, order, holdings_dates, snapshots):
        calls.append({"order": order, "holdings_dates": holdings_dates, "snapshots": snapshots})
        selected = holdings_dates if holdings_dates is not None else times[:snapshots]
        return {"rows": [row for row in rows if row["time_index"] in selected]}

    monkeypatch.setattr(core, "read_account_holdings_snapshots", read_snapshots)
    monkeypatch.setattr(core, "get_account_by_uid", lambda context, uid: {"row": {"uid": account_uid}})

    latest_two = core.get_account_holdings_snapshots_response(object(), account_uid=account_uid, limit=2)

    assert [snapshot["holdings_date"] for snapshot in latest_two] == times[:2]
    assert [len(snapshot["holdings"]) for snapshot in latest_two] == [600, 600]
    assert calls == [{"order": "desc", "holdings_dates": None, "snapshots": 2}]

    calls.clear()
    chosen = core.get_account_holdings_snapshots_response(
        object(), account_uid=account_uid, holdings_dates=[times[2], dt.datetime(2020, 1, 1, tzinfo=dt.UTC)]
    )
    assert [snapshot["holdings_date"] for snapshot in chosen] == [times[2]]
    assert calls[0]["holdings_dates"][0] == times[2]

    calls.clear()
    # An empty list of dates selects nothing; it does not fall back to the latest.
    assert (
        core.get_account_holdings_snapshots_response(object(), account_uid=account_uid, holdings_dates=[])
        == []
    )
    assert calls == []
