from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .curves import CurveTable


class PricingMarketDataSetTable(MarketsMetaTableMixin, MarketsBase):
    """Named set of market-data sources used together by pricing workflows."""

    __tablename__ = "pricing_market_data_set"
    __metatable_description__ = (
        "One row per set of market data used to price instruments, such as end of day, live or a "
        "stress scenario."
    )
    __metatable_concept_name__ = "Pricing Market Data Set"
    __metatable_labels__ = ["pricing", "market-data"]
    __table_args__ = (
        Index(
            None,
            "set_key",
            unique=True,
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
            "description": "Permanent ID of the market data set.",
        },
    )
    set_key: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Set key",
            "description": (
                "Key of the set, such as default, eod, live or the name of a stress scenario; "
                "unique."
            ),
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the set shown to people.",
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "What the set is for; null when not described.",
        },
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="ACTIVE",
        info={
            "label": "Status",
            "description": "Whether the set may be used for pricing.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the set, as JSON; null when there are none.",
        },
    )


class PricingMarketDataSetBindingTable(MarketsMetaTableMixin, MarketsBase):
    """Binding from a market-data set and pricing concept to a time-index-table output UID."""

    __tablename__ = "pricing_market_data_set_binding"
    __metatable_description__ = (
        "One row per kind of market data in a set, such as discount curves or interest rate "
        "fixings. The table that pricing reads it from."
    )
    __metatable_concept_name__ = "Pricing Data Source"
    __metatable_labels__ = ["pricing", "market-data"]
    __table_args__ = (
        Index(
            None,
            "market_data_set_uid",
            "concept_key",
            unique=True,
        ),
        Index(
            None,
            "concept_key",
        ),
        Index(
            None,
            "storage_table_uid",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the data source.",
        },
    )
    market_data_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{PricingMarketDataSetTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Market data set UID",
            "description": "Set that the data source belongs to.",
        },
    )
    concept_key: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        info={
            "label": "Concept key",
            "description": (
                "Kind of market data, such as discount_curves or interest_rate_index_fixings."
            ),
        },
    )
    storage_table_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        info={
            "label": "Storage table UID",
            "description": "Uid, in the MetaTables catalog, of the table that pricing reads.",
        },
    )
    storage_table_identifier: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Storage table identifier",
            "description": (
                "Name of that table in the catalog, for people; pricing uses the uid. Null when "
                "not recorded."
            ),
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": "System or provider that the choice came from; null when not stated.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the data source, as JSON; null when there are none."
            ),
        },
    )


class PricingMarketDataSetCurveBindingTable(MarketsMetaTableMixin, MarketsBase):
    """Binding from a market-data set valuation role to a curve identity."""

    __tablename__ = "pricing_market_data_set_curve_binding"
    __metatable_description__ = (
        "One row per choice of a curve in a set of market data. The curve used for a currency, "
        "index, asset or issuer, and its role, such as discounting or projection."
    )
    __metatable_concept_name__ = "Pricing Curve Selection"
    __metatable_labels__ = ["pricing", "market-data", "curves"]
    __metatable_example_queries__ = [
        {
            "name": "Which curve discounts cash flows in each set of market data?",
            "description": (
                "The choices in use, with the currency, index, asset or issuer that each applies "
                "to."
            ),
            "sql": (
                "SELECT s.set_key, b.selector_type, b.selector_key, b.quote_side,\n"
                "  c.unique_identifier AS curve\n"
                "FROM mainsequence_markets.pricing_market_data_set_curve_binding AS b\n"
                "JOIN mainsequence_markets.pricing_market_data_set AS s ON s.uid = b.market_data_set_uid\n"
                "JOIN mainsequence_markets.curve AS c ON c.uid = b.curve_uid\n"
                "WHERE b.role_key = 'discount'\n"
                "  AND b.status = 'ACTIVE'\n"
                "  AND s.status = 'ACTIVE'\n"
                "ORDER BY s.set_key, b.selector_type, b.selector_key, b.quote_side"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "market_data_set_uid",
            "binding_key",
            unique=True,
        ),
        Index(
            None,
            "role_key",
        ),
        Index(
            None,
            "selector_type",
            "selector_key",
        ),
        Index(
            None,
            "quote_side",
        ),
        Index(
            None,
            "curve_uid",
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
            "description": "Permanent ID of the curve selection.",
        },
    )
    market_data_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{PricingMarketDataSetTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Market data set UID",
            "description": "Set that the choice belongs to.",
        },
    )
    binding_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Binding key",
            "description": "Key of the choice, made of its role, selector and quote side.",
        },
    )
    role_key: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Role key",
            "description": (
                "What the curve is used for, such as discount, projection or z_spread_base."
            ),
        },
    )
    selector_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Selector type",
            "description": (
                "What the curve is chosen for: a currency, index, asset or issuer, or global for "
                "everything."
            ),
        },
    )
    selector_key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Selector key",
            "description": "The one it is chosen for, such as USD.",
        },
    )
    quote_side: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        info={
            "label": "Quote side",
            "description": (
                "Side of the quotes, such as bid, mid or offer; null when it applies to all."
            ),
        },
    )
    curve_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{CurveTable.__table__.fullname}.uid", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Curve UID",
            "description": "Curve that is used.",
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": "System or provider that the choice came from; null when not stated.",
        },
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        info={
            "label": "Priority",
            "description": "Number reserved for choosing between several curves; not used yet.",
        },
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="ACTIVE",
        info={
            "label": "Status",
            "description": "Whether the choice may be used for pricing.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the choice, as JSON; null when there are none.",
        },
    )


__all__ = [
    "PricingMarketDataSetBindingTable",
    "PricingMarketDataSetCurveBindingTable",
    "PricingMarketDataSetTable",
]
