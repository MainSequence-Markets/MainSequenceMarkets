# MetaTable Registration

`msm` persists market-domain records through SQLAlchemy models registered as
Main Sequence MetaTables. The library owns the model definitions and dependency
order; TS Manager owns governed execution.

## Platform Managed

Use platform-managed models when TS Manager should own physical tables on the
runtime DataSource of the MetaTables API. Creating or evolving those tables is
handled by the `metatables migrations ... --provider msm_migrations:migration`
admin flow of the MetaTables client (`mainsequence-metatable`, imported as
`metatables`), not by runtime startup.

Market models inherit `MarketsMetaTableMixin`, which itself inherits the
`metatables` `PlatformManagedMetaTable` base. Time-indexed time-index-table output inherits
`PlatformTimeIndexMetaTable` through `MarketsTimeIndexMetaTableMixin`.
Each model states its `__tablename__`, and its `__metatable_namespace__` is the schema the
table is in: `mainsequence_markets.account` for a built-in table, the project's own schema
for a project-local one, such as `my_provider.provider_account`. The names are the same
in every database; a sandbox is a
[separate database](../../../concepts.md#namespaces-and-sandboxes).

Every concrete markets MetaTable model must declare `__metatable_concept_name__`,
`__metatable_description__` and `__metatable_labels__`, which the registered MetaTable
carries: what one row is, as people say it, and how to find it. The rules are in
[Models](../models/index.md#key-contracts).
TimeIndexTableUpdater output storage classes follow the same rule, and their default TimeIndexTableUpdater
descriptions are sourced from the storage table's `__metatable_description__`.
Every physical column must also carry non-empty SQLAlchemy `info["description"]`
metadata so generated UIs can explain fields without
guessing from column names.

```python
import msm


runtime = msm.start_engine(
    management_mode="platform_managed",
)
```

`msm.start_engine(...)` is the supported runtime attachment entrypoint for
platform-managed markets tables. It resolves requested models in foreign-key
dependency order, resolves registered backend `MetaTable` and
`TimeIndexMetaTable` objects by each model's namespace and table name, and binds
those backend objects onto their SQLAlchemy model classes. It must not create
application tables, apply migrations, or repair catalog drift.

Schema mutation goes through the migration provider. Hosted environments apply
it in the Markets API project's migration Job (`jobs/migrate_markets.py` in
`ms-markets-backend`);
during development, apply it to the local runtime:

```bash
metatables --local migrations upgrade --provider msm_migrations:migration head
```

MetaTable registration is migration-owned. Normal applications, examples, and
runtime bootstrap code should not call model `.register()` methods or local
registration helpers. The MetaTables migration provider resolves the package model
registry, applies Alembic migrations, and registers the MetaTables as part of
the admin migration flow.

Runtime lookup is keyed by namespace and table name, which are a table's identity in the
catalog. For example, `AccountTable` resolves as `mainsequence_markets.account`.
The registered platform `MetaTable.uid` is only known after migration
finalization and runtime attachment. Compiled row operations do not carry
MetaTable UIDs: each operation selects a DataSource, and the database enforces
the caller's table permissions on the tables the SQL touches.

Foreign keys between platform-managed MetaTables are normal SQLAlchemy/Alembic
foreign keys:

```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import mapped_column
from sqlalchemy.types import Uuid

from msm.models.assets import AssetTable


asset_uid = mapped_column(
    Uuid(as_uuid=True),
    ForeignKey(AssetTable.__table__.c.uid, ondelete="RESTRICT"),
    nullable=False,
)
```

A key given as text resolves only inside one metadata, so a key from a project's
table to a Markets table always passes the column object.

The authored target is the SQLAlchemy table/column. The MetaTables migration
provider reserves and finalizes the MetaTables, while Alembic renders and applies the
physical FK DDL from the SQLAlchemy metadata.

User-facing row operations use the active markets runtime. They do not attach
to MetaTables, register tables, or run platform discovery on first use. In
production, initialize the required schema set during application startup and
then use the typed API directly:

```python
import msm
from msm.api.assets import Asset

msm.start_engine(models=["asset"])

asset = Asset.upsert(
    unique_identifier="example-asset-btc",
    asset_type="crypto",  # a registered AssetType
)
```

If the runtime was not initialized, or if it was initialized without a required
table, row operations raise an initialization error that names the missing table
declarations.

Use `msm.start_engine(...)` as an explicit startup preflight when an application
wants to verify and attach the complete MetaTable set during process
initialization:

```python
import msm

msm.start_engine()
```

`msm.start_engine(...)` is direct and read-only. Startup queries backend
`MetaTable` and `TimeIndexMetaTable` resources by requested namespaces and table names. Missing
backend rows are treated as missing migration finalization, not as permission to
register application tables.

The catalog is finalized by the MetaTables migration upgrade flow. That command
reserves the provider's MetaTables through the MetaTables API, applies the
Alembic revisions with the environment connection selected by that API, and
finalizes the provider's `MetaTable` and `TimeIndexMetaTable` bindings from
`reserved` to `active`. The `msm` provider registers no
`after_register_metatables` hook and keeps no secondary catalog table; the
finalized backend resources are the inventory.

When startup attaches platform-managed MetaTables, it partitions requested
models into normal `MetaTable` models and `PlatformTimeIndexMetaTable` storage
models, then performs one backend filter lookup per resource type and namespace, by table
name. Runtime attachment does not call `MetaTable.get_by_uid(...)`
one table at a time and does not introspect physical storage. Physical schema
validation belongs to the MetaTables migration flow and explicit diagnostics, not to
normal application startup.

For narrow explicit startup, pass `models=[...]` to attach only the tables the
process needs:

```python
import msm

msm.start_engine(models=["asset"])
```

Project-local extension models use the same startup boundary. The registered
artifact is the SQLAlchemy MetaTable model class, not the Pydantic row wrapper.
The model is declared on the project's own declarative base, never on
`MarketsBase`, whose metadata holds every Markets table, and the project's
migration provider targets that base's metadata
([MetaTable migrations](metatable_migrations.md)):

```python
import uuid

from metatables import sqlalchemy_naming_convention
from sqlalchemy import ForeignKey, MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import String, Uuid

from msm.base import MarketsMetaTableMixin
from msm.models.assets import AssetTable


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class MyProjectMarketsMetaTableMixin(MarketsMetaTableMixin):
    __abstract__ = True
    __metatable_namespace__ = "my_project"


class MyAssetDetailsTable(MyProjectMarketsMetaTableMixin, Base):
    __tablename__ = "asset_details"
    __metatable_concept_name__ = "Project Asset Detail"
    __metatable_description__ = (
        "One row per asset the project classifies. The project's own asset class of a "
        "Markets asset."
    )
    __metatable_labels__ = ["assets", "classification"]

    asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(AssetTable.__table__.c.uid, ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
        info={"label": "Asset", "description": "The asset these details describe."},
    )
    internal_asset_class: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={"label": "Asset class", "description": "Asset class the project assigns."},
    )
```

After the project's provider has migrated the table, the application attaches it:

```python
import msm

msm.start_engine(models=[MyAssetDetailsTable])
```

Startup expands SQLAlchemy `ForeignKey(...)` dependencies, so `AssetTable` is
verified and attached before `MyAssetDetailsTable`, and so is another table of
the project's base that a selected table references. The caller does not pass a
MetaTable UID.

The table is `my_project.asset_details`: `__metatable_namespace__` is the schema of every
table that inherits the local mixin, and `__tablename__` the concept, without the
project's name. A concept name is the project's own: two projects cannot use the same one,
so an extension never takes Markets'.

The mixin namespace is final. Isolated tests and examples use a separate
database, with the same namespaces and names.

Changing either name after a table has been migrated and registered points the model at a
different table and must go through the normal MetaTables migration and registration path.

Projects with several extension tables define the base and the abstract local
mixin once and declare every table on both.

If a project wants a typed row API for that table, subclass
`MarketsMetaTableRow` and keep it as a Pydantic row-operation wrapper:

```python
import uuid
from typing import ClassVar

from pydantic import AliasChoices, Field

from msm.api.base import MarketsMetaTableRow


class MyAssetDetails(MarketsMetaTableRow):
    __table__: ClassVar[type[MyAssetDetailsTable]] = MyAssetDetailsTable
    __required_tables__: ClassVar[list[type[MyAssetDetailsTable]]] = [
        MyAssetDetailsTable,
    ]
    __upsert_keys__: ClassVar[tuple[str, ...]] = ("asset_uid",)

    uid: uuid.UUID = Field(validation_alias=AliasChoices("uid", "asset_uid"))
    asset_uid: uuid.UUID
    internal_asset_class: str
```

The row wrapper is not registered as a MetaTable. It can be passed as a
`models=[...]` selector, but startup still normalizes it to the backing
SQLAlchemy model before catalog attachment.

See `examples/msm/platform/custom_asset_details_extension.py` for the same
extension shape in executable example form.

`runtime.table("asset")` returns a single registered MetaTable handle with the
SQLAlchemy model, MetaTable UID, optional registered `MetaTable` object, limits,
and timeout. It remains available for lower-level repository or
service internals. User-facing examples should operate through typed
`msm.api.*` class methods and avoid passing table handles around.

Every process uses the library's built-in MetaTable identity: Markets' namespace
and table names cannot be overridden. A missing table is a deployment error.

When explicit runtime attachment is used, call it once during application
initialization, before row operations, repositories, or services depend on the
registered tables. The call verifies the selected markets table set, builds the
repository context, and caches the runtime for the current Python process. A
second call with the same arguments returns the cached
runtime; a second call with different arguments raises instead of silently
rotating table names or execution context.

Runtime attachment emits structured Main Sequence `info` logs for model
resolution, direct backend attachment, repository context
creation, final runtime creation, and cached-runtime reuse. Missing backend
`MetaTable` or `TimeIndexMetaTable` resources fail startup and must be
corrected by the MetaTables migration upgrade flow or an explicit admin/platform
repair.

`msm.start_engine(...)` does not accept labels because initialization should
not broadcast the same labels to every platform resource. The returned runtime
exposes `runtime.meta_tables` and `runtime.meta_table_models` so callers can
decide which concrete MetaTables need labels or other follow-up handling. When
`models=[...]` is used, those runtime collections contain only the selected
registered models. TimeIndexTableUpdater classes are imported from their owning package
modules, not from the runtime attachment object.

Examples and notebooks that write select MetaTables' local SQLite runtime before
importing client models, and check it before the first write. The explicit
startup call is still required before row operations:

```python
from metatables import configure_local_client, get_runtime_status

configure_local_client()
state = get_runtime_status()
if state.get("local_mode") is not True or state.get("dialect") != "sqlite":
    raise RuntimeError("Expected the local SQLite runtime.")

import msm
from msm.api.assets import Asset, AssetType

msm.start_engine(models=["asset_type", "asset"])
AssetType.upsert(asset_type="crypto", display_name="Crypto")
Asset.upsert(unique_identifier="example-asset-btc", asset_type="crypto")
```

Repository and service helpers receive table handles or context objects. Those
lower-level objects already point at the registered MetaTable UID. Normal
examples should avoid exposing that plumbing and use the `msm.api` row API
instead.

## External Registered

Use external-registered mode when an admin workflow has already registered
application-owned physical tables. Runtime startup still attaches by direct
backend lookup. It does not perform external table
registration.

```python
import msm


runtime = msm.start_engine(
    management_mode="external_registered",
)
```

External mode does not import application ORM code into the backend. The
admin migration/registration flow registers a neutral table contract derived
from the `msm` SQLAlchemy model metadata. If an external registration flow has
to provide already registered FK targets explicitly, pass them through the
model-keyed `target_meta_tables={TargetModel: meta_table_uid}` input; do not key
runtime state by SQLAlchemy table names.

## Table Handles And Repository Context

Repository and service functions assume the relevant model classes have already
been bound by `msm.start_engine(...)`. Single-table helpers should receive a
`MarketsMetaTableHandle`; multi-table helpers should receive the full
`MarketsRepositoryContext`.

```python
from msm.repositories.base import MarketsRepositoryContext

context = MarketsRepositoryContext(
    limits={"max_rows": 1000, "statement_timeout_ms": 15000},
)
asset_table = context.table("asset")
```

Operations compiled by repositories use the `compiled-sql.v1` platform protocol
through `metatables.compiled_sql.v1`. Application code keeps SQLAlchemy
ergonomics; the MetaTables API receives SQL, bound parameters, the selected
DataSource UID, the dialect, limits, and the operation kind. There is no
declared table scope: the API executes as the authenticated user and the
database enforces that user's permissions on the tables the SQL touches.

```python
from sqlalchemy import select

from msm.models import AssetTable
from msm.repositories.base import compile_markets_statement, execute_markets_operation

operation = compile_markets_statement(
    select(AssetTable).where(AssetTable.unique_identifier == "example-asset-btc"),
    context=context,
    operation="select",
)
result = execute_markets_operation(operation, context=context)
```

Leave `MarketsRepositoryContext.data_source_uid` as `None`, as
`msm.start_engine(...)` does. The compiler then takes the DataSource UID, the
dialect, and the parameter style together from the runtime of the MetaTables
API that the caller's Organization Environment selects, so applications set no
API URL or DataSource. A runtime without a usable DataSource raises
`metatables.DataSourceResolutionError` instead of falling back to another
source. An explicit `data_source_uid` must match that runtime when the dialect
is inferred; pass both `data_source_uid` and `dialect=` only to compile offline
for another DataSource. A MetaTable UID is never a DataSource UID.
`operation="select"` selects read execution; the other operation labels select
write execution. Limits, offsets, statement deadlines, and the HTTP `timeout`
are preserved from the context.
