from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)
from msm.models.portfolios.core import PortfolioTable


class PortfolioGroupTable(MarketsMetaTableMixin, MarketsBase):
    """Reusable many-to-many portfolio classification group."""

    __tablename__ = "portfolio_group"
    __metatable_description__ = (
        "One row per group of portfolios, such as a family of strategies, a client view or a "
        "reporting group."
    )
    __metatable_concept_name__ = "Portfolio Group"
    __metatable_labels__ = ["portfolios", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "unique_identifier",
            unique=True,
        ),
        Index(
            None,
            "display_name",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the portfolio group.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the group, unique and permanent, used to find and join it."
            ),
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the group shown to people.",
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "Which portfolios belong in the group; null when not described.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the group, as JSON; null when there are none.",
        },
    )


class PortfolioGroupMembershipTable(MarketsMetaTableMixin, MarketsBase):
    """Many-to-many membership row between portfolio groups and portfolios."""

    __tablename__ = "portfolio_group_membership"
    __metatable_description__ = (
        "One row per portfolio in a group. Which portfolios belong to which groups; a portfolio "
        "can be in several."
    )
    __metatable_concept_name__ = "Portfolio Group Member"
    __metatable_labels__ = ["portfolios", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "portfolio_group_uid",
            "portfolio_uid",
            unique=True,
        ),
        Index(
            None,
            "portfolio_group_uid",
        ),
        Index(
            None,
            "portfolio_uid",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the membership.",
        },
    )
    portfolio_group_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{PortfolioGroupTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Portfolio group UID",
            "description": "Group the portfolio belongs to.",
        },
    )
    portfolio_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{PortfolioTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        nullable=False,
        info={
            "label": "Portfolio UID",
            "description": "Portfolio that is in the group.",
        },
    )


__all__ = [
    "PortfolioGroupMembershipTable",
    "PortfolioGroupTable",
]
