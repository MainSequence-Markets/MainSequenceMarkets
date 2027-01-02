"""Pricing index-fixing time-index-table output contracts."""

from __future__ import annotations

import datetime
from typing import ClassVar

from sqlalchemy import DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.storage_instances import TimeIndexInstance
from msm.models.indices import IndexTable
from msm.settings import INDEX_IDENTIFIER_DIMENSION


class IndexFixingsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Timestamped interest-rate index fixings used by msm_pricing.

    Each row represents one observation timestamp and one Index identifier,
    with the rate column storing the observed fixing as a decimal value. Pricing
    uses this data to load historical SOFR, TIIE, IBOR, overnight, and other
    reference-rate fixings for floating-rate bonds and swaps.
    """

    __tablename__ = "index_fixings"
    __metatable_description__ = (
        "One row per interest rate index and fixing date. The observed fixings of reference "
        "interest rates, used to value floating-rate bonds and swaps."
    )
    __metatable_concept_name__ = "Interest Rate Fixing"
    __metatable_labels__ = ["fixed-income", "interest-rates", "market-data"]
    __metatable_example_queries__ = [
        {
            "name": (
                "What is the last fixing of each reference interest rate, in percent?"
            ),
            "description": (
                "Rates are stored as decimals, so they are multiplied by 100 here."
            ),
            "sql": (
                "SELECT DISTINCT ON (f.index_identifier) f.index_identifier, i.display_name, f.time_index,\n"
                "  f.rate * 100 AS rate_percent\n"
                "FROM mainsequence_markets.index_fixings AS f\n"
                "JOIN mainsequence_markets.index AS i ON i.unique_identifier = f.index_identifier\n"
                "WHERE f.rate IS NOT NULL\n"
                "ORDER BY f.index_identifier, f.time_index DESC"
            ),
        },
    ]
    __time_index_name__: ClassVar[str] = "time_index"
    __cadence__: ClassVar[str] = "1d"
    __index_names__: ClassVar[list[str]] = ["time_index", INDEX_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time of the fixing.",
        },
    )
    index_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{IndexTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Index identifier",
            "description": "Interest rate index that was fixed.",
        },
    )
    rate: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Fixing rate",
            "description": "Fixed rate as a decimal: 0.05 is 5 percent; null when not published.",
        },
    )


class IndexFixingsInstance(TimeIndexInstance):
    """The base of an owner's own ``index_fixings`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = IndexFixingsStorage


__all__ = ["IndexFixingsInstance", "IndexFixingsStorage"]
