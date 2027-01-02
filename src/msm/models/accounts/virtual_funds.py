from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from msm.models.accounts import (
    AccountHoldingsSetTable,
    AccountTable,
    AccountTargetAllocationTable,
)
from msm.models.portfolios import PortfolioTable


class VirtualFundTable(MarketsMetaTableMixin, MarketsBase):
    """Account-owned virtual-fund allocation view targeting a portfolio."""

    __tablename__ = "virtual_fund"
    __metatable_description__ = (
        "One row per virtual fund: the part of an investment account that follows one portfolio. "
        "It is a view of the account and holds no assets of its own."
    )
    __metatable_concept_name__ = "Virtual Fund"
    __metatable_labels__ = ["accounts", "portfolios", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": (
                "Which portfolio does each part of an investment account follow now?"
            ),
            "description": (
                "The virtual funds of the target allocations that the accounts follow now."
            ),
            "sql": (
                "SELECT a.unique_identifier AS account, f.unique_identifier AS virtual_fund,\n"
                "  p.unique_identifier AS portfolio\n"
                "FROM mainsequence_markets.virtual_fund AS f\n"
                "JOIN mainsequence_markets.account AS a ON a.uid = f.account_uid\n"
                "JOIN mainsequence_markets.account_target_allocation AS t\n"
                "  ON t.uid = f.account_target_allocation_uid\n"
                "JOIN mainsequence_markets.portfolio AS p ON p.uid = f.target_portfolio_uid\n"
                "WHERE t.is_active\n"
                "ORDER BY a.unique_identifier, f.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
        Index(
            None,
            "account_uid",
        ),
        Index(
            None,
            "target_portfolio_uid",
        ),
        Index(
            None,
            "account_target_allocation_uid",
            "target_portfolio_uid",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the virtual fund.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the fund, unique and permanent, used to find and join it."
            ),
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
            "description": "Account that the fund is a part of.",
        },
    )
    account_target_allocation_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountTargetAllocationTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Account target allocation UID",
            "description": "Target allocation of the account under which the fund exists.",
        },
    )
    target_portfolio_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Target portfolio UID",
            "description": "Portfolio that the fund follows.",
        },
    )


class VirtualFundHoldingsSetTable(MarketsMetaTableMixin, MarketsBase):
    """Allocation set that binds one virtual fund to one source account holdings set."""

    __tablename__ = "virtual_fund_holdings_set"
    __metatable_description__ = (
        "One row per virtual fund and time at which it was given part of its account's holdings. "
        "One snapshot of what the fund holds."
    )
    __metatable_concept_name__ = "Virtual Fund Holdings Snapshot"
    __metatable_labels__ = ["accounts", "portfolios", "positions"]
    __table_args__ = (
        Index(
            None,
            "virtual_fund_uid",
        ),
        Index(
            None,
            "source_account_holdings_set_uid",
        ),
        Index(
            None,
            "virtual_fund_uid",
            "source_account_holdings_set_uid",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the virtual fund snapshot.",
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
            "description": "Fund that was given the holdings.",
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
            "description": "Snapshot of the account that the holdings were taken from.",
        },
    )
    time_index: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time at which the fund held this.",
        },
    )


__all__ = ["VirtualFundHoldingsSetTable", "VirtualFundTable"]
