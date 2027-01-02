"""Execution time-index-table output contracts."""

from __future__ import annotations

import datetime
import uuid
from typing import ClassVar

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, ForeignKeyConstraint, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.accounts import AccountTable
from msm.models.assets.core import AssetTable
from msm.models.execution import OrderTable
from msm.storage_instances import TimeIndexInstance


class OrdersStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """An order's state over time, keyed by ``(order_time, order_uid)`` (ADR 0064).

    The order itself, with its account, asset, batch and terms, is its ``Order`` row.
    These rows hold what the venue reports.
    """

    __tablename__ = "order_state"
    __metatable_description__ = (
        "One row per order and time at which the broker or exchange reported on it. The status of "
        "an order over time, how much of it is filled and at what price."
    )
    __metatable_concept_name__ = "Trading Order Status"
    __metatable_labels__ = ["execution", "transactions"]
    __metatable_example_queries__ = [
        {
            "name": "What was the last reported status of each trading order?",
            "description": (
                "The terms of the order with its last report. An order that was never reported on "
                "has no status."
            ),
            "sql": (
                "SELECT DISTINCT ON (o.uid) o.uid AS order_uid, o.account_identifier, o.asset_identifier,\n"
                "  CASE o.order_side WHEN 1 THEN 'buy' WHEN -1 THEN 'sell' END AS side,\n"
                "  o.quantity, s.order_time, s.status, s.filled_quantity, s.filled_price\n"
                "FROM mainsequence_markets.\"order\" AS o\n"
                "LEFT JOIN mainsequence_markets.order_state AS s ON s.order_uid = o.uid\n"
                "ORDER BY o.uid, s.order_time DESC NULLS LAST"
            ),
        },
    ]
    # The unique index leads with order_time; this one serves one order's rows and the
    # foreign key into the order (ADR 0064).
    __table_args__ = (Index(None, "order_uid", "order_time"),)
    __time_index_name__: ClassVar[str] = "order_time"
    __index_names__: ClassVar[list[str]] = ["order_time", "order_uid"]

    order_time: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Order time",
            "description": "UTC time of the report.",
        },
    )
    order_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{OrderTable.__table__.fullname}.uid", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Order UID",
            "description": "Order that the report is about.",
        },
    )
    order_remote_id: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Order remote ID",
            "description": "ID the broker or exchange gave the order; null when not reported.",
        },
    )
    status: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Status",
            "description": (
                "Status of the order at that time, as the broker or exchange reports it; null "
                "when not reported."
            ),
        },
    )
    filled_quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Filled quantity",
            "description": "Units bought or sold so far; null when not reported.",
        },
    )
    filled_price: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Filled price",
            "description": (
                "Average price of the units bought or sold so far; null when not reported."
            ),
        },
    )
    comments: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Comments",
            "description": "Free text about the report; null when there is none.",
        },
    )
    venue_metadata: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Venue metadata",
            "description": (
                "Further facts from the broker or exchange, as JSON; null when there are none."
            ),
        },
    )


class OrderEventsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Timestamped order status events keyed by ``(event_time, order_uid)``."""

    __tablename__ = "order_events"
    __metatable_description__ = (
        "One row per order and event, such as accepted, partly filled or cancelled. The history "
        "of what happened to an order, added as the broker or exchange reports it."
    )
    __metatable_concept_name__ = "Trading Order Event"
    __metatable_labels__ = ["execution", "transactions"]
    # The unique index leads with event_time; this one serves one order's events and the
    # foreign key into the order.
    __table_args__ = (Index(None, "order_uid", "event_time"),)
    __time_index_name__: ClassVar[str] = "event_time"
    __index_names__: ClassVar[list[str]] = ["event_time", "order_uid"]

    event_time: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Event time",
            "description": "UTC time of the event.",
        },
    )
    order_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{OrderTable.__table__.fullname}.uid", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Order UID",
            "description": "Order that the event happened to.",
        },
    )
    order_status: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Order status",
            "description": "Status of the order after the event; null when not reported.",
        },
    )
    event_metadata: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Event metadata",
            "description": (
                "Further facts about the event from the broker or exchange, as JSON; null when "
                "there are none."
            ),
        },
    )


class TradesStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Timestamped trade execution records keyed by ``(trade_time, trade_identifier)``.

    A trade of an order names it by ``order_uid``; the key over ``(order_uid,
    account_identifier, asset_identifier)`` makes its account and asset the order's. A
    trade without an order has a null ``order_uid``, which the key does not check.
    """

    __tablename__ = "trades"
    __metatable_description__ = (
        "One row per executed trade, also called a fill. What an account bought or sold, the "
        "quantity and price, and the commission and settlement cost. Added when the broker or "
        "exchange reports the trade."
    )
    __metatable_concept_name__ = "Executed Trade"
    __metatable_labels__ = ["execution", "transactions"]
    __metatable_example_queries__ = [
        {
            "name": (
                "How much of each asset did each account buy and sell this year, and at what "
                "average price?"
            ),
            "description": (
                "The average price is weighted by quantity. Trades without a side, a quantity or a "
                "price are left out."
            ),
            "sql": (
                "SELECT account_identifier, asset_identifier,\n"
                "  CASE trade_side WHEN 1 THEN 'buy' ELSE 'sell' END AS side,\n"
                "  SUM(quantity) AS quantity,\n"
                "  SUM(quantity * price) / NULLIF(SUM(quantity), 0) AS average_price\n"
                "FROM mainsequence_markets.trades\n"
                "WHERE trade_time >= date_trunc('year', now(), 'UTC')\n"
                "  AND trade_side IN (1, -1)\n"
                "  AND quantity IS NOT NULL\n"
                "  AND price IS NOT NULL\n"
                "GROUP BY account_identifier, asset_identifier, trade_side\n"
                "ORDER BY account_identifier, asset_identifier, side"
            ),
        },
        {
            "name": (
                "How much commission did each account pay on its trades this year?"
            ),
            "description": (
                "One total per account and currency or asset the commission was paid in. Amounts "
                "in different currencies cannot be added."
            ),
            "sql": (
                "SELECT account_identifier, commission_asset_identifier, SUM(commission) AS commission\n"
                "FROM mainsequence_markets.trades\n"
                "WHERE trade_time >= date_trunc('year', now(), 'UTC')\n"
                "  AND commission IS NOT NULL\n"
                "GROUP BY account_identifier, commission_asset_identifier\n"
                "ORDER BY account_identifier, commission_asset_identifier"
            ),
        },
    ]
    # The unique index leads with trade_time; these serve one account's trades and the
    # foreign keys that reference the account and the order.
    __table_args__ = (
        Index(None, "account_identifier", "trade_time"),
        Index(None, "order_uid"),
        ForeignKeyConstraint(
            ["order_uid", "account_identifier", "asset_identifier"],
            [
                f"{OrderTable.__table__.fullname}.uid",
                f"{OrderTable.__table__.fullname}.account_identifier",
                f"{OrderTable.__table__.fullname}.asset_identifier",
            ],
            ondelete="RESTRICT",
        ),
    )
    __time_index_name__: ClassVar[str] = "trade_time"
    __index_names__: ClassVar[list[str]] = ["trade_time", "trade_identifier"]

    trade_time: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Trade time",
            "description": "UTC time at which the trade was executed.",
        },
    )
    trade_identifier: Mapped[str] = mapped_column(
        String,
        nullable=False,
        info={
            "label": "Trade identifier",
            "description": "Key of the trade, unique at its time.",
        },
    )
    account_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{AccountTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Account identifier",
            "description": "Account that bought or sold.",
        },
    )
    order_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Order UID",
            "description": "Order that the trade fills; null when it belongs to no order.",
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
            "description": "Asset that was bought or sold.",
        },
    )
    trade_side: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        info={
            "label": "Trade side",
            "description": "1 for a purchase, -1 for a sale; null when not reported.",
        },
    )
    quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Quantity",
            "description": "Units bought or sold; null when not reported.",
        },
    )
    price: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Price",
            "description": "Price of one unit; null when not reported.",
        },
    )
    commission: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Commission",
            "description": "Commission paid, in the commission asset; null when not reported.",
        },
    )
    commission_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=True,
        info={
            "label": "Commission asset identifier",
            "description": (
                "Asset or currency the commission was paid in; null when there was none."
            ),
        },
    )
    settlement_cost: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Settlement cost",
            "description": (
                "Cost of settling the trade, in the settlement asset; null when not reported."
            ),
        },
    )
    settlement_asset_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=True,
        info={
            "label": "Settlement asset identifier",
            "description": (
                "Asset or currency the settlement cost was paid in; null when there was none."
            ),
        },
    )
    comments: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Comments",
            "description": "Free text about the trade; null when there is none.",
        },
    )
    venue_metadata: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Venue metadata",
            "description": (
                "Further facts from the broker or exchange, as JSON; null when there are none."
            ),
        },
    )


class OrdersInstance(TimeIndexInstance):
    """The base of an owner's own ``order_state`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = OrdersStorage


class OrderEventsInstance(TimeIndexInstance):
    """The base of an owner's own ``order_events`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = OrderEventsStorage


class TradesInstance(TimeIndexInstance):
    """The base of an owner's own ``trades`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = TradesStorage


__all__ = [
    "OrderEventsInstance",
    "OrderEventsStorage",
    "OrdersInstance",
    "OrdersStorage",
    "TradesInstance",
    "TradesStorage",
]
