"""Portfolio time-index-table output contracts."""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Any, ClassVar

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.assets import AssetTable
from msm.models.calendars import CalendarTable
from msm.models.portfolios import PortfolioTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION
from msm_portfolios.time_index.constants import (
    PORTFOLIO_IDENTIFIER_DIMENSION,
)


class PortfolioWeightsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Executed portfolio weights keyed by portfolio identity and held asset."""

    __tablename__ = "portfolio_weights"
    __metatable_description__ = (
        "One row per portfolio, asset and time at which the asset's weight changed. The share of "
        "each asset in the net asset value of an investment portfolio, before and after the "
        "change. Added when the portfolio is calculated."
    )
    __metatable_concept_name__ = "Portfolio Weight"
    __metatable_labels__ = ["portfolios", "positions"]
    __metatable_example_queries__ = [
        {
            "name": (
                "What weight did each asset of a portfolio have after its last change?"
            ),
            "description": (
                "An asset has a row only at the times its weight changed, so the last row is taken "
                "per asset and not per portfolio. Assets that were sold are left out."
            ),
            "sql": (
                "SELECT portfolio_identifier, asset_identifier, time_index, weight\n"
                "FROM (\n"
                "  SELECT DISTINCT ON (portfolio_identifier, asset_identifier)\n"
                "    portfolio_identifier, asset_identifier, time_index, weight\n"
                "  FROM mainsequence_markets.portfolio_weights\n"
                "  ORDER BY portfolio_identifier, asset_identifier, time_index DESC\n"
                ") AS last_change\n"
                "WHERE weight <> 0\n"
                "ORDER BY portfolio_identifier, weight DESC"
            ),
        },
    ]
    # The unique index leads with time, so it cannot find one portfolio's rows or
    # its last time without walking other portfolios' rows. This one can (issue 77).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        PORTFOLIO_IDENTIFIER_DIMENSION,
        ASSET_IDENTIFIER_DIMENSION,
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time at which the weight changed.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio that holds the asset.",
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
            "description": "Asset that has the weight.",
        },
    )
    weight: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Weight",
            "description": (
                "Value of the asset divided by the portfolio's net asset value after the change, "
                "as a decimal; null when not known."
            ),
        },
    )
    weight_before: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Weight before",
            "description": "The same share before the change, as a decimal; null when not known.",
        },
    )
    price_current: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Price current",
            "description": (
                "Price the asset was booked at, in its own currency; null when not known."
            ),
        },
    )
    price_before: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Price before",
            "description": "Price at the change before this one; null when there is none.",
        },
    )
    volume_current: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Volume current",
            "description": (
                "Market volume seen at the trade; null when the strategy does not look at volume."
            ),
        },
    )
    volume_before: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Volume before",
            "description": (
                "Market volume at the change before this one; null when there is none."
            ),
        },
    )


class PortfolioCalendarEventsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Published calendar events that strategies may declare as observed inputs."""

    __tablename__ = "portfolio_calendar_events"
    __metatable_description__ = (
        "One row per opening or closing of a market's trading session, with its exact time. "
        "Portfolios use it to decide when to rebalance."
    )
    __metatable_concept_name__ = "Trading Session Event"
    __metatable_labels__ = ["portfolios", "calendars"]
    __metatable_example_queries__ = [
        {
            "name": "When did each market last open and close?",
            "description": (
                "The last opening and closing up to now of each calendar and session, in UTC."
            ),
            "sql": (
                "SELECT calendar_identifier, session_label,\n"
                "  MAX(time_index) FILTER (WHERE event_type = 'market_open') AS last_open,\n"
                "  MAX(time_index) FILTER (WHERE event_type = 'market_close') AS last_close\n"
                "FROM mainsequence_markets.portfolio_calendar_events\n"
                "WHERE time_index <= now()\n"
                "GROUP BY calendar_identifier, session_label\n"
                "ORDER BY calendar_identifier, session_label"
            ),
        },
    ]
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        "calendar_identifier",
        "session_label",
        "event_type",
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Calendar event time",
            "description": "UTC time of the opening or closing.",
        },
    )
    calendar_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{CalendarTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Calendar identifier",
            "description": "Calendar that the session belongs to.",
        },
    )
    session_label: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Session label",
            "description": "Name of the session, such as regular.",
        },
    )
    event_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Event type",
            "description": "What happens: market_open or market_close.",
        },
    )
    local_date: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        info={
            "label": "Local session date",
            "description": "Date of the session in the calendar's timezone, as YYYY-MM-DD.",
        },
    )


class PortfolioRebalanceStateStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Auditable rebalance intent and execution progress by portfolio asset."""

    __tablename__ = "portfolio_rebalance_state"
    __metatable_description__ = (
        "One row per portfolio, asset and step of a rebalance. How far a portfolio has traded "
        "towards its target weights, with the price and quantity of each step. Added when the "
        "portfolio is calculated."
    )
    __metatable_concept_name__ = "Portfolio Rebalance Progress"
    __metatable_labels__ = ["portfolios", "execution"]
    __metatable_example_queries__ = [
        {
            "name": (
                "Which assets does each portfolio still have to trade to finish its rebalance?"
            ),
            "description": (
                "The last step of each asset, when it is not finished. Two rebalances can have a "
                "step at the same time; the one with the newer signal counts."
            ),
            "sql": (
                "SELECT portfolio_identifier, asset_identifier, time_index, execution_status,\n"
                "  target_weight, weight_after, remaining_weight_delta\n"
                "FROM (\n"
                "  SELECT DISTINCT ON (portfolio_identifier, asset_identifier) *\n"
                "  FROM mainsequence_markets.portfolio_rebalance_state\n"
                "  ORDER BY portfolio_identifier, asset_identifier, time_index DESC, target_signal_time_index DESC\n"
                ") AS last_step\n"
                "WHERE execution_status IN ('pending', 'partial')\n"
                "ORDER BY portfolio_identifier, asset_identifier"
            ),
        },
    ]
    # The unique index leads with time, so it cannot find one portfolio's rows without
    # walking other portfolios' rows. This one can: counts, reads and deletes of one
    # portfolio, and the RESTRICT check of a portfolio row's delete (issue 96).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        PORTFOLIO_IDENTIFIER_DIMENSION,
        "rebalance_intent_id",
        ASSET_IDENTIFIER_DIMENSION,
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Execution event time",
            "description": "UTC time of the step.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio that is rebalanced.",
        },
    )
    rebalance_intent_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Rebalance intent ID",
            "description": (
                "Key of the rebalance, calculated from the signal's time and target weights."
            ),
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
            "description": "Asset that is traded towards its target.",
        },
    )
    target_signal_time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Target signal time",
            "description": "UTC time of the signal that set the targets.",
        },
    )
    event_source: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Event source",
            "description": "Input whose new data caused the step, such as prices.",
        },
    )
    execution_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Execution status",
            "description": (
                "State of the rebalance: pending, partial, complete, superseded, cancelled, "
                "expired or rejected."
            ),
        },
    )
    target_weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Target weight",
            "description": "Weight the asset should reach, as a decimal.",
        },
    )
    weight_before: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Weight before",
            "description": "Weight of the asset before the step, as a decimal.",
        },
    )
    weight_after: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Weight after",
            "description": "Weight of the asset after the step, as a decimal.",
        },
    )
    executed_weight_delta: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Executed weight delta",
            "description": (
                "Change of weight in this step, as a decimal: positive buys, negative sells."
            ),
        },
    )
    remaining_weight_delta: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Remaining weight delta",
            "description": "Change of weight still to do after the step, as a decimal.",
        },
    )
    execution_price: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Execution price",
            "description": "Price the asset was traded at; null when nothing was traded.",
        },
    )
    executed_quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Executed quantity",
            "description": (
                "Units traded: positive buys, negative sells; null when nothing was traded."
            ),
        },
    )
    executed_notional: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Executed notional",
            "description": "Value traded, always positive; null when nothing was traded.",
        },
    )
    observed_volume: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Observed volume",
            "description": (
                "Market volume the strategy saw; null when it does not look at volume."
            ),
        },
    )
    observed_available_liquidity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Observed available liquidity",
            "description": (
                "Market liquidity the strategy saw; null when it does not look at liquidity."
            ),
        },
    )
    strategy_state: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        info={
            "label": "Strategy state",
            "description": "What the strategy needs to continue from here, as JSON.",
        },
    )


class PortfoliosStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Canonical portfolio value series keyed by portfolio unique identifier."""

    __tablename__ = "portfolio_values"
    __metatable_description__ = (
        "One row per portfolio and time. The value and return of an investment portfolio over "
        "time, calculated from its accounting ledger. Added when the portfolio is calculated."
    )
    __metatable_concept_name__ = "Portfolio Value"
    __metatable_labels__ = ["portfolios", "performance"]
    __metatable_example_queries__ = [
        {
            "name": "What is the last value of each investment portfolio?",
            "description": (
                "The value starts at 1 when the portfolio starts. It says whether an asset was "
                "valued at a price that is too old."
            ),
            "sql": (
                "SELECT DISTINCT ON (portfolio_identifier)\n"
                "  portfolio_identifier, time_index, close, valuation_stale\n"
                "FROM mainsequence_markets.portfolio_values\n"
                "WHERE close IS NOT NULL\n"
                "ORDER BY portfolio_identifier, time_index DESC"
            ),
        },
        {
            "name": "What did each investment portfolio return in each month?",
            "description": (
                "The last value of each month divided by the last value of the month before. The "
                "first month has no return."
            ),
            "sql": (
                "WITH month_end AS (\n"
                "  SELECT DISTINCT ON (portfolio_identifier, date_trunc('month', time_index, 'UTC'))\n"
                "    portfolio_identifier, date_trunc('month', time_index, 'UTC') AS month, close\n"
                "  FROM mainsequence_markets.portfolio_values\n"
                "  WHERE close IS NOT NULL\n"
                "  ORDER BY portfolio_identifier, date_trunc('month', time_index, 'UTC'),\n"
                "    time_index DESC\n"
                ")\n"
                "SELECT portfolio_identifier, month, close,\n"
                "  close / NULLIF(LAG(close) OVER (PARTITION BY portfolio_identifier ORDER BY month), 0) - 1\n"
                "    AS monthly_return\n"
                "FROM month_end\n"
                "ORDER BY portfolio_identifier, month"
            ),
        },
    ]
    # The unique index leads with time, so it cannot find one portfolio's rows without
    # walking other portfolios' rows. This one can: counts, reads and deletes of one
    # portfolio, and the RESTRICT check of a portfolio row's delete (issue 96).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = ["time_index", PORTFOLIO_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time the value is for.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio that has this value.",
        },
    )
    close: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Close",
            "description": "Published value of the portfolio; null when not known.",
        },
    )
    return_: Mapped[float | None] = mapped_column(
        "return",
        Float,
        nullable=True,
        info={
            "label": "Return",
            "description": (
                "Return since the row before, as a decimal; zero on the first row. Null when not "
                "known."
            ),
        },
    )
    calculated_close: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Calculated close",
            "description": (
                "Value as calculated, before any published price replaces it; null when not "
                "calculated."
            ),
        },
    )
    close_time: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Close time",
            "description": "UTC time of the market close the value is for; null when not stated.",
        },
    )
    valuation_stale: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        info={
            "label": "Valuation stale",
            "description": (
                "True when an asset was valued at a price older than the portfolio allows. The "
                "asset still counts at that price. Null when it was not checked."
            ),
        },
    )


class PortfolioAnalyticsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Derived portfolio observations with explicit period and source lineage."""

    __tablename__ = "portfolio_analytics"
    __metatable_description__ = (
        "One row per portfolio, period and kind of analysis. The closing value and return of an "
        "investment portfolio per day, week, month or other period, calculated from the "
        "portfolio's values."
    )
    __metatable_concept_name__ = "Portfolio Performance"
    __metatable_labels__ = ["portfolios", "performance"]
    # The unique index leads with time, so it cannot find one portfolio's rows without
    # walking other portfolios' rows. This one can: counts, reads and deletes of one
    # portfolio, and the RESTRICT check of a portfolio row's delete (issue 96).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        PORTFOLIO_IDENTIFIER_DIMENSION,
        "analysis_identifier",
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time of the last portfolio value in the period.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio that is analyzed.",
        },
    )
    analysis_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Analysis identifier",
            "description": (
                "Key of the kind of analysis: its frequency, timezone and way of grouping."
            ),
        },
    )
    close: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Close",
            "description": "Last value of the portfolio in the period; null when there is none.",
        },
    )
    return_: Mapped[float | None] = mapped_column(
        "return",
        Float,
        nullable=True,
        info={
            "label": "Return",
            "description": (
                "Return since the period before, as a decimal; zero for the first period. Null "
                "when not known."
            ),
        },
    )
    source_time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Source time index",
            "description": "UTC time of the portfolio value that was used.",
        },
    )
    period_start: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Period start",
            "description": "UTC start of the period.",
        },
    )
    period_end: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Period end",
            "description": "UTC end of the period.",
        },
    )


_PORTFOLIO_EVENT_LEDGER_DIMENSIONS = [
    PORTFOLIO_IDENTIFIER_DIMENSION,
    "event_identifier",
    "event_revision",
    "record_identifier",
]


class PortfolioEventLedgerStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Authoritative typed records for position-aware portfolio accounting."""

    __tablename__ = "portfolio_event_ledger"
    __metatable_description__ = (
        "One row per entry in a portfolio's accounting ledger: each trade, dividend, split, cost "
        "and other event, and the net asset value before and after it. A correction adds a new "
        "revision. Added when the portfolio is calculated."
    )
    __metatable_concept_name__ = "Portfolio Ledger Entry"
    __metatable_labels__ = ["portfolios", "accounting", "transactions"]
    __metatable_example_queries__ = [
        {
            "name": "What does each investment portfolio hold now, cash included?",
            "description": (
                "The sum of every change of position and cash since the portfolio started. Costs "
                "are paid from its cash, so they count too."
            ),
            "sql": (
                "SELECT portfolio_identifier, asset_identifier, balance_role, quantity_unit,\n"
                "  SUM(quantity_delta) AS quantity\n"
                "FROM mainsequence_markets.portfolio_event_ledger\n"
                "WHERE event_status = 'active'\n"
                "  AND record_kind IN ('position_delta', 'cash_delta', 'cost')\n"
                "GROUP BY portfolio_identifier, asset_identifier, balance_role, quantity_unit\n"
                "HAVING ABS(SUM(quantity_delta)) > 1e-9\n"
                "ORDER BY portfolio_identifier, balance_role, asset_identifier"
            ),
        },
        {
            "name": (
                "How much did each investment portfolio pay in costs each month?"
            ),
            "description": (
                "Costs are booked as negative amounts of a currency; here they are positive."
            ),
            "sql": (
                "SELECT portfolio_identifier, date_trunc('month', time_index, 'UTC') AS month,\n"
                "  asset_identifier AS currency, -SUM(quantity_delta) AS costs\n"
                "FROM mainsequence_markets.portfolio_event_ledger\n"
                "WHERE event_status = 'active'\n"
                "  AND record_kind = 'cost'\n"
                "GROUP BY portfolio_identifier, month, asset_identifier\n"
                "ORDER BY portfolio_identifier, month, asset_identifier"
            ),
        },
    ]
    # The unique index leads with time, so it cannot find one portfolio's rows without
    # walking other portfolios' rows. This one can: counts, reads and deletes of one
    # portfolio, and the RESTRICT check of a portfolio row's delete (issue 96).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        *_PORTFOLIO_EVENT_LEDGER_DIMENSIONS,
    ]
    # The default layout names the lookup index by joining the identity
    # dimensions (70 characters here), which exceeds PostgreSQL's 63-character
    # identifier limit. MetaTables never shortens derived names, so the table
    # declares its own. Keep this name stable: it is the physical index name.
    __storage_layout__: ClassVar[dict] = {
        "version": 1,
        "time_index": {"name": "time_index"},
        "identity_dimensions": _PORTFOLIO_EVENT_LEDGER_DIMENSIONS,
        "index_progress": {"grain": _PORTFOLIO_EVENT_LEDGER_DIMENSIONS},
        "uniqueness": {"columns": ["time_index", *_PORTFOLIO_EVENT_LEDGER_DIMENSIONS]},
        "tail_delete": {"scope_dimensions": _PORTFOLIO_EVENT_LEDGER_DIMENSIONS},
        "secondary_indexes": [
            {
                "name": "portfolio_event_ledger_identity",
                "columns": _PORTFOLIO_EVENT_LEDGER_DIMENSIONS,
            }
        ],
    }
    # The mixin enforces the full time-first grain. An additional unique
    # constraint without time_index prevents TimescaleDB hypertable creation.
    # Cross-time economic identity is checked by the canonical ledger validator
    # and replay comparison, not by another database constraint or table.

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Economic time",
            "description": "UTC time at which the event takes effect.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{PortfolioTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio that the entry belongs to.",
        },
    )
    event_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Event identifier",
            "description": (
                "Key of the event, such as one trade or one dividend; an event has one or more "
                "entries."
            ),
        },
    )
    event_revision: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Event revision",
            "description": "Revision of the event; a correction adds a new one.",
        },
    )
    record_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Record identifier",
            "description": "Key of the entry within its revision.",
        },
    )
    observed_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Observed at",
            "description": "UTC time at which the revision became known.",
        },
    )
    event_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Event type",
            "description": (
                "Kind of event, such as execution for a trade, entitlement or settlement."
            ),
        },
    )
    event_status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Event status",
            "description": "Whether the revision is active or cancels the event.",
        },
    )
    phase: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Event phase",
            "description": (
                "Whether the event comes before, with or after the trades of the same time."
            ),
        },
    )
    event_sequence: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        info={
            "label": "Event sequence",
            "description": "Order of the event among those of the same time.",
        },
    )
    record_sequence: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        info={
            "label": "Record sequence",
            "description": "Order of the entry within its event.",
        },
    )
    event_record_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        info={
            "label": "Event record count",
            "description": "Number of entries a complete event has.",
        },
    )
    event_digest: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Event digest",
            "description": (
                "Digest of all entries of the event, used to check that it is complete."
            ),
        },
    )
    source_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Source identifier",
            "description": "Key of the event at its source.",
        },
    )
    source_revision: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Source revision",
            "description": "Revision of the event at its source.",
        },
    )
    model_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Model identifier",
            "description": "Model that produced the event.",
        },
    )
    model_version: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Model version",
            "description": "Version of that model.",
        },
    )
    supersedes_event_revision: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Superseded revision",
            "description": "Revision that this one corrects; null when it corrects none.",
        },
    )
    causal_event_identifiers: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Causal events",
            "description": (
                "Events that led to this one, as a JSON list; null when there are none."
            ),
        },
    )
    input_state_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Input state identifier",
            "description": "Key of the state of the ledger before the event.",
        },
    )
    ledger_state_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Ledger state identifier",
            "description": "Key of the state of the ledger after the event.",
        },
    )
    terms_version: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Terms version",
            "description": "Version of the instrument's terms that was used; null when none was.",
        },
    )
    valuation_references: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        info={
            "label": "Valuation references",
            "description": "Prices that the portfolio was valued with, as JSON.",
        },
    )
    record_kind: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Record kind",
            "description": "What the entry records, such as a change of position, cash or value.",
        },
    )
    position_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Position identifier",
            "description": "Key of the position that changes; null when none does.",
        },
    )
    obligation_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Obligation identifier",
            "description": (
                "Key of the receivable, payable or delivery that changes; null when none does."
            ),
        },
    )
    state_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "State identifier",
            "description": (
                "Key of the further state that changes, such as a corporate event in progress; "
                "null when none does."
            ),
        },
    )
    asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Asset identifier",
            "description": "Asset whose position or balance changes; null when none does.",
        },
    )
    balance_role: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Balance role",
            "description": (
                "What the balance is: instrument, settled cash, collateral, receivable or "
                "payable; null when no balance changes."
            ),
        },
    )
    quantity_delta: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Quantity delta",
            "description": (
                "Change in quantity, in the quantity unit: positive adds, negative removes; null "
                "when there is none."
            ),
        },
    )
    quantity_unit: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Quantity unit",
            "description": "Unit of the change in quantity; null when there is none.",
        },
    )
    amount_delta: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Amount delta",
            "description": (
                "Change in money, in the amount asset: positive adds, negative removes; null when "
                "there is none."
            ),
        },
    )
    amount_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Amount asset",
            "description": "Currency of the change in money; null when there is none.",
        },
    )
    price: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Price",
            "description": (
                "Price of the trade or event, in the price asset; null when it has none."
            ),
        },
    )
    price_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Price asset",
            "description": "Currency the price is in; null when there is no price.",
        },
    )
    eligible_quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Eligible quantity",
            "description": (
                "Units held that the event applies to, such as those with a right to a dividend; "
                "null when it does not matter."
            ),
        },
    )
    recognized_pnl: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Recognized PnL",
            "description": (
                "Profit or loss of the event, in the portfolio's currency; null on entries that "
                "do not sum up the event."
            ),
        },
    )
    nav_before: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "NAV before",
            "description": (
                "Net asset value of the portfolio before the event, in its currency; null on "
                "entries that do not sum up the event."
            ),
        },
    )
    nav_after: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "NAV after",
            "description": (
                "Net asset value of the portfolio after the event, in its currency; null on "
                "entries that do not sum up the event."
            ),
        },
    )
    valuation_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Valuation asset",
            "description": (
                "Currency the portfolio is valued in; null on entries without a value."
            ),
        },
    )
    state_schema_version: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        info={
            "label": "State schema version",
            "description": "Version of the format of the further state; null when there is none.",
        },
    )
    extension_payload: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Extension payload",
            "description": "Further state of the event, as JSON; null when there is none.",
        },
    )


class PortfolioStateStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Rebuildable valued position, cash, and obligation state projection."""

    __tablename__ = "portfolio_state"
    __metatable_description__ = (
        "One row per portfolio, time and balance, such as a position, cash or a receivable. What "
        "an investment portfolio holds and what it is worth, calculated from its accounting "
        "ledger and stored only by applications that need it: a portfolio's own run adds no rows "
        "here."
    )
    __metatable_concept_name__ = "Portfolio Balance"
    __metatable_labels__ = ["portfolios", "positions", "accounting"]
    # The unique index leads with time, so it cannot find one portfolio's rows without
    # walking other portfolios' rows. This one can: counts, reads and deletes of one
    # portfolio, and the RESTRICT check of a portfolio row's delete (issue 96).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        PORTFOLIO_IDENTIFIER_DIMENSION,
        "state_identifier",
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time at which the portfolio had the balance.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{PortfolioTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio that has the balance.",
        },
    )
    state_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "State identifier",
            "description": (
                "Key of the position, cash balance or other state, the same over time."
            ),
        },
    )
    ledger_state_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Ledger state identifier",
            "description": "Key of the state of the ledger that the row was calculated from.",
        },
    )
    originating_event_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Originating event",
            "description": "Last ledger event that changed the balance.",
        },
    )
    state_kind: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "State kind",
            "description": (
                "What it is: a position, cash, an obligation or further state of an instrument."
            ),
        },
    )
    asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Asset identifier",
            "description": "Asset that is held or owed; null when the state is about no asset.",
        },
    )
    balance_role: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Balance role",
            "description": (
                "Role in the accounts, such as instrument, settled cash, collateral, receivable "
                "or payable; null when it is no balance."
            ),
        },
    )
    quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Quantity",
            "description": (
                "Quantity held, in the quantity unit: negative when short or owed; null when it "
                "has none."
            ),
        },
    )
    quantity_unit: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Quantity unit",
            "description": "Unit of the quantity; null when there is none.",
        },
    )
    value: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Value",
            "description": (
                "Value of the balance in the portfolio's currency; null when it has none."
            ),
        },
    )
    valuation_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Valuation asset",
            "description": "Currency the portfolio is valued in; null when there is no value.",
        },
    )
    is_closed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        info={
            "label": "Is closed",
            "description": "True on the last row of a balance that went to zero.",
        },
    )
    extension_payload: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Extension payload",
            "description": "Further state of an instrument, as JSON; null when there is none.",
        },
    )


class PortfolioCashFlowsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Rebuildable projection of completed cash movements only."""

    __tablename__ = "portfolio_cash_flows"
    __metatable_description__ = (
        "One row per completed cash movement of a portfolio, such as cash from trades, dividends "
        "and coupons, or costs paid. Calculated from its accounting ledger and stored only by "
        "applications that need it: a portfolio's own run adds no rows here."
    )
    __metatable_concept_name__ = "Portfolio Cash Flow"
    __metatable_labels__ = ["portfolios", "accounting", "transactions"]
    # The unique index leads with time, so it cannot find one portfolio's rows without
    # walking other portfolios' rows. This one can: counts, reads and deletes of one
    # portfolio, and the RESTRICT check of a portfolio row's delete (issue 96).
    __table_args__ = (Index(None, PORTFOLIO_IDENTIFIER_DIMENSION, "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        PORTFOLIO_IDENTIFIER_DIMENSION,
        "cash_flow_identifier",
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time at which the cash moved.",
        },
    )
    portfolio_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{PortfolioTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Portfolio identifier",
            "description": "Portfolio whose cash moved.",
        },
    )
    cash_flow_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Cash flow identifier",
            "description": (
                "Key of the cash movement, the same each time the portfolio is calculated."
            ),
        },
    )
    ledger_state_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Ledger state identifier",
            "description": "Key of the state of the ledger that the row was calculated from.",
        },
    )
    event_identifier: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Event identifier",
            "description": "Ledger event that moved the cash, such as a trade or a dividend.",
        },
    )
    cash_flow_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Cash flow type",
            "description": (
                "Kind of movement: trade, income, expense, cost, premium, principal or settlement."
            ),
        },
    )
    asset_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Cash asset",
            "description": "Currency or other asset that moved.",
        },
    )
    amount: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Amount",
            "description": (
                "Amount that moved, in that asset: positive when received, negative when paid."
            ),
        },
    )
    valuation_amount: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Valuation amount",
            "description": (
                "The amount in the portfolio's currency; null when it was not converted."
            ),
        },
    )
    valuation_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Valuation asset",
            "description": (
                "Currency the portfolio is valued in; null when the amount was not converted."
            ),
        },
    )


