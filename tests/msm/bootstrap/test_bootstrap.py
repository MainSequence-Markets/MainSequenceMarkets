from __future__ import annotations

import inspect
import os
import sys
from types import SimpleNamespace
import uuid

import pytest
from sqlalchemy import ForeignKey, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import Uuid

os.environ["MAIN_SEQUENCE_PROJECT_UID"] = " "
os.environ["MAIN_SEQUENCE_PROJECT_ID"] = " "

import msm.bootstrap as bootstrap
from msm.base import MarketsMetaTableMixin
from msm.models import AssetTable, AssetTypeTable, IndexTable


class ProjectBase(DeclarativeBase):
    metadata = MetaData()


class BootstrapExtensionAssetDetailsTable(MarketsMetaTableMixin, ProjectBase):
    __tablename__ = "bootstrap_extension_asset_details"
    __metatable_namespace__ = "my_project"
    __metatable_description__ = (
        "Project-local asset details table used to verify bootstrap dependency "
        "closure for extension models."
    )

    asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(AssetTable.__table__.c.uid, ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )
    internal_asset_class: Mapped[str] = mapped_column(String(64), nullable=False)


@pytest.fixture(autouse=True)
def reset_schema_runtime(monkeypatch) -> None:
    monkeypatch.setattr(bootstrap, "_RUNTIME", None)
    monkeypatch.setattr(bootstrap, "_START_ENGINE_CONFIG", None)
    monkeypatch.setattr(bootstrap, "_RUNTIME_BY_CONFIG", {})


def install_fake_bootstrap_modules(monkeypatch):
    resolve_calls = []
    registration = SimpleNamespace(
        meta_tables=["asset-meta-table"],
        models=["asset"],
        meta_table_by_model={"asset": "asset-meta-table"},
    )

    class FakeMarketsRepositoryContext:
        def __init__(self, timeout=None) -> None:
            self.timeout = timeout

    def fake_resolve_registered_markets_meta_tables(**kwargs):
        resolve_calls.append(kwargs)
        return registration

    monkeypatch.setitem(
        sys.modules,
        "msm.models.registration",
        SimpleNamespace(
            markets_meta_table_models=lambda: ["asset"],
            resolve_markets_meta_table_models=lambda models=None: list(models or ["asset"]),
            resolve_registered_markets_meta_tables=fake_resolve_registered_markets_meta_tables,
        ),
    )
    monkeypatch.setitem(sys.modules, "msm.repositories", SimpleNamespace())
    monkeypatch.setitem(
        sys.modules,
        "msm.repositories.base",
        SimpleNamespace(MarketsRepositoryContext=FakeMarketsRepositoryContext),
    )
    return resolve_calls, registration


class SpyLogger:
    def __init__(self) -> None:
        self.events = []

    def info(self, event: str, **kwargs) -> None:
        self.events.append((event, kwargs))


def test_start_engine_attaches_metatables_and_returns_repository_context(
    monkeypatch,
) -> None:
    calls, registration = install_fake_bootstrap_modules(monkeypatch)

    runtime = bootstrap.start_engine()

    assert runtime.registration is registration
    assert runtime.meta_tables == ["asset-meta-table"]
    assert runtime.meta_table_models == ["asset"]
    assert calls[0]["models"] == ["asset"]
    assert "data_source_uid" not in calls[0]


def test_start_engine_signature_excludes_migration_setup_arguments() -> None:
    parameters = inspect.signature(bootstrap.start_engine).parameters

    assert "data_source_uid" not in parameters
    assert "open_for_everyone" not in parameters
    assert "protect_from_deletion" not in parameters
    assert "introspect" not in parameters


def test_start_engine_can_attach_selected_models(monkeypatch) -> None:
    calls, _registration = install_fake_bootstrap_modules(monkeypatch)

    runtime = bootstrap.start_engine(models=["asset"])

    assert runtime.meta_table_models == ["asset"]
    assert calls[0]["models"] == ["asset"]


def test_start_engine_expands_project_local_model_dependencies(monkeypatch) -> None:
    import msm.models.registration as registration_module

    captured_models = []

    def fake_resolve_registered_markets_meta_tables(**kwargs):
        captured_models.append(kwargs["models"])
        return SimpleNamespace(
            meta_tables=[],
            models=kwargs["models"],
            meta_table_by_model={},
        )

    monkeypatch.setattr(
        registration_module,
        "resolve_registered_markets_meta_tables",
        fake_resolve_registered_markets_meta_tables,
    )
    runtime = bootstrap.start_engine(models=[BootstrapExtensionAssetDetailsTable])

    assert captured_models == [[
        AssetTypeTable,
        AssetTable,
        BootstrapExtensionAssetDetailsTable,
    ]]
    assert runtime.meta_table_models == [
        AssetTypeTable,
        AssetTable,
        BootstrapExtensionAssetDetailsTable,
    ]


