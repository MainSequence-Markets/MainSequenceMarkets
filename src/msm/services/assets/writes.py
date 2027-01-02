"""Register assets, each with its details and trading calendar or not at all (ADR 0057).

Everything a payload names is looked up before anything is written: its calendar, and the
rows its details reference. An item that names something missing is refused there, which
costs no write. The others go to the database in one transaction for as many as it holds.
When the database refuses a transaction for a row's own values, the transaction is sent
again in halves until the refused item is alone, so the others are written and only a
refusal costs more operations.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from msm.repositories import MarketsRepositoryContext
from msm.repositories.asset_writes import (
    AssetKind,
    AssetWrite,
    refusal_reason,
    run_asset_writes,
    transaction_batches,
)
from msm.repositories.base import resolve_markets_sql_target
from msm.repositories.complete_reads import IN_FILTER_VALUES
from msm.repositories.crud import existing_model_uids
from msm.services.asset_calendars import (
    calendar_name,
    calendar_not_found,
    find_calendars,
)

_CALENDAR_FIELDS = ("calendar_uid", "calendar_identifier")


@dataclass(frozen=True)
class AssetWriteResult:
    """The row of each asset written, and why each other one was refused, by identifier."""

    rows: dict[str, dict[str, Any]] = field(default_factory=dict)
    refused: dict[str, Exception] = field(default_factory=dict)

    def failed(self) -> list[dict[str, str]]:
        """The refused items with their reason, for a bulk answer."""

        return [
            {
                "unique_identifier": identifier,
                "detail": refusal_reason(error) or str(error),
            }
            for identifier, error in self.refused.items()
        ]


def write_assets(
    context: MarketsRepositoryContext,
    payloads: Sequence[Mapping[str, Any]],
    *,
    kind: AssetKind | None = None,
    create: bool = False,
) -> AssetWriteResult:
    """Write one asset for each payload; the last payload of an identifier is kept.

    A payload holds the asset's own columns or, with ``kind``, its details, and may name
    its calendar. Both answers keep the order of the payloads. ``create`` refuses an asset
    that exists. An error that is no item's refusal is raised, and so is a transaction
    without an answer: the transactions before it stay written, and the same call again
    writes the others.
    """

    wanted = {str(payload["unique_identifier"]): payload for payload in payloads}
    if not wanted:
        return AssetWriteResult()
    names: dict[str, uuid.UUID | str | None] = {}
    reasons: dict[str, list[str]] = {identifier: [] for identifier in wanted}
    for identifier, payload in wanted.items():
        try:
            names[identifier] = calendar_name(payload)
        except ValueError:
            reasons[identifier].append(f"Calendar {payload['calendar_uid']} was not found.")
    calendars = find_calendars(context, [name for name in names.values() if name is not None])
    references = _existing_references(context, wanted.values(), kind=kind)

    rows: dict[str, dict[str, Any]] = {}
    refused: dict[str, Exception] = {}
    writes: list[AssetWrite] = []
    for identifier, payload in wanted.items():
        name = names.get(identifier)
        if name is not None and name not in calendars:
            reasons[identifier].append(calendar_not_found([name]))
        for column, model in (kind.references if kind else {}).items():
            if _canonical_uid(payload[column]) not in references[model]:
                reasons[identifier].append(
                    f"{kind.name} {column}={payload[column]} does not reference an existing row."
                )
        if reasons[identifier]:
            refused[identifier] = LookupError(" ".join(reasons[identifier]))
        else:
            writes.append(_asset_write(payload, kind=kind, calendar_uid=calendars.get(name)))

    if writes:
        data_source_uid, dialect = resolve_markets_sql_target(context)

        def send(batch: Sequence[AssetWrite]) -> dict[str, dict[str, Any]]:
            return run_asset_writes(
                context,
                batch,
                kind=kind,
                create=create,
                data_source_uid=data_source_uid,
                dialect=dialect,
            )

        for batch in transaction_batches(writes, kind=kind):
            _write_batch(batch, send=send, rows=rows, refused=refused)
    return AssetWriteResult(
        rows={name: rows[name] for name in wanted if name in rows},
        refused={name: refused[name] for name in wanted if name in refused},
    )


def write_asset(
    context: MarketsRepositoryContext,
    payload: Mapping[str, Any],
    *,
    kind: AssetKind | None = None,
    create: bool = False,
) -> dict[str, Any]:
    """Write one asset and return its row; a refusal is raised and nothing is written."""

    result = write_assets(context, [payload], kind=kind, create=create)
    for error in result.refused.values():
        raise error
    (row,) = result.rows.values()
    return row


def _write_batch(
    batch: Sequence[AssetWrite],
    *,
    send: Callable[[Sequence[AssetWrite]], dict[str, dict[str, Any]]],
    rows: dict[str, dict[str, Any]],
    refused: dict[str, Exception],
) -> None:
    """Write ``batch``, in halves when the database refuses it, down to the refused item."""

    try:
        rows.update(send(batch))
    except Exception as error:
        if refusal_reason(error) is None:
            raise
        if len(batch) == 1:
            refused[batch[0].unique_identifier] = error
            return
        middle = len(batch) // 2
        for half in (batch[:middle], batch[middle:]):
            _write_batch(half, send=send, rows=rows, refused=refused)


def _asset_write(
    payload: Mapping[str, Any], *, kind: AssetKind | None, calendar_uid: uuid.UUID | None
) -> AssetWrite:
    values = {name: value for name, value in payload.items() if name not in _CALENDAR_FIELDS}
    if kind is None:
        return AssetWrite(asset=values, calendar_uid=calendar_uid)
    asset = {
        "unique_identifier": values.pop("unique_identifier"),
        "asset_type": kind.asset_type.asset_type,
    }
    return AssetWrite(asset=asset, details=values, calendar_uid=calendar_uid)


def _canonical_uid(value: Any) -> str | None:
    """``value`` as a uid is stored, or ``None`` for a text that is no uid."""

    try:
        return str(uuid.UUID(str(value)))
    except ValueError:
        return None


def _existing_references(
    context: MarketsRepositoryContext,
    payloads: Iterable[Mapping[str, Any]],
    *,
    kind: AssetKind | None,
) -> dict[Any, set[str]]:
    """The uids the payloads reference that exist, by table; one read for each table."""

    wanted: dict[Any, dict[str, None]] = defaultdict(dict)
    for payload in payloads if kind else ():
        for column, model in kind.references.items():
            uid = _canonical_uid(payload[column])
            if uid is not None:
                wanted[model][uid] = None
    existing: dict[Any, set[str]] = defaultdict(set)
    for model, named in wanted.items():
        uids = list(named)
        for start in range(0, len(uids), IN_FILTER_VALUES):
            existing[model] |= existing_model_uids(
                context, model=model, uids=uids[start : start + IN_FILTER_VALUES]
            )
    return existing


__all__ = ["AssetWriteResult", "write_asset", "write_assets"]
