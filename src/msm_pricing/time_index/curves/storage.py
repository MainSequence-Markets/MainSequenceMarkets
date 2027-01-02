"""Pricing curve time-index-table output contracts."""

from __future__ import annotations

import datetime
from typing import ClassVar

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.storage_instances import TimeIndexInstance
from msm_pricing.models.curves import CurveTable

CURVE_IDENTIFIER_DIMENSION = "curve_identifier"


class DiscountCurvesStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Daily compressed discount curves used by msm_pricing valuation workflows.

    Each row represents one valuation timestamp and one curve_identifier
    registered in the Curve MetaTable, with the curve column storing the
    compressed term-structure payload and key_nodes recording the input quotes
    used to build that observation. The dataset reconstructs discount term
    structures by curve identity when pricing bonds and other fixed-income
    instruments, while preserving compressed row-level construction provenance
    for audit and diagnostics.
    """

    __tablename__ = "discount_curves"
    __metatable_description__ = (
        "One row per curve and time. The observed points of discount curves and other interest "
        "rate curves, compressed, and the quotes they were built from. Added when a curve is "
        "built."
    )
    __metatable_concept_name__ = "Discount Curve"
    __metatable_labels__ = ["fixed-income", "curves", "market-data"]
    __metatable_example_queries__ = [
        {
            "name": "When was each discount curve last updated?",
            "description": (
                "The points of a curve are compressed, so SQL cannot read the rates; it can tell "
                "how recent they are."
            ),
            "sql": (
                "SELECT c.unique_identifier, c.display_name, c.curve_type, c.currency_code,\n"
                "  MAX(d.time_index) AS last_observation\n"
                "FROM mainsequence_markets.curve AS c\n"
                "LEFT JOIN mainsequence_markets.discount_curves AS d ON d.curve_identifier = c.unique_identifier\n"
                "GROUP BY c.unique_identifier, c.display_name, c.curve_type, c.currency_code\n"
                "ORDER BY c.unique_identifier"
            ),
        },
    ]
    __time_index_name__: ClassVar[str] = "time_index"
    __cadence__: ClassVar[str] = "1d"
    __index_names__: ClassVar[list[str]] = ["time_index", CURVE_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time the curve is for.",
        },
    )
    curve_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{CurveTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Curve identifier",
            "description": "Curve that was observed.",
        },
    )
    curve: Mapped[str] = mapped_column(
        String,
        nullable=False,
        info={
            "label": "Curve points",
            "description": (
                "Points of the curve, compressed. How the curve is built says what they mean."
            ),
        },
    )
    key_nodes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Source quotes",
            "description": (
                "Quotes the curve was built from, compressed JSON; null when not recorded."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Facts about the source and quality of the curve, as JSON; null when there are "
                "none."
            ),
        },
    )


class DiscountCurvesInstance(TimeIndexInstance):
    """The base of an owner's own ``discount_curves`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = DiscountCurvesStorage


__all__ = ["CURVE_IDENTIFIER_DIMENSION", "DiscountCurvesInstance", "DiscountCurvesStorage"]
