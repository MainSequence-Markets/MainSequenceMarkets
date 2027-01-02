"""A statement the database refuses, raised as the MetaTables client raises it.

The MetaTables API answers a database error with HTTP 400 and the database's own text,
and the client raises ``BadRequestError``. The `sqlite_markets` and `postgresql_markets`
harnesses run the statements without HTTP and raise the error below it.
"""

from __future__ import annotations

import json

import psycopg
import requests
from mainsequence.client.exceptions import raise_for_response

from metatables import MetaTable


def refusals_as_the_client_raises_them(monkeypatch) -> None:
    """Every later operation and transaction raises ``BadRequestError`` for a database error."""

    from metatables.api.backend.backends.contracts import SQLExecutionError

    def translated(run):
        def execute(cls, request, *, timeout=None):
            try:
                return run(request, timeout=timeout)
            except SQLExecutionError as error:
                detail = {"code": error.code, "detail": error.detail, **error.extra}
            except psycopg.Error as error:
                detail = {
                    "code": "compiled_sql_database_error",
                    "detail": str(error),
                    "statement_index": 0,
                    "label": None,
                }
            response = requests.Response()
            response.status_code = 400
            response._content = json.dumps({"detail": detail}).encode()
            raise_for_response(response)

        return classmethod(execute)

    for name in ("execute_operation", "execute_transaction"):
        monkeypatch.setattr(MetaTable, name, translated(getattr(MetaTable, name)))


__all__ = ["refusals_as_the_client_raises_them"]
