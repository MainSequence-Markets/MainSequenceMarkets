"""A read with a limit answers every row asked for, or raises (#189).

Run on a migrated SQLite DataSource through MetaTables' own server code, which cuts an answer
at the rows a request asks for, 1,000 by default and 10,000 at most, and at 8 MiB.
"""

from __future__ import annotations

import uuid

import pytest

from metatables import MetaTable
from msm.api.assets import Asset, AssetCalendar
from msm.api.derivatives import Future
from msm.models import (
    AssetTable,
    IndexFormulaDefinitionTable,
    IndexFormulaInputTable,
    IndexTable,
    OpenFigiAssetDetailsTable,
)
from msm.repositories.assets import search_assets
from msm.repositories.complete_reads import IncompleteReadError
from msm.repositories.crud import search_model
from msm.repositories.indices import validate_no_formula_cycle
from msm.repositories.operation_count import counting_operations
from tests.support.sqlite_markets import _insert, _insert_many, serve_row_operations

STORED = 10_500
NAMES = [f"A{number:05d}" for number in range(STORED)]


@pytest.fixture
def markets(sqlite_markets, monkeypatch):
    serve_row_operations(monkeypatch, sqlite_markets)
    return sqlite_markets


@pytest.fixture
def assets(markets):
    with markets.engine.begin() as connection:
        connection.execute(
            AssetTable.__table__.insert(),
            [{"uid": uuid.uuid4(), "unique_identifier": name} for name in NAMES],
        )
    return markets


def names(rows) -> list[str]:
    return [row.unique_identifier for row in rows]


@pytest.mark.parametrize(
    ("limit", "offset", "operations"),
    [
        (1_000, 0, 1),
        (1_001, 0, 1),
        (1_500, 1_000, 1),
        (10_000, 0, 1),
        # Two answers of one read, and the same read again: nothing changed between them.
        (10_001, 0, 4),
        (20_000, 0, 4),
        (20_000, 10_000, 1),
    ],
)
def test_filter_answers_every_row_up_to_its_limit(assets, limit, offset, operations) -> None:
    with counting_operations() as count:
        rows = Asset.filter(limit=limit, offset=offset, order_by="unique_identifier")

    assert names(rows) == NAMES[offset : offset + limit]
    assert count.operations == operations


@pytest.mark.parametrize("order_by", [None, "asset_type", "-asset_type"])
def test_rows_that_tie_in_the_order_are_answered_once(assets, order_by) -> None:
    assert sorted(names(Asset.filter(limit=STORED, order_by=order_by))) == NAMES


def test_filters_apply_to_a_large_limit(assets) -> None:
    with counting_operations() as count:
        rows = Asset.filter(
            limit=5_000, unique_identifier_contains="a0012", order_by="-unique_identifier"
        )

    assert names(rows) == [f"A0012{digit}" for digit in range(9, -1, -1)]
    assert count.operations == 1


def test_every_identifier_named_is_answered(assets) -> None:
    found = Asset.get_many_by_unique_identifier([*NAMES[:1_500], "missing"])

    assert sorted(found) == NAMES[:1_500]


def test_a_select_that_compiles_its_own_limit_is_not_cut(assets) -> None:
    assert names(AssetCalendar.unlinked_assets(limit=1_500)) == NAMES[:1_500]
    assert len(search_assets(assets.context, limit=10_000)["rows"]) == 10_000
    with pytest.raises(ValueError, match="10,000 rows"):
        AssetCalendar.unlinked_assets(limit=10_001)


@pytest.mark.parametrize("changes", [1, 100])
def test_a_table_that_changes_between_two_answers(assets, monkeypatch, changes) -> None:
    """Each change deletes the first asset, which would shift the next answer by one row."""

    execute, deleted = MetaTable.execute_operation, []

    def execute_operation(cls, operation, *, timeout=None):
        answer = execute(operation, timeout=timeout)
        if len(deleted) < changes:
            deleted.append(NAMES[len(deleted)])
            with assets.engine.begin() as connection:
                connection.exec_driver_sql(
                    "DELETE FROM ms_markets__asset WHERE unique_identifier = ?", (deleted[-1],)
                )
        return answer

    monkeypatch.setattr(MetaTable, "execute_operation", classmethod(execute_operation))

    if changes == 1:
        assert names(Asset.filter(limit=STORED, order_by="unique_identifier")) == NAMES[1:]
    else:
        with pytest.raises(IncompleteReadError):
            Asset.filter(limit=STORED, order_by="unique_identifier")


