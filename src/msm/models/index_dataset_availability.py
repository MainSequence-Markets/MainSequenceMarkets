from __future__ import annotations

import datetime
import uuid

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index as SqlIndex, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import MarketsBase, MarketsMetaTableMixin, new_markets_uid
from msm.models.indices import IndexTable


class IndexDatasetAvailabilityTable(MarketsMetaTableMixin, MarketsBase):
    """Rebuildable per-Index population state for canonical value datasets."""

    __tablename__ = "index_dataset_availability"
    __metatable_description__ = (
        "One row per index and table of index values. Whether the index has values there, how "
        "many, and from when to when, as of the last check."
    )
    __metatable_concept_name__ = "Index Data Availability"
    __metatable_labels__ = ["indices", "data-quality"]
    __metatable_example_queries__ = [
        {
            "name": (
                "Which market indices have values, at which interval and until when?"
            ),
            "description": "Only the tables where values were found, as of the last check.",
            "sql": (
                "SELECT i.unique_identifier, i.display_name, a.cadence, a.row_count,\n"
                "  a.earliest_time_index, a.latest_time_index, a.reconciled_at\n"
                "FROM mainsequence_markets.index_dataset_availability AS a\n"
                "JOIN mainsequence_markets.index AS i ON i.uid = a.index_uid\n"
                "WHERE a.population_state = 'populated'\n"
                "ORDER BY i.unique_identifier, a.cadence"
            ),
        },
    ]
    __table_args__ = (
        CheckConstraint(
            "(population_state = 'populated' AND row_count > 0 "
            "AND error_code IS NULL AND error_message IS NULL) OR "
            "(population_state = 'compatible_empty' AND row_count = 0 "
            "AND earliest_time_index IS NULL AND latest_time_index IS NULL "
            "AND error_code IS NULL AND error_message IS NULL) OR "
            "(population_state = 'unavailable' AND row_count IS NULL "
            "AND earliest_time_index IS NULL AND latest_time_index IS NULL)",
            name="dataset_population_state_coherent",
        ),
        SqlIndex(None, "index_uid", "meta_table_uid", unique=True),
        SqlIndex(None, "index_uid", "population_state", "cadence"),
        SqlIndex(None, "population_state", "cadence", "index_uid"),
    )

    uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=new_markets_uid,
        info={
            "label": "UID",
            "description": "Permanent ID of the availability record.",
        },
    )
    index_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(f"{IndexTable.__table__.fullname}.uid", ondelete="CASCADE"),
        nullable=False,
        info={
            "label": "Index UID",
            "description": "Index whose values were looked for.",
        },
    )
    meta_table_uid: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        info={
            "label": "MetaTable UID",
            "description": "Uid, in the MetaTables catalog, of the table that was checked.",
        },
    )
    cadence: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Cadence",
            "description": "Interval between the values of that table, such as 1m, 1h or 1d.",
        },
    )
    population_state: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Population state",
            "description": (
                "What was found: populated, compatible_empty (the table fits and has no values of "
                "the index) or unavailable (it could not be read)."
            ),
        },
    )
    row_count: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        info={
            "label": "Row count",
            "description": (
                "Number of values of the index in the table; null when it could not be read."
            ),
        },
    )
    earliest_time_index: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Earliest time index",
            "description": "UTC time of the first value; null when there is none.",
        },
    )
    latest_time_index: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Latest time index",
            "description": "UTC time of the last value; null when there is none.",
        },
    )
    reconciled_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.datetime.now(datetime.UTC),
        info={
            "label": "Reconciled at",
            "description": "UTC time of the last check.",
        },
    )
    error_code: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
        info={
            "label": "Error code",
            "description": (
                "Short code of the reason the table could not be read; null when it was read."
            ),
        },
    )
    error_message: Mapped[str | None] = mapped_column(
        String(1024),
        nullable=True,
        info={
            "label": "Error message",
            "description": (
                "Explanation of why the table could not be read; null when it was read."
            ),
        },
    )


__all__ = ["IndexDatasetAvailabilityTable"]
