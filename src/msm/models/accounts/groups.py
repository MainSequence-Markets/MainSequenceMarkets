from __future__ import annotations

import uuid

from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class AccountGroupTable(MarketsMetaTableMixin, MarketsBase):
    """Account grouping metadata used by market workflows."""

    __tablename__ = "account_group"
    __metatable_description__ = (
        "One row per group of accounts, such as a risk bucket or an operating desk. An account is "
        "in at most one."
    )
    __metatable_concept_name__ = "Account Group"
    __metatable_labels__ = ["accounts", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "group_name",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the account group.",
        },
    )
    group_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        info={
            "label": "Group name",
            "description": (
                "Name of the group, such as a risk bucket or an operating desk; unique. Null when "
                "it has none."
            ),
        },
    )
    group_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Group description",
            "description": "Which accounts belong in the group; null when not described.",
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


__all__ = [
    "AccountGroupTable",
]
