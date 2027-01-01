"""Revision 0041: a holdings set records that the account closed everything (issue 185).

The upgrade adds ``is_flat`` to ``ms_markets__accountholdingsset`` in place, false on every
stored set. Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to a disposable ``markets_*``
database on localhost to run the PostgreSQL cases; they are skipped otherwise.
"""

from __future__ import annotations

import datetime as dt
import importlib
import os
import uuid

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from msm.base import MarketsBase
from msm_migrations.registry import metatable_provider_models
from tests.support.migrations import _config
from tests.support.postgresql_databases import worker_database

REVISION = importlib.import_module(
    "msm_migrations.versions.mainsequence_markets.0041_holdings_set_records_a_close"
)
URL_VARIABLE = "MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL"
SETS = REVISION.TABLE
TABLES = MarketsBase.metadata.tables


@pytest.fixture(params=["sqlite", "postgresql"])
def at_0040(request, tmp_path, sqlite_revisions):
    """An engine on a database at revision 0040, on SQLite or on PostgreSQL."""

    if request.param == "sqlite":
        engine = sqlite_revisions.engine(tmp_path / "at-0040.sqlite", "0040")
    else:
        url = os.environ.get(URL_VARIABLE)
        if not url:
            pytest.skip(f"Set {URL_VARIABLE} to a disposable PostgreSQL database")
        parsed = make_url(url)
        if parsed.host not in {"localhost", "127.0.0.1"} or not (parsed.database or "").startswith(
            "markets_"
        ):
            pytest.fail("These tests accept only a disposable markets_* database on localhost")
        parsed = worker_database(parsed)
        engine = sa.create_engine(parsed.set(drivername="postgresql+psycopg"), poolclass=NullPool)
        with engine.connect() as connection:
            connection.exec_driver_sql("DROP SCHEMA public CASCADE")
            connection.exec_driver_sql("CREATE SCHEMA public")
            connection.commit()
            command.upgrade(_config(connection), "0040")
            connection.commit()
    yield engine
    engine.dispose()


def _write_set(connection, account: uuid.UUID, day: int) -> uuid.UUID:
    """Insert a set as a release without ``is_flat`` does."""

    sets = sa.table(
        SETS,
        sa.column("uid", sa.Uuid()),
        sa.column("account_uid", sa.Uuid()),
        sa.column("time_index", sa.DateTime(timezone=True)),
    )
    uid = uuid.uuid4()
    connection.execute(
        sets.insert(),
        [
            {
                "uid": uid,
                "account_uid": account,
                "time_index": dt.datetime(2026, 11, day, tzinfo=dt.UTC),
            }
        ],
    )
    return uid


def _schema(connection) -> tuple:
    inspector = sa.inspect(connection)
    return (
        [column["name"] for column in inspector.get_columns(SETS)],
        sorted(index["name"] for index in inspector.get_indexes(SETS)),
        sorted(
            (key["name"], key["options"].get("ondelete"))
            for key in inspector.get_foreign_keys(SETS)
        ),
    )


def _names_the_sets(difference) -> bool:
    item = difference[0] if isinstance(difference, list) else difference
    return any(
        value == SETS
        or getattr(value, "name", None) == SETS
        or getattr(getattr(value, "table", None), "name", None) == SETS
        for value in item[1:]
    )


def test_0041_calls_no_stored_set_flat_and_lets_a_writer_omit_the_column(at_0040) -> None:
    metatable_provider_models()
    with at_0040.connect() as connection:
        account = uuid.uuid4()
        connection.execute(
            TABLES["ms_markets__account"].insert(),
            [
                {
                    "uid": account,
                    "unique_identifier": "a",
                    "account_name": "A",
                    "is_paper": True,
                    "account_is_active": True,
                }
            ],
        )
        stored = _write_set(connection, account, 10)
        connection.commit()
        before = _schema(connection)

        command.upgrade(_config(connection), "0041")
        connection.commit()
        later = _write_set(connection, account, 11)
        connection.commit()

        sets = TABLES[SETS]
        assert dict(connection.execute(sa.select(sets.c.uid, sets.c.is_flat)).all()) == {
            stored: False,
            later: False,
        }
        assert not [
            difference
            for difference in compare_metadata(
                MigrationContext.configure(
                    connection, opts={"compare_type": True, "compare_server_default": True}
                ),
                MarketsBase.metadata,
            )
            if _names_the_sets(difference)
        ]

        command.downgrade(_config(connection), "0040")
        connection.commit()
        assert _schema(connection) == before
        assert connection.exec_driver_sql(f"SELECT count(*) FROM {SETS}").scalar_one() == 2


def test_0041_changes_the_table_in_place_on_sqlite(tmp_path, sqlite_revisions) -> None:
    """A rebuilt table would be created last, which changes the order of SQLite's key
    actions on an account delete (revision 0035)."""

    def entry(connection) -> tuple:
        return tuple(
            connection.exec_driver_sql(
                f"SELECT rowid, rootpage FROM sqlite_master WHERE name = '{SETS}'"
            ).one()
        )

    with sqlite_revisions.engine(tmp_path / "in-place.sqlite", "0040").connect() as connection:
        before = entry(connection)
        command.upgrade(_config(connection), "0041")
        connection.commit()
        assert entry(connection) == before
        command.downgrade(_config(connection), "0040")
        connection.commit()
        assert entry(connection) == before
