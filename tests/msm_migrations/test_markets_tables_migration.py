"""Revision 0001 creates Markets' tables exactly as the models declare them, on each dialect."""

from __future__ import annotations

from alembic import command
from sqlalchemy import inspect

from msm.base import MARKETS_NAMESPACE
from msm_migrations import migration
from msm_migrations.registry import metatable_provider_models
from tests.support.migrations import _config, sqlite_engine

TABLES = {model.__table__.name for model in metatable_provider_models()}


def _tables(connection) -> set[str]:
    return set(inspect(connection).get_table_names(schema=MARKETS_NAMESPACE))


def _check_and_downgrade(engine) -> None:
    with engine.connect() as connection:
        config = _config(connection)
        assert _tables(connection) == {*TABLES, migration.version_table}
        # Autogenerate finds nothing to add: the revision and the models are the same schema.
        command.check(config)

        command.downgrade(config, "base")
        connection.commit()
        assert _tables(connection) <= {migration.version_table}


def test_the_revision_matches_the_models_on_sqlite(tmp_path) -> None:
    engine = sqlite_engine(tmp_path / "markets.sqlite")
    with engine.connect() as connection:
        command.upgrade(_config(connection), "head")
        connection.commit()

    _check_and_downgrade(engine)
    engine.dispose()


def test_the_revision_matches_the_models_on_postgresql(postgresql_markets) -> None:
    engine, _context, _operations = postgresql_markets

    _check_and_downgrade(engine)
