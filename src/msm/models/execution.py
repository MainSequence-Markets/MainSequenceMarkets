from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, ForeignKeyConstraint, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .accounts import AccountTable
from .assets.core import AssetTable


class OrderManagerTable(MarketsMetaTableMixin, MarketsBase):
    """Order-manager or rebalance execution batch row."""

    __tablename__ = "order_manager"
    __metatable_description__ = (
        "One row per batch of orders sent together for an account, such as those of one "
        "rebalance. When the batch should trade, when it was received and when it ended."
    )
    __metatable_concept_name__ = "Order Batch"
    __metatable_labels__ = ["execution", "transactions"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
        Index(
            None,
            "target_account_uid",
        ),
        Index(
            None,
            "status",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the order batch.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the batch, unique and permanent, used to find and join it."
            ),
        },
    )
    target_account_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Target account UID",
            "description": "Account that the orders are for.",
        },
    )
    target_time: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Target time",
            "description": "UTC time at which the batch should trade.",
        },
    )
    order_received_time: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Order received time",
            "description": "UTC time at which the batch was received; null when not recorded.",
        },
    )
    execution_end: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Execution end",
            "description": "UTC time at which the batch ended; null while it has not.",
        },
    )
    status: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
        info={
            "label": "Status",
            "description": "State of the batch; null when not recorded.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the batch, as JSON; null when there are none.",
        },
    )


class OrderTable(MarketsMetaTableMixin, MarketsBase):
    """One order: its account, asset, batch and the terms it was created with (ADR 0064).

    ``uid`` is the order's own UUID, minted by the application that creates it and
    unique across accounts. A row never changes once written: what the venue reports
    over time is ``order_state``, and a replaced order is a new order that names the one it
    replaces. ``order_state``, ``order_events`` and ``trades`` reference it by ``uid``; a
    trade by ``(uid, account_identifier, asset_identifier)``, so a trade under an order
    has the order's account and asset.
    """

    __tablename__ = "order"
    __metatable_description__ = (
        "One row per order to buy or sell an asset for an account, with the terms it was created "
        "with: side, type, quantity, limit price and expiry."
    )
    __metatable_concept_name__ = "Trading Order"
    __metatable_labels__ = ["execution", "transactions"]
    __table_args__ = (
        Index(None, "uid", "account_identifier", "asset_identifier", unique=True),
        Index(None, "account_identifier"),
        Index(None, "order_manager_identifier"),
        Index(None, "replaces_order_uid"),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": (
                "Permanent ID of the order, created by the application that places it."
            ),
        },
    )
    account_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{AccountTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Account identifier",
            "description": "Account that buys or sells.",
        },
    )
    asset_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{AssetTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Asset identifier",
            "description": "Asset that is bought or sold.",
        },
    )
    order_manager_identifier: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(
            f"{OrderManagerTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"
        ),
        nullable=True,
        info={
            "label": "Order manager identifier",
            "description": "Batch the order was sent in; null when it was sent alone.",
        },
    )
    replaces_order_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Replaces order UID",
            "description": (
                "Order that this one replaces, of the same account and asset; null when it "
                "replaces none."
            ),
        },
    )
    order_side: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        info={
            "label": "Order side",
            "description": "1 to buy, -1 to sell; null when not recorded.",
        },
    )
    order_type: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Order type",
            "description": "Type of order, such as market or limit; null when not recorded.",
        },
    )
    quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Quantity",
            "description": "Units of the asset to buy or sell; null when not recorded.",
        },
    )
    limit_price: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Limit price",
            "description": "Worst price accepted; null when the order has no limit.",
        },
    )
    time_in_force: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Time in force",
            "description": (
                "How long the order stays open, such as day or until cancelled; null when not "
                "recorded."
            ),
        },
    )
    expires_time: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Expires time",
            "description": "UTC time at which the order expires; null when it does not.",
        },
    )
    client_order_id: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
        info={
            "label": "Client order ID",
            "description": (
                "ID of the order that was sent to the broker or exchange; null when none was sent."
            ),
        },
    )


# A replacement names an order of its own account and asset. The key has no ON DELETE
# action, so it is checked at the end of each statement: deleting an account's orders
# deletes an order and its replacement in one statement. It targets the table's own
# unique index, which PostgreSQL needs before the key, so the key is added after it.
OrderTable.__table__.append_constraint(
    ForeignKeyConstraint(
        ["replaces_order_uid", "account_identifier", "asset_identifier"],
        [
            OrderTable.__table__.c.uid,
            OrderTable.__table__.c.account_identifier,
            OrderTable.__table__.c.asset_identifier,
        ],
        use_alter=True,
    )
)


__all__ = [
    "OrderManagerTable",
    "OrderTable",
]
