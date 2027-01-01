"""`Future.filter` and `CurrencySpot.filter` on PostgreSQL (issue 186).

Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to an empty, disposable ``markets_*``
database on localhost. `test_sqlite_composite_filters` checks each filter; this checks that
PostgreSQL runs the statement and answers the same rows, pages and order.
"""

from __future__ import annotations

import datetime as dt
import uuid
from types import SimpleNamespace

from msm.api.assets import Asset, CurrencySpot
from msm.api.derivatives import Future
from tests.support.markets_runtime import serve_runtime
from tests.support.postgresql_markets import _insert


def test_each_page_is_one_read(postgresql_markets, monkeypatch) -> None:
    engine, context, operations = postgresql_markets
    serve_runtime(monkeypatch, lambda **_kwargs: SimpleNamespace(context=context))
    usd = Asset.get_or_create_currency("USD").uid
    index, other = (
        _insert(engine, "ms_markets__index", calculation_method="custom", value_format="decimal")[
            "uid"
        ]
        for _ in range(2)
    )
    futures = sorted(
        Future.upsert_many(
            [
                {
                    "unique_identifier": f"F{number}",
                    "kind": "EXPIRING",
                    "expires_at": dt.datetime(2030, 1, 1, tzinfo=dt.UTC),
                    "underlying_index_uid": index,
                    "quote_unit": "USD",
                    "settlement_asset": usd,
                    "margin_asset": usd,
                    "settlement_model": "LINEAR",
                    "settlement_method": "CASH",
                    "contract_size": "0.5",
                    "contract_unit": "BTC",
                    "metadata": {"lot": {"number": number}} if number else None,
                }
                for number in range(7)
            ]
        ).upserted,
        key=lambda row: row.asset_uid,
    )
    spots = sorted(
        CurrencySpot.upsert_many(
            [
                {
                    "unique_identifier": f"{base}/USD",
                    "base_currency_uid": Asset.get_or_create_currency(base).uid,
                    "quote_currency_uid": usd,
                }
                for base in ("BTC", "ETH", "SOL")
            ]
        ).upserted,
        key=lambda row: row.asset_uid,
    )

    def read(cls, **arguments) -> list:
        operations.clear()
        rows = cls.filter(**arguments)
        assert operations == ["read"]
        return rows

    assert [read(Future, limit=3, offset=offset) for offset in (0, 3, 6)] == [
        futures[:3],
        futures[3:6],
        futures[6:],
    ]
    assert read(
        Future,
        asset_uids=[futures[5].asset_uid, futures[1].asset_uid],
        underlying_index_uids=[index],
        kinds=["expiring"],
    ) == [futures[1], futures[5]]
    assert read(Future, underlying_index_uids=[other]) == []
    assert read(CurrencySpot, quote_currency_uids=[usd], limit=2) == spots[:2]
    assert read(CurrencySpot, base_currency_uids=[uuid.uuid4()]) == []

    with engine.begin() as connection:
        # Without the triggers of the foreign key, so that the details stay.
        connection.exec_driver_sql("SET LOCAL session_replication_role = replica")
        connection.exec_driver_sql(
            "DELETE FROM ms_markets__asset WHERE uid = %s", (futures[1].asset_uid,)
        )
    assert read(Future, limit=3) == [futures[0], futures[2]]
    assert read(Future, limit=3, offset=3) == futures[3:6]
