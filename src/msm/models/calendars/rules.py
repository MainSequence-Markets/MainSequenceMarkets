from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import Boolean, Date, ForeignKey, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .core import CalendarTable


class CalendarSessionRuleTable(MarketsMetaTableMixin, MarketsBase):
    """The regular week of one session of a calendar, from a date on (ADR 0055)."""

    __tablename__ = "calendar_session_rule"
    __metatable_description__ = (
        "One row per trading session of a calendar and date its hours took effect. The regular "
        "week of a market: the weekdays it opens, and its opening and closing times."
    )
    __metatable_concept_name__ = "Regular Trading Hours"
    __metatable_labels__ = ["calendars", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": "On which weekdays and at what local times is each market open?",
            "description": (
                "The hours of the main session that apply today. The weekdays are seven "
                "characters, Monday first, where 1 means open."
            ),
            "sql": (
                "SELECT c.unique_identifier, c.timezone,\n"
                "  substr(r.weekdays, 1, 1) = '1' AS monday,\n"
                "  substr(r.weekdays, 2, 1) = '1' AS tuesday,\n"
                "  substr(r.weekdays, 3, 1) = '1' AS wednesday,\n"
                "  substr(r.weekdays, 4, 1) = '1' AS thursday,\n"
                "  substr(r.weekdays, 5, 1) = '1' AS friday,\n"
                "  substr(r.weekdays, 6, 1) = '1' AS saturday,\n"
                "  substr(r.weekdays, 7, 1) = '1' AS sunday,\n"
                "  r.opens_at_local, r.closes_at_local\n"
                "FROM mainsequence_markets.calendar_session_rule AS r\n"
                "JOIN mainsequence_markets.calendar AS c ON c.uid = r.calendar_uid\n"
                "WHERE r.is_primary\n"
                "  AND r.effective_from <= (now() AT TIME ZONE c.timezone)::date\n"
                "  AND (r.effective_to IS NULL OR r.effective_to >= (now() AT TIME ZONE c.timezone)::date)\n"
                "ORDER BY c.unique_identifier"
            ),
        },
    ]
    __table_args__ = (Index(None, "calendar_uid", "session_label", "effective_from", unique=True),)

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the session rule.",
        },
    )
    calendar_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CalendarTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Calendar UID",
            "description": "Calendar whose regular hours these are.",
        },
    )
    session_label: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="regular",
        info={
            "label": "Session label",
            "description": "Name of the session, such as regular, pre_market or fixing_window.",
        },
    )
    effective_from: Mapped[dt.date] = mapped_column(
        Date,
        nullable=False,
        info={
            "label": "Effective from",
            "description": "First local date these hours apply to.",
        },
    )
    effective_to: Mapped[dt.date | None] = mapped_column(
        Date,
        nullable=True,
        info={
            "label": "Effective to",
            "description": "Last local date these hours apply to; null while they are current.",
        },
    )
    weekdays: Mapped[str] = mapped_column(
        String(7),
        nullable=False,
        info={
            "label": "Weekdays",
            "description": (
                "Seven characters, Monday first: 1 where the session takes place, 0 where it does "
                "not."
            ),
        },
    )
    opens_at_local: Mapped[str | None] = mapped_column(
        String(8),
        nullable=True,
        info={
            "label": "Opens at (local)",
            "description": (
                "Opening time, HH:MM:SS in the calendar's timezone; null when the calendar has "
                "dates only."
            ),
        },
    )
    closes_at_local: Mapped[str | None] = mapped_column(
        String(8),
        nullable=True,
        info={
            "label": "Closes at (local)",
            "description": (
                "Closing time, HH:MM:SS in the calendar's timezone; null when the calendar has "
                "dates only."
            ),
        },
    )
    open_day_offset: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=0,
        info={
            "label": "Open day offset",
            "description": (
                "Days from the session's date to its opening: -1 when it opens the evening before."
            ),
        },
    )
    close_day_offset: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=0,
        info={
            "label": "Close day offset",
            "description": (
                "Days from the session's date to its closing: 1 when it closes at the next "
                "midnight."
            ),
        },
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        info={
            "label": "Is primary",
            "description": "Whether this is the main session of the day.",
        },
    )


__all__ = ["CalendarSessionRuleTable"]
