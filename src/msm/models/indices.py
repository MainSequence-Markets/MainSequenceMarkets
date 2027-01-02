from __future__ import annotations

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy import Index as SqlIndex
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
    new_markets_uid,
)


class IndexTypeTable(MarketsMetaTableMixin, MarketsBase):
    """Registered index type used to classify canonical market indexes."""

    __tablename__ = "index_type"
    __metatable_description__ = (
        "One row per type of market index, such as interest rate, equity, crypto or derived. The "
        "types an index can have."
    )
    __metatable_concept_name__ = "Market Index Type"
    __metatable_labels__ = ["indices", "reference-data"]
    __table_args__ = (
        SqlIndex(
            None,
            "index_type",
            unique=True,
        ),
        SqlIndex(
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
            "description": "Permanent ID of the index type.",
        },
    )
    index_type: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Index type",
            "description": "Short code of the type, such as interest_rate or equity; unique.",
        },
    )
    display_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        info={
            "label": "Display name",
            "description": "Name of the type shown to people; null when it has none.",
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "What indices of this type are; null when not described.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the type, as JSON; null when there are none.",
        },
    )


class IndexTable(MarketsMetaTableMixin, MarketsBase):
    """Reference row for market indexes used by derivative contracts."""

    __tablename__ = "index"
    __metatable_description__ = (
        "One row per market index: an interest rate, a stock index, a spread or another series of "
        "values. Its permanent identity, its name, and whether its values are calculated with a "
        "formula or supplied."
    )
    __metatable_concept_name__ = "Market Index"
    __metatable_labels__ = ["indices", "reference-data"]
    __table_args__ = (
        CheckConstraint(
            "calculation_method IN ('formula', 'custom')",
            name="index_calculation_method_valid",
        ),
        CheckConstraint(
            "value_format IN ('decimal', 'percent')",
            name="index_value_format_valid",
        ),
        SqlIndex(
            None,
            "unique_identifier",
            unique=True,
        ),
        SqlIndex(
            None,
            "display_name",
        ),
        SqlIndex(
            None,
            "index_type",
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the index.",
        },
    )
    unique_identifier: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Unique identifier",
            "description": (
                "Business key of the index, unique and permanent; its values name the index by it."
            ),
        },
    )
    index_type: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(f"{IndexTypeTable.__table__.fullname}.index_type", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Index type",
            "description": "Type of the index, such as interest_rate or equity.",
        },
    )
    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Display name",
            "description": "Name of the index shown to people.",
        },
    )
    calculation_method: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        info={
            "label": "Calculation method",
            "description": (
                "How its values come: formula when they are calculated here, custom when they are "
                "supplied."
            ),
        },
    )
    value_format: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        info={
            "label": "Value format",
            "description": (
                "How values are shown: decimal or percent. It does not change the stored values."
            ),
        },
    )
    value_suffix: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        info={
            "label": "Value suffix",
            "description": (
                "Text shown after a value, such as bp or USD; null when there is none."
            ),
        },
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        info={
            "label": "Description",
            "description": "What the index measures; null when not described.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": "Further attributes of the index, as JSON; null when there are none.",
        },
    )


__all__ = ["IndexTable", "IndexTypeTable"]
