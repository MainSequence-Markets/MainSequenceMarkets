"""Virtual-fund time-index-table output contracts."""

from __future__ import annotations

import datetime
import uuid
from typing import ClassVar

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, SmallInteger, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.accounts import AccountHoldingsSetTable, AccountTable
from msm.storage_instances import TimeIndexInstance
from msm.models.assets.core import AssetTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION
from msm.models.accounts.virtual_funds import VirtualFundHoldingsSetTable, VirtualFundTable


class VirtualFundHoldingsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Virtual-fund allocations keyed by virtual fund UID and held asset."""

    __tablename__ = "virtual_fund_holdings"
    __metatable_description__ = (
        "One row per virtual fund, asset and time. The part of its account's position in each "
        "asset that belongs to the fund, and whether it is long or short. Added each time the "
        "account's holdings are allocated."
    )
    __metatable_concept_name__ = "Virtual Fund Holding"
    __metatable_labels__ = ["accounts", "portfolios", "positions"]
    __metatable_example_queries__ = [
        {
            "name": (
                "What did each virtual fund hold when it was last given part of its account?"
            ),
            "description": (
                "The positions of each fund's last snapshot, negative when short."
            ),
            "sql": (
                "WITH latest AS (\n"
                "  SELECT DISTINCT ON (virtual_fund_uid) uid, virtual_fund_uid, time_index\n"
                "  FROM mainsequence_markets.virtual_fund_holdings_set\n"
                "  ORDER BY virtual_fund_uid, time_index DESC\n"
                ")\n"
                "SELECT f.unique_identifier AS virtual_fund, l.time_index, h.asset_identifier,\n"
                "  h.allocated_quantity * h.direction AS signed_quantity\n"
                "FROM latest AS l\n"
                "JOIN mainsequence_markets.virtual_fund AS f ON f.uid = l.virtual_fund_uid\n"
                "JOIN mainsequence_markets.virtual_fund_holdings AS h\n"
                "  ON h.virtual_fund_uid = l.virtual_fund_uid AND h.virtual_fund_holdings_set_uid = l.uid\n"
                "ORDER BY f.unique_identifier, h.asset_identifier"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint("direction IN (1, -1)", name="ck_virtual_fund_holdings_direction"),
        # The unique index leads with time_index; these serve one fund's rows from one
        # source holdings set, and the foreign keys that reference them.
        Index(None, "virtual_fund_uid", "source_account_holdings_set_uid"),
        Index(None, "source_account_holdings_set_uid"),
        Index(None, "virtual_fund_holdings_set_uid"),
    )
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        "virtual_fund_uid",
        ASSET_IDENTIFIER_DIMENSION,
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": (
                "UTC time at which the fund held the position; the same for all positions of one "
                "snapshot."
            ),
        },
    )
    virtual_fund_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{VirtualFundTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Virtual fund UID",
            "description": "Virtual fund that the position belongs to.",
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
            "description": "Asset that is held.",
        },
    )
    virtual_fund_holdings_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{VirtualFundHoldingsSetTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Virtual fund holdings set UID",
            "description": "Snapshot of the fund that this holding belongs to.",
        },
    )
    source_account_holdings_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountHoldingsSetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Source account holdings set UID",
            "description": "Snapshot of the account that the units were taken from.",
        },
    )
    allocated_quantity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Allocated quantity",
            "description": (
                "Units of the account that belong to the fund, always positive; the direction "
                "says whether they are long or short."
            ),
        },
    )
    allocation_strategy: Mapped[str] = mapped_column(
        String(64),
        default="explicit",
        nullable=False,
        info={
            "label": "Allocation strategy",
            "description": (
                "Rule that divided the account's holdings, such as proportional_attribution; "
                "explicit when the units were given directly."
            ),
        },
    )
    direction: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        nullable=False,
        info={
            "label": "Direction",
            "description": "1 for a long position, -1 for a short one.",
        },
    )
    target_trade_time: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Target trade time",
            "description": (
                "UTC time at which the trade is wanted or expected; null when there is none."
            ),
        },
    )
    extra_details: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Extra details",
            "description": (
                "Further facts about the position from its source, as JSON; null when there are "
                "none."
            ),
        },
    )


OWNER_TYPE_FUND = "fund"
OWNER_TYPE_DIRECT = "direct"


class AccountAllocationLinesStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """The lines of one allocation of an account's holdings: target, assigned, per owner."""

    __tablename__ = "account_allocation_lines"
    __metatable_description__ = (
        "One row per allocation of an account's holdings, owner and asset, where the owner is a "
        "virtual fund or the account itself. What each owner should hold and what it was "
        "assigned; the difference is what it would trade. Added each time holdings are allocated."
    )
    __metatable_concept_name__ = "Account Holding Allocation"
    __metatable_labels__ = ["accounts", "allocation", "positions"]
    __metatable_example_queries__ = [
        {
            "name": (
                "What does each investment account still have to buy or sell to reach its targets?"
            ),
            "description": (
                "Target minus assigned units in the last allocation, per asset and owner: positive "
                "is to buy, negative is to sell. An owner without a fund is the account itself."
            ),
            "sql": (
                "WITH latest AS (\n"
                "  SELECT DISTINCT ON (account_uid) account_uid, holdings_set_uid, time_index\n"
                "  FROM mainsequence_markets.account_allocation_lines\n"
                "  ORDER BY account_uid, time_index DESC\n"
                ")\n"
                "SELECT a.unique_identifier AS account, f.unique_identifier AS virtual_fund, n.asset_identifier,\n"
                "  n.target_quantity * n.target_direction\n"
                "    - n.assigned_quantity * n.assigned_direction AS quantity_to_trade\n"
                "FROM latest AS l\n"
                "JOIN mainsequence_markets.account_allocation_lines AS n\n"
                "  ON n.account_uid = l.account_uid\n"
                "  AND n.holdings_set_uid = l.holdings_set_uid\n"
                "  AND n.time_index = l.time_index\n"
                "JOIN mainsequence_markets.account AS a ON a.uid = n.account_uid\n"
                "LEFT JOIN mainsequence_markets.virtual_fund AS f ON f.uid = n.virtual_fund_uid\n"
                "WHERE n.target_quantity * n.target_direction <> n.assigned_quantity * n.assigned_direction\n"
                "ORDER BY a.unique_identifier, f.unique_identifier, n.asset_identifier"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint(
            f"owner_type IN ('{OWNER_TYPE_FUND}', '{OWNER_TYPE_DIRECT}')",
            name="ck_account_allocation_lines_owner_type",
        ),
        CheckConstraint(
            f"(owner_type = '{OWNER_TYPE_FUND}' AND virtual_fund_uid IS NOT NULL "
            "AND owner_uid = virtual_fund_uid) OR "
            f"(owner_type = '{OWNER_TYPE_DIRECT}' AND virtual_fund_uid IS NULL "
            "AND owner_uid = account_uid)",
            name="ck_account_allocation_lines_owner_reference",
        ),
        CheckConstraint(
            "target_quantity >= 0 AND assigned_quantity >= 0",
            name="ck_account_allocation_lines_quantities",
        ),
        CheckConstraint(
            "target_direction IN (1, -1) AND assigned_direction IN (1, -1)",
            name="ck_account_allocation_lines_directions",
        ),
        # The unique index leads with time_index; these serve one account's lines and the
        # foreign keys that reference the account, its holdings sets and its funds.
        Index(None, "account_uid", "time_index"),
        Index(None, "holdings_set_uid"),
        Index(None, "virtual_fund_uid"),
    )
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        "holdings_set_uid",
        "owner_type",
        "owner_uid",
        ASSET_IDENTIFIER_DIMENSION,
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time of the holdings that were allocated.",
        },
    )
    holdings_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountHoldingsSetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Holdings set UID",
            "description": (
                "Snapshot of the account whose holdings were allocated. Each is allocated once."
            ),
        },
    )
    owner_type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        info={
            "label": "Owner type",
            "description": (
                "Who the line is for: fund for a virtual fund, direct for what the account holds "
                "outside its funds."
            ),
        },
    )
    owner_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        info={
            "label": "Owner UID",
            "description": (
                "Uid of the owner: the virtual fund, or the account when the line is direct."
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
            "description": "Asset that the line is about.",
        },
    )
    account_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Account UID",
            "description": "Account whose holdings were allocated.",
        },
    )
    virtual_fund_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{VirtualFundTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=True,
        info={
            "label": "Virtual fund UID",
            "description": "Virtual fund that owns the units; null when the line is direct.",
        },
    )
    target_quantity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Target quantity",
            "description": (
                "Units the owner should hold, always positive. Zero when it has units of an asset "
                "it should not hold."
            ),
        },
    )
    target_direction: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        nullable=False,
        info={
            "label": "Target direction",
            "description": "Side of the target: 1 for long, -1 for short.",
        },
    )
    assigned_quantity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Assigned quantity",
            "description": (
                "Units of the account given to the owner, always positive. Zero when it gets none "
                "of an asset it should hold."
            ),
        },
    )
    assigned_direction: Mapped[int] = mapped_column(
        SmallInteger,
        default=1,
        nullable=False,
        info={
            "label": "Assigned direction",
            "description": "Side of the units given: 1 for long, -1 for short.",
        },
    )
    allocation_strategy: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Allocation strategy",
            "description": (
                "Rule that divided the account's holdings, such as proportional_attribution."
            ),
        },
    )
    extra_details: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Extra details",
            "description": (
                "Version of the rule, the targets used and a digest of the plan, as JSON; null "
                "when not recorded."
            ),
        },
    )


class VirtualFundHoldingsInstance(TimeIndexInstance):
    """The base of an owner's own ``virtual_fund_holdings`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = VirtualFundHoldingsStorage


__all__ = [
    "OWNER_TYPE_DIRECT",
    "OWNER_TYPE_FUND",
    "AccountAllocationLinesStorage",
    "VirtualFundHoldingsInstance",
    "VirtualFundHoldingsStorage",
]
