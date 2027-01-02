from __future__ import annotations

import uuid

from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class SignalMetadataTable(MarketsMetaTableMixin, MarketsBase):
    """Metadata row for a canonical portfolios signal."""

    __tablename__ = "signal_metadata"
    __metatable_description__ = (
        "One row per signal that portfolios can follow. What an investment signal does, and who "
        "may publish its weights."
    )
    __metatable_concept_name__ = "Portfolio Signal"
    __metatable_labels__ = ["portfolios", "signals"]
    __table_args__ = (
        Index(
            None,
            "signal_uid",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the signal record.",
        },
    )
    signal_uid: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Signal UID",
            "description": (
                "Permanent key of the signal, calculated from its settings; its weights name the "
                "signal by it."
            ),
        },
    )
    signal_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Signal description",
            "description": (
                "What the signal does, as plain text or Markdown; null when not described."
            ),
        },
    )
    managed_by: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Managed by",
            "description": (
                "Who may publish the weights of the signal or delete it: `branch:<uid>` for the "
                "workloads of a code repository branch, `user:<uid>` for a person. Recorded when "
                "it is created. Null means nobody: nothing can be published until an Organization "
                "admin names a manager."
            ),
        },
    )


__all__ = ["SignalMetadataTable"]
