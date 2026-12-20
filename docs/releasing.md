# Releasing ms-markets

The PyPI distribution is **`ms-markets`**. Releases follow the same branch-based
process as MetaTables: development pushes publish development builds; merges into
`main` publish stable builds. No manual upload or manually pushed release tag is
needed, and pushing a `v*` tag publishes nothing.

## Branches and versions

| Branch | Purpose | Publication |
| --- | --- | --- |
| Feature branches | Reviewed implementation work, merged into `development` | None |
| `development` | Integration and the next planned release | `X.Y.Z.devN` on each push |
| `main` | Stable releases, through pull requests from `development` | `X.Y.Z` on each merge |

`pyproject.toml` declares the next final version. The development publisher
appends `.devN`, using its GitHub workflow run number. The edit is temporary and
is never committed. PyPI is consulted to refuse used versions, including yanked
releases; it does not select the release number.

Users install a stable release with:

```bash
python -m pip install ms-markets
```

Development releases are selected explicitly:

```bash
python -m pip install --pre ms-markets
```

A development build still resolves the stable `mainsequence-metatable` range
declared in `pyproject.toml`. Pin a MetaTables development build explicitly when
a change depends on one.

## Checks

The reusable `checks.yml` workflow (check name `Package and static checks`)
runs on every pull request and is called by both publishing workflows. It:

