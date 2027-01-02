from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)
from msm.models.portfolios.core import PortfolioTable


class PortfolioMetadataTable(MarketsMetaTableMixin, MarketsBase):
    """Human-facing portfolio metadata keyed by stable portfolio identifier."""

    __tablename__ = "portfolio_metadata"
    __metatable_description__ = (
        "One row per portfolio with a description. The text that explains an investment portfolio "
        "to its readers."
    )
    __metatable_concept_name__ = "Portfolio Description"
    __metatable_labels__ = ["portfolios", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the portfolio description.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{PortfolioTable.__table__.fullname}.unique_identifier", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": "Portfolio that the text describes.",
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "What the portfolio invests in and how; null when not written yet.",
        },
    )


__all__ = ["PortfolioMetadataTable"]
