"""Asset time-index-table output contracts."""

from __future__ import annotations

import datetime
from typing import ClassVar

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.assets.core import AssetTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION


class AssetSnapshotsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Timestamped asset display snapshots keyed by asset unique identifier."""

    __tablename__ = "asset_snapshots"
    __metatable_description__ = (
        "One row per asset and time at which its listing was recorded. The name, ticker and "
        "exchange of a stock or other asset over time, as the data provider reports them."
    )
    __metatable_concept_name__ = "Asset Listing"
    __metatable_labels__ = ["assets", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": "What are the current name, ticker and exchange of each asset?",
            "description": "The last listing recorded for each asset.",
            "sql": (
                "SELECT DISTINCT ON (asset_identifier) asset_identifier, name, ticker, exchange_code, time_index\n"
                "FROM mainsequence_markets.asset_snapshots\n"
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
            "description": "UTC time from which these facts hold.",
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
            "description": "Asset that the facts are about.",
        },
    )
    name: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Name",
            "description": "Name of the asset; null when not reported.",
        },
    )
    ticker: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Ticker",
            "description": "Ticker of the asset; null when not reported.",
        },
    )
    exchange_code: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Exchange code",
            "description": "Code of the exchange it is listed on; null when not reported.",
        },
    )
    asset_ticker_group_id: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Asset ticker group ID",
            "description": (
                "Key shared by all listings of the same share class; null when not reported."
            ),
        },
    )


__all__ = ["AssetSnapshotsStorage"]
