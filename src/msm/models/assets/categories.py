from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .core import AssetTable


class AssetCategoryTable(MarketsMetaTableMixin, MarketsBase):
    """Client-owned category used to group assets in the markets catalog."""

    __tablename__ = "asset_category"
    __metatable_description__ = (
        "One row per category of assets, such as an investment universe, a sector or a watch list."
    )
    __metatable_concept_name__ = "Asset Category"
    __metatable_labels__ = ["assets", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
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
            "description": "Permanent ID of the asset category.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the category, unique and permanent, used to find and join it."
            ),
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the category shown to people.",
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "Which assets belong in the category; null when not described.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the category, as JSON; null when there are none."
            ),
        },
    )


class AssetCategoryMembershipTable(MarketsMetaTableMixin, MarketsBase):
    """Many-to-many membership row between assets and asset categories."""

    __tablename__ = "asset_category_membership"
    __metatable_description__ = (
        "One row per asset in a category. Which assets belong to which categories; an asset can "
        "be in several."
    )
    __metatable_concept_name__ = "Asset Category Member"
    __metatable_labels__ = ["assets", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "category_uid",
            "asset_uid",
            unique=True,
        ),
        Index(
            None,
            "asset_uid",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the membership.",
        },
    )
    category_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetCategoryTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Category UID",
            "description": "Category the asset belongs to.",
        },
    )
    asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Asset UID",
            "description": "Asset that is in the category.",
        },
    )


__all__ = [
    "AssetCategoryMembershipTable",
    "AssetCategoryTable",
]
