# 0069. The Library And The Markets API Ship Separately

## Status

Proposed (2026-12-17). Drafted at the owner's request on 2026-12-17.

- Decisions 1 and 2 are the owner's (marked (owner)). The others follow from them and
  are proposed.
- It would amend [ADR 0047](0047-markets-api-application-boundary.md): discovery searches
  the API's own repository (decision 7), and a consumer's workflow grants `reader` on that
  repository's branch instead of `MainSequenceMarkets`.
- It would replace the "Platform deployment" part of [Releasing](../releasing.md) in this
  repository: the deployment moves to the API's repository.

## Context

One repository holds two things with one version:

- **The library**, `ms-markets` on PyPI: the packages under `src/` (`msm`, `msm_portfolios`,
  `msm_pricing`, `msm_migrations`, `msm_cli`). Other applications install it.
- **The Markets API**: `apps/v1`, served from `api/main.py`, deployed on Main Sequence by
  `.mainsequence/workflows/ms-markets-api.yaml` together with the `migrate-markets` Job
  (`jobs/migrate_markets.py`) and the `resync-calendars` Job (`jobs/resync_calendars.py`).
  Its image installs `requirements.txt`, which installs the library from the same commit
  (`-e .`).

The wheel does not contain the API, but everything else is shared:

- **One version.** The API reports the library's version as its own:
  `API_VERSION = package_version()` is the OpenAPI `info.version`, and the health and
  settings responses report `package_version()` too.
- **One push does everything.** A push to `development` publishes a `.devN` wheel, and the
  platform rebuilds the image, runs `migrate-markets` and redeploys the API. A merge into
  `main` publishes a stable release to PyPI and redeploys the `main` API.
- **The library requires the API's web stack.** `fastapi` and `uvicorn` are required
  dependencies, so every application that installs `ms-markets` installs them. Three modules
  of the wire contract `msm.api.http` import FastAPI: `errors.py` and `collections.py`
  raise `HTTPException`, and `progress_stream.py` builds a `StreamingResponse`.

What each of the 67 stable releases after 2.0.1, up to 6.5.1, changed, compared with the
release before it:

| The release changed | Releases | What it did anyway |
| --- | --- | --- |
| the API only (`apps/`, `api/`) | 4 | a PyPI release with nothing new for the library's users (6.5.1 is one) |
| the library only (`src/`) | 20 | redeployed the API |
| neither (docs, dependencies, CI) | 16 | a PyPI release and an API redeployment |
| both | 27 | |

19 of the 67 carried a migration. A library change usually has to reach the API, which
runs on the library and applies its migrations. The waste is the other way: an API change,
a docs change or a CI change cannot ship without a library release.

The owner's view is that `ms-markets` is not really a Main Sequence project. It is a
library. The Main Sequence project is the Markets API.

## Decision

1. **(owner) The library and the Markets API live in separate repositories.** The library
   stays in `MainSequence-Markets/MainSequenceMarkets`, which keeps its name. The API moves
   to its own repository in the same GitHub organization. Its name is open.

2. **(owner) The library is not a Main Sequence project.** Its repository has no
   `.mainsequence/` directory, no `jobs/`, no `api/`, no `apps/` and no `requirements.txt`.
   It keeps the packages under `src/`, their tests, the examples, the documentation, the
   shipped skills, the CHANGELOG and its GitHub workflows (checks, docs, and the two PyPI
   publishes). A push to it publishes to PyPI and deploys nothing.

3. **The API's repository is the Markets Main Sequence project.** It takes `apps/`,
   `api/main.py`, `jobs/migrate_markets.py`, `jobs/resync_calendars.py`, the workflow file
   (deployment, Jobs, `acts_for_requester`, MetaTables access), `requirements.txt`,
   `tests/apps`, the tests that guard the image (`tests/packaging/test_image_imports.py`,
   `tests/packaging/test_requirements_export.py`), the route reference (`docs/fast_api/`)
   and the platform parts of `docs/releasing.md`.

4. **The API installs `ms-markets` from PyPI, at the version its lock pins.** Its
   `requirements.txt` is exported from its own `uv.lock` and pins one `ms-markets` release.
   Its `migrate-markets` Job applies the migrations of that release. The database of an
   Environment therefore follows the API's lock: bumping the lock is how a library release
   with a migration reaches an Environment. Only the Markets API project migrates the
   Markets tables; other applications still never do.

5. **Each has its own version and changelog.** The API's version is its own, in its own
   `pyproject.toml`; it is the OpenAPI `info.version`. The health and settings responses
   report both: the API's version and the `ms-markets` version it runs. An API change
   releases the API only. A library change releases the library only.

6. **The library stops requiring the web stack.** `fastapi` and `uvicorn` leave the
   required dependencies. The wire contract in `msm.api.http` keeps its request, response
   and event models, which the library's own client uses. The parts that raise
   `HTTPException` or build a `StreamingResponse` move to the API. The `public_api` extra
   goes, since nothing in the library needs it.

7. **Discovery searches the API's repository.** `DEFAULT_REPOSITORY_NAME` in
   `msm.client.discovery` names the platform CodeRepository that holds the API, and its
   docstring shows that repository in the `access.branches` example. A consumer's workflow
   grants `reader` on that repository's branch. `MARKETS_API_REPOSITORY_NAME` still
   overrides it.

8. **A change that needs both ships in order.** The library is released first. The API
   then bumps its lock and is released. Applications that install `ms-markets` upgrade to
   that release once the API runs it, as ADR 0047 already requires: a consumer's table
   classes must match the schema the Markets migration Job applied.

## Consequences

- An API-only, docs-only or CI-only change no longer publishes to PyPI, and a library-only
  release no longer redeploys anything. In the history above, 4 API releases and 16 other
  releases would not have been library releases, and 20 library releases would not have
  redeployed the API.
- The 27 releases that changed both would each have been two releases: the library, then
  the API.
- A library release with a migration is not in any Environment until the API bumps to it.
  An application that upgrades `ms-markets` before then runs against tables that were not
  migrated.
- The API's Jobs and its release are new workload Users. In each Environment, the owners
  of `mainsequence.markets` grant them the roles the current ones have (`editor` for
  `migrate-markets`, `data_writer` for the API and for `resync-calendars`) before the
  API's first deployment there. Without `editor` the first `migrate-markets` run fails and
  blocks the rollout.
- The migration history does not move. The revisions stay in `msm_migrations`, and the
  Job that applies them changes repository, not what it applies.
- Every consumer's workflow changes its `access.branches` entry from `MainSequenceMarkets`
  to the API's repository, and upgrades to the library release whose discovery names it.
- The library's tests no longer include the API's. `tests/packaging/test_import_boundaries.py`
  drops its `apps` entry. The API's repository runs its own tests against the pinned
  release.
- The shipped skills and the knowledge pages that describe the `migrate-markets` Job or the
  workflow file point to the API's repository.

## Open Questions

- The API repository's name, and the name the platform gives its CodeRepository, which
  discovery searches.
- What happens to the `MainSequenceMarkets` deployment in each Environment once the
  library's repository has no workflow file. Whether the platform removes it or it keeps
  serving until someone removes it has not been checked.
- Whether the library refuses to run against a schema older than its own migrations, or
  fails later with an unclear error. This has not been checked. Decision 8's order matters
  more if nothing refuses.
