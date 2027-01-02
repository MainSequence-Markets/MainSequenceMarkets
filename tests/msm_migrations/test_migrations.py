from __future__ import annotations

import datetime as dt
import tomllib
from importlib import resources
from pathlib import Path

import pytest
from sqlalchemy import DateTime, MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from metatables import (
    POSTGRES_IDENTIFIER_MAX_LENGTH,
    PlatformManagedMetaTable,
    PlatformTimeIndexMetaTable,
)
from metatables.migrations import (
    AlembicMetaTableMigration,
    load_alembic_metatable_migration_provider,
    namespace_version_location,
    namespace_version_slug,
)

from msm.base import MARKETS_NAMESPACE, MarketsBase, MarketsTimeIndexMetaTableMixin, table_relation
from msm_migrations import (
    BRANCH_ACCESS,
    MarketsAlembicVersion,
    migration,
)
from msm_migrations.registry import metatable_provider_models
from msm.models import AssetTable


def test_migration_provider_is_single_sdk_alembic_provider() -> None:
    assert isinstance(migration, AlembicMetaTableMigration)
    assert migration.package == "msm"
    assert migration.script_location == "msm_migrations:"
    assert migration.target_metadata is MarketsBase.metadata
    assert migration.alembic_registry is MarketsAlembicVersion
    assert migration.migration_namespace == MARKETS_NAMESPACE == "mainsequence_markets"
    assert MarketsAlembicVersion.__metatable_namespace__ == MARKETS_NAMESPACE
    assert MarketsAlembicVersion.__metatable_identifier__ == "mainsequence_markets__alembic_version"
    # The version table is in the schema of the tables it describes.
    assert migration.version_table_schema == MARKETS_NAMESPACE
    assert migration.version_table == "alembic_version"
    assert migration.after_register_metatables is None
    assert list(migration.metatable_models) == metatable_provider_models()


def test_the_provider_declares_editor_for_its_branch_on_the_markets_namespace() -> None:
    # MetaTables ADR 0029: the migration Job declares the role of every workload of its branch,
    # so a recreated Job or release needs no person's grant. This is the only provider the
    # Job runs, so what it declares is everything the branch holds.
    assert BRANCH_ACCESS == {"mainsequence_markets": "editor"}
    assert migration.branch_access == BRANCH_ACCESS


def test_migration_upgrade_command_uses_metatables_cli_flags() -> None:
    from click import unstyle
    from metatables.cli.app import app
    from typer.testing import CliRunner

    upgrade_command = (
        "metatables --local migrations upgrade --provider msm_migrations:migration head"
    )
    help_result = CliRunner().invoke(
        app,
        ["migrations", "upgrade", "--help"],
        env={"COLUMNS": "200"},
    )
    # Typer forces styled Rich help under GITHUB_ACTIONS, splitting option names
    # with ANSI codes.
    help_text = unstyle(help_result.output)

    assert help_result.exit_code == 0
    assert "--provider" in help_text
    assert "--register-metatables" not in help_text
    assert "--apply" not in help_text
    assert "--register-metatables" not in upgrade_command
    assert "--apply" not in upgrade_command
    provider_reference = upgrade_command.split("--provider ", 1)[1].split()[0]
    assert load_alembic_metatable_migration_provider(provider_reference) is migration


def test_sdk_loader_resolves_msm_migration_provider() -> None:
    loaded = load_alembic_metatable_migration_provider("msm_migrations:migration")

    assert loaded is migration


def test_legacy_migrations_provider_import_is_compatibility_alias() -> None:
    from msm.migrations import migration as legacy_migration

    assert legacy_migration is migration
    assert load_alembic_metatable_migration_provider("msm.migrations:migration") is migration


def test_wheel_ships_only_namespaced_migration_package() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    wheel = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]

    assert "src/msm_migrations" in wheel["packages"]
    assert "src/migrations" not in wheel["packages"]
    assert not any(
        target.split("/", 1)[0] == "migrations"
        for target in wheel.get("force-include", {}).values()
    )


def test_migration_script_template_is_packaged() -> None:
    template = resources.files("msm_migrations").joinpath("script.py.mako")

    assert template.is_file()
    template_text = template.read_text(encoding="utf-8")
    assert "revision: str = ${repr(up_revision)}" in template_text
    assert "def upgrade() -> None:" in template_text
    assert "def downgrade() -> None:" in template_text


def test_namespace_version_slug_is_deterministic() -> None:
    assert namespace_version_slug(None) == "default"
    assert namespace_version_slug("") == "default"
    assert namespace_version_slug("mainsequence_markets") == "mainsequence_markets"
    assert namespace_version_slug("client-a.production") == "client_a_production"
    assert len(namespace_version_slug("x" * 100)) <= 48


