---
name: mainsequence-markets-start-here
description: Read this first in any project that uses ms-markets. It says when to call the Markets API and when to import the library, what each needs (workflow access, MetaTables roles, migrations), what a project never does, and which ms-markets skill covers the task.
---

# Main Sequence Markets: start here

ms-markets is a library on PyPI. The Markets API is a separate Main Sequence project,
`ms-markets-backend`, that runs the same library over the Markets tables in the
`mainsequence_markets` namespace
([ADR 0069](https://mainsequence-markets.github.io/MainSequenceMarkets/ADR/0069-the-library-and-the-markets-api-ship-separately/)).
A project always imports the library. What it decides is how its Markets rows are
reached: through the Markets API, or directly through MetaTables.

## Import the library, always

The row classes and their calls are the same whichever way they reach Markets:
`msm.api` (assets, calendars, accounts, indices), `msm_portfolios.api` and
`msm_portfolios.recipes` (signals, portfolios), `msm_pricing.api` (curves, market-data
sets). `Portfolio.get_by_uid(uid)` or `Asset.upsert(...)` is one call under both.
Pricing with `msm_pricing` and portfolio accounting with `msm_portfolios.accounting`
compute in the project's own process.

## Call the Markets API for the Markets tables

An application reads and writes the Markets registries (assets, calendars, accounts,
portfolios, indices, signal and portfolio metadata) through the Markets API, and
publishes into the Markets series (signal weights, portfolio weights and values,
holdings, asset snapshots) the same way. Only the Markets deployment writes those
tables directly
([ADR 0047](https://mainsequence-markets.github.io/MainSequenceMarkets/ADR/0047-markets-api-application-boundary/)).

Select the remote backend once, before the first row call:

```python
from msm.api.remote import use_remote_backend
from msm.client import LazyRemoteBackend

use_remote_backend(LazyRemoteBackend())
```

or set `MSM_API_BACKEND=remote`. `LazyRemoteBackend` finds the Markets API on the
first row call, so a process that never touches a Markets registry never needs it.

- The workload needs no role on `mainsequence_markets`. Do not call
  `msm.start_engine(...)` for Markets tables: under the remote backend it attaches
  nothing.
- The workload sees the Markets API when the project's workflow grants it the
  Markets API project's branch:

  ```yaml
  access:
    branches:
      - repository: ms-markets-backend
        policy: reader
  ```

- A refused call raises `msm.api.remote.MarketsAccessError`, a `PermissionError`.
  The [client guide](https://mainsequence-markets.github.io/MainSequenceMarkets/knowledge/msm/client/)
  has every error, the set-based calls (`upsert_many`, `filter`, `count`) and the
  variables for local development (`MARKETS_API_URL`, `MARKETS_API_TOKEN`).

## Keep your own data in your own tables

Data that is the project's own (computed signals, rebalance state, provider details,
prices it owns, its analytics) lives in its own tables, in its own namespace, on the
project's own declarative base, migrated by the project's own MetaTables migration
provider. The project attaches only those tables:

```python
import msm

msm.start_engine(models=[MyTable])
```

Each table says what it holds, for people and for agents: a concept name no other project
uses, a description, labels, and a foreign key to the Markets registry its rows are about
(`asset.uid`). The rules are in
`.agents/skills/ms_markets/platform/metatable_migrations/SKILL.md` ("Concepts, Keys And
Example Queries"). The Markets API is deployed before the project in every Environment:
the project's migration fails while the tables its keys name do not exist.

A Markets table that one of them only keys to is referenced by its physical name and
not attached. Markets never reads a project's tables: what Markets must serve is
published to it. `.agents/skills/ms_markets/platform/producer_boundary/SKILL.md`
decides, per dataset, whether to publish or keep.

## Direct MetaTables access to Markets tables

A few workloads reach Markets tables without the API: the Markets deployment itself,
and a workload whose branch an owner of `mainsequence_markets` granted a role (an
updater producer that writes an ms-markets table, a row writer, a reader). They keep
the default `runtime` backend and attach the Markets tables they use with
`msm.start_engine(...)`. The roles, and how a project asks for one, are in
`.agents/skills/ms_markets/platform/metatable_migrations/SKILL.md` ("MetaTables
Access"). Prefer the Markets API: it needs no person's step in a new Environment.

## Never

- Apply ms-markets' own migrations (`msm_migrations`) or create a Markets table. The
  Markets API project's migration Job does that in every Environment.
- Write signal weights, portfolio weights or portfolio values with a MetaTables role:
  they are published through the Markets API (ADR 0060).
- Give a Markets workload a role on the project's tables, or send Markets a table uid.
- Upgrade ms-markets in a project before the Markets API runs that release: tables
  that key into Markets must match the schema the Markets migration Job applied.

## Which skill next

| Task | Skill under `.agents/skills/ms_markets/` |
| --- | --- |
| How the project's data meets Markets: publish or keep | `platform/producer_boundary` |
| Calendars | `calendars/calendar_workflow` |
| Accounts, holdings, virtual funds | `accounts/account_workflow` |
| Orders and executions | `accounts/execution_workflow` |
| Sizing account targets | `accounts/target_sizing` |
| Asset types and asset detail tables | `assets/asset_model_extension` |
| The project's own time series keyed to assets | `assets/asset_indexed_updaters` |
| Indices | `indices/index_workflow` |
| Portfolios | `portfolios/portfolio_workflow` |
| Pricing, curves, fixings | `pricing/general_pricing`, `pricing/fixed_income_curve_building` |
| The project's migrations and MetaTables roles | `platform/metatable_migrations` |
| Naming tables and concepts, keys to Markets, example queries | `platform/metatable_migrations` ("Concepts, Keys And Example Queries") |
| A library that other projects install, built on ms-markets | `platform/metatable_migrations` ("A Library Built On ms-markets") |
| Moving a project to ms-markets 6.7 | [Upgrading To 6.7](https://mainsequence-markets.github.io/MainSequenceMarkets/upgrading-to-6-7/) |
| Attaching tables at startup | `platform/bootstrap_registration` |

`msm copy-msm-skills --path .` copies these skills into a project; run it again after
upgrading ms-markets. The Main Sequence SDK
(`mainsequence code-repository update-agent-skills --path .`) and MetaTables
(`metatables copy-metatables-skills`) copy theirs, which these skills cite under
`.agents/skills/mainsequence/` and `.agents/skills/metatables/`.
