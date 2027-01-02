# Migrations

`msm` schema creation and schema evolution are admin workflows. Runtime code
attaches to already-registered `MetaTable` and `TimeIndexMetaTable` resources
through direct backend lookups keyed by namespace and table name; it does not
create tables, apply DDL, or repair schema drift.

The package exposes one application-owned MetaTables Alembic provider:

```text
msm_migrations:migration
```

That single provider covers core `msm`, `msm_portfolios`, and `msm_pricing`
MetaTables. Do not create separate migration configurations for those packages.

`msm.migrations:migration` remains a compatibility alias for the same provider
object. The provider key is `msm:mainsequence_markets`, and the applied revision is in
`mainsequence_markets.alembic_version`.

The history starts at `0001_markets_tables`, which creates the 66 tables in the
`mainsequence_markets` schema. It replaces every revision of earlier releases and takes
over none of their tables: a database that holds tables of ms-markets 6.6 or earlier is
emptied of them and loaded again
([ADR 0070](../../../ADR/0070-markets-tables-are-named-by-hand-in-their-own-schema.md)).
[Upgrading To 6.7](../../../upgrading-to-6-7.md) has the steps.

## Admin Commands

Use the `metatables` CLI from the `mainsequence-metatable` client directly:

```bash
metatables --json migrations current --provider msm_migrations:migration
metatables migrations revision --provider msm_migrations:migration -m "describe change"
metatables --local migrations upgrade --provider msm_migrations:migration head
metatables --local migrations downgrade --provider msm_migrations:migration <revision>
```

`revision` autogenerates by default. The retired `mainsequence migrations`
commands are not available in Main Sequence SDK 9.

There is no `msm migrations ...` command group. The `msm` package integration is
the provider object.

Run `upgrade` and `downgrade` yourself only against a local runtime
(`metatables --local migrations ...`). Hosted environments are migrated by the
deployment workflow, described next.

## Hosted Deployments

Hosted runtimes are migrated only by a Job in the deployment workflow, which
runs from the candidate image before anything that uses the tables rolls out.
ms-markets is a library and deploys nothing (ADR 0069). The Markets API project,
`ms-markets-backend`, does: its `.mainsequence/workflows/ms-markets-api.yaml` builds the
image with the ms-markets release it pins, runs `jobs/migrate_markets.py`, and deploys
the Markets API with `needs: [migrate]`. The Job calls
`metatables.upgrade_application("msm_migrations:migration")`; a database already
at head is left unchanged, and a failure blocks the API rollout while the
previous release keeps serving.

### Migration diagnostics and repeated runs

