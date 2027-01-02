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


class AccountAllocationModelTable(MarketsMetaTableMixin, MarketsBase):
    """Reusable account allocation model that can be tracked by many accounts."""

    __tablename__ = "account_allocation_model"
    __metatable_description__ = (
        "One row per allocation model: a named investment policy that several accounts can follow."
    )
    __metatable_concept_name__ = "Account Allocation Model"
    __metatable_labels__ = ["accounts", "allocation"]
    __table_args__ = (
        Index(
            None,
            "allocation_model_name",
            unique=True,
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the allocation model.",
        },
    )
    allocation_model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        info={
            "label": "Allocation model name",
            "description": "Name of the model; unique.",
        },
    )
    allocation_model_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Allocation model description",
            "description": "The policy the model stands for; null when not described.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the model, as JSON; null when there are none.",
        },
    )


__all__ = ["AccountAllocationModelTable"]
