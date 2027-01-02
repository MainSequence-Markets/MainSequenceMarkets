---
name: mainsequence-markets-metatable-migrations
description: Use this skill when an ms-markets project extension needs MetaTables-managed migration wiring, when a project or library names its own tables, concepts, keys to Markets and example queries, or when a workload needs MetaTables roles on the `mainsequence_markets` namespace. MetaTable migrations are handled by the metatables client (mainsequence-metatable); this skill covers project table/spec refresh through after_register_metatables and the roles that the Markets API deployment and consuming projects need.
---

# Main Sequence Markets MetaTable Migration Extensions

Start with `.agents/skills/ms_markets/start_here/SKILL.md`: it says when a project
calls the Markets API and when it imports the library.

MetaTable migrations are handled by the MetaTables client: the
`mainsequence-metatable` distribution, imported as `metatables`. Main Sequence
SDK 9 no longer ships `mainsequence.meta_tables` or the `mainsequence
migrations` commands.

Use the application-owned MetaTables migration system for schema changes and
MetaTable registration:

- `metatables.migrations.AlembicMetaTableMigration`
- `metatables.migrations.build_alembic_version_metatable`
- `metatables.migrations.build_metatable_migration_provider`
- `metatables.migrations.build_metatable_model_registry`
- `metatables.migrations.run_mainsequence_alembic_env`
- the `metatables migrations ... --provider <package>.migrations:migration` CLI
- the `metatables-migrations` skill that `metatables copy-metatables-skills`
  installs under `.agents/skills/metatables/`
- the project-local migration provider, when the project defines one

This skill does not own schema migration commands, migration engines, registry
rows, DDL apply behavior, or built-in ms-markets table registration. Built-in
ms-markets tables are migrated by the package provider
`msm_migrations:migration` (compatibility alias `msm.migrations:migration`).

## Core Rule

The default path is the `metatables.migrations` helper/scaffold path. Do not hand-roll namespace
slugging, Alembic version-table subclasses, provider model dedupe, Alembic
`env.py` online/offline boilerplate, or revision templates in ms-markets.

The only ms-markets-specific extension point here is
`after_register_metatables`.

Use `after_register_metatables` only when the project defines project tables
that need project table specs refreshed after MetaTable registration.

Do not add built-in ms-markets tables to `after_register_metatables`.

Do not add project table specs when the project does not define project tables.

## Read First

Before changing project extension migration wiring, inspect:

