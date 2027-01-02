from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)
from msm.models import IndexTable


class IndexConventionDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """Pricing convention details linked to a canonical market index."""

    __tablename__ = "index_convention_details"
    __metatable_description__ = (
        "One row per interest rate index with a pricing convention. The rules that rebuild a "
        "reference rate to value bonds and swaps, stored as one payload."
    )
    __metatable_concept_name__ = "Index Convention"
    __metatable_labels__ = ["fixed-income", "interest-rates", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "index_family",
        ),
        Index(
            None,
            "source",
        ),
    )

    index_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{IndexTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        primary_key=True,
        nullable=False,
        info={
            "label": "Index UID",
            "description": "Index that the convention is for.",
        },
    )
    index_family: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Index family",
            "description": (
                "Family of the index, such as SOFR or EURIBOR, which decides how it is rebuilt."
            ),
        },
    )
    convention_dump: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        info={
            "label": "Convention dump",
            "description": "The convention itself, in the serialization format.",
        },
    )
    serialization_format: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        info={
            "label": "Serialization format",
            "description": "Format of the stored convention.",
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": (
                "System or provider that the convention came from; null when not stated."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the convention, as JSON; null when there are none."
            ),
        },
    )


__all__ = ["IndexConventionDetailsTable"]
