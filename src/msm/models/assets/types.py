from __future__ import annotations

import uuid

from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class AssetTypeTable(MarketsMetaTableMixin, MarketsBase):
    """Registered asset type used to classify assets without widening AssetTable."""

    __tablename__ = "asset_type"
    __metatable_description__ = (
        "One row per type of financial asset, such as equity, bond, currency or future. The types "
        "an asset can have, and the events an asset of each type can have, such as dividends, "
        "splits and coupons."
    )
    __metatable_concept_name__ = "Financial Asset Type"
    __metatable_labels__ = ["assets", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": "Which events can each type of financial asset have?",
            "description": (
                "One row per asset type and event, such as bond and coupon. The events are a JSON "
                "list, unpacked here."
            ),
            "sql": (
                "SELECT t.asset_type, e.event_type\n"
                "FROM mainsequence_markets.asset_type AS t\n"
                "CROSS JOIN LATERAL json_array_elements_text(\n"
                "  CASE WHEN json_typeof(t.event_types) = 'array' THEN t.event_types ELSE '[]'::json END\n"
                ") AS e(event_type)\n"
                "ORDER BY t.asset_type, e.event_type"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "asset_type",
            unique=True,
        ),
        Index(
            None,
            "display_name",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the asset type.",
        },
    )
    asset_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Asset type",
            "description": "Short code of the type, such as equity or bond; unique.",
        },
    )
    display_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Display name",
            "description": "Name of the type shown to people; null when it has none.",
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "What assets of this type are; null when not described.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the type, as JSON; null when there are none.",
        },
    )
    event_types: Mapped[list[str] | None] = mapped_column(
        JSON,
        nullable=True,
        default=list,
        info={
            "label": "Event types",
            "description": (
                "Events that assets of this type can have, such as dividend, split, coupon, "
                "redemption or expiry, as a JSON list. With unadjusted prices, a portfolio must "
                "book each of them in its ledger, or it does not run. Null when not stated."
            ),
        },
    )


__all__ = ["AssetTypeTable"]