1. `.agents/skills/metatables/metatables-migrations/SKILL.md` and the guide it
   links, [Define and migrate managed tables](https://mainsequencecorp.github.io/MetaTables/client/define-and-migrate-tables/)
2. `.agents/skills/mainsequence/maintenance/metatables_transition/SKILL.md` when the
   project still imports `mainsequence.meta_tables` or calls
   `mainsequence migrations`
3. `metatables migrations --help` for the installed client's command shape
4. the project-local `AlembicMetaTableMigration` provider, if present
5. the project code that defines project table specs, if present

Run provider commands with the project's Python provider reference, for example
`metatables --local migrations upgrade --provider my_project.migrations:migration head`.
Run `upgrade` and `downgrade` from a developer or agent session only against a
local runtime.

Hosted runtimes are migrated only by the deployment workflow's migration Job,
as `.agents/skills/metatables/metatables-migrations/SKILL.md` describes. The
ms-markets schema is migrated only by the Markets API deployment's
`migrate-markets` Job. A project that installs ms-markets to read or write its
tables does not apply `msm_migrations:migration`; its own migration Job applies
only its own providers. Do not migrate at application startup.

The MetaTables API needs no provider code, allowlist, or
`application_migration_providers` alias. Keep the provider package, namespace,
model registry, version-table binding, revision IDs, and applied revision
history when upgrading the client.

## MetaTables Access

Access to the ms-markets tables follows the MetaTables namespace and table roles
([MetaTables ADR 0024](https://mainsequencecorp.github.io/MetaTables/adr/api/0024-namespace-and-table-access-roles/)).
Every ms-markets table is in the `mainsequence_markets` namespace, which is also the
name of its schema in the database, and a role on the namespace covers every table in
it, including tables registered later. Workloads run
as their own workload Users: they never grant roles, are never `owner`, and get no
MetaTables role from a workflow entry. The workflow's
`access.branches: [{repository: MetaTables, policy: reader}]` only lets them find the
Environment's MetaTables API.

In each Environment, the Markets API deployment's principals hold these roles on
`mainsequence_markets`:

| Principal | Role |
| --- | --- |
| the Markets API project's branch: `migrate-markets`, `markets-api`, `resync-calendars` | `editor`, declared by the migration |
| a person, or a Team of people only | `owner` |

In an Environment where `mainsequence_markets` does not exist yet, the first `migrate-markets` run creates it, gets `editor` and declares
`editor` for every workload of the Markets branch; the people who manage that Job then
grant an owner, and owners grant every other role. Nobody creates the namespace or its
schema before the push.

A workload without a role can't see the tables: `msm.start_engine` then fails at
startup because they look unregistered, so that workload's rollout fails and only
the next push deploys it.

**Teams are for people, branches are for workloads.** This is the MetaTables rule for
every role below. A project that installs ms-markets and uses these tables asks an
owner of `mainsequence_markets` to grant the project's **code repository branch** the
role its workloads need, once in each Environment:
`grant_role(<branch_uid>, "<role>", principal_kind="branch")`. Every Job, release and
Agent of that branch then holds it, also after the platform recreates or renames one.
A branch holds one role per namespace or table, so ask for the strongest one its
workloads need. Never ask for a grant to a workload User, and never add a workload
User to a Team to give it a role: a recreated workload gets a new User and loses both.
Ask before the project's first push; a branch can be granted before its workloads exist.

| Consumer workload | Role its branch needs on `mainsequence_markets` |
| --- | --- |
| Migration Job that registers its own tables in `mainsequence_markets` | `editor` on the namespace |
| Updater producer that writes an ms-markets table | table `editor` on each output table, plus `data_viewer` on the namespace for its inputs |
| Row writer (asset or OpenFIGI registration, categories, calendars, Index rows) | `data_writer` |
| Reader | `data_viewer` |
| Application that publishes signals or portfolios through the Markets API (`msm.client`) | none: it calls the Markets API |

Prefer table `editor` for producers: namespace `editor` also allows deleting every
table in the namespace. Markets' signal weights, portfolio weights and portfolio values
are never written with a role: they are published through the Markets API
(`SignalWeightsSeries`, `PortfolioWeightsSeries`, `PortfolioValuesSeries`, ADR 0060).
The project's own tables belong in its own namespace, which its first migration
creates (see `.agents/skills/metatables/metatables-migrations/SKILL.md`). Its computed
signals' table is one of them: each signal node writes it and publishes the same rows.

The other direction never exists: a Markets workload (`markets-api`,
`migrate-markets`) gets no role on a project's tables or namespace, and a project
never registers a table with Markets or sends it a table uid. Markets reads and writes
only its own tables; read `.agents/skills/ms_markets/platform/producer_boundary/SKILL.md`
before designing how a project meets it.

Refusals name what is missing:

- `namespace_access_required` (403) when a migration Job registers into
  `mainsequence_markets`: the Job's workload User (`caller_user_uid`) lacks
  `tables.create` there. An owner grants the Job's branch `editor`, then the Job runs
  again.
- `table_not_editable`: the caller lacks `tables.update` on an existing table. An
  owner of the table or of the namespace grants the caller's branch `editor`.
- A refused row read or write in a running workload: it lacks `data_viewer` or
  `data_writer`. Its requests succeed from the next one after the grant, with no
  redeployment.

Do not work around a refusal by changing revisions, table definitions or physical
names, by putting grants in a Job or in application code, or by running the Job as an
Organization admin. Check the Job run logs, then ask an owner of
`mainsequence_markets` for the role. The Markets API project (`ms-markets-backend`)
keeps the grants of the Markets deployment itself.

## Expected Project Pattern

The project migration provider owns the migrated model list and targets the metadata
of the project's own declarative base:

```python
from metatables import sqlalchemy_naming_convention
from metatables.migrations import (
    build_alembic_version_metatable,
    build_metatable_migration_provider,
)
from msm.base import MarketsMetaTableMixin
from msm.models import IndexTable
from msm_portfolios.time_index.contract_instances import PortfolioRebalanceStateInstance
from sqlalchemy import ForeignKey, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class ProjectMarketsMetaTableMixin(MarketsMetaTableMixin):
    __abstract__ = True
    __metatable_namespace__ = "my_project"


class ProjectMarketTable(ProjectMarketsMetaTableMixin, Base):
    __tablename__ = "followed_index"  # my_project.followed_index
    __metatable_concept_name__ = "Followed Index"
    __metatable_description__ = (
        "One row per market index the project follows. The list its daily report covers."
    )
    __metatable_labels__ = ["indices", "reporting"]

    index_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(IndexTable.__table__.c.unique_identifier, ondelete="RESTRICT"),
        primary_key=True,
        info={"label": "Index", "description": "The market index the project follows."},
    )


class ProjectRebalanceState(PortfolioRebalanceStateInstance, Base):
    __instance_key__ = "main"  # my_project.portfolio_rebalance_state__main
    __metatable_namespace__ = "my_project"
    __metatable_concept_name__ = "My Project Rebalance State"
    __metatable_description__ = (
        "One row per portfolio, asset and time. What each rebalance of the project's "
        "portfolios still has to trade."
    )


ProjectAlembicVersion = build_alembic_version_metatable(
    class_name="ProjectAlembicVersion",
    namespace="my_project",
    identifier="my_project__alembic_version",
)

migration = build_metatable_migration_provider(
    package="my_project",
    migration_namespace="my_project",
    script_location="my_project.migrations:",
    version_location_prefix="my_project.migrations:versions",
    target_metadata=Base.metadata,
    alembic_registry=ProjectAlembicVersion,
    metatable_models=[
        ProjectMarketTable,
        ProjectRebalanceState,
    ],
    after_register_metatables=refresh_project_market_specs,
)
```

Autogenerate compares every table in `target_metadata` with the database, so that
metadata holds the project's tables and no Markets table:

- `Base` is the project's own base, never `MarketsBase`, whose metadata holds every
  Markets table: autogenerate would drop a column that a newer Markets deployment
  added. Its `MetaData` sets no `schema`: Alembic would write that schema onto each
  key to Markets.
- Every model in `metatable_models` is a class statement on `Base`: a hand-written
  table, or an instance of a Markets contract on its `<Contract>Instance` base
  (`msm.storage_instances`). Each one sits at the top level of a module of the
  project, so a node Job run imports it by `module:qualname`; nothing builds a table
  class at run time. A model on another base is missing from the target, so its table is never created
  and the upgrade fails. When the target holds no table at all, MetaTables 0.1.73
  and later refuse to autogenerate. Earlier clients wrote a revision that drops
  every table in the database: read any revision they generated before applying it.
- Autogenerate never drops a table (MetaTables 0.1.73). Write the project's own
  drops by hand, in a revision created with `--no-autogenerate`. Set no
  `include_name_hook` to get them generated: it replaces both protections, so a
  hook that admits another owner's table gets that table dropped.
- Upgrade to the provider's head before authoring its next revision: autogenerate
  compares with what is applied, and an added table needs nothing else.
- A time-index table's cadence follows its model (MetaTables 0.1.74, client and API):
  each upgrade stores `__cadence__`, with no revision, and clears the stored one when
  the model declares none.
- A table that `msm.start_engine` attaches carries a Markets mixin with the
  project's own namespace, as above. It refuses a table built only on
  `PlatformManagedMetaTable`.
- The namespace is the schema the tables are in, so it is a schema name: lowercase
  words joined by underscores. MetaTables creates the schema; no revision does.
  `__tablename__` is the concept in full words, without the project's name.
- Every table says what one row is: `__metatable_concept_name__`, a description that
  starts with "One row per", and two to six labels. See "Concepts, Keys And Example
  Queries" below.
- A key to a Markets table passes Markets' column object, as above, or
  `ForeignKey(AssetTable.__table__.c.uid)` for a key to `uid`. SQLAlchemy resolves a
  key given as text only inside one `MetaData`, so
  `ForeignKey("mainsequence_markets.asset.uid")` on `Base` raises `NoReferencedTableError`.
  The ms-markets contract bases key their instances by column object.
- Never copy a Markets table into that metadata, with `to_metadata` or as a `Table`
  of the same name. Autogenerate would compare the copy with the deployed table and
  drop whatever the copy lacks.
- Target `Base.metadata` itself. `metadata_for_models` copies the models' tables,
  which turns their keys back into text that does not resolve.

The revision file still holds only the schema, table and key column, for example
`["mainsequence_markets.index.unique_identifier"]`, and needs no Markets import and no
include hook. Each of its own operations names `schema="my_project"`.

Always pass both `script_location` and `version_location_prefix`, pointing at
the provider's own module the way
`metatables migrations scaffold --module my_project.migrations` derives them.
The client default is `migrations:versions`, which resolves to whichever
top-level `migrations` package is first on `sys.path`, including one installed
by another distribution.

`refresh_project_market_specs` should refresh only specs for project tables
registered by that provider.

It must not register built-in ms-markets tables, infer the built-in model graph,
or mutate schema. The MetaTables provider already owns schema work.

## Concepts, Keys And Example Queries

MetaTables turns the tables' concept names and foreign keys into the concepts and links
that agents use to find a table and to know how to join it. It accepts a mistake here
without failing the migration, so check each rule yourself. How to choose the names is in
`.agents/skills/metatables/metatables-concept-names/SKILL.md`: propose the whole list to
the user before writing it.

**Concept name**

- Every table has one. Two projects cannot use the same one: the second is refused only in
  the log of the MetaTables API. Start it with the project's name where another project
  could hold the same thing (`My Project Trade`), and never take one of Markets', such as
  `Financial Asset` or `Executed Trade`.
- An instance of a Markets contract states its own on the class itself. Without one, or
  with one inherited from a base, the class statement raises `ValueError`.

**Foreign keys**

- Every column that holds the key of another table is a `ForeignKey`, and its description
  says what the relationship means (`The asset this rating is for.`), not that it is a key.
- Key to the registry, not to a table about it: `AssetTable.__table__.c.uid` or
  `.unique_identifier`, never `BondAssetDetailsTable.__table__.c.asset_uid`. That column is
  itself a key to `asset.uid`, so the key works in the database and the two concepts are
  not linked. In the same way a portfolio is `PortfolioTable`, not
  `PortfolioMetadataTable`.
- Markets is deployed first in each Environment. The project's revision names
  `mainsequence_markets.asset`, so without that table its migration fails. When Markets'
  concepts are not known there yet, the migration passes and the link is sent with a later
  deployment of the project.

**Example queries**

- Add `__metatable_example_queries__` where the columns do not show how to answer a common
  question, such as what an account holds now: a name, which is the question, a
  description, and the PostgreSQL query. Run the query before writing it.
- No other project may use the same name or the same SQL. Name the project in the question
  (`What does My Project hold now?`). Markets' tables have theirs, and an instance takes
  none of them.
- The SQL has the full name of the table, `my_project.trades__main`. Take it from
  `MyTrades.__table__.fullname`: a name longer than 63 characters is shortened, and a key
  that starts with a digit gets `t_` before it.
- Example queries run on PostgreSQL only. SQL in code that also runs on local SQLite takes
  the name from `MyTrades.sql_name()`, because SQLite has no schemas.

## A Library Built On ms-markets

A library that other projects install, and whose tables each project owns, is different
from a project: every project would inherit what the library's class states.

```python
# broker_library/tables.py: abstract, so it builds no table
class BrokerTradesInstance(TradesInstance):
    __abstract__ = True
    __metatable_description__ = "One row per trade a broker reported."
    __metatable_labels__ = ["trades", "brokers"]


# my_project/tables.py: the project's own table
class MyBrokerTrades(BrokerTradesInstance, Base):
    __instance_key__ = "main"  # my_project.trades__main
    __metatable_namespace__ = "my_project"
    __metatable_concept_name__ = "My Project Trade"
```

- The library gives the contract, and a description and labels when they are true for every
  project.
- Each project gives the namespace, the declarative base, the concept name and the example
  queries. An instance takes neither of the last two from the library's class. A table the
  library writes by hand, on a Markets mixin, has no such check: the library leaves its
  concept name and example queries out and says so in its guide.
- Each project declares its class with a `class` statement in its own module, and its own
  migration provider lists it. The library never returns a table class from a function.
- The library ships no migration for those tables and declares no Job.
- A library with tables of its own, the same rows for every project, is a project here: it
  has its own namespace, concept names and migration provider, inside its own import
  package, and one deployment that migrates them.
- Its own skills tell the projects what to state, with the class above as the example.

## Review Checklist

- The provider is a `metatables.migrations.AlembicMetaTableMigration`.
- The provider sets `script_location` and `version_location_prefix` inside the
  project's own package, never a bare top-level `migrations` package.
- Provider construction uses `metatables.migrations` helpers unless a
  documented helper gap requires a direct constructor.
- Project tables are listed in the project provider.
- `target_metadata` is the metadata of the project's own base and holds no Markets
  table; keys to Markets pass column objects.
- Every project table, hand-written or an instance of a Markets contract, is a class
  statement at the top level of a project module, on that base.
- A generated revision has operations on the project's tables only.
- Every operation of a revision names the project's schema, and none creates a schema.
- Every table has a concept name, a description that says what one row is, and labels.
- The user saw the concept names. None is Markets' or another project's, and a library's
  class states none.
- Every key to Markets goes to the registry's own column (`asset.uid`), not to a column
  that is itself a key, and its description says what the relationship means.
- Every example query ran on PostgreSQL, has the table's real full name, and no other
  project's name or SQL.
- Markets is deployed in the Environment before the project's first migration there.
- `after_register_metatables` is present only when project table specs need
  refresh.
- The hook handles project tables/specs only.
- Built-in ms-markets tables are not added to the hook.
- No project table spec is added when the project has no project tables.
