from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)

from .curves import CurveTable


class CurveBuildingDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """Curve-owned build specification for pricing term structures."""

    __tablename__ = "curve_building_details"
    __metatable_description__ = (
        "One row per pricing curve. How the curve is built from its points: calendar, day count, "
        "interpolation, compounding, and what applies beyond the last point."
    )
    __metatable_concept_name__ = "Pricing Curve Construction"
    __metatable_labels__ = ["fixed-income", "curves", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "builder_type",
        ),
        Index(
            None,
            "quote_convention",
        ),
        Index(
            None,
            "source",
        ),
    )

    curve_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{CurveTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        primary_key=True,
        nullable=False,
        info={
            "label": "Curve UID",
            "description": "Curve that is built this way.",
        },
    )
    builder_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Builder type",
            "description": (
                "Way of building the curve, such as zero_rate_curve or discount_factor_curve."
            ),
        },
    )
    quote_convention: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Quote convention",
            "description": "What its points are, such as zero_rate or discount_factor.",
        },
    )
    rate_unit: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Rate unit",
            "description": "Unit of its rates, such as decimal or percent.",
        },
    )
    day_counter_code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Day counter code",
            "description": "Day count convention of its rates.",
        },
    )
    calendar_code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Calendar code",
            "description": "Calendar of its dates.",
        },
    )
    interpolation_method: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Interpolation method",
            "description": "How values between two points are calculated.",
        },
    )
    compounding: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Compounding",
            "description": "How its rates compound.",
        },
    )
    compounding_frequency: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Compounding frequency",
            "description": "How often its rates compound; null when it does not apply.",
        },
    )
    extrapolation_policy: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Extrapolation policy",
            "description": "What applies before the first and after the last point.",
        },
    )
    bootstrap_method: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Bootstrap method",
            "description": (
                "Method used to derive the curve from market quotes; null when its points are "
                "given directly."
            ),
        },
    )
    builder_payload: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Builder payload",
            "description": "Further settings of the builder, as JSON; null when there are none.",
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
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the curve's construction, as JSON; null when there are none."
            ),
        },
    )


__all__ = ["CurveBuildingDetailsTable"]