- checks that `uv.lock` matches `pyproject.toml` and installs from it
- runs `ruff check` and `mkdocs build --strict`
- runs the full `pytest` suite in parallel (`-n auto --dist worksteal`, see
  [Testing](testing.md#parallel-runs)), which needs no database or platform services
- builds the wheel and sdist, then runs `scripts/check_distribution_sources.py`
  and `twine check --strict`

The distribution check reads the hatch build configuration: the wheel must hold
exactly the files of the declared packages and the force-included
`.agents/skills/ms_markets` bundle, byte for byte, and the sdist must hold every
declared include path. Every top-level package under `src/` must be listed in
`[tool.hatch.build.targets.wheel] packages`.

Run the same checks locally before pushing:

```bash
uv lock --check
uv sync --frozen --all-extras
uv run --frozen --all-extras ruff check --no-fix .
uv run --frozen --all-extras mkdocs build --strict
uv run --frozen --all-extras pytest -q -n auto --dist worksteal
rm -rf dist
uv run --frozen --all-extras python -m build
uv run --frozen --all-extras python -m scripts.check_distribution_sources
uv run --frozen --all-extras python -m twine check --strict dist/*
```

hatchling writes `Metadata-Version: 2.5`, which twine 6 rejects; the `dev` extra
therefore requires `twine>=7`.

## GitHub and PyPI setup

The repository is `MainSequence-Markets/MainSequenceMarkets`. Its GitHub
environments and allowed deployment branches are:

| Environment | Allowed branch | Workflow |
| --- | --- | --- |
| `pypi` | `main` | `publish-to-pypi.yml` |
| `pypi-development` | `development` | `publish-dev-to-pypi.yml` |
| `github-pages` | `main` | `docs.yml` |

The `ms-markets` project on PyPI needs one trusted publisher per publishing
workflow, with owner `MainSequence-Markets` and repository
`MainSequenceMarkets`:

| Workflow | Environment |
| --- | --- |
| `publish-to-pypi.yml` | `pypi` |
| `publish-dev-to-pypi.yml` | `pypi-development` |

Add them in the project's **Manage → Publishing** settings. The workflow
filename and environment must match exactly. Trusted publishing uses GitHub OIDC,
so no long-lived PyPI API token is required.

`main` requires pull requests and the `Package and static checks` check, applies
to administrators, and refuses force pushes and deletion. The repository allows
only merge commits. `development` is not protected: it must share history with
`main` and accept the release workflow's automatic push. A tag ruleset makes
`v*` tags immutable after creation.

## Publishing a stable release

1. Finish changes on `development` and confirm its development build passed and
   installs from PyPI in a fresh environment.
2. On `development`, rename the `## [Unreleased]` section of `CHANGELOG.md` to
   `## [X.Y.Z] - YYYY-MM-DD` for the declared version and start a new empty
   `## [Unreleased]` section above it.
3. Open a pull request from `development` into `main`.
4. Merge it with a **merge commit**. Squashing or rebasing breaks the shared
   branch history needed by the automatic merge back to `development`.

The stable workflow runs the shared checks, refuses an already released version
or a tag on another commit, builds and verifies the package, and uploads it.
After the upload, separate jobs create the `vX.Y.Z` tag and GitHub release,
deploy the documentation, and merge the released commit into `development`. If
`development` still declares the released version, the workflow bumps its patch
number and updates `uv.lock`. That automatic push uses the workflow token and
does not trigger another development publication.

For a minor or major release, declare that version deliberately on `development`
and regenerate the lockfile with `uv lock`. Every merge into `main` is a release:
even a documentation-only change there needs an unpublished version.

## Platform deployment

ms-markets deploys nothing ([ADR 0069](ADR/0069-the-library-and-the-markets-api-ship-separately.md)).
The Markets API project, `MainSequence-Markets/ms-markets-backend`, pins an ms-markets
release in its `requirements.txt`. Its rollout runs the `migrate-markets` Job with that
release's migrations and then deploys the API; its `docs/deployment.md` covers rollouts,
the calendar re-sync Job and the Markets workloads' MetaTables roles. After each migration
the Job gives `editor` on `mainsequence.markets` to every workload of the branch it runs
from (`BRANCH_ACCESS` in `msm_migrations`, MetaTables ADR 0029), so the Markets API's
workloads hold their role through that branch.

A release reaches an Environment when the Markets API adopts it:

1. Release ms-markets.
2. In `ms-markets-backend`, bump the ms-markets pin and release the API. Its rollout
   migrates the Environment.
3. Applications that install ms-markets upgrade to the release once the Markets API runs
   it: their table classes must match the schema the Job applied.

### MetaTables roles for applications that use the ms-markets tables

An application that uses the ms-markets tables gets its roles in each Environment from
an owner of `mainsequence.markets`, who grants them to the application's code repository
branch (`grant_role(branch_uid, role, principal_kind="branch")`), never to its workload
Users or to a Team that contains them. Teams are for people and branches are for
workloads: a recreated workload gets a new User, and its branch stays the same. A branch
holds one role per namespace or table, the strongest its workloads need:

| Consumer workload | Role |
| --- | --- |
| Producer that publishes signal weights, portfolio weights or portfolio values through the Markets API (`msm.client`, remote backend) | none on `mainsequence.markets`; it needs only access to the Markets API |
| Migration Job that registers tables in `mainsequence.markets` | `editor` on the namespace |
| Updater producer that writes an ms-markets table directly | table `editor` on each output table, plus `data_viewer` on the namespace |
| Row writer (assets, OpenFIGI details, categories, calendars, Index rows) | `data_writer` on the namespace |
| Reader | `data_viewer` on the namespace |

The grants go one way. Markets workloads (`migrate-markets`, `markets-api`,
`resync-calendars`) never get a role on an application's namespace or tables:
Markets reads and writes only its own tables
([ADR 0060](ADR/0060-producers-publish-markets-reads-only-its-own-tables.md)), so
a new Environment needs no person's step for Markets to read a producer.

Prefer table `editor` for producers: namespace `editor` would also let them delete
every table in the namespace. Grant before the consumer's push when its workload
already exists. A workload the push creates gets its role right after it; if it
attaches ms-markets tables at startup (`msm.start_engine`), its first rollout fails
until then and the next push deploys it. A consumer keeps its own tables in its own
namespace, which its first migration creates.

## Failure recovery

Before upload, failed checks publish nothing. Correct the problem on
`development` and push again. The development publisher can also be dispatched
manually from `development`; each new run gets a new serial. Dispatching it from
another branch publishes nothing.

PyPI accepts each distribution filename once. Do not rerun a complete stable
publication after its upload succeeded. If tagging, documentation, or the
next-version job failed afterward, rerun only the failed jobs in the same run.
If an upload only partially succeeded, inspect PyPI's uploaded files before
retrying; do not replace existing files or assume a new build is identical.

Resolve a merge-back conflict on `development` while preserving both branch
histories and the intended next version, then regenerate the lockfile and run the
checks. The documentation workflow can be dispatched from `main` to recover its
deployment independently.
