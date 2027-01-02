"""Asset pricing-detail time-index-table output contracts."""

from __future__ import annotations

import datetime
from typing import ClassVar

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.assets.core import AssetTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION
from msm.storage_instances import TimeIndexInstance


class AssetPricingDetailsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Timestamped provider pricing metadata keyed by asset unique identifier."""

    __tablename__ = "asset_pricing_details"
    __metatable_description__ = (
        "One row per asset and time at which its terms were recorded. The past and present terms "
        "of a bond, swap or other instrument, stored so that it can be valued."
    )
    __metatable_concept_name__ = "Asset Pricing Terms"
    __metatable_labels__ = ["fixed-income", "pricing"]
    __metatable_example_queries__ = [
        {
            "name": (
                "Which terms was each asset priced with at the start of this year?"
            ),
            "description": "The last terms recorded for each asset up to that time.",
            "sql": (
                "SELECT DISTINCT ON (asset_identifier) asset_identifier, time_index, instrument_type,\n"
                "  instrument_dump\n"
                "FROM mainsequence_markets.asset_pricing_details\n"
                "WHERE time_index <= date_trunc('year', now(), 'UTC')\n"
                "ORDER BY asset_identifier, time_index DESC"
            ),
        },
    ]
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = ["time_index", ASSET_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time from which the terms hold.",
        },
    )
    asset_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Asset identifier",
            "description": "Asset that has these terms.",
        },
    )
    instrument_dump: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=False,
        info={
            "label": "Instrument dump",
            "description": "The terms themselves, in the serialization format.",
        },
    )
    instrument_type: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        info={
            "label": "Instrument type",
            "description": "Kind of instrument the terms describe, such as a fixed-rate bond.",
        },
    )
    serialization_format: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        info={
            "label": "Serialization format",
            "description": "Format of the stored terms.",
        },
    )
    pricing_package_version: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Pricing package version",
            "description": (
                "Version of the pricing package that stored the terms; null when not recorded."
            ),
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": "System or provider that the terms came from; null when not stated.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the terms, as JSON; null when there are none.",
        },
    )


class AssetPricingDetailsInstance(TimeIndexInstance):
    """The base of an owner's own ``asset_pricing_details`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = AssetPricingDetailsStorage


__all__ = ["AssetPricingDetailsInstance", "AssetPricingDetailsStorage"]
