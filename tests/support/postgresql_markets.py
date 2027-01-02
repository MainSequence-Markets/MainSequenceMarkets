"""Markets on a disposable PostgreSQL database, the hosted dialect.

The `postgresql_markets` fixture (`tests/conftest.py`) needs
``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL``, an empty, disposable ``markets_*``
database on localhost; tests that use it are skipped otherwise. For each test it migrates
the database to head and sends every compiled statement the way MetaTables' PostgreSQL
backend does: values bound by its ``parameters_for``, each statement executed with
``prepare=True``, a statement list in one transaction with its row guards, and the rows
answered in their wire form, at most the operation's ``max_rows`` of them. Portfolio
dataset rows and plans are in `tests/support/postgresql_portfolios.py`.
"""

from __future__ import annotations

import datetime as dt
import os
import time
import uuid

import pytest
import sqlalchemy as sa
from alembic import command
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import make_url

from metatables import (
    MetaTable,
    MetaTableCompiledSQLOperation,
    MetaTableCompiledSQLTransaction,
    MetaTableTransactionGuardError,
    RuntimeContext,
)
from msm.repositories.base import MarketsRepositoryContext
from msm.base import MARKETS_NAMESPACE
from msm.models import AssetTypeTable, IndexTypeTable
from tests.support.markets_runtime import use_runtime_context
from tests.support.migrations import _config
from tests.support.postgresql_databases import worker_database

URL_VARIABLE = "MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL"
WHEN = dt.datetime(2026, 11, 10, 15, 30, tzinfo=dt.UTC)
"""The time `_insert` gives a required time column the test leaves out."""


