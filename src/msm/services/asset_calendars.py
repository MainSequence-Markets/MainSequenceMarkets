"""Link assets to their trading calendars in bulk (ADR 0057).

An asset's trading calendar is its ``AssetCalendar`` row (ADR 0056). These
services link many assets in one transaction, naming assets by
``unique_identifier`` and the calendar by uid or ``unique_identifier``.
"""

from __future__ import annotations

import uuid
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from msm.api.base import operation_result_rows
from msm.repositories import MarketsRepositoryContext
from msm.repositories.asset_calendars import (
    link_assets,
    read_asset_link_state,
    read_named_calendars,
    read_unlinked_assets,
)

_CALENDAR_READ_SIZE = 500


def calendar_name(payload: Mapping[str, Any]) -> uuid.UUID | str | None:
    """How a registration payload names its asset's trading calendar.

    The uid for ``calendar_uid``, the text for ``calendar_identifier``, ``None`` when the
    payload names no calendar.
    """

    if payload.get("calendar_uid") not in (None, ""):
        return uuid.UUID(str(payload["calendar_uid"]))
    if payload.get("calendar_identifier") not in (None, ""):
        return str(payload["calendar_identifier"]).strip()
    return None


def calendar_not_found(names: Sequence[uuid.UUID | str]) -> str:
    """Says that the calendars ``names`` do not exist."""

    listed = ", ".join(repr(name) if isinstance(name, str) else str(name) for name in names)
    return (
        f"Calendar {listed} was not found."
        if len(names) == 1
        else f"Calendars {listed} were not found."
    )


def find_calendars(
    context: MarketsRepositoryContext,
    names: Iterable[uuid.UUID | str],
) -> dict[uuid.UUID | str, uuid.UUID]:
    """The uid of each stored calendar among ``names``, by the name it was given.

    A ``uuid.UUID`` names a calendar by uid and a text by ``unique_identifier``. One read
    for every 500 names; a name that is missing from the answer names no calendar.
    """

    wanted = list(dict.fromkeys(names))
    found: dict[uuid.UUID | str, uuid.UUID] = {}
    for index in range(0, len(wanted), _CALENDAR_READ_SIZE):
        chunk = wanted[index : index + _CALENDAR_READ_SIZE]
        asked = set(chunk)
        for row in read_named_calendars(
            context,
            uids=[name for name in chunk if isinstance(name, uuid.UUID)],
            identifiers=[name for name in chunk if isinstance(name, str)],
        ):
            uid = uuid.UUID(str(row["uid"]))
            found.update(
                {name: uid for name in (uid, str(row["unique_identifier"])) if name in asked}
            )
    return found


def resolve_calendar_uid(
    context: MarketsRepositoryContext,
    *,
    calendar_uid: uuid.UUID | str | None = None,
    calendar_identifier: str | None = None,
) -> uuid.UUID:
    """The uid of one stored calendar, named by uid or by ``unique_identifier``.

    Exactly one of the two names is given. Raises ``LookupError`` when the
    calendar does not exist.
    """

    if (calendar_uid in (None, "")) == (calendar_identifier in (None, "")):
        raise ValueError("Name the calendar with calendar_uid or calendar_identifier, not both.")
    name = calendar_name({"calendar_uid": calendar_uid, "calendar_identifier": calendar_identifier})
    found = find_calendars(context, [name])
    if name not in found:
        raise LookupError(calendar_not_found([name]))
    return found[name]


def resolve_calendar_identifiers(
    context: MarketsRepositoryContext,
    calendar_identifiers: Iterable[str],
) -> dict[str, uuid.UUID]:
    """The uid of each named stored calendar, by ``unique_identifier``.

    Raises ``LookupError`` naming every calendar that does not exist, so a write
    that names an unknown calendar writes nothing.
    """

    names = list(dict.fromkeys(str(name).strip() for name in calendar_identifiers))
    if any(not name for name in names):
        raise ValueError("calendar_identifier cannot be empty.")
    found = find_calendars(context, names)
    missing = [name for name in names if name not in found]
    if missing:
        raise LookupError(calendar_not_found(missing))
    return {name: found[name] for name in names}


def link_assets_to_calendar(
    context: MarketsRepositoryContext,
    *,
    asset_identifiers: Sequence[str],
    calendar_uid: uuid.UUID | str | None = None,
    calendar_identifier: str | None = None,
    relink: bool = True,
) -> dict[str, Any]:
    """Link the named assets to one stored calendar, in one transaction.

    Returns the calendar's uid and what happened to each identifier:

    - ``linked``: the asset had no trading calendar and now has this one;
    - ``moved``: the asset was on another calendar and is now on this one;
    - ``unchanged``: the asset was already on this calendar;
    - ``kept``: the asset is on another calendar and ``relink`` is false;
    - ``unknown``: no asset has that identifier. Nothing is written for it.

    The links are read first and written after, so the lists describe the state
    the call found.
    """

    names = list(dict.fromkeys(str(identifier).strip() for identifier in asset_identifiers))
    if not names or any(not name for name in names):
        raise ValueError("asset_identifiers names at least one asset, and none is empty.")
    calendar = resolve_calendar_uid(
        context, calendar_uid=calendar_uid, calendar_identifier=calendar_identifier
    )
    state = read_asset_link_state(context, asset_identifiers=names)

    outcome: dict[str, list[str]] = defaultdict(list)
    for name in names:
        row = state.get(name)
        if row is None:
            outcome["unknown"].append(name)
        elif row.get("calendar_uid") in (None, ""):
            outcome["linked"].append(name)
        elif uuid.UUID(str(row["calendar_uid"])) == calendar:
            outcome["unchanged"].append(name)
        else:
            outcome["moved" if relink else "kept"].append(name)

    to_write = [*outcome["linked"], *outcome["moved"]]
    if to_write:
        link_assets(context, links={calendar: to_write}, relink=relink)
    return {
        "calendar_uid": calendar,
        **{key: outcome[key] for key in ("linked", "moved", "unchanged", "kept", "unknown")},
    }


def list_unlinked_assets(
    context: MarketsRepositoryContext,
    *,
    asset_type: str | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Assets that have no trading calendar, by ``unique_identifier``."""

    return operation_result_rows(
        read_unlinked_assets(context, asset_type=asset_type, limit=limit, offset=offset)
    )


__all__ = [
    "calendar_name",
    "calendar_not_found",
    "find_calendars",
    "link_assets_to_calendar",
    "list_unlinked_assets",
    "resolve_calendar_identifiers",
    "resolve_calendar_uid",
]
