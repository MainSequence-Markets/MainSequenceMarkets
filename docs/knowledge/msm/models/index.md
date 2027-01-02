# Models

The models concept owns SQLAlchemy definitions for the market-domain schema.
These declarations define what can be registered as Main Sequence MetaTables and
in which dependency order. Table declaration class names use the `Table` suffix;
for example, `AssetTable` is the SQLAlchemy MetaTable declaration while
`msm.api.assets.Asset` is the user-facing Pydantic row object.

`msm.models` does not export unsuffixed row names. Imports such as
`from msm.models import Asset` are removed; use `from msm.models import
AssetTable` for schema work or `from msm.api.assets import Asset` for row
operations.

Pricing-specific MetaTables are not core markets models. Tables such as
`IndexConventionDetailsTable`, `CurveTable`, and
`AssetCurrentPricingDetailsTable` live under `msm_pricing.models` and are
selected through `msm_pricing.meta_tables.pricing_sqlalchemy_models()`.
Runtime initialization should use
`msm_pricing.bootstrap.attach_pricing_schemas(...)`, which includes core
dependencies such as `AssetTable`, `IndexTypeTable`, and `IndexTable` before
pricing extension tables and resolves them through direct backend attachment.

## Scope

Models answer these questions:

- Which market objects are persisted as relational records?
- Which fields and indexes belong to the platform schema?
- Which relationships are database concerns rather than client concerns?
- In what order should MetaTables be registered?

## Primary Modules

- `msm.models.__init__`: aggregate model exports and `markets_sqlalchemy_models`.
- `msm.models.registration`: registration and resolution helpers for turning
  SQLAlchemy table declarations into Main Sequence MetaTables.
- `msm.models.accounts`: account registry, account target allocations, position
  sets, account groups, and account allocation models.
- `msm.models.accounts.allocation_models`: reusable account allocation-model
  registry rows.
- `msm.models.accounts.core`: core account registry, account target allocation,
  and position-set tables.
- `msm.models.accounts.groups`: account group tables.
- `msm.models.assets`: asset-related models, including the core asset registry,
  registered asset types, categories, memberships, and provider details.
- `msm.models.assets.core`: core asset registry.
- `msm.models.assets.types`: registered asset type definitions.
- `msm.models.assets.bonds`: one-to-one bond asset detail rows.
- `msm.models.assets.categories`: categories and memberships.
- `msm.models.calendars`: calendar identity, session rule, and exception tables.
- `msm.models.execution`: execution tables.
- `msm_portfolios.models.virtual_funds`: funds.
- `msm.models.indices`: index type registry and canonical index reference rows.
- `msm.models.issuers`: issuer reference data used by bond assets.
- `msm.models.portfolios`: core portfolio identity, signal metadata, portfolio
  group, and portfolio group membership tables.
- `msm.models.assets.provider_details`: provider-specific asset metadata.
- `msm_portfolios.models.rebalancing`: rebalance strategy metadata.
- `msm_portfolios.models.signals`: signal metadata.
- `msm.api.*` and `msm_portfolios.api.*`: user-facing Pydantic rows and
  class-owned row operations for markets MetaTables.

## Key Contracts

`markets_sqlalchemy_models()` returns core `msm` models in dependency order.
`msm_portfolios.models.portfolio_sqlalchemy_models()` returns portfolio
construction models. Keep the owning package list updated when adding
persistent market objects so schema registration stays deterministic.

Models should represent durable schema. Runtime-only behavior belongs in
updaters, services, pricing classes, or `msm.api` row helpers depending on the
use case.

The core `markets_sqlalchemy_models()` list intentionally does not include
portfolio-package or optional pricing-package tables. It does include core
account allocation and virtual-fund state. Use `msm_portfolios` for portfolio
construction workflows and the pricing helper when a workflow needs
pricing-owned current instrument payloads, index conventions, or curve identity
rows.

Every model returned by `markets_sqlalchemy_models()` must be registerable as a
MetaTable in both platform-managed and external-registered modes.

Platform-managed models inherit `MarketsMetaTableMixin`, which puts the table in the
`mainsequence_markets` schema. Each model states, by hand:

- `__tablename__`: the concept in full words, without `markets`. `AssetCategoryTable` is
  `mainsequence_markets.asset_category`, in every database.
