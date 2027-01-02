"""Account time-index-table output contracts."""

from __future__ import annotations

import datetime
import uuid
from typing import ClassVar

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    SmallInteger,
    String,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, validates
from sqlalchemy.types import Uuid

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.time_index.accounts.constants import (
    TARGET_POSITION_TARGET_TYPES,
    TARGET_POSITION_TARGET_TYPE_SQL,
    TARGET_TYPE_ASSET,
    TARGET_TYPE_PORTFOLIO,
)
from msm.models.accounts import AccountHoldingsSetTable, AccountTable, PositionSetTable
from msm.models.assets.core import AssetTable
from msm.models.portfolios import PortfolioTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION
from msm.storage_instances import TimeIndexInstance


class AccountHoldingsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Account historical holdings keyed by account UID and held asset."""

    __tablename__ = "account_holdings"
    __metatable_description__ = (
        "One row per account, asset and time. The positions an investment account holds: the "
        "quantity of each stock, bond, currency or other asset, and whether it is long or short. "
        "Added each time the account's holdings are recorded."
    )
    __metatable_concept_name__ = "Account Holding"
    __metatable_labels__ = ["accounts", "positions"]
    __metatable_example_queries__ = [
        {
            "name": "What does each investment account hold now?",
            "description": (
                "The positions of each account's last snapshot, negative when short. The last "
                "snapshot can say that the account holds nothing, so the last position alone can "
                "be one it no longer has."
            ),
            "sql": (
                "WITH latest AS (\n"
                "  SELECT DISTINCT ON (s.account_uid) s.uid, s.account_uid, s.time_index\n"
                "  FROM mainsequence_markets.account_holdings_set AS s\n"
                "  WHERE s.is_flat OR EXISTS (\n"
                "    SELECT 1 FROM mainsequence_markets.account_holdings AS h\n"
                "    WHERE h.account_uid = s.account_uid AND h.holdings_set_uid = s.uid\n"
                "  )\n"
                "  ORDER BY s.account_uid, s.time_index DESC\n"
                ")\n"
                "SELECT a.unique_identifier AS account, l.time_index, h.asset_identifier,\n"
                "  h.quantity * h.direction AS signed_quantity\n"
                "FROM latest AS l\n"
                "JOIN mainsequence_markets.account AS a ON a.uid = l.account_uid\n"
                "JOIN mainsequence_markets.account_holdings AS h\n"
                "  ON h.account_uid = l.account_uid AND h.holdings_set_uid = l.uid\n"
                "ORDER BY a.unique_identifier, h.asset_identifier"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint("direction IN (1, -1)", name="ck_account_holdings_direction"),
        # The unique index leads with time_index; these serve one account's or one
        # holdings set's rows, and the foreign keys that reference both.
        Index(None, "account_uid", "time_index"),
        Index(None, "holdings_set_uid"),
    )
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        "account_uid",
        ASSET_IDENTIFIER_DIMENSION,
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": (
                "UTC time at which the account held the position; the same for all positions of "
                "one snapshot."
            ),
        },
    )
    account_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Account UID",
            "description": "Account that holds the position.",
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
    holdings_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountHoldingsSetTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Holdings set UID",
            "description": "Snapshot of the account that this holding belongs to.",
        },
    )
    is_trade_snapshot: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
        info={
            "label": "Is trade snapshot",
            "description": "Whether the snapshot was taken for a trade; null when not stated.",
        },
    )
    quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Quantity",
            "description": (
                "Units held, always positive; the direction says whether they are long or short. "
                "Null when not known."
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


class TargetPositionsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Account target allocation rows keyed by position set and target object."""

    __tablename__ = "target_positions"
    __metatable_description__ = (
        "One row per target of an investment account and time: one asset or one portfolio it "
        "should hold, as a share of its value or as a quantity. Added each time the targets are "
        "set."
    )
    __metatable_concept_name__ = "Account Target Position"
    __metatable_labels__ = ["accounts", "allocation", "positions"]
    __metatable_example_queries__ = [
        {
            "name": (
                "What should each investment account hold, according to its latest targets?"
            ),
            "description": (
                "One row per asset or portfolio, as a share of the account's value or as a number "
                "of units. Only the allocation the account follows now counts."
            ),
            "sql": (
                "WITH latest AS (\n"
                "  SELECT DISTINCT ON (t.account_uid) t.account_uid, s.uid, s.position_set_time\n"
                "  FROM mainsequence_markets.position_set AS s\n"
                "  JOIN mainsequence_markets.account_target_allocation AS t\n"
                "    ON t.uid = s.account_target_allocation_uid\n"
                "  WHERE t.is_active\n"
                "  ORDER BY t.account_uid, s.position_set_time DESC, s.uid DESC\n"
                ")\n"
                "SELECT a.unique_identifier AS account, l.position_set_time, p.target_type,\n"
                "  COALESCE(x.unique_identifier, f.unique_identifier) AS target,\n"
                "  p.weight_notional_exposure, p.single_asset_quantity\n"
                "FROM latest AS l\n"
                "JOIN mainsequence_markets.account AS a ON a.uid = l.account_uid\n"
                "JOIN mainsequence_markets.target_positions AS p ON p.position_set_uid = l.uid\n"
                "LEFT JOIN mainsequence_markets.asset AS x ON x.uid = p.asset_uid\n"
                "LEFT JOIN mainsequence_markets.portfolio AS f ON f.uid = p.portfolio_uid\n"
                "ORDER BY a.unique_identifier, p.target_type, target"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint(
            f"target_type IN ({TARGET_POSITION_TARGET_TYPE_SQL})",
            name="ck_target_positions_target_type",
        ),
        CheckConstraint(
            "("
            f"target_type = '{TARGET_TYPE_ASSET}' AND asset_uid IS NOT NULL "
            "AND portfolio_uid IS NULL AND target_uid = asset_uid"
            ") OR ("
            f"target_type = '{TARGET_TYPE_PORTFOLIO}' AND portfolio_uid IS NOT NULL "
            "AND asset_uid IS NULL AND target_uid = portfolio_uid"
            ")",
            name="ck_target_positions_target_reference",
        ),
        CheckConstraint(
            "("
            "CASE WHEN weight_notional_exposure IS NOT NULL THEN 1 ELSE 0 END"
            ") + ("
            "CASE WHEN single_asset_quantity IS NOT NULL THEN 1 ELSE 0 END"
            ") = 1",
            name="ck_target_positions_single_exposure",
        ),
        Index(None, "asset_uid"),
        Index(None, "portfolio_uid"),
        Index(None, "position_set_uid", "target_type", "target_uid"),
    )
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = [
        "time_index",
        "position_set_uid",
        "target_type",
        "target_uid",
    ]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time from which the target applies.",
        },
    )
    position_set_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{PositionSetTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Position set UID",
            "description": "Snapshot of the account's targets that this target belongs to.",
        },
    )
    target_type: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Target type",
            "description": "What should be held: asset or portfolio.",
        },
    )
    target_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        info={
            "label": "Target UID",
            "description": "Uid of the asset or portfolio that should be held.",
        },
    )
    asset_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=True,
        info={
            "label": "Asset UID",
            "description": "Asset that should be held; null when the target is a portfolio.",
        },
    )
    portfolio_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=True,
        info={
            "label": "Portfolio UID",
            "description": "Portfolio that should be held; null when the target is an asset.",
        },
    )
    weight_notional_exposure: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Weight notional exposure",
            "description": (
                "Share of the account's value to hold, as a decimal; null when the target is a "
                "quantity."
            ),
        },
    )
    single_asset_quantity: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Single asset quantity",
            "description": (
                "Units to hold; null when the target is a share of the account's value."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSONB,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the target, as JSON; null when there are none.",
        },
    )

    @validates("target_type")
    def validate_target_type(self, _key: str, value: str) -> str:
        target_type = str(value)
        if target_type not in TARGET_POSITION_TARGET_TYPES:
            allowed = ", ".join(TARGET_POSITION_TARGET_TYPES)
            raise ValueError(f"target_type must be one of: {allowed}.")
        return target_type


class AccountHoldingsInstance(TimeIndexInstance):
    """The base of an owner's own ``account_holdings`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = AccountHoldingsStorage


class TargetPositionsInstance(TimeIndexInstance):
    """The base of an owner's own ``target_positions`` table (``msm.storage_instances``)."""

    __abstract__ = True
    __core_storage__ = TargetPositionsStorage


__all__ = [
    "AccountHoldingsInstance",
    "AccountHoldingsStorage",
    "TargetPositionsInstance",
    "TargetPositionsStorage",
]
