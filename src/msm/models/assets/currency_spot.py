from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)

from .core import AssetTable


class CurrencySpotAssetDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """Currency spot pair detail row linked to a markets asset."""

    __tablename__ = "currency_spot_asset_details"
    __metatable_description__ = (
        "One row per currency pair, such as EUR/USD. The two currencies of a foreign exchange "
        "spot rate: the one that is priced, and the one it is priced in."
    )
    __metatable_concept_name__ = "Currency Pair"
    __metatable_labels__ = ["fx", "assets", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": "Which currency is each currency pair priced in?",
            "description": (
                "The price of a pair is the amount of the quote currency paid for one unit of the "
                "base currency."
            ),
            "sql": (
                "SELECT p.unique_identifier AS currency_pair, b.unique_identifier AS base_currency,\n"
                "  q.unique_identifier AS quote_currency\n"
                "FROM mainsequence_markets.currency_spot_asset_details AS s\n"
                "JOIN mainsequence_markets.asset AS p ON p.uid = s.asset_uid\n"
                "JOIN mainsequence_markets.asset AS b ON b.uid = s.base_currency_uid\n"
                "JOIN mainsequence_markets.asset AS q ON q.uid = s.quote_currency_uid\n"
                "ORDER BY p.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "base_currency_uid",
            "quote_currency_uid",
            unique=True,
        ),
        Index(
            None,
            "base_currency_uid",
        ),
        Index(
            None,
            "quote_currency_uid",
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
                "Asset that this currency pair is, as something that can be priced and traded."
            ),
        },
    )
    base_currency_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Base currency UID",
            "description": "Currency that is priced: EUR in EUR/USD.",
        },
    )
    quote_currency_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Quote currency UID",
            "description": "Currency the price is expressed in: USD in EUR/USD.",
        },
    )


__all__ = ["CurrencySpotAssetDetailsTable"]
