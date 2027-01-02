from __future__ import annotations

from metatables.migrations import (
    build_alembic_version_metatable,
    build_metatable_migration_provider,
)

from msm.base import MARKETS_NAMESPACE, MarketsBase
from msm_migrations.registry import metatable_provider_models


# The roles of every workload of the branch the migration Job runs from, the Markets API
# project's, by namespace (MetaTables ADR 0029). After each finalization the Job declares them
# for its own branch, so the Markets API and the Jobs of its workflow file, also when the
# platform recreates them, have the role on their first request with nobody granting it. A
# branch holds one role per namespace.
BRANCH_ACCESS = {MARKETS_NAMESPACE: "editor"}


MarketsAlembicVersion = build_alembic_version_metatable(
    class_name="MarketsAlembicVersion",
    namespace=MARKETS_NAMESPACE,
    identifier=f"{MARKETS_NAMESPACE}__alembic_version",
)


migration = build_metatable_migration_provider(
    package="msm",
    migration_namespace=MARKETS_NAMESPACE,
    script_location="msm_migrations:",
    version_location_prefix="msm_migrations:versions",
    target_metadata=MarketsBase.metadata,
    alembic_registry=MarketsAlembicVersion,
    metatable_models=metatable_provider_models(),
    branch_access=BRANCH_ACCESS,
)


__all__ = [
    "BRANCH_ACCESS",
    "MarketsAlembicVersion",
    "migration",
]
