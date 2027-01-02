from __future__ import annotations

import uuid

from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class CurveTable(MarketsMetaTableMixin, MarketsBase):
    """Pricing-owned curve registry identity."""

    __tablename__ = "curve"
    __metatable_description__ = (
        "One row per pricing curve, such as a discount, zero, forward or projection curve. Its "
        "permanent identity, name, type and currency."
    )
    __metatable_concept_name__ = "Pricing Curve"
    __metatable_labels__ = ["fixed-income", "curves", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
        Index(
            None,
            "curve_type",
        ),
        Index(
            None,
            "currency_code",
        ),
        Index(
            None,
            "quote_side",
        ),
        Index(
            None,
            "source",
        ),
        Index(
            None,
            "status",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the curve.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the curve, unique and permanent; its observations name the curve "
                "by it."
            ),
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the curve shown to people.",
        },
    )
    curve_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Curve type",
            "description": "Type of curve, such as discount, zero, forward, projection or basis.",
        },
    )
    currency_code: Mapped[str | None] = mapped_column(
        String(16),
        nullable=True,
        info={
            "label": "Currency code",
            "description": (
                "ISO code of the curve's currency, such as USD; null when it has none."
            ),
        },
    )
    quote_side: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        info={
            "label": "Quote side",
            "description": (
                "Side of the quotes it is built from, such as bid, mid or offer; null when not "
                "stated."
            ),
        },
    )
    interpolation_method: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Interpolation method",
            "description": (
                "How values between two points are calculated; null when not stated here."
            ),
        },
    )
    compounding: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Compounding",
            "description": "How its rates compound; null when not stated here.",
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": "System or provider that the curve came from; null when not stated.",
        },
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="ACTIVE",
        info={
            "label": "Status",
            "description": "Whether the curve may be used for pricing.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the curve, as JSON; null when there are none.",
        },
    )


__all__ = ["CurveTable"]
