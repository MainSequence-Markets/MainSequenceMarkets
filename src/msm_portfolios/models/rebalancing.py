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


class RebalanceStrategyMetadataTable(MarketsMetaTableMixin, MarketsBase):
    """Metadata row for a canonical portfolios rebalance strategy."""

    __tablename__ = "rebalance_strategy_metadata"
    __metatable_description__ = (
        "One row per rebalance strategy: a way for a portfolio to trade towards its target "
        "weights. Its description and settings."
    )
    __metatable_concept_name__ = "Rebalance Strategy"
    __metatable_labels__ = ["portfolios", "execution"]
    __table_args__ = (
        Index(
            None,
            "rebalance_strategy_uid",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the rebalance strategy record.",
        },
    )
    rebalance_strategy_uid: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Rebalance strategy UID",
            "description": "Permanent key of the strategy, calculated from its settings.",
        },
    )
    rebalance_strategy_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Rebalance strategy description",
            "description": "What the strategy does; null when not described.",
        },
    )
    configuration_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Configuration JSON",
            "description": "Settings of the strategy, as JSON; null when not recorded.",
        },
    )


__all__ = ["RebalanceStrategyMetadataTable"]
