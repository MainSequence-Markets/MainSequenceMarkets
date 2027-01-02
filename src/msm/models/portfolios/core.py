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

from msm.models.indices import IndexTable
from msm.models.calendars import CalendarTable
from msm.models.portfolios.signals import SignalMetadataTable


class PortfolioTable(MarketsMetaTableMixin, MarketsBase):
    """Portfolio identity and relational configuration metadata."""

    __tablename__ = "portfolio"
    __metatable_description__ = (
        "One row per investment portfolio, such as a strategy or a model portfolio. Its permanent "
        "identity, its calendar, the signal it follows, who manages it, and whether it is still "
        "in use."
    )
    __metatable_concept_name__ = "Investment Portfolio"
    __metatable_labels__ = ["portfolios", "reference-data"]
    __metatable_example_queries__ = [
        {
            "name": (
                "Which investment portfolios are in use, and which signal does each follow?"
            ),
            "description": "A portfolio is in use until the time it was retired.",
            "sql": (
                "SELECT p.unique_identifier, c.unique_identifier AS calendar, p.managed_by, s.signal_description\n"
                "FROM mainsequence_markets.portfolio AS p\n"
                "JOIN mainsequence_markets.calendar AS c ON c.uid = p.calendar_uid\n"
                "LEFT JOIN mainsequence_markets.signal_metadata AS s ON s.signal_uid = p.signal_uid\n"
                "WHERE p.retired_at IS NULL OR p.retired_at > now()\n"
                "ORDER BY p.unique_identifier"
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
            "calendar_uid",
        ),
        Index(
            None,
            "published_index_uid",
        ),
        Index(
            None,
            "signal_uid",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the portfolio.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the portfolio, unique and permanent; its values and weights name "
                "the portfolio by it."
            ),
        },
    )
    calendar_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{CalendarTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Calendar UID",
            "description": "Calendar that decides on which days the portfolio runs.",
        },
    )
    published_index_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{IndexTable.__table__.fullname}.uid",
            ondelete="SET NULL",
        ),
        nullable=True,
        info={
            "label": "Published index UID",
            "description": (
                "Index under which the portfolio is also published; null when it is not published "
                "as an index."
            ),
        },
    )
    portfolio_weights_table_update_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Portfolio weights table update UID",
            "description": (
                "Uid, in the MetaTables catalog, of the update that writes its weights; null "
                "before the first run."
            ),
        },
    )
    signal_weights_table_update_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Signal weights table update UID",
            "description": (
                "Uid, in the MetaTables catalog, of the update that writes the weights of its "
                "signal; null before the first run."
            ),
        },
    )
    signal_uid: Mapped[str | None] = mapped_column(
        String(255),
        ForeignKey(
            f"{SignalMetadataTable.__table__.fullname}.signal_uid",
            ondelete="RESTRICT",
        ),
        nullable=True,
        info={
            "label": "Signal UID",
            "description": "Signal whose weights the portfolio follows; null before it is known.",
        },
    )
    portfolio_table_update_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
        info={
            "label": "Portfolio values table update UID",
            "description": (
                "Uid, in the MetaTables catalog, of the update that writes its values; null "
                "before the first run."
            ),
        },
    )
    backtest_table_price_column_name: Mapped[str] = mapped_column(
        String(20),
        default="close",
        nullable=False,
        info={
            "label": "Backtest table price column name",
            "description": (
                "Column of the price tables that the portfolio is valued with, such as close."
            ),
        },
    )
    managed_by: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Managed by",
            "description": (
                "Who may publish the portfolio's weights and values or delete it: `branch:<uid>` "
                "for the workloads of a code repository branch, `user:<uid>` for a person. "
                "Recorded when it is created. Null means nobody: nothing can be published until "
                "an Organization admin names a manager."
            ),
        },
    )
    retired_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Retired at",
            "description": (
                "UTC time from which the portfolio is no longer used; null while it is. The "
                "accounts that held it keep their history."
            ),
        },
    )


__all__ = ["PortfolioTable"]