def postgresql_markets(monkeypatch):
    """Yield the engine, a repository context and the list of MetaTables requests.

    The `postgresql_markets` fixture in `tests/conftest.py` runs this.
    """

    url = os.environ.get(URL_VARIABLE)
    if not url:
        pytest.skip(f"Set {URL_VARIABLE} to a disposable PostgreSQL database")
    parsed = make_url(url)
    if parsed.host not in {"localhost", "127.0.0.1"} or not (parsed.database or "").startswith("markets_"):
        pytest.fail("These tests accept only a disposable markets_* database on localhost")
    parsed = worker_database(parsed)

    import psycopg
    from metatables.api.backend.backends.restricted_sql import json_value, parameters_for

    engine = sa.create_engine(parsed.set(drivername="postgresql+psycopg"))
    with engine.connect() as connection:
        for schema in (MARKETS_NAMESPACE, "public"):
            connection.exec_driver_sql(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
            connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
        connection.commit()
        command.upgrade(_config(connection), "head")
        connection.commit()

    runtime = RuntimeContext(
        git_source=None,
        dialect="postgresql",
        paramstyle="pyformat",
        data_source={"uid": "00000000-0000-0000-0000-000000000063"},
        default_schema="public",
    )
    use_runtime_context(runtime)
    dsn = parsed.set(drivername="postgresql").render_as_string(hide_password=False)
    operations: list[str] = []

    def run(statements, *, guarded):
        with psycopg.connect(dsn) as connection, connection.cursor() as cursor:
            rows, names = [], []
            for index, statement in enumerate(statements):
                values = parameters_for(statement.parameters, statement.parameter_types, "postgresql")
                cursor.execute(statement.sql, values or None, prepare=True)
                rows = cursor.fetchall() if cursor.description else []
                names = [column.name for column in cursor.description or ()]
                expected = getattr(statement, "expect_rows", None) if guarded else None
                count = len(rows) if cursor.description else max(cursor.rowcount, 0)
                if expected is not None and (
                    count < 1 if expected == "at_least_one" else count != expected
                ):
                    connection.rollback()
                    raise MetaTableTransactionGuardError(
                        "guard", statement_index=index, label=statement.label,
                        expect_rows=expected, row_count=count,
                    )
            return {"ok": True, "rows": [json_value(dict(zip(names, row))) for row in rows]}

    def execute_operation(cls, operation, *, timeout=None):
        operations.append("read" if operation.operation == "select" else operation.operation)
        wire = MetaTableCompiledSQLOperation.model_validate_json(operation.model_dump_json())
        assert wire.limits.max_rows <= 10_000, "MetaTables refuses to answer more rows"
        answer = run([wire.statement], guarded=False)
        return {**answer, "rows": answer["rows"][: wire.limits.max_rows]}

    def execute_transaction(cls, transaction, *, timeout=None):
        operations.append("transaction")
        wire = MetaTableCompiledSQLTransaction.model_validate_json(transaction.model_dump_json())
        return run(wire.statements, guarded=True)

    monkeypatch.setattr(MetaTable, "execute_operation", classmethod(execute_operation))
    monkeypatch.setattr(MetaTable, "execute_transaction", classmethod(execute_transaction))
    yield engine, MarketsRepositoryContext(), operations
    engine.dispose()


def left_open(connection):
    """``MetaTable.execute_transaction`` on ``connection``, without the commit.

    Patched in for one write, it holds that write open while a test starts another.
    """

    from metatables.api.backend.backends.restricted_sql import json_value, parameters_for

    def execute_transaction(cls, transaction, *, timeout=None):
        for statement in transaction.statements:
            values = parameters_for(statement.parameters, statement.parameter_types, "postgresql")
            result = connection.exec_driver_sql(statement.sql, values or None)
            rows = result.mappings().all() if result.returns_rows else []
        return {"ok": True, "rows": [json_value(dict(row)) for row in rows]}

    return classmethod(execute_transaction)


def wait_until_blocked(engine, write) -> None:
    """Return once the future ``write`` waits for a lock in this database."""

    waiting = (
        "SELECT 1 FROM pg_locks WHERE NOT granted AND pid IN "
        "(SELECT pid FROM pg_stat_activity WHERE datname = current_database())"
    )
    for _attempt in range(200):
        if write.done() or _scalar_rows(engine, waiting):
            break
        time.sleep(0.05)
    assert not write.done(), "The write did not wait for the one before it"


def _scalar_rows(engine, sql):
    with engine.connect() as connection:
        return [tuple(row) for row in connection.exec_driver_sql(sql)]


def _insert(engine, table_name: str, **values) -> dict:
    """Insert one row, filling required columns the test does not care about."""

    table = sa.Table(table_name, sa.MetaData(), schema=MARKETS_NAMESPACE, autoload_with=engine)
    row = dict(values)
    for column in table.columns:
        if column.name in row or column.nullable or column.server_default is not None:
            continue
        kind = column.type
        if isinstance(kind, sa.Uuid):
            row[column.name] = uuid.uuid4()
        elif isinstance(kind, sa.Boolean):
            row[column.name] = True
        elif isinstance(kind, sa.DateTime):
            row[column.name] = WHEN
        elif isinstance(kind, sa.Date):
            row[column.name] = WHEN.date()
        elif isinstance(kind, sa.Integer):
            row[column.name] = 1
        elif isinstance(kind, (sa.Float, sa.Numeric)):
            row[column.name] = 1.0
        elif isinstance(kind, sa.JSON):
            row[column.name] = {}
        else:
            length = getattr(kind, "length", None) or 255
            row[column.name] = f"{uuid.uuid4().hex[:8]}-{column.name}"[:length]
    with engine.begin() as connection:
        for column, type_table in (("asset_type", AssetTypeTable), ("index_type", IndexTypeTable)):
            if type_table.__tablename__ != table_name and row.get(column):
                # A type is registered before the row that has it.
                connection.execute(
                    pg_insert(type_table.__table__)
                    .values({"uid": uuid.uuid4(), column: row[column], "display_name": row[column]})
                    .on_conflict_do_nothing()
                )
        connection.execute(table.insert(), row)
    return row
