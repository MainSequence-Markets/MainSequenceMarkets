from __future__ import annotations

import datetime
import uuid

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index as SqlIndex
from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import text
from sqlalchemy.types import JSON, Uuid

from msm.base import MarketsBase, MarketsMetaTableMixin, new_markets_uid
from msm.models.assets.core import AssetTable
from msm.models.indices import IndexTable


class IndexFormulaDefinitionTable(MarketsMetaTableMixin, MarketsBase):
    """Immutable formula version for one Index."""

    __tablename__ = "index_formula_definition"
    __metatable_description__ = (
        "One row per version of an index's formula. The arithmetic that calculates an index from "
        "asset prices and other indices, the period it applies to, and what it does with missing "
        "or old inputs."
    )
    __metatable_concept_name__ = "Index Formula"
    __metatable_labels__ = ["indices", "formulas"]
    __metatable_example_queries__ = [
        {
            "name": "Which formula calculates each market index today?",
            "description": "The active version whose period includes this moment.",
            "sql": (
                "SELECT i.unique_identifier, i.display_name, d.version, d.formula, d.valid_from\n"
                "FROM mainsequence_markets.index_formula_definition AS d\n"
                "JOIN mainsequence_markets.index AS i ON i.uid = d.index_uid\n"
                "WHERE d.status = 'active'\n"
                "  AND d.valid_from <= now()\n"
                "  AND (d.valid_to IS NULL OR d.valid_to > now())\n"
                "ORDER BY i.unique_identifier"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint("version > 0", name="formula_version_positive"),
        CheckConstraint(
            "valid_to IS NULL OR valid_to > valid_from",
            name="formula_validity_interval_valid",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'retired')",
            name="formula_status_valid",
        ),
        CheckConstraint(
            "alignment_policy IN ('exact', 'asof')",
            name="formula_alignment_policy_valid",
        ),
        CheckConstraint(
            "missing_data_policy IN ('drop', 'fail')",
            name="formula_missing_data_policy_valid",
        ),
        SqlIndex(None, "index_uid", "version", unique=True),
        SqlIndex(None, "index_uid", "definition_hash", unique=True),
        SqlIndex(None, "index_uid"),
        SqlIndex(None, "status"),
        SqlIndex(None, "valid_from"),
        SqlIndex(
            None,
            "index_uid",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "Formula UID",
            "description": "Permanent ID of the formula version.",
        },
    )
    index_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{IndexTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Index UID",
            "description": "Index that the formula calculates.",
        },
    )
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        info={
            "label": "Version",
            "description": "Number of the version, starting at 1 for each index.",
        },
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="draft",
        info={
            "label": "Status",
            "description": (
                "State of the version: draft, active or retired. An index has at most one active "
                "version."
            ),
        },
    )
    valid_from: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Formula starts at",
            "description": "UTC time from which this version calculates the index, included.",
        },
    )
    valid_to: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Formula ends at",
            "description": (
                "UTC time at which this version stops applying, excluded; null while it has no end."
            ),
        },
    )
    formula: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        info={
            "label": "Formula",
            "description": (
                "Arithmetic expression over the inputs, calculated at each point in time."
            ),
        },
    )
    alignment_policy: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="exact",
        info={
            "label": "Alignment",
            "description": (
                "How inputs at different times are matched: exact, or asof for the last value "
                "within a limit."
            ),
        },
    )
    alignment_parameters_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Alignment parameters",
            "description": (
                "Settings of the asof match, such as the oldest value accepted, as JSON; null "
                "when the match is exact."
            ),
        },
    )
    missing_data_policy: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default="drop",
        info={
            "label": "Missing data",
            "description": (
                "What happens when an input is missing: drop skips that time, fail stops the "
                "calculation."
            ),
        },
    )
    definition_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        info={
            "label": "Definition hash",
            "description": (
                "SHA-256 of everything that changes the result, used to recognize the same formula."
            ),
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Notes that do not change the calculation, as JSON; null when there are none."
            ),
        },
    )


class IndexFormulaInputTable(MarketsMetaTableMixin, MarketsBase):
    """Exact Asset or Index observable referenced by a formula."""

    __tablename__ = "index_formula_input"
    __metatable_description__ = (
        "One row per input of an index formula. The asset or index the formula reads, and the "
        "table and column its numbers come from."
    )
    __metatable_concept_name__ = "Index Formula Input"
    __metatable_labels__ = ["indices", "formulas"]
    __metatable_example_queries__ = [
        {
            "name": (
                "Which assets and indices does the formula of each market index read?"
            ),
            "description": (
                "The inputs of the active version. Each input is an asset or another index, never "
                "both."
            ),
            "sql": (
                "SELECT i.unique_identifier AS index_identifier, d.version,\n"
                "  a.unique_identifier AS input_asset, c.unique_identifier AS input_index, n.observable\n"
                "FROM mainsequence_markets.index_formula_input AS n\n"
                "JOIN mainsequence_markets.index_formula_definition AS d ON d.uid = n.definition_uid\n"
                "JOIN mainsequence_markets.index AS i ON i.uid = d.index_uid\n"
                "LEFT JOIN mainsequence_markets.asset AS a ON a.uid = n.asset_uid\n"
                "LEFT JOIN mainsequence_markets.index AS c ON c.uid = n.component_index_uid\n"
                "WHERE d.status = 'active'\n"
                "ORDER BY i.unique_identifier, input_asset, input_index"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint(
            "(CASE WHEN asset_uid IS NOT NULL THEN 1 ELSE 0 END + "
            "CASE WHEN component_index_uid IS NOT NULL THEN 1 ELSE 0 END) = 1",
            name="formula_input_source_exclusive",
        ),
        SqlIndex(
            None,
            "definition_uid",
            "asset_uid",
            "observable",
            unique=True,
            postgresql_where=text("asset_uid IS NOT NULL"),
        ),
        SqlIndex(
            None,
            "definition_uid",
            "component_index_uid",
            "observable",
            unique=True,
            postgresql_where=text("component_index_uid IS NOT NULL"),
        ),
        SqlIndex(None, "definition_uid"),
        SqlIndex(None, "asset_uid"),
        SqlIndex(None, "component_index_uid"),
        SqlIndex(None, "meta_table_uid"),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "Input UID",
            "description": "Permanent ID of the formula input.",
        },
    )
    definition_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{IndexFormulaDefinitionTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Formula UID",
            "description": "Formula version that reads this input.",
        },
    )
    asset_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{AssetTable.__table__.fullname}.uid", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Asset UID",
            "description": "Asset the formula reads; null when the input is an index.",
        },
    )
    component_index_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{IndexTable.__table__.fullname}.uid", ondelete="RESTRICT"),
        nullable=True,
        info={
            "label": "Component index UID",
            "description": (
                "Index the formula reads as a component; null when the input is an asset."
            ),
        },
    )
    meta_table_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        info={
            "label": "MetaTable UID",
            "description": "Uid, in the MetaTables catalog, of the table the numbers come from.",
        },
    )
    observable: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "Observable",
            "description": "Numeric column of that table that the formula reads, such as close.",
        },
    )


__all__ = ["IndexFormulaDefinitionTable", "IndexFormulaInputTable"]
