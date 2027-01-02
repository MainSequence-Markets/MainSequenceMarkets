from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)
from msm.models.calendars import CalendarTable

from .core import AssetTable


class AssetCalendarTable(MarketsMetaTableMixin, MarketsBase):
    """The stored calendar whose sessions say when an asset has price bars."""

    __tablename__ = "asset_calendar"
    __metatable_description__ = (
        "One row per asset with a trading calendar. The calendar whose sessions decide on which "
        "days and times the asset has prices."
    )
    __metatable_concept_name__ = "Asset Trading Calendar"
    __metatable_labels__ = ["calendars", "assets", "reference-data"]
    __table_args__ = (Index(None, "calendar_uid"),)

    asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        primary_key=True,
        nullable=False,
        info={
            "label": "Asset UID",
            "description": "Asset that follows the calendar.",
        },
    )
    calendar_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{CalendarTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Calendar UID",
            "description": "Calendar whose sessions decide when the asset has prices.",
        },
    )


__all__ = ["AssetCalendarTable"]