- `__metatable_concept_name__`: what one row is, as people say it, such as
  `Asset Category`. Tables share one only when they hold the same thing, as the three
  tables of Index values do.
- `__metatable_description__`: starts with "One row per", and then the subject, the
  source and the timing.
- `__metatable_labels__`: two to six labels to find it by.
- a `ForeignKey` for each relationship, with a column description that says what the
  relationship means.

MetaTables builds the business concepts of a deployment, and the links between them,
from these five. Nothing warns about a missing one, so
`tests/msm_migrations/test_metatable_models.py` checks them on every table.

A table whose columns do not show how to answer a common question also states
`__metatable_example_queries__`: the question, a description and the PostgreSQL query, with
`mainsequence_markets` before every table name. What an account holds now is the example: its
last snapshot can say that it holds nothing, so the last position is not the answer. Leave the
examples out where the question is obvious. `tests/msm_migrations/test_example_queries.py`
checks them, and runs each one when it has a PostgreSQL database.

Project-local extension models keep the markets mixins and state their own
`__metatable_namespace__`, in the model class or in an abstract project-local mixin.
Declare the model on the project's own declarative
base, never on `MarketsBase`, which is for built-in models, and pass Markets'
column object to each key to Markets:

```python
import uuid

from metatables import sqlalchemy_naming_convention
from sqlalchemy import ForeignKey, MetaData, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from msm.base import MarketsMetaTableMixin
from msm.models import AccountTable


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class MyProjectMarketsMetaTableMixin(MarketsMetaTableMixin):
    __abstract__ = True
    __metatable_namespace__ = "my_project"


class ProviderAccountDetailsTable(MyProjectMarketsMetaTableMixin, Base):
    __tablename__ = "provider_account"
    __metatable_concept_name__ = "Provider Account"
    __metatable_description__ = (
        "One row per account the provider holds for the project. What the provider "
        "calls a Markets account."
    )
    __metatable_labels__ = ["accounts", "providers"]

    account_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(AccountTable.__table__.c.uid, ondelete="CASCADE"),
        primary_key=True,
        info={"label": "Account", "description": "The account these details describe."},
    )
```

The project's migration provider targets `Base.metadata`, so it migrates only
the project's tables
([MetaTable migrations](../platform/metatable_migrations.md)).

The table is `my_project.provider_account`: the namespace is its schema, and the two
together are its identity in the catalog and at runtime.

The mixin namespace is final. Tests and examples are isolated by a
[separate database](../../../concepts.md#namespaces-and-sandboxes), without changing
the project-local model source.

`__metatable_description__` is required on every concrete markets MetaTable,
including `PlatformTimeIndexMetaTable` storage classes used by updaters. Column labels
and column descriptions stay on SQLAlchemy column `info` metadata. Built-in markets and
pricing tables are validated so every physical column has a non-empty
description before registration-facing tests pass.

## Extension Notes

When adding a built-in library model:

1. Define the SQLAlchemy class in the relevant module with a `Table` suffix, its table
   name, concept name, description and labels.
2. Add it to `markets_sqlalchemy_models()` in dependency order.
3. Add repository operations if application code needs compiled database access.
4. Add a `MarketsMetaTableRow` Pydantic row model under `msm.api` when users
   should manipulate typed row objects.
5. Add service wrappers if the operation is part of a broader application
   workflow.

Portfolio groups are an example of this split: `PortfolioGroupTable` and
`PortfolioGroupMembershipTable` live in `msm.models.portfolios` because they
reference core `PortfolioTable`, while the user-facing helpers live in
`msm.api.portfolios.PortfolioGroup` and the HTTP route lives in the Markets API.

Project-local extension models do not need to modify `markets_sqlalchemy_models()`:
they live on the project's own declarative base and migrate with the project's
provider. Pass the SQLAlchemy model class directly to
`msm.start_engine(models=[MyExtensionTable])`; bootstrap expands SQLAlchemy
`ForeignKey(...)` dependencies and attaches the model through the shared direct
backend lookup path.

## Related Concepts

- [Platform](../platform/index.md)
- [Repositories](../repositories/index.md)
- [Client](../client/index.md)