def test_start_engine_logs_bootstrap_resources(monkeypatch) -> None:
    install_fake_bootstrap_modules(monkeypatch)
    spy_logger = SpyLogger()
    monkeypatch.setattr(bootstrap, "logger", spy_logger)

    bootstrap.start_engine()
    bootstrap.start_engine()

    event_names = [event for event, _kwargs in spy_logger.events]
    assert event_names == [
        "Starting markets runtime attachment",
        "Resolved markets MetaTable models",
        "Resolved registered markets MetaTables",
        "Created markets repository context",
        "Created markets runtime",
        "Reusing cached markets runtime; no schema mutation needed",
    ]
    resolved_event = spy_logger.events[1][1]
    assert resolved_event["model_count"] == 1
    assert resolved_event["models"] == ["asset"]
    attached_event = spy_logger.events[2][1]
    assert attached_event["meta_table_count"] == 1
    runtime_event = spy_logger.events[4][1]
    assert "data_node_handles" not in runtime_event


def test_start_engine_returns_existing_runtime_for_same_process_config(
    monkeypatch,
) -> None:
    calls, _registration = install_fake_bootstrap_modules(monkeypatch)

    first_runtime = bootstrap.start_engine()
    second_runtime = bootstrap.start_engine()

    assert second_runtime is first_runtime
    assert len(calls) == 1


def test_start_engine_rejects_second_process_config_change(monkeypatch) -> None:
    install_fake_bootstrap_modules(monkeypatch)

    bootstrap.start_engine(models=["asset"])

    with pytest.raises(RuntimeError, match="already initialized"):
        bootstrap.start_engine(models=["index"])


def test_attach_schemas_resolves_registered_metatables_without_registering(monkeypatch) -> None:
    resolve_calls, _registration = install_fake_bootstrap_modules(monkeypatch)

    bootstrap.attach_schemas(models=["asset"])

    assert resolve_calls == [
        {
            "management_mode": "platform_managed",
            "timeout": None,
            "models": ["asset"],
        }
    ]


def test_resolve_runtime_requires_an_initialized_runtime(monkeypatch) -> None:
    resolve_calls, _registration = install_fake_bootstrap_modules(monkeypatch)

    with pytest.raises(RuntimeError, match="initialized markets runtime"):
        bootstrap.resolve_runtime(models=["asset"], row_model_name="Asset")

    assert resolve_calls == []


def test_resolve_runtime_returns_active_runtime_for_required_tables(monkeypatch) -> None:
    resolve_calls, _registration = install_fake_bootstrap_modules(monkeypatch)

    runtime = bootstrap.start_engine(models=["asset"])

    assert bootstrap.resolve_runtime(models=["asset"], row_model_name="Asset") is runtime
    assert len(resolve_calls) == 1


def test_the_runtime_gives_a_models_registered_table(monkeypatch) -> None:
    from msm.repositories.base import MarketsRepositoryContext

    registration = SimpleNamespace(
        meta_tables=["asset-type-meta-table"],
        models=[AssetTypeTable],
        meta_table_by_model={AssetTypeTable: "asset-type-meta-table"},
    )
    runtime = bootstrap.MarketsRuntime(
        registration=registration,
        context=MarketsRepositoryContext(),
    )
    monkeypatch.setattr(bootstrap, "_RUNTIME", runtime)
    monkeypatch.setattr(
        AssetTypeTable,
        "__metatable_uid__",
        "asset-type-meta-table-uid",
        raising=False,
    )

    assert bootstrap.resolve_runtime(models=[AssetTypeTable], row_model_name="AssetType") is runtime
    assert runtime.table(AssetTypeTable).meta_table == "asset-type-meta-table"


def test_resolve_runtime_missing_tables_error_names_table_declarations(
    monkeypatch,
) -> None:
    install_fake_bootstrap_modules(monkeypatch)

    bootstrap.start_engine(models=["asset"])

    with pytest.raises(RuntimeError, match="mainsequence_markets__index") as exc_info:
        bootstrap.resolve_runtime(models=[IndexTable], row_model_name="Index")

    message = str(exc_info.value)
    assert "Index" in message
    assert "Initialized tables: asset" in message