@dataclass(frozen=True)
class PortfolioDatasetTable:
    """One of the portfolio's own Markets datasets, keyed by ``portfolio_identifier``."""

    key: str
    model: type[Any]

    @property
    def table_name(self) -> str:
        return str(self.model.__table__.name)


PORTFOLIO_DATASET_TABLES: tuple[PortfolioDatasetTable, ...] = (
    PortfolioDatasetTable("weights", PortfolioWeightsStorage),
    PortfolioDatasetTable("values", PortfoliosStorage),
    PortfolioDatasetTable("rebalance_state", PortfolioRebalanceStateStorage),
    PortfolioDatasetTable("analytics", PortfolioAnalyticsStorage),
    PortfolioDatasetTable("event_ledger", PortfolioEventLedgerStorage),
    PortfolioDatasetTable("state", PortfolioStateStorage),
    PortfolioDatasetTable("cash_flows", PortfolioCashFlowsStorage),
)
"""The portfolio's own Markets datasets, keyed by ``portfolio_identifier`` with a
``RESTRICT`` key on ``Portfolio.unique_identifier``, in the order a delete clears them."""


__all__ = [
    "PORTFOLIO_DATASET_TABLES",
    "PORTFOLIO_IDENTIFIER_DIMENSION",
    "PortfolioDatasetTable",
    "PortfolioAnalyticsStorage",
    "PortfolioCashFlowsStorage",
    "PortfolioCalendarEventsStorage",
    "PortfolioEventLedgerStorage",
    "PortfolioRebalanceStateStorage",
    "PortfolioStateStorage",
    "PortfolioWeightsStorage",
    "PortfoliosStorage",
]