ms-markets requires MetaTables 0.1.103 or later. Since 0.1.64 it waits out a MetaTables API
rollout during discovery instead of failing (MetaTables#108). `upgrade_application()` automatically
uses fresh table inventories and batched physical inspections; PostgreSQL
reflection is batched by schema. Finalization requests remain bounded to ten
tables each, with the version table first. No batching option or project-specific
runner is required.

The hosted Job wraps `upgrade_application` in
`api_endpoint_scope(discovery_timeout=300)`, explicitly allowing up to 300 seconds
for a waking MetaTables deployment. Ordinary client calls retain a 30-second
discovery budget. A deployment reported as unavailable, a discovery failure,
or a schema/catalog failure still fails the Job and blocks deployment. Verify
the Environment's MetaTables deployment is ready before restarting a failed workflow.

The Markets API project's `jobs/migrate_markets.py` enables INFO logging for `metatables.migrations.runner`.
Its logs separate preparation, database setup, table checks, Alembic execution,
catalog finalization, and total time. Measure these separately from platform
scheduling and workflow coordination; do not log migration connection responses
or credentials.

An already-current revision **still runs catalog reconciliation**, including
missing-table checks and description, label, and column metadata refresh. Do not
skip the Job or finalization because `migrated=False`. If DDL committed but
finalization failed, inspect the actual schema and per-table errors, then rerun
the same migration through a new deployment. Do not stamp, rewrite applied
revisions, or downgrade to recover catalog state.


Legacy TimescaleDB finalization also requires the shared **MetaTables API
0.1.34** ownership-before-conversion repair. On TimescaleDB 2.10.2, converting
a populated ordinary table and then reassigning it fails when the API login
lacks `CREATE` on `_timescaledb_internal`. The API now transfers the ordinary
table first, then converts it with `migrate_data`, in one transaction. This
requires no new grant or application revision. If a revision committed but
finalization failed, deploy the repaired shared API and rerun the hosted Job at
head; keep all existing application data and applied revisions.

The runner carries changed, non-empty authored table descriptions, labels, and
column descriptions, labels, and logical names in each finalization batch. An
unchanged revision can therefore refresh catalog metadata without new DDL.
Empty or absent metadata preserves existing values, except a time-index table's cadence:
since MetaTables 0.1.74 each upgrade stores the model's `__cadence__`, and clears the stored
one when the model declares none. The shared API must be 0.1.74 or later for such a change;
an earlier one refuses that finalization with `422`. Fresh physical inspection
still owns types, keys, indexes, and nullability. Equal-valued reruns avoid
catalog writes. This payload requires the matching MetaTables API update, which
also corrects SQLite schema reflection for multi-batch downgrades.

Client improvements require an updated application image. API-side batching,
unchanged-contract write avoidance, and startup optimizations require the shared
MetaTables API to be deployed with that release too. Update matching guidance
with `metatables copy-metatables-skills --path .` after updating the client.

!!! warning "MetaTables roles for the deployment"
    The migration Job runs as its own workload User and needs the `editor` role on
    the `mainsequence_markets` namespace. After each migration it declares `editor`
    for every workload of the branch it runs from, the Markets API project's
    (`branch_access`), so the API and
    the Jobs need no grant, also after the platform recreates them. The first run in an
    Environment creates the namespace and its schema, and gets the role; the people who
    manage the Job then grant an owner. See
    [MetaTables access in each Environment](https://github.com/MainSequence-Markets/ms-markets-backend/blob/main/docs/deployment.md#metatables-access-in-each-environment)
    in the Markets API project.

The ms-markets schema is migrated only by the Markets API project's
deployment. An application that installs ms-markets to read or write its tables
does not apply `msm_migrations:migration`; its own migration Job, if it has one,
applies only its own providers, and it runs against the schema the ms-markets
deployment has applied.

Do not run migrations at application startup, and do not run
`metatables migrations upgrade` or `downgrade` against a hosted API from a
developer or agent session.

Each revision must stay usable by the release that is still deployed, because
it keeps serving during the rollout and after a failed one: add tables and
nullable or defaulted columns first, and drop or rename in a later release.
Redeploying an older image does not roll back the schema.

`revision` creates normal Alembic revision files at the provider's
namespace version location. Revision files and namespace-specific revision
directories are generated authoring output; documentation must not treat them
as pre-existing checkout state. Revisions are generated by Alembic; they are not
hand-authored operation manifests.

The package migration environment stays on the standard MetaTables scaffold
path:

- `src/msm_migrations/env.py`;
- `src/msm_migrations/script.py.mako`;
- namespace version locations calculated by `metatables.migrations`.

`env.py`, provider construction, provider model registry, version-table class
construction, metadata extraction, namespace version-location calculation, and
the revision template should stay on the `metatables.migrations` helper path
instead of local boilerplate.

## Schema Rule

A table is in the schema its `__metatable_namespace__` names, and no Markets table is in
`public`. Every operation of a revision names `schema="mainsequence_markets"`, and the
tables its foreign keys point at name theirs. MetaTables creates the schema before the
first revision runs; a revision never does.

`upgrade` loads the provider in the application process, reserves its catalog
entries through the MetaTables API, applies the Alembic migration with the
environment connection selected by that API, and finalizes the provider
MetaTable resources.

`downgrade` uses the same provider and Alembic revision graph to move the
schema back to an earlier revision.

## Lifecycle

1. Add or change SQLAlchemy model declarations.
2. Ensure the model is returned by the package model graph:
   `markets_sqlalchemy_models()`, `portfolio_sqlalchemy_models()`, or
   `pricing_sqlalchemy_models()`.
3. Let `metatables migrations revision --provider msm_migrations:migration`
   generate a normal Alembic revision.
4. Review the generated Alembic operations. A no-op model state must not produce
   FK drop/create churn or index churn.
5. Apply and finalize the revision against the local runtime:
   ```bash
   metatables --local migrations upgrade --provider msm_migrations:migration head
   ```
6. Start runtime code with `msm.start_engine(...)`.
7. Commit the revision with the code that needs it. The deployment workflow's
   migration Job applies it to hosted environments before the API rolls out.

`msm.start_engine(...)` is direct and read-only. It resolves selected backend
tables by namespace and table name and fails if required platform `MetaTable` or
`TimeIndexMetaTable` resources are missing.

## Registry

`src/msm_migrations/registry.py` defines the package-owned table universe used
by the MetaTables provider. It is the `msm` equivalent of an installed-app
registry, not migration history.

The registry is derived from:

- `msm.models.markets_sqlalchemy_models()`;
- `msm_portfolios.models.portfolio_sqlalchemy_models()`;
- `msm_pricing.meta_tables.pricing_sqlalchemy_models()`.

Managed models must inherit normal `metatables` authoring bases. Plain MetaTables use
`PlatformManagedMetaTable` through `MarketsMetaTableMixin`; time-indexed
time-index-table output uses `PlatformTimeIndexMetaTable` through
`MarketsTimeIndexMetaTableMixin`.

The registry is built through the `metatables.migrations`
`build_metatable_model_registry(...)` helper so filtering, duplicate identifier
detection, and provider order follow the same rules as other MetaTables
migration providers.

Table names are full words in lowercase, without the package's name: `asset_category`,
`asset_snapshots`. See [Models](../models/index.md#key-contracts).

See the platform-focused migration reference for provider details:
[MetaTable Migrations](../platform/metatable_migrations.md).
