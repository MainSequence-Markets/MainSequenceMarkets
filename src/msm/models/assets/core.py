from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .types import AssetTypeTable


class AssetTable(MarketsMetaTableMixin, MarketsBase):
    """Relational asset catalog row owned by markets MetaTables."""

    __tablename__ = "asset"
    __metatable_description__ = (
        "One row per financial asset: a stock, bond, currency, currency pair, future or other "
        "instrument. Its permanent identity, which prices, holdings, orders and portfolios refer "
        "to."
    )
    __metatable_concept_name__ = "Financial Asset"
    __metatable_labels__ = ["assets", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
        Index(
            None,
            "asset_type",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the asset.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the asset, unique and permanent; prices, holdings and orders "
                "name the asset by it."
            ),
        },
    )
    asset_type: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey(f"{AssetTypeTable.__table__.fullname}.asset_type", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Asset type",
            "description": "Type of the asset, such as equity or bond; null when not classified.",
        },
    )


__all__ = ["AssetTable"]
