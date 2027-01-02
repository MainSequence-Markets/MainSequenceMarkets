"""The asset registration transaction on PostgreSQL (issue 184, ADR 0057).

Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to an empty, disposable ``markets_*``
database on localhost. `test_sqlite_asset_writes` checks what a registration does; these
check the statements PostgreSQL runs, their size, and its error text. The constraint a
test adds refuses a marked row after the transaction's first write.
"""

from __future__ import annotations

import datetime as dt
import uuid
from types import SimpleNamespace

import pytest
from mainsequence.client.exceptions import BadRequestError

from metatables import MetaTable
from msm.api.assets import Asset, AssetType, Bond, CurrencySpot
from msm.api.calendars import Calendar
from msm.api.derivatives import Future
from msm.api.issuers import Issuer
from msm.repositories.crud import MAX_STATEMENT_PARAMETERS, MAX_STATEMENT_SQL_CHARACTERS
from tests.support.database_refusals import refusals_as_the_client_raises_them
from tests.support.markets_runtime import serve_runtime
from tests.support.postgresql_markets import _insert, _scalar_rows

REFUSED = "REFUSED"


@pytest.fixture
def markets(postgresql_markets, monkeypatch):
    engine, context, operations = postgresql_markets
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE mainsequence_markets.future_asset_details "
            f"ADD CONSTRAINT refused_unit CHECK (contract_unit <> '{REFUSED}')"
        )
    run = MetaTable.execute_transaction
    statements = []

    def execute_transaction(transaction, *, timeout=None):
        statements.extend(transaction.statements)
        return run(transaction, timeout=timeout)

    monkeypatch.setattr(MetaTable, "execute_transaction", execute_transaction)
    refusals_as_the_client_raises_them(monkeypatch)
    serve_runtime(monkeypatch, lambda **_kwargs: SimpleNamespace(context=context))
    for name in ("NYSE", "DESK"):
        Calendar.create(unique_identifier=name, display_name=name, calendar_type="CUSTOM")
    index = _insert(
        engine, "index", calculation_method="custom", value_format="decimal"
    )
    return SimpleNamespace(
        engine=engine,
        operations=operations,
        statements=statements,
        index=index["uid"],
        usd=Asset.get_or_create_currency("USD").uid,
        eur=Asset.get_or_create_currency("EUR").uid,
    )


def future(markets, identifier: str, **values) -> dict:
    return {
        "unique_identifier": identifier,
        "kind": "PERPETUAL",
        "underlying_index_uid": markets.index,
        "quote_unit": "USD",
        "settlement_asset": markets.usd,
        "margin_asset": markets.usd,
        "settlement_model": "LINEAR",
        "settlement_method": "CASH",
        "contract_size": "1",
        "contract_unit": "BTC",
        "calendar_identifier": "NYSE",
        **values,
    }


VERSIONS = (
    "SELECT a.unique_identifier, a.uid, a.xmin::text, d.xmin::text, l.xmin::text, c.unique_identifier "
    "FROM mainsequence_markets.asset a JOIN mainsequence_markets.future_asset_details d ON d.asset_uid = a.uid "
    "LEFT JOIN mainsequence_markets.asset_calendar l ON l.asset_uid = a.uid "
    "LEFT JOIN mainsequence_markets.calendar c ON c.uid = l.calendar_uid ORDER BY 1"
)


