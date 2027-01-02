"""Run the Markets migrations in tests, and share databases migrated to a revision."""

from __future__ import annotations

import shutil
from pathlib import Path

import sqlalchemy as sa
from alembic import command

from metatables.compiled_sql.sqlite import DRIVER
from metatables.migrations import alembic_config_for_provider
from msm.base import MARKETS_NAMESPACE
from msm_migrations import migration


def _config(connection):
    config = alembic_config_for_provider(migration, sqlalchemy_url=str(connection.engine.url))
    config.attributes["connection"] = connection
    return config


def sqlite_engine(path) -> sa.Engine:
    """An engine on a SQLite file that knows MetaTables' namespaces.

    ``mainsequence_markets.asset`` is the file's table ``mainsequence_markets__asset``:
    SQLAlchemy names it with its schema, and SQL written as text by its name in the file.
    """

    return sa.create_engine(f"{DRIVER}:///{path}", namespaces=(MARKETS_NAMESPACE,))


class SQLiteRevisions:
    """SQLite files migrated from an empty database, one per Alembic revision.

    A file is built the first time a test asks for its revision, once per test session,
    as a test would build it: ``command.upgrade`` on a new file, then a commit. Tests get
    copies, so the shared files never change; they are read-only to make sure.
    """

    def __init__(self, directory: Path) -> None:
        self._directory = directory
        self._files: dict[str, Path] = {}

    def file(self, revision: str) -> Path:
        """The shared file migrated to ``revision`` ("head" or a revision id)."""

        if revision not in self._files:
            path = self._directory / f"{revision}.sqlite"
            engine = sqlite_engine(path)
            with engine.connect() as connection:
                command.upgrade(_config(connection), revision)
                connection.commit()
            engine.dispose()
            path.chmod(0o444)
            self._files[revision] = path
        return self._files[revision]

    def engine(self, path: Path, revision: str) -> sa.Engine:
        """An engine on ``path``, a new copy of the file migrated to ``revision``."""

        shutil.copyfile(self.file(revision), path)
        return sqlite_engine(path)
