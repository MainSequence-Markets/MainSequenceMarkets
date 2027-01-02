from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)

from .core import AssetTable


class OpenFigiAssetDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """OpenFIGI/provider detail row linked to a markets asset."""

    __tablename__ = "openfigi_asset_details"
    __metatable_description__ = (
        "One row per asset with details from OpenFIGI. Its FIGI codes, ticker, ISIN, exchange and "
        "type of security, as the provider reports them."
    )
    __metatable_concept_name__ = "OpenFIGI Security"
    __metatable_labels__ = ["assets", "reference-data", "openfigi"]
    __table_args__ = (
        Index(None, "figi"),
        Index(None, "ticker"),
        Index(None, "isin"),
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
            "description": "Asset that this OpenFIGI security is.",
        },
    )
    figi: Mapped[str | None] = mapped_column(
        String(12),
        nullable=True,
        info={
            "label": "FIGI",
            "description": (
                "Financial Instrument Global Identifier (FIGI) of the security; null when not "
                "found."
            ),
        },
    )
    composite: Mapped[str | None] = mapped_column(
        String(12),
        nullable=True,
        info={
            "label": "Composite",
            "description": (
                "FIGI of the security across all exchanges of its country; null when not reported."
            ),
        },
    )
    share_class: Mapped[str | None] = mapped_column(
        String(12),
        nullable=True,
        info={
            "label": "Share class",
            "description": "FIGI of the share class in all countries; null when not reported.",
        },
    )
    isin: Mapped[str | None] = mapped_column(
        String(12),
        nullable=True,
        info={
            "label": "ISIN",
            "description": (
                "International Securities Identification Number (ISIN); null when not reported."
            ),
        },
    )
    ticker: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        info={
            "label": "Ticker",
            "description": "Ticker of the security; null when not reported.",
        },
    )
    name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Name",
            "description": "Name of the security; null when not reported.",
        },
    )
    exchange_code: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        info={
            "label": "Exchange code",
            "description": "OpenFIGI code of the exchange, such as US; null when not reported.",
        },
    )
    security_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        info={
            "label": "Security type",
            "description": "Type of security, such as Common Stock; null when not reported.",
        },
    )
    security_type_2: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        info={
            "label": "Security type 2",
            "description": "Second, broader type of security; null when not reported.",
        },
    )
    security_market_sector: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        info={
            "label": "Security market sector",
            "description": "Market sector, such as Equity or Govt; null when not reported.",
        },
    )
    security_description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Security description",
            "description": "Short description of the security; null when not reported.",
        },
    )
    unique_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Unique ID",
            "description": (
                "Other unique identifier given by the provider; null when not reported."
            ),
        },
    )
    unique_id_fut_opt: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Unique ID of futures and options",
            "description": (
                "Identifier the provider gives to futures and options; null when not reported."
            ),
        },
    )
    metadata_text: Mapped[str | None] = mapped_column(
        "metadata",
        Text,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the security, as JSON; null when there are none."
            ),
        },
    )
    raw_payload: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Raw payload",
            "description": (
                "The provider's full answer, as JSON, kept for checks; null when not kept."
            ),
        },
    )


__all__ = ["OpenFigiAssetDetailsTable"]
