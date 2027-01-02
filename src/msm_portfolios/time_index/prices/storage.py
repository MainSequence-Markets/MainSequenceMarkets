"""Portfolio price-source time-index-table output contracts."""

from __future__ import annotations

import datetime
import hashlib
import json
from typing import ClassVar

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.assets.core import AssetTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION
from msm.storage_instances import TimeIndexInstance, normalized_cadence


class _ProducerContracts(DeclarativeBase):
    """The base of a contract Markets has no table of; its producers have them."""


class InterpolatedPricesStorage(MarketsTimeIndexMetaTableMixin, _ProducerContracts):
    """Interpolated/upsampled OHLCV price bars keyed by asset unique identifier.

    The contract of interpolated prices. A producer writes its own instance of it, one
    per interpolation configuration (:func:`interpolated_prices_instance_key`), declared
    on :class:`InterpolatedPricesInstance`.
    """

    __tablename__ = "interpolated_prices"
    __metatable_description__ = (
        "One row per asset and price bar. Prices of stocks, currencies and other assets with the "
        "gaps between observations filled, used to value portfolios: open, high, low, close, "
        "volume and average price."
    )
    __metatable_labels__ = ["prices", "market-data"]
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = ["time_index", ASSET_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time of the price bar.",
        },
    )
    asset_identifier: Mapped[str] = mapped_column(
        String(255),
        # The column, not its name: a name resolves only inside the table's own MetaData.
        ForeignKey(AssetTable.__table__.c.unique_identifier, ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Asset identifier",
            "description": "Asset that has this price.",
        },
    )
    open_time: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Open time",
            "description": "UTC time at which the bar starts; null when not stated.",
        },
    )
    open: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Open",
            "description": (
                "First price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    high: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "High",
            "description": (
                "Highest price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    low: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Low",
            "description": (
                "Lowest price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    close: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Close",
            "description": (
                "Last price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    volume: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Volume",
            "description": "Units traded in the bar; null when not known.",
        },
    )
    trade_count: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Trade count",
            "description": "Number of trades in the bar; null when not known.",
        },
    )
    vwap: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "VWAP",
            "description": (
                "Average price of the bar weighted by volume, in the asset's quote currency; null "
                "when not known."
            ),
        },
    )
    interpolated: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        info={
            "label": "Interpolated",
            "description": "True when the bar fills a gap and was not observed.",
        },
    )


def interpolated_prices_instance_key(
    *,
    source_table: str,
    source_cadence: str,
    intraday_bar_interpolation_rule: str,
    upsample_frequency_id: str | None = None,
) -> str:
    """The instance key of the one table that an interpolation configuration writes (#95).

    A producer declares that table with a class statement on
    :class:`InterpolatedPricesInstance` (``__instance_key__`` and ``__cadence__``) and migrates
    it, and ``InterpolatedPrices`` computes the same key when it runs.
    ``source_table`` is the source's namespace and name, such as ``my_provider.daily_bars``:
    ``__table__.fullname`` of its class. It is the same in every Environment, where the
    table's UID is not. ``upsample_frequency_id`` is the source
    cadence when absent, and is the table's cadence.

    Rows are keyed only by time and asset, so another value of any of the four is
    another table.
    """

    table = str(source_table or "").strip().removeprefix("public.")
    rule = str(intraday_bar_interpolation_rule or "").strip()
    if not table:
        raise ValueError("source_table must be a non-empty string.")
    if not rule:
        raise ValueError("intraday_bar_interpolation_rule must be a non-empty string.")
    cadence = normalized_cadence(source_cadence, argument="source_cadence")
    configuration = {
        "source_table": table,
        "source_cadence": cadence,
        "upsample_frequency_id": normalized_cadence(
            upsample_frequency_id or cadence, argument="upsample_frequency_id"
        ),
        "intraday_bar_interpolation_rule": rule,
    }
    encoded = json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()[:16]


class ExternalPricesStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Externally supplied OHLCV price bars keyed by asset unique identifier."""

    __tablename__ = "external_prices"
    __metatable_description__ = (
        "One row per asset and day. Daily prices of stocks, currencies and other assets from "
        "outside data providers: open, high, low, close, volume and average price."
    )
    __metatable_concept_name__ = "Daily Asset Price"
    __metatable_labels__ = ["prices", "market-data"]
    __metatable_example_queries__ = [
        {
            "name": "What is the last closing price of each asset?",
            "description": "Days that the provider filled in without a trade are left out.",
            "sql": (
                "SELECT DISTINCT ON (asset_identifier) asset_identifier, time_index, close\n"
                "FROM mainsequence_markets.external_prices\n"
                "WHERE close IS NOT NULL\n"
                "  AND interpolated IS NOT TRUE\n"
                "ORDER BY asset_identifier, time_index DESC"
            ),
        },
    ]
    __time_index_name__: ClassVar[str] = "time_index"
    __cadence__: ClassVar[str] = "1d"
    __index_names__: ClassVar[list[str]] = ["time_index", ASSET_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time of the price bar.",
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
            "description": "Asset that has this price.",
        },
    )
    open_time: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Open time",
            "description": "UTC time at which the bar starts; null when not stated.",
        },
    )
    open: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Open",
            "description": (
                "First price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    high: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "High",
            "description": (
                "Highest price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    low: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Low",
            "description": (
                "Lowest price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    close: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Close",
            "description": (
                "Last price of the bar, in the asset's quote currency; null when not known."
            ),
        },
    )
    volume: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Volume",
            "description": "Units traded in the bar; null when not known.",
        },
    )
    trade_count: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Trade count",
            "description": "Number of trades in the bar; null when not known.",
        },
    )
    vwap: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "VWAP",
            "description": (
                "Average price of the bar weighted by volume, in the asset's quote currency; null "
                "when not known."
            ),
        },
    )
    interpolated: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        info={
            "label": "Interpolated",
            "description": (
                "True when the provider filled the bar without a trade; null when not stated."
            ),
        },
    )


class ExternalPricesInstance(TimeIndexInstance):
    """The base of an owner's own ``external_prices`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = ExternalPricesStorage


class InterpolatedPricesInstance(TimeIndexInstance):
    """The base of a producer's interpolated-price table, one per configuration.

    Its key is :func:`interpolated_prices_instance_key` of the configuration and its
    ``__cadence__`` the configuration's upsample frequency::

        class DailyInterpolatedPrices(InterpolatedPricesInstance, ProviderBase):
            __instance_key__ = interpolated_prices_instance_key(
                source_table=DailyBars.__table__.fullname,
                source_cadence="1d",
                upsample_frequency_id="1d",
                intraday_bar_interpolation_rule="ffill",
            )
            __metatable_namespace__ = "my_provider"
            __cadence__ = "1d"

    ``InterpolatedPrices`` refuses any other table for that configuration.
    """

    __abstract__ = True
    __core_storage__ = InterpolatedPricesStorage


__all__ = [
    "ExternalPricesInstance",
    "ExternalPricesStorage",
    "InterpolatedPricesInstance",
    "InterpolatedPricesStorage",
    "interpolated_prices_instance_key",
]