def test_the_order_names_columns_of_the_table(markets) -> None:
    """Also one whose attribute has another name, as ``metadata`` must have."""

    uids = [uuid.uuid4() for _ in range(3)]
    with markets.engine.begin() as connection:
        connection.execute(
            AssetTable.__table__.insert(),
            [{"uid": uid, "unique_identifier": str(uid)} for uid in uids],
        )
        connection.execute(
            OpenFigiAssetDetailsTable.__table__.insert(),
            [
                {"asset_uid": uid, "figi": f"FIGI{number}", "metadata": text}
                for number, (uid, text) in enumerate(zip(uids, "bca", strict=True))
            ],
        )

    for limit in (1_000, 5_000):
        rows = search_model(
            markets.context,
            model=OpenFigiAssetDetailsTable,
            order_by=("-metadata",),
            limit=limit,
        )["rows"]
        assert [(row["metadata"], row["figi"]) for row in rows] == [
            ("c", "FIGI1"),
            ("b", "FIGI0"),
            ("a", "FIGI2"),
        ]
        with pytest.raises(ValueError, match="cannot order by unknown column 'missing'"):
            search_model(markets.context, model=AssetTable, order_by=("missing",), limit=limit)


def test_a_formula_cycle_is_found_among_more_than_one_answer_of_formulas(markets) -> None:
    """The cycle is in the last formula stored, after 1,000 others."""

    def insert(model, rows):
        return _insert_many(markets.engine, model.__table__.name, rows)

    count = 1_100
    indices = insert(
        IndexTable,
        [{"calculation_method": "formula", "value_format": "decimal"} for _ in range(count)],
    )
    definitions = insert(
        IndexFormulaDefinitionTable,
        [
            {
                "index_uid": index["uid"],
                "version": 1,
                "status": "active",
                "formula": 'index["RATE"].price',
                "definition_hash": "0" * 64,
                "alignment_policy": "exact",
                "missing_data_policy": "drop",
            }
            for index in indices
        ],
    )
    first, last = indices[0]["uid"], indices[-1]["uid"]
    insert(
        IndexFormulaInputTable,
        [
            {
                "definition_uid": definitions[-1]["uid"],
                "component_index_uid": first,
                "observable": "x",
            }
        ],
    )

    with pytest.raises(ValueError, match="dependency cycle"):
        validate_no_formula_cycle(
            markets.context,
            index_uid=uuid.UUID(first),
            component_index_uids=[uuid.UUID(last)],
        )


def test_futures_over_one_answer_of_eight_mebibytes(markets) -> None:
    usd = Asset.get_or_create_currency("USD").uid
    index = _insert(
        markets.engine, "ms_markets__index", calculation_method="custom", value_format="decimal"
    )["uid"]
    answer = Future.upsert_many(
        [
            {
                "unique_identifier": f"F{number}",
                "kind": "PERPETUAL",
                "underlying_index_uid": index,
                "quote_unit": "USD",
                "settlement_asset": usd,
                "margin_asset": usd,
                "settlement_model": "LINEAR",
                "settlement_method": "CASH",
                "contract_size": "1",
                "contract_unit": "BTC",
                "metadata": {"number": number, "terms": "x" * 8_000},
            }
            for number in range(1_200)
        ]
    )
    stored = sorted(answer.upserted, key=lambda row: row.asset_uid)
    assert len(stored) == 1_200

    assert Future.filter(limit=1_100) == stored[:1_100]
    assert Future.filter(limit=5_000, offset=100) == stored[100:]
