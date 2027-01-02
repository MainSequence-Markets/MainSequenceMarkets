from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import Date, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .core import CalendarTable


class CalendarExceptionTable(MarketsMetaTableMixin, MarketsBase):
    """One dated departure from a calendar's session rules (ADR 0055)."""

    __tablename__ = "calendar_exception"
    __metatable_description__ = (
        "One row per date on which a market departs from its regular hours: a holiday, an early "
        "close, a late open or an extra session."
    )
    __metatable_concept_name__ = "Trading Calendar Exception"
    __metatable_labels__ = ["calendars", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": "Which market holidays come in the next thirty days?",
            "description": (
                "Dates on which a market is closed all day. An empty session label means the whole "
                "day."
            ),
            "sql": (
                "SELECT c.unique_identifier, c.display_name, x.local_date, x.name\n"
                "FROM mainsequence_markets.calendar_exception AS x\n"
                "JOIN mainsequence_markets.calendar AS c ON c.uid = x.calendar_uid\n"
                "WHERE x.exception_type = 'CLOSED'\n"
                "  AND x.session_label = ''\n"
                "  AND x.local_date >= CURRENT_DATE\n"
                "  AND x.local_date < CURRENT_DATE + 30\n"
                "ORDER BY x.local_date, c.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "calendar_uid",
            "local_date",
            "session_label",
            "exception_type",
            "source",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the calendar exception.",
        },
    )
    calendar_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CalendarTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Calendar UID",
            "description": "Calendar whose regular hours do not hold on this date.",
        },
    )
    local_date: Mapped[dt.date] = mapped_column(
        Date,
        nullable=False,
        info={
            "label": "Local date",
            "description": "Date of the exception, in the calendar's timezone.",
        },
    )
    session_label: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="",
        info={
            "label": "Session label",
            "description": "Session that changes; empty when it is the whole day.",
        },
    )
    exception_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Exception type",
            "description": "What changes: CLOSED, EARLY_CLOSE, LATE_OPEN or OPEN.",
        },
    )
    opens_at_local: Mapped[str | None] = mapped_column(
        String(8),
        nullable=True,
        info={
            "label": "Opens at (local)",
            "description": (
                "Opening time on this date, HH:MM:SS in the calendar's timezone; null when the "
                "regular one holds."
            ),
        },
    )
    closes_at_local: Mapped[str | None] = mapped_column(
        String(8),
        nullable=True,
        info={
            "label": "Closes at (local)",
            "description": (
                "Closing time on this date, HH:MM:SS in the calendar's timezone; null when the "
                "regular one holds."
            ),
        },
    )
    name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Name",
            "description": (
                "Name of the exception, such as Thanksgiving Day; null when it has none."
            ),
        },
    )
    source: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="user",
        info={
            "label": "Source",
            "description": (
                "Who wrote it: the name of a source, such as pandas_market_calendars, or user."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the exception, as JSON; null when there are none."
            ),
        },
    )


__all__ = ["CalendarExceptionTable"]
