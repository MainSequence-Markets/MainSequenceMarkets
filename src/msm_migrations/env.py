from __future__ import annotations

from metatables.migrations.env import run_mainsequence_alembic_env

from msm_migrations import migration as default_migration


run_mainsequence_alembic_env(default_provider=default_migration)
