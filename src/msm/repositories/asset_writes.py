"""Write assets with their details and calendar links in one transaction (ADR 0057).

One transaction holds many assets. Its statements are the same on PostgreSQL and SQLite:

1. the kind's asset type, when the assets are of a kind with details;
2. the assets, by ``unique_identifier``;
3. their details and their calendar links, each naming its asset's uid by a lookup in the
   same transaction, so nothing is read first;
4. a select that answers the assets with their details.

Each upsert updates only the rows that differ. Any failure rolls the transaction back, so
an asset is stored with its details and link, or as it was.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select

from mainsequence.client.exceptions import BadRequestError
from metatables import MetaTableCompiledSQLDialect
from msm.base import MarketsBase
from msm.constants import AssetTypeDefinition
from msm.models import AssetCalendarTable, AssetTable, AssetTypeTable
from msm.repositories.base import (
    MarketsRepositoryContext,
    compile_markets_statements,
    execute_markets_write,
    with_max_rows,
)
from msm.repositories.complete_reads import IncompleteReadError
from msm.repositories.crud import (
    MAX_STATEMENT_ROW_BYTES,
    _result_rows,
    bulk_upsert_statement,
    insert_statement,
)

ROWS_PER_TRANSACTION = 3_000
"""Assets one transaction writes at most."""

VALUES_PER_STATEMENT = 15_000
"""Values one statement binds at most.

With ``ROWS_PER_TRANSACTION`` it keeps every statement inside the 1,000,000 characters of
SQL text MetaTables accepts and the 32,766 values SQLite binds.
"""

_COLUMN_BYTES = 46
"""Bytes a column adds to a row on the wire besides its name and value."""

_REFUSAL = re.compile(
    r"violates [\w-]+( key)? constraint|constraint failed|too long for type|out of range"
    r"|field overflow|cannot contain NUL|unsupported Unicode escape",
    re.IGNORECASE,
)
"""What PostgreSQL and SQLite say when they refuse a row's own values.

