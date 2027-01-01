"""`Future.filter` and `CurrencySpot.filter` read each page in one MetaTables read (issue 186).

Run on a migrated SQLite DataSource through MetaTables' own server code;
`test_postgresql_composite_filters` runs the statement on PostgreSQL.
"""

from __future__ import annotations

import json
import uuid
from types import SimpleNamespace

import pytest

from msm.api.assets import Asset, CurrencySpot
from msm.api.derivatives import Future
from msm.api.remote import (
    decode_arguments,
    encode_result,
    runtime_backend_only,
    use_remote_backend,
    use_runtime_backend,
)
from msm.repositories.operation_count import counting_operations
from tests.support.sqlite_markets import _insert, serve_row_operations


@pytest.fixture
def markets(sqlite_markets, monkeypatch):
    serve_row_operations(monkeypatch, sqlite_markets)
    return sqlite_markets


@pytest.fixture
def futures(markets) -> list[Future]:
    """Nine futures in the order of their uids, of two kinds on two indexes."""

    usd = Asset.get_or_create_currency("USD").uid
    indexes = [
        uuid.UUID(
            _insert(
                markets.engine,
                "ms_markets__index",
                calculation_method="custom",
                value_format="decimal",
            )["uid"]
        )
        for _ in range(2)
    ]
    answer = Future.upsert_many(
        [
            {
                "unique_identifier": f"F{number}",
                "kind": "EXPIRING" if number % 3 == 0 else "PERPETUAL",
                "expires_at": "2030-01-01T00:00:00Z" if number % 3 == 0 else None,
                "underlying_index_uid": indexes[number % 2],
                "quote_unit": "USD",
                "settlement_asset": usd,
                "margin_asset": usd,
                "settlement_model": "LINEAR",
                "settlement_method": "CASH",
                "contract_size": "0.5",
                "contract_unit": "BTC",
                "metadata": {"lot": {"number": number}} if number else None,
            }
            for number in range(9)
        ]
    )
    assert answer.failed == []
    return sorted(answer.upserted, key=lambda row: row.asset_uid)


@pytest.fixture
def spots(markets) -> list[CurrencySpot]:
    """Six currency spots in the order of their uids: three bases, two quotes."""

    uids = {
        code: Asset.get_or_create_currency(code).uid for code in ("BTC", "ETH", "SOL", "USD", "EUR")
    }
    answer = CurrencySpot.upsert_many(
        [
            {
                "unique_identifier": f"{base}/{quote}",
                "base_currency_uid": uids[base],
                "quote_currency_uid": uids[quote],
            }
            for base in ("BTC", "ETH", "SOL")
            for quote in ("USD", "EUR")
        ]
    )
    assert answer.failed == []
    return sorted(answer.upserted, key=lambda row: row.asset_uid)


def read(cls, **arguments) -> list:
    """What ``cls.filter`` answers, after checking that it sent one MetaTables read."""

    with counting_operations() as count:
        rows = cls.filter(**arguments)
    assert count.operations == 1
    return rows


def delete_asset_only(markets, asset_uid: uuid.UUID) -> None:
    """Delete an asset and leave its details, which the foreign key would delete with it."""

    with markets.engine.begin() as connection:
        # This connection does not enforce foreign keys; those of MetaTables do.
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 0
        connection.exec_driver_sql("DELETE FROM ms_markets__asset WHERE uid = ?", (asset_uid.hex,))


def test_futures_are_read_by_each_filter_and_by_all_of_them(futures) -> None:
    index = futures[0].underlying_index_uid
    chosen = [futures[7], futures[2], futures[4], futures[0]]

    assert read(Future) == futures
    assert read(Future, asset_uids=[row.asset_uid for row in chosen]) == [
        row for row in futures if row in chosen
    ]
    assert read(Future, underlying_index_uids=[index]) == [
        row for row in futures if row.underlying_index_uid == index
    ]
    assert read(Future, kinds=["perpetual"]) == [row for row in futures if row.kind == "PERPETUAL"]
    combined = [
        row for row in chosen if row.underlying_index_uid == index and row.kind == futures[0].kind
    ]
    assert read(
        Future,
        asset_uids=[str(row.asset_uid) for row in chosen],
        underlying_index_uids=[str(index)],
        kinds=[futures[0].kind],
    ) == sorted(combined, key=lambda row: row.asset_uid)


def test_currency_spots_are_read_by_each_filter_and_by_all_of_them(spots) -> None:
    base, quote = spots[0].base_currency_uid, spots[0].quote_currency_uid
    others = [row for row in spots if row.base_currency_uid != base]

    assert read(CurrencySpot) == spots
    assert read(CurrencySpot, asset_uids=[spots[5].asset_uid, spots[1].asset_uid]) == [
        spots[1],
        spots[5],
    ]
    assert read(CurrencySpot, base_currency_uids=[base]) == [
        row for row in spots if row not in others
    ]
    assert read(CurrencySpot, quote_currency_uids=[quote]) == [
        row for row in spots if row.quote_currency_uid == quote
    ]
    assert read(
        CurrencySpot,
        asset_uids=[row.asset_uid for row in spots],
        base_currency_uids=[base],
        quote_currency_uids=[quote],
    ) == [spots[0]]


def test_an_empty_list_does_not_filter(futures) -> None:
    assert read(Future, asset_uids=[], underlying_index_uids=[], kinds=[]) == futures


def test_an_empty_answer_is_one_read(futures, spots) -> None:
    assert read(Future, asset_uids=[uuid.uuid4()]) == []
    assert read(Future, offset=len(futures)) == []
    assert read(CurrencySpot, base_currency_uids=[uuid.uuid4()]) == []


def test_pages_hold_every_row_once_in_order(futures, spots) -> None:
    for cls, rows in ((Future, futures), (CurrencySpot, spots)):
        pages = [read(cls, limit=4, offset=offset) for offset in (0, 4, 8)]

        assert pages == [rows[:4], rows[4:8], rows[8:]]

    perpetuals = [row for row in futures if row.kind == "PERPETUAL"]
    pages = [read(Future, kinds=["PERPETUAL"], limit=4, offset=offset) for offset in (0, 4)]
    assert pages == [perpetuals[:4], perpetuals[4:]]


@pytest.mark.parametrize("kind", ["futures", "spots"])
def test_details_without_an_asset_shorten_their_own_page(markets, request, kind) -> None:
    rows = request.getfixturevalue(kind)
    cls = type(rows[0])
    delete_asset_only(markets, rows[1].asset_uid)

    assert read(cls, limit=3) == [rows[0], rows[2]]
    assert read(cls, limit=3, offset=3) == rows[3:6]
    assert read(cls, asset_uids=[rows[1].asset_uid]) == []


def test_a_filter_answers_the_same_through_the_remote_backend(futures, spots) -> None:
    calls = []

    def call(resource, operation, arguments):
        calls.append((resource, operation))
        cls = {"future": Future, "currency-spot": CurrencySpot}[resource]
        decoded = decode_arguments(cls, operation, json.loads(json.dumps(arguments)))
        with runtime_backend_only():
            return json.loads(json.dumps(encode_result(getattr(cls, operation)(**decoded))))

    use_remote_backend(SimpleNamespace(call=call))
    try:
        assert (
            Future.filter(kinds=["EXPIRING"], limit=2)
            == [row for row in futures if row.kind == "EXPIRING"][:2]
        )
        assert CurrencySpot.filter(asset_uids=[spots[3].asset_uid]) == [spots[3]]
    finally:
        use_runtime_backend()
    assert calls == [("future", "filter"), ("currency-spot", "filter")]
