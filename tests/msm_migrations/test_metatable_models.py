"""The migration provider's models: every package's MetaTables, as the registry collects them.

Split from ``tests/msm/models/test_metatable_models.py``.
"""

from __future__ import annotations

import re

import sqlalchemy as sa

from metatables import (
    POSTGRES_IDENTIFIER_MAX_LENGTH,
    PlatformManagedMetaTable,
    PlatformTimeIndexMetaTable,
)
from msm.base import MARKETS_NAMESPACE, table_identifier, table_relation
from msm.models import (
    AssetTable,
    AssetTypeTable,
    IndexTable,
    IndexTypeTable,
    PortfolioTable,
    VirtualFundTable,
)
from msm.time_index.accounts.storage import AccountHoldingsStorage
from msm.time_index.indices.storage import (
    IndexValues1d,
    IndexValues1h,
    IndexValues1m,
    IndexValuesStorage,
)
from msm_migrations.registry import metatable_provider_models
from msm_pricing.models import AssetCurrentPricingDetailsTable
from msm_pricing.time_index.pricing_details.storage import AssetPricingDetailsStorage
from msm_portfolios.models.portfolios.metadata import PortfolioMetadataTable
from msm_portfolios.time_index.portfolios.storage import (
    PORTFOLIO_DATASET_TABLES,
    PortfolioEventLedgerStorage,
)

SHARED_CONCEPTS = [
    {IndexValuesStorage, IndexValues1m, IndexValues1h, IndexValues1d},
    {AssetCurrentPricingDetailsTable, AssetPricingDetailsStorage},
]
"""Tables that hold the same thing: index values per interval, and an asset's terms now and then."""


def test_time_index_provider_models_have_valid_storage_layouts() -> None:
    # Run the API's own layout check: without __storage_layout__, MetaTables
    # derives the lookup index name from the identity dimensions and rejects
    # it when it exceeds PostgreSQL's 63-character limit.
    from metatables.api.backend.contracts.storage_layouts import parse_storage_layout

    time_index_models = [
        model
        for model in metatable_provider_models()
        if issubclass(model, PlatformTimeIndexMetaTable)
    ]
    assert PortfolioEventLedgerStorage in time_index_models

    for model in time_index_models:
        layout = parse_storage_layout(
            getattr(model, "__storage_layout__", None),
            time_index_name=model.__time_index_name__,
            index_names=model.__index_names__,
            columns_by_name={column.name: column for column in model.__table__.columns},
        )
        for secondary_index in layout.secondary_indexes:
            # The physical index is "<name>_idx" and must not be truncated.
            assert len(f"{secondary_index.name}_idx") <= 63, model.__name__


def test_every_column_says_what_it_holds() -> None:
    for model in metatable_provider_models():
        for column in model.__table__.columns:
            description = column.info.get("description")

            assert isinstance(description, str), f"{model.__name__}.{column.name}"
            assert description.strip() == description, f"{model.__name__}.{column.name}"
            assert len(description.split()) >= 3, f"{model.__name__}.{column.name}"


def test_every_table_is_in_the_markets_schema_under_its_own_name() -> None:
    models = metatable_provider_models()
    relations = [table_relation(model) for model in models]

    assert {schema for schema, _name in relations} == {MARKETS_NAMESPACE}
    assert len(set(relations)) == len(relations) == 66
    for model in models:
        # Lower-case words; the key of an Index-value table follows a double underscore.
        assert re.fullmatch(r"[a-z][a-z0-9]*(__?[a-z0-9]+)*", model.__table__.name)
        assert len(table_identifier(model)) <= POSTGRES_IDENTIFIER_MAX_LENGTH


def test_every_table_says_what_one_row_is() -> None:
    """Its concept name, description and labels, which the catalog shows (MetaTables ADR 0041)."""

    concepts: dict[str, set[type]] = {}
    for model in metatable_provider_models():
        description = model.__metatable_description__
        assert description == description.strip(), model.__name__
        assert len(description) <= 500, model.__name__
        assert 2 <= len(model.__metatable_labels__) <= 6, model.__name__
        if model is not IndexValuesStorage:  # the contract of the others, which holds no rows
            assert description.startswith("One row per "), model.__name__
        concepts.setdefault(model.__metatable_concept_name__, set()).add(model)
    assert None not in concepts
    assert [tables for tables in concepts.values() if len(tables) > 1] == SHARED_CONCEPTS


def test_a_type_is_registered_before_what_has_it_and_settings_go_with_their_portfolio() -> None:
    def key(model, column: str) -> tuple[object, str]:
        (foreign_key,) = model.__table__.c[column].foreign_keys
        return foreign_key.column, foreign_key.ondelete

    assert key(AssetTable, "asset_type") == (AssetTypeTable.__table__.c.asset_type, "RESTRICT")
    assert key(IndexTable, "index_type") == (IndexTypeTable.__table__.c.index_type, "RESTRICT")
    assert key(PortfolioMetadataTable, "unique_identifier") == (
        PortfolioTable.__table__.c.unique_identifier,
        "CASCADE",
    )


def test_every_time_index_unique_key_contains_its_partition_column() -> None:
    for model in metatable_provider_models():
        if not issubclass(model, PlatformTimeIndexMetaTable):
            continue
        keys = [index for index in model.__table__.indexes if index.unique]
        keys += [
            constraint
            for constraint in model.__table__.constraints
            if isinstance(constraint, (sa.UniqueConstraint, sa.PrimaryKeyConstraint))
            and len(constraint.columns)
        ]
        assert keys, model.__name__
        for key in keys:
            assert model.__time_index_name__ in key.columns.keys(), (model.__name__, key.name)


def test_every_portfolio_dataset_has_the_series_index() -> None:
    for table in PORTFOLIO_DATASET_TABLES:
        series = [
            index
            for index in table.model.__table__.indexes
            if [column.name for column in index.columns] == ["portfolio_identifier", "time_index"]
        ]
        assert len(series) == 1, table.key
        assert not series[0].unique


def test_markets_declares_index_values_at_1m_1h_and_1d_after_their_contract() -> None:
    models = metatable_provider_models()
    cadenced = [model for model in models if model.__table__.name.startswith("index_values__")]

    assert [model.__cadence__ for model in cadenced] == ["1m", "1h", "1d"]
    assert models.index(IndexValuesStorage) < models.index(cadenced[0])


def test_a_fund_goes_with_its_target_allocation_and_has_one_portfolio_in_it() -> None:
    table = VirtualFundTable.__table__
    (allocation,) = table.c.account_target_allocation_uid.foreign_keys

    assert allocation.ondelete == "CASCADE"
    assert ["account_target_allocation_uid", "target_portfolio_uid"] in [
        [column.name for column in index.columns] for index in table.indexes if index.unique
    ]


def test_migration_registry_models_use_sdk_base_metatable_classes() -> None:
    registry = metatable_provider_models()
    assert registry
    assert AccountHoldingsStorage in registry
    assert all(issubclass(model, PlatformManagedMetaTable) for model in registry)
    assert issubclass(AccountHoldingsStorage, PlatformTimeIndexMetaTable)
