---
name: library_maintenance_shipped_skill_areas
description: Use this skill when changing ms-markets itself in an area a shipped ms_markets skill covers (accounts, calendars, indices, portfolios, position accounting, fixed-income pricing), and when editing any skill under .agents/skills/ms_markets/. It holds the checks to run in this repository and the surfaces to keep aligned, which the shipped skills leave out because they are copied into the projects that use ms-markets.
---

# Shipped Skill Areas: Checks In This Repository

`.agents/skills/ms_markets/` ships in the wheel (`msm_cli/_skills/ms_markets`) and
`msm copy-msm-skills` copies it into the projects that use ms-markets. Those projects
have no `src/`, `tests/`, `docs/` or `examples/` of this repository, so a shipped skill:

- names a module (`msm.api.accounts`), not a source path (`src/msm/api/accounts.py`);
- links a page of the documentation site
  (`https://mainsequence-markets.github.io/MainSequenceMarkets/...`), not a `docs/` path;
- links an example on GitHub
  (`https://github.com/MainSequence-Markets/MainSequenceMarkets/blob/main/examples/...`);
- verifies the project's own code, never this repository's tests;
- points to `.agents/skills/ms_markets/start_here/SKILL.md`, which decides when a
  project calls the Markets API and when it imports the library;
- describes what the Markets API does, never a file of the Markets API project.

The checks and surfaces below are for this repository. Run only the tests for what
changed (`docs/testing.md`).

## Accounts

For account changes, run at least:

```bash
uv run --extra dev ruff check src/msm/api/accounts.py src/msm/models/accounts src/msm/time_index/accounts src/msm/services/holdings.py src/msm/services/target_positions.py examples/msm/accounts
uv run --extra dev pytest tests/msm/api/test_rows.py tests/msm/time_index/test_contracts.py tests/msm/time_index/test_target_positions_contracts.py tests/msm/models/test_metatable_models.py
uv run --extra dev mkdocs build --strict --site-dir /private/tmp/msmarkets-docs-site
git diff --check
```

Do not run live examples unless the user wants platform writes.

## Calendars

```bash
.venv/bin/pytest tests/msm/services/calendars tests/msm/api/calendars tests/msm/models/calendars -q
.venv/bin/pytest tests/msm_migrations/test_calendar_rules_migration.py -q
.venv/bin/pytest tests/msm_portfolios/services/test_calendars.py -q
```

`tests/msm_cli/test_cli.py` pins the calendar skill's sections and rules.

## Indices

After schema changes, keep provider migrations, runtime model registration,
tests, docs, examples, tutorial, changelog, and the index skill aligned. The
Markets API project keeps its routes and OpenAPI document aligned with the release
it adopts.

1. Run focused parser, engine, API, repository, TimeIndexTableUpdater, model, migration, and
   example tests.
2. Run Ruff on every changed Python file.
3. Build MkDocs in strict mode.
4. Apply the migration to the local runtime with
   `metatables --local migrations upgrade --provider msm_migrations:migration head` and
   verify current head. Hosted environments receive it only from the Markets API
   project's migration Job.
5. Verify mixed Asset/Index example output and custom Portfolio publication.

`tests/msm_cli/test_cli.py` pins the index skill's sections and rules.

## Portfolios

For explicit portfolio valuation-source changes, run:

```bash
uv run --extra portfolios --extra dev ruff check src/msm_portfolios/configuration.py src/msm_portfolios/time_index/portfolios src/msm_portfolios/contrib/signals examples/msm_portfolios tests/msm_portfolios/time_index/test_portfolio_contracts.py
uv run --extra portfolios --extra dev pytest tests/msm_portfolios/time_index/test_portfolio_contracts.py tests/msm_portfolios/examples/test_equal_weight_portfolio_schema.py tests/msm_portfolios/configuration/test_prices_configuration.py
uv run --extra portfolios --extra dev mkdocs build --strict --site-dir /private/tmp/msmarkets-docs-site
```

For position-aware accounting changes, also run:

```bash
uv run --extra portfolios --extra dev ruff check src/msm_portfolios/accounting src/msm_portfolios/time_index/portfolios examples/msm_portfolios tests/msm_portfolios/accounting
uv run --extra portfolios --extra dev pytest tests/msm_portfolios/accounting/test_accounting.py
uv run --extra portfolios python examples/msm_portfolios/portfolio_cashflows_and_fx_valuation_example.py
uv run --extra portfolios python examples/msm_portfolios/portfolio_custom_cashflow_model_example.py
uv run --extra portfolios python examples/msm_portfolios/portfolio_perpetual_funding_example.py
```

For portfolio target-position changes, run:

```bash
uv run --extra dev ruff check src/msm/time_index/accounts src/msm/services/target_positions.py tests/msm/time_index/test_target_positions_contracts.py
uv run --extra dev pytest tests/msm/time_index/test_target_positions_contracts.py tests/msm_portfolios/models/test_model_graph.py
```

Keep these surfaces aligned with position-accounting changes:

- `docs/ADR/0042-position-cash-flow-portfolio-accounting.md`
- `docs/knowledge/msm_portfolios/portfolios/accounting.md`
- `docs/knowledge/msm_portfolios/portfolios/index.md`
- `docs/tutorial/04-portfolios.md`
- `CHANGELOG.md`
- `examples/msm_portfolios/portfolio_cashflows_and_fx_valuation_example.py`
- `examples/msm_portfolios/portfolio_custom_cashflow_model_example.py`
- `examples/msm_portfolios/portfolio_perpetual_funding_example.py`

## Fixed-Income Pricing

Docs, examples, tutorial, and changelog are updated for user-facing changes.

## Code Blocks The Tests Run

`tests/msm_portfolios/time_index/test_producer_migrations.py` runs the code blocks
that declare a table on a project's own declarative base in the asset updater, asset
model extension, bootstrap registration, migration and portfolio skills. A change to
one of those blocks must keep it migrating only the project's own tables.
