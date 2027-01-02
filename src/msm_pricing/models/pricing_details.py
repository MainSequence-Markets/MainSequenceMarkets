from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)
from msm.models.assets import AssetTable


class AssetCurrentPricingDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """Current priceable instrument details linked to a canonical markets asset."""

    __tablename__ = "asset_current_pricing_details"
    __metatable_description__ = (
        "One row per asset that can be priced. The current terms of a bond, swap or other "
        "instrument, stored so that it can be valued."
    )
    __metatable_concept_name__ = "Asset Pricing Terms"
    __metatable_labels__ = ["fixed-income", "pricing"]
    __metatable_example_queries__ = [
        {
            "name": "Which active bonds have no terms to price them with?",
            "description": "Bonds without current terms cannot be valued.",
            "sql": (
                "SELECT a.unique_identifier AS bond, b.issue_date, b.maturity_date\n"
                "FROM mainsequence_markets.bond_asset_details AS b\n"
                "JOIN mainsequence_markets.asset AS a ON a.uid = b.asset_uid\n"
                "LEFT JOIN mainsequence_markets.asset_current_pricing_details AS p ON p.asset_uid = b.asset_uid\n"
                "WHERE b.status = 'ACTIVE'\n"
                "  AND p.asset_uid IS NULL\n"
                "ORDER BY a.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "instrument_type",
        ),
        Index(
            None,
            "pricing_details_date",
        ),
    )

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
            "description": "Asset that has these terms.",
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
    instrument_dump: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        info={
            "label": "Instrument dump",
            "description": "The terms themselves, in the serialization format.",
        },
    )
    pricing_details_date: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Pricing details date",
            "description": "UTC time at which these terms were recorded.",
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
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the terms, as JSON; null when there are none.",
        },
    )


__all__ = ["AssetCurrentPricingDetailsTable"]
