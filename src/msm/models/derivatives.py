from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)

from .assets import AssetTable
from .indices import IndexTable


class FutureAssetDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """Future contract detail row linked to a canonical markets asset."""

    __tablename__ = "future_asset_details"
    __metatable_description__ = (
        "One row per futures contract, perpetual futures included. The index a future follows, "
        "its contract size, how it is quoted, margined and settled, and when it expires."
    )
    __metatable_concept_name__ = "Futures Contract"
    __metatable_labels__ = ["derivatives", "assets", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": "Which futures contracts expire in the next thirty days?",
            "description": "Perpetual futures never expire, so they are left out.",
            "sql": (
                "SELECT a.unique_identifier AS future, i.unique_identifier AS underlying_index,\n"
                "  f.contract_size, f.contract_unit, f.expires_at\n"
                "FROM mainsequence_markets.future_asset_details AS f\n"
                "JOIN mainsequence_markets.asset AS a ON a.uid = f.asset_uid\n"
                "JOIN mainsequence_markets.index AS i ON i.uid = f.underlying_index_uid\n"
                "WHERE f.kind = 'EXPIRING'\n"
                "  AND f.expires_at >= now()\n"
                "  AND f.expires_at < now() + INTERVAL '30 days'\n"
                "ORDER BY f.expires_at, a.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "underlying_index_uid",
        ),
        Index(
            None,
            "settlement_asset",
        ),
        Index(
            None,
            "margin_asset",
        ),
        Index(
            None,
            "expires_at",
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
            "description": (
                "Asset that this futures contract is, as something that can be priced and traded."
            ),
        },
    )
    kind: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Kind",
            "description": (
                "Kind of contract: EXPIRING, or PERPETUAL for a future without expiry."
            ),
        },
    )
    underlying_index_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{IndexTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Underlying index UID",
            "description": "Index whose value the contract follows.",
        },
    )
    quote_unit: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Quote unit",
            "description": "Unit the price of the contract is quoted in.",
        },
    )
    settlement_asset: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Settlement asset",
            "description": "Asset or currency paid or delivered when the contract settles.",
        },
    )
    margin_asset: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Margin asset",
            "description": "Asset or currency posted as margin for the contract.",
        },
    )
    settlement_model: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Settlement model",
            "description": (
                "How gains and losses are calculated: LINEAR, INVERSE, QUANTO or UNKNOWN."
            ),
        },
    )
    settlement_method: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Settlement method",
            "description": "How the contract settles: CASH, PHYSICAL or UNKNOWN.",
        },
    )
    contract_size: Mapped[Decimal] = mapped_column(
        Numeric(38, 18),
        nullable=False,
        info={
            "label": "Contract size",
            "description": "Quantity of the underlying in one contract, in the contract unit.",
        },
    )
    contract_unit: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Contract unit",
            "description": "Unit of the contract size.",
        },
    )
    expires_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Expires at",
            "description": "UTC time at which the contract expires; null for a perpetual future.",
        },
    )
    settles_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Settles at",
            "description": "UTC time at which the contract settles; null when not stated.",
        },
    )
    metadata_payload: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the contract, as JSON; null when there are none."
            ),
        },
    )


__all__ = ["FutureAssetDetailsTable"]