def test_a_long_mixed_list_writes_every_valid_future(markets) -> None:
    refused = {
        3: {"calendar_identifier": "MISSING"},
        700: {"contract_unit": REFUSED},
        1400: {"settlement_asset": uuid.uuid4()},
    }
    values = [
        future(markets, f"F{index:04d}", metadata={"lot": index}, **refused.get(index, {}))
        for index in range(1500)
    ]
    values[9] |= {"kind": "EXPIRING", "expires_at": dt.datetime(2030, 1, 1, tzinfo=dt.UTC)}

    answer = Future.upsert_many(values)

    valid = [row["unique_identifier"] for index, row in enumerate(values) if index not in refused]
    assert [row.unique_identifier for row in answer.upserted] == valid
    assert answer.upserted[8].expires_at == dt.datetime(2030, 1, 1, tzinfo=dt.UTC)
    assert answer.upserted[8].metadata == {"lot": 9}
    reasons = {failure.unique_identifier: failure.detail for failure in answer.failed}
    assert list(reasons) == ["F0003", "F0700", "F1400"]
    assert 'violates check constraint "refused_unit"' in reasons["F0700"]
    assert (
        max(len(statement.sql) for statement in markets.statements) <= MAX_STATEMENT_SQL_CHARACTERS
    )
    assert (
        max(len(statement.parameters) for statement in markets.statements)
        <= MAX_STATEMENT_PARAMETERS
    )
    stored = _scalar_rows(markets.engine, VERSIONS)
    assert [(row[0], row[-1]) for row in stored] == [(name, "NYSE") for name in valid]
    # No refused item left an asset.
    assert _scalar_rows(markets.engine, "SELECT count(*) FROM mainsequence_markets.asset") == [(1497 + 2,)]

    # The same call again, corrected, adds the refused ones and rewrites no other row.
    markets.operations.clear()
    for index in refused:
        values[index] = future(markets, f"F{index:04d}")
    again = Future.upsert_many(values)

    assert again.failed == []
    assert len(again.upserted) == 1500
    after = {row[0]: row for row in _scalar_rows(markets.engine, VERSIONS)}
    assert [after[row[0]] for row in stored] == stored
    # Two transactions hold the list; the calendars and the two referenced tables are read once.
    assert markets.operations == ["read", "read", "read", "transaction", "transaction"]


def test_a_failed_update_keeps_the_previous_contract(markets) -> None:
    Future.upsert(future(markets, "F1"))
    before = _scalar_rows(markets.engine, VERSIONS)

    with pytest.raises(BadRequestError, match="refused_unit"):
        Future.upsert(
            future(
                markets, "F1", contract_unit=REFUSED, contract_size="5", calendar_identifier="DESK"
            )
        )

    assert _scalar_rows(markets.engine, VERSIONS) == before


def test_assets_spots_and_bonds_are_inserted_updated_and_left_alone(markets) -> None:
    issuer = Issuer.upsert(unique_identifier="ACME", display_name="Acme").uid
    pair = {
        "unique_identifier": "EURUSD",
        "base_currency_uid": markets.eur,
        "quote_currency_uid": markets.usd,
        "calendar_identifier": "DESK",
    }
    bond = {
        "unique_identifier": "ACME-2030",
        "issuer_uid": issuer,
        "currency_asset_uid": markets.usd,
        "issue_date": dt.date(2020, 1, 1),
        "status": "ACTIVE",
        "calendar_identifier": "NYSE",
    }

    (spot,) = CurrencySpot.upsert_many([pair]).upserted
    # PostgreSQL refuses a second asset for the same pair; the other items are written.
    mixed = CurrencySpot.upsert_many(
        [
            {**pair, "unique_identifier": "EURUSD-2"},
            {
                **pair,
                "unique_identifier": "USDEUR",
                "base_currency_uid": markets.usd,
                "quote_currency_uid": markets.eur,
            },
        ]
    )
    first = Bond.upsert(bond)
    matured = Bond.upsert({**bond, "maturity_date": dt.date(2030, 1, 1)})
    AssetType.upsert(asset_type="equity", display_name="Equity")
    plain = Asset.upsert_many(
        [
            {"unique_identifier": "EURUSD"},
            {"unique_identifier": "ACME", "asset_type": "equity"},
            {"unique_identifier": "NUL\x00"},
        ]
    )

    assert CurrencySpot.upsert(pair) == spot
    assert [row.unique_identifier for row in mixed.upserted] == ["USDEUR"]
    assert "violates unique constraint" in mixed.failed[0].detail
    assert (matured.uid, matured.maturity_date) == (first.uid, dt.date(2030, 1, 1))
    assert [row.asset_type for row in plain.upserted] == ["currency_spot", "equity"]
    assert [failure.unique_identifier for failure in plain.failed] == ["NUL\x00"]