def test_migration_provider_uses_sdk_namespace_version_location() -> None:
    expected_location = namespace_version_location(
        migration.migration_namespace,
        prefix="msm_migrations:versions",
    )

    assert migration.version_locations == [expected_location]
    assert migration.version_path == expected_location


def test_migration_version_packages_do_not_assume_generated_history() -> None:
    versions_root = resources.files("msm_migrations").joinpath("versions")

    assert not versions_root.joinpath("0001_migration.py").is_file()
    assert versions_root.joinpath("mainsequence_markets").is_dir()


def test_the_history_is_one_revision_that_creates_every_table() -> None:
    versions_root = resources.files("msm_migrations").joinpath("versions", "mainsequence_markets")

    assert [item.name for item in versions_root.iterdir() if item.name[:4].isdigit()] == [
        "0001_markets_tables.py"
    ]


def test_migration_provider_filters_unrelated_tables() -> None:
    asset_table_name = AssetTable.__table__.name

    # A table of the same name in another schema is not Markets' (MetaTables#125).
    assert migration.include_name(asset_table_name, "table", {"schema_name": MARKETS_NAMESPACE})
    assert not migration.include_name(asset_table_name, "table", {"schema_name": "another_schema"})
    assert not migration.include_name("other", "table", {"schema_name": MARKETS_NAMESPACE})
    assert migration.include_name("other_index", "index", {"schema_name": MARKETS_NAMESPACE})


def test_markets_time_index_mixin_uses_sdk_table_contract_validation() -> None:
    class TestBase(DeclarativeBase):
        metadata = MetaData()

    with pytest.raises(
        ValueError,
        match="PlatformTimeIndexMetaTable index_names must all exist as table columns",
    ):

        class BrokenTimeIndexStorage(MarketsTimeIndexMetaTableMixin, TestBase):
            __tablename__ = "broken_time_index_storage"
            __time_index_name__ = "time_index"
            __index_names__ = ["time_index", "missing_identifier"]

            time_index: Mapped[dt.datetime] = mapped_column(
                DateTime(timezone=True),
                nullable=False,
            )


def test_migration_metadata_uses_deterministic_bounded_names() -> None:
    tables = list(migration.target_metadata.tables.values())
    foreign_keys = [
        constraint
        for table in tables
        for constraint in table.constraints
        if constraint.__class__.__name__ == "ForeignKeyConstraint"
    ]
    primary_keys = [
        constraint
        for table in tables
        for constraint in table.constraints
        if constraint.__class__.__name__ == "PrimaryKeyConstraint"
    ]
    indexes = [index for table in tables for index in table.indexes]
    schema_names = [
        *(constraint.name for constraint in foreign_keys),
        *(constraint.name for constraint in primary_keys),
        *(index.name for index in indexes),
    ]

    assert foreign_keys
    assert all(constraint.name is not None for constraint in foreign_keys)
    assert all(constraint.name is not None for constraint in primary_keys)
    assert all(index.name is not None for index in indexes)
    assert all(len(name) <= POSTGRES_IDENTIFIER_MAX_LENGTH for name in schema_names)
    assert len([index.name for index in indexes]) == len({index.name for index in indexes})


def test_account_holdings_single_and_composite_indexes_have_distinct_names() -> None:
    from msm.models.accounts.core import AccountHoldingsSetTable

    indexes_by_columns = {
        tuple(column.name for column in index.columns): index
        for index in AccountHoldingsSetTable.__table__.indexes
    }

    assert (
        indexes_by_columns[("account_uid",)].name
        != indexes_by_columns[("account_uid", "time_index")].name
    )


def test_alembic_env_is_metatables_own() -> None:
    env_text = Path("src/msm_migrations/env.py").read_text(encoding="utf-8")

    assert "run_mainsequence_alembic_env" in env_text
    assert "engine_from_config" not in env_text
    assert "run_migrations_online" not in env_text


def test_package_migration_registry_covers_all_markets_subpackages() -> None:
    model_names = {model.__name__ for model in metatable_provider_models()}

    assert "AssetTable" in model_names
    assert "PortfolioTable" in model_names
    assert "CurveTable" in model_names
    assert "OrdersStorage" in model_names
    assert "OrderEventsStorage" in model_names
    assert "TradesStorage" in model_names
    assert "ExecutionErrorTable" not in model_names
    assert "OrderTargetQuantityTable" not in model_names


def test_portfolios_and_pricing_do_not_define_separate_migration_providers() -> None:
    assert not Path("src/msm_portfolios/migrations").exists()
    assert not Path("src/msm_pricing/migrations").exists()


def test_package_migration_registry_is_deduplicated_and_sdk_managed() -> None:
    models = metatable_provider_models()
    relations = [table_relation(model) for model in models]

    assert len(relations) == len(set(relations))
    assert all(issubclass(model, MarketsBase) for model in models)
    assert all(
        issubclass(model, (PlatformManagedMetaTable, PlatformTimeIndexMetaTable))
        for model in models
    )
