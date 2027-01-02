from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import DateTime, ForeignKey, Index, String, false
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)

from .allocation_models import AccountAllocationModelTable
from .groups import AccountGroupTable


class AccountTable(MarketsMetaTableMixin, MarketsBase):
    """Client account or execution account registered as a markets MetaTable."""

    __tablename__ = "account"
    __metatable_description__ = (
        "One row per investment account: a client, strategy or broker account that holds and "
        "trades assets. Its name, its group, and whether it is active or only simulated."
    )
    __metatable_concept_name__ = "Investment Account"
    __metatable_labels__ = ["accounts", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
        Index(
            None,
            "account_name",
        ),
        Index(
            None,
            "account_is_active",
        ),
        Index(
            None,
            "account_group_uid",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the account.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the account, unique and permanent; its orders and trades name "
                "the account by it."
            ),
        },
    )
    account_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Account name",
            "description": "Name of the account shown to people.",
        },
    )
    is_paper: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
        info={
            "label": "Is paper",
            "description": "Whether the account is simulated and holds no real assets.",
        },
    )

    # mock_att: Mapped[bool] = mapped_column(
    #     default=True,
    #     nullable=False,
    #     info={
    #         "label": "Is Paper",
    #         "description": "Whether the account is a paper or simulated account.",
    #     },
    # )

    account_is_active: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
        info={
            "label": "Account is active",
            "description": "Whether the account is in use.",
        },
    )
    account_group_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountGroupTable.__table__.fullname}.uid",
            ondelete="SET NULL",
        ),
        nullable=True,
        info={
            "label": "Account group UID",
            "description": "Group the account belongs to; null when it is in none.",
        },
    )
    holdings_storage_table_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Holdings storage table UID",
            "description": (
                "Uid, in the MetaTables catalog, of the table with the history of its holdings; "
                "null when it is the standard one."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the account, as JSON; null when there are none."
            ),
        },
    )


class AccountTargetAllocationTable(MarketsMetaTableMixin, MarketsBase):
    """Account-level target allocation mandate tracked through position sets."""

    __tablename__ = "account_target_allocation"
    __metatable_description__ = (
        "One row per target allocation of an account: the allocation model an investment account "
        "follows, and whether it still does."
    )
    __metatable_concept_name__ = "Account Target Allocation"
    __metatable_labels__ = ["accounts", "allocation", "positions"]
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
            "account_allocation_model_uid",
        ),
        Index(
            None,
            "is_active",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the target allocation.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the target allocation, unique and permanent, used to find and "
                "join it."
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
            "description": "Account that should follow the allocation model.",
        },
    )
    account_allocation_model_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AccountAllocationModelTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Account allocation model UID",
            "description": "Allocation model that the account follows.",
        },
    )
    display_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Display name",
            "description": "Name shown to people; null when it has none.",
        },
    )
    is_active: Mapped[bool] = mapped_column(
        default=True,
        nullable=False,
        info={
            "label": "Is active",
            "description": "Whether the account follows it now.",
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": (
                "System or provider that the target allocation came from; null when not stated."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the target allocation, as JSON; null when there are none."
            ),
        },
    )


class AccountHoldingsSetTable(MarketsMetaTableMixin, MarketsBase):
    """Concrete source holdings snapshot for an account."""

    __tablename__ = "account_holdings_set"
    __metatable_description__ = (
        "One row per account and time at which its holdings were recorded. One snapshot of "
        "everything an investment account holds, also when it holds nothing."
    )
    __metatable_concept_name__ = "Account Holdings Snapshot"
    __metatable_labels__ = ["accounts", "positions"]
    __metatable_example_queries__ = [
        {
            "name": "Which investment accounts hold nothing now?",
            "description": (
                "The accounts whose last snapshot records that they held nothing. A snapshot that "
                "has no positions and does not say so was never finished, and is skipped."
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
                "SELECT a.unique_identifier, a.account_name, l.time_index\n"
                "FROM latest AS l\n"
                "JOIN mainsequence_markets.account AS a ON a.uid = l.account_uid\n"
                "WHERE NOT EXISTS (\n"
                "  SELECT 1 FROM mainsequence_markets.account_holdings AS h\n"
                "  WHERE h.account_uid = l.account_uid AND h.holdings_set_uid = l.uid\n"
                ")\n"
                "ORDER BY a.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        Index(
            None,
            "account_uid",
        ),
        Index(
            None,
            "time_index",
        ),
        Index(
            None,
            "account_uid",
            "time_index",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the holdings snapshot.",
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
            "description": "Account whose holdings were recorded.",
        },
    )
    time_index: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time at which the account held this.",
        },
    )
    source_storage_table_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Source storage table UID",
            "description": (
                "Uid, in the MetaTables catalog, of the table the holdings were taken from; null "
                "when not stated."
            ),
        },
    )
    is_flat: Mapped[bool] = mapped_column(
        default=False,
        server_default=false(),
        nullable=False,
        info={
            "label": "Is flat",
            "description": (
                "True when it was recorded that the account held nothing at this time. It tells "
                "that apart from a snapshot whose positions were never written."
            ),
        },
    )


class PositionSetTable(MarketsMetaTableMixin, MarketsBase):
    """Concrete target-position snapshot for an account target allocation."""

    __tablename__ = "position_set"
    __metatable_description__ = (
        "One row per target allocation and time at which its targets were set. One snapshot of "
        "what an investment account should hold."
    )
    __metatable_concept_name__ = "Account Target Snapshot"
    __metatable_labels__ = ["accounts", "allocation", "positions"]
    __table_args__ = (
        Index(
            None,
            "account_target_allocation_uid",
        ),
        Index(
            None,
            "position_set_time",
        ),
        Index(
            None,
            "account_target_allocation_uid",
            "position_set_time",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the target snapshot.",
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
            "description": "Target allocation whose targets were set.",
        },
    )
    position_set_time: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Position set time",
            "description": "UTC time from which these targets apply.",
        },
    )
    source: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Source",
            "description": "System or provider that the targets came from; null when not stated.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Further attributes of the snapshot, as JSON; null when there are none."
            ),
        },
    )


__all__ = [
    "AccountHoldingsSetTable",
    "AccountTable",
    "AccountTargetAllocationTable",
    "PositionSetTable",
]
