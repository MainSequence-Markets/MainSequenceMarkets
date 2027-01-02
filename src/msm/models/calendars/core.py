from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import Date, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class CalendarTable(MarketsMetaTableMixin, MarketsBase):
    """Calendar identity and the range its rules and exceptions are complete for."""

    __tablename__ = "calendar"
    __metatable_description__ = (
        "One row per calendar, such as the trading days of a stock exchange or the settlement "
        "days of a currency. Its timezone, its source, and the dates it is complete for."
    )
    __metatable_concept_name__ = "Trading Calendar"
    __metatable_labels__ = ["calendars", "reference-data"]
    __table_args__ = (
        Index(None, "unique_identifier", unique=True),
        Index(None, "calendar_type"),
        Index(None, "source", "source_identifier"),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the calendar.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the calendar, unique and permanent, used to find and join it."
            ),
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the calendar shown to people.",
        },
    )
    calendar_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Calendar type",
            "description": (
                "What the calendar is for, such as TRADING, SETTLEMENT, FIXING, BUSINESS, "
                "HOLIDAY, EVENT or CUSTOM."
            ),
        },
    )
    timezone: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="UTC",
        info={
            "label": "Timezone",
            "description": (
                "IANA timezone of its local dates and times, such as America/New_York."
            ),
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        info={
            "label": "Source",
            "description": "Source that wrote its hours and exceptions; null when not stated.",
        },
    )
    source_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source identifier",
            "description": (
                "Name of the calendar at its source, such as NYSE or TARGET; null when it has none."
            ),
        },
    )
    valid_from: Mapped[dt.date | None] = mapped_column(
        Date,
        nullable=True,
        info={
            "label": "Valid from",
            "description": (
                "First local date its hours and exceptions are complete for; null when there is "
                "no limit."
            ),
        },
    )
    valid_to: Mapped[dt.date | None] = mapped_column(
        Date,
        nullable=True,
        info={
            "label": "Valid to",
            "description": (
                "Last local date its source can answer for; null when there is no limit."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the calendar, as JSON; null when there are none."
            ),
        },
    )


__all__ = ["CalendarTable"]
