from __future__ import annotations

import uuid

from sqlalchemy import Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class IssuerTable(MarketsMetaTableMixin, MarketsBase):
    """Reference row for organizations or entities that issue securities."""

    __tablename__ = "issuer"
    __metatable_description__ = (
        "One row per organization that issues securities, such as a government, a bank or a "
        "company."
    )
    __metatable_concept_name__ = "Securities Issuer"
    __metatable_labels__ = ["fixed-income", "reference-data"]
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
            "description": "Permanent ID of the issuer.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the issuer, unique and permanent, used to find and join it."
            ),
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the organization shown to people.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the issuer, as JSON; null when there are none.",
        },
    )


__all__ = ["IssuerTable"]