MetaTables answers with the database's text and no error code.
"""


class UnwritableValueError(ValueError):
    """A value no statement can bind, such as a timestamp without a UTC offset on SQLite."""


@dataclass(frozen=True)
class AssetKind:
    """A kind of asset whose details have their own table, such as a future."""

    name: str
    asset_type: AssetTypeDefinition
    details: type[MarketsBase]
    references: Mapping[str, type[MarketsBase]]
    """The details' fields that name the uid of another row, with that row's table."""


@dataclass(frozen=True)
class AssetWrite:
    """One asset to write. ``asset`` and ``details`` hold the columns its payload names."""

    asset: Mapping[str, Any]
    details: Mapping[str, Any] = field(default_factory=dict)
    calendar_uid: uuid.UUID | None = None

    @property
    def unique_identifier(self) -> str:
        return str(self.asset["unique_identifier"])


def asset_write_statements(
    writes: Sequence[AssetWrite],
    *,
    kind: AssetKind | None,
    create: bool,
    dialect: MetaTableCompiledSQLDialect,
) -> list[Any]:
    """The ordered statements that write ``writes`` and answer one row for each."""

    # Always in this order, so two calls that write the same assets do not deadlock.
    ordered = sorted(writes, key=lambda write: write.unique_identifier)

    def upsert(model: type[MarketsBase], values: list[Mapping[str, Any]], key: str) -> Any:
        return bulk_upsert_statement(model, values, (key,), dialect=dialect)

    statements: list[Any] = []
    if kind is not None:
        statements.append(upsert(AssetTypeTable, [kind.asset_type.as_payload()], "asset_type"))
    if create:
        statements.extend(insert_statement(AssetTable, write.asset) for write in ordered)
    else:
        # A payload that leaves the asset type out keeps the stored one.
        typed = [write.asset for write in ordered if "asset_type" in write.asset]
        untyped = [write.asset for write in ordered if "asset_type" not in write.asset]
        statements.extend(
            upsert(AssetTable, values, "unique_identifier") for values in (typed, untyped) if values
        )
    if kind is not None:
        details = [{"asset_uid": _asset_uid(write), **write.details} for write in ordered]
        statements.append(upsert(kind.details, details, "asset_uid"))
    links = [
        {"asset_uid": _asset_uid(write), "calendar_uid": write.calendar_uid}
        for write in ordered
        if write.calendar_uid is not None
    ]
    if links:
        statements.append(upsert(AssetCalendarTable, links, "asset_uid"))
    statements.append(_answer([write.unique_identifier for write in ordered], kind=kind))
    return statements


def run_asset_writes(
    context: MarketsRepositoryContext,
    writes: Sequence[AssetWrite],
    *,
    kind: AssetKind | None,
    create: bool,
    data_source_uid: str,
    dialect: MetaTableCompiledSQLDialect,
) -> dict[str, dict[str, Any]]:
    """Write ``writes`` in one transaction; the row of each asset, by ``unique_identifier``."""

    try:
        operation = compile_markets_statements(
            asset_write_statements(writes, kind=kind, create=create, dialect=dialect),
            context=with_max_rows(context, len(writes)),
            operation="upsert",
            data_source_uid=data_source_uid,
            dialect=dialect,
        )
    except ValueError as error:
        raise UnwritableValueError(str(error)) from error
    rows = {
        str(row["unique_identifier"]): row
        for row in _result_rows(execute_markets_write(operation, context=context))
    }
    if len(rows) != len(writes):
        raise IncompleteReadError(
            f"The {len(writes)} assets of the call are stored, but MetaTables answered "
            f"{len(rows)} of them: the others do not fit one answer. Read them again.",
            written=True,
        )
    return rows


def transaction_batches(
    writes: Sequence[AssetWrite], *, kind: AssetKind | None
) -> Iterator[Sequence[AssetWrite]]:
    """``writes`` in the order given, in the parts one transaction can hold."""

    table = AssetTable if kind is None else kind.details
    columns = table.__table__.c
    names = sum(len(column.name) + _COLUMN_BYTES for column in columns)
    size = max(1, min(ROWS_PER_TRANSACTION, VALUES_PER_STATEMENT // len(columns)))
    batch: list[AssetWrite] = []
    batch_bytes = 0
    for write in writes:
        values = (*write.asset.values(), *write.details.values())
        row_bytes = names + sum(len(str(value)) for value in values)
        if batch and (len(batch) == size or batch_bytes + row_bytes > MAX_STATEMENT_ROW_BYTES):
            yield batch
            batch, batch_bytes = [], 0
        batch.append(write)
        batch_bytes += row_bytes
    if batch:
        yield batch


def refusal_reason(error: Exception) -> str | None:
    """Why the values of a row were refused, when ``error`` is such a refusal.

    ``None`` for every other error, which says nothing about one item: a missing table, a
    lost permission, a lock, or a call without an answer.
    """

    if isinstance(error, UnwritableValueError):
        return str(error)
    if not isinstance(error, BadRequestError) or not isinstance(error.payload, Mapping):
        return None
    detail = error.payload.get("detail")
    if not isinstance(detail, Mapping) or detail.get("code") != "compiled_sql_database_error":
        return None
    reason = str(detail.get("detail") or "").strip()
    return reason if _REFUSAL.search(reason) else None


def _asset_uid(write: AssetWrite) -> Any:
    return (
        select(AssetTable.uid)
        .where(AssetTable.unique_identifier == write.unique_identifier)
        .scalar_subquery()
    )


def _answer(identifiers: Sequence[str], *, kind: AssetKind | None) -> Any:
    statement = select(*AssetTable.__table__.c)
    if kind is not None:
        statement = select(
            AssetTable.unique_identifier, AssetTable.asset_type, *kind.details.__table__.c
        ).join(kind.details, kind.details.asset_uid == AssetTable.uid)
    return statement.where(AssetTable.unique_identifier.in_(identifiers))


__all__ = [
    "ROWS_PER_TRANSACTION",
    "VALUES_PER_STATEMENT",
    "AssetKind",
    "AssetWrite",
    "UnwritableValueError",
    "asset_write_statements",
    "refusal_reason",
    "run_asset_writes",
    "transaction_batches",
]
