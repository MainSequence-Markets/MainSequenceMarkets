"""Canonical Index value storage."""

from __future__ import annotations

import datetime
import re
import uuid
from typing import Any, ClassVar

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index as SqlIndex,
    MetaData,
    String,
    Table,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, Uuid

from metatables import PlatformTimeIndexMetaTable, bounded_identifier

from msm.base import MARKETS_NAMESPACE, MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.storage_instances import TimeIndexInstance, add_lookup_index, owner_attribute
from msm.models.index_formulas import IndexFormulaDefinitionTable
from msm.models.indices import IndexTable
from msm.settings import INDEX_IDENTIFIER_DIMENSION

INDEX_VALUES_LOOKUP_INDEXES = (
    (INDEX_IDENTIFIER_DIMENSION, "time_index"),
    ("definition_uid",),
    ("observation_status",),
)


class IndexValuesStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Schema anchor for canonical Index observations.

    Production datasets have a stable frequency, so each cadence is its own table, and
    cadence is part of the table's name. Markets' own are
    :class:`IndexValues1m`, :class:`IndexValues1h` and :class:`IndexValues1d`; a provider
    declares its own with a class statement on :class:`IndexValuesInstance`.
    """

    __tablename__ = "index_values"
    __metatable_description__ = (
        "Holds no rows. It defines the columns of the tables of index values, which have one row "
        "per index and time and are separate for each interval."
    )
    __metatable_concept_name__ = "Index Value"
    __metatable_labels__ = ["indices", "market-data"]
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = ["time_index", INDEX_IDENTIFIER_DIMENSION]
    __table_args__ = tuple(SqlIndex(None, *columns) for columns in INDEX_VALUES_LOOKUP_INDEXES)

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time the value is for.",
        },
    )
    index_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(f"{IndexTable.__table__.fullname}.unique_identifier", ondelete="RESTRICT"),
        nullable=False,
        info={
            "label": "Index identifier",
            "description": "Index that has this value.",
        },
    )
    value: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        info={
            "label": "Index value",
            "description": "Value of the index at that time, in the unit of the index.",
        },
    )
    definition_uid: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{IndexFormulaDefinitionTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=True,
        info={
            "label": "Definition UID",
            "description": (
                "Formula version that calculated the value; null when the value was supplied."
            ),
        },
    )
    observation_status: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        info={
            "label": "Observation status",
            "description": (
                "Quality of the value, such as ready, preliminary, stale, partial or corrected; "
                "null when not stated."
            ),
        },
    )
    source_as_of: Mapped[datetime.datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        info={
            "label": "Source as of",
            "description": "UTC time of the newest input behind the value; null when not stated.",
        },
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        info={
            "label": "Metadata",
            "description": (
                "Where the value comes from, as JSON, when the other columns do not say it; null "
                "when there is nothing to add."
            ),
        },
    )


def index_values_cadence(cadence: str) -> str:
    """A validated Index-value cadence: a canonical interval, lower-case."""

    normalized_cadence = str(cadence).strip().lower()
    if not normalized_cadence:
        raise ValueError("Index value storage cadence must be a non-empty string")
    if re.fullmatch(r"[1-9][0-9]*(?:s|m|h|d|w|mo|q|y)", normalized_cadence) is None:
        raise ValueError(
            "Index value storage cadence must use a canonical interval such as "
            "1m, 5m, 1h, 1d, 1w, 1mo, 1q, or 1y"
        )
    return normalized_cadence


def index_values_output_table_name(*, cadence: str) -> str:
    """The name of an Index-value table at one cadence, in its owner's namespace."""

    return bounded_identifier(IndexValuesStorage.__table__.name, index_values_cadence(cadence))


class IndexValuesInstance(TimeIndexInstance):
    """A provider's own Index-value table at one cadence (ADR 0047 decision 4, ADR 0066).

    Declare one class per cadence, at the top level of a module of the provider's
    repository, with the provider's declarative base::

        class DailyIndexValues(IndexValuesInstance, ProviderBase):
            __cadence__ = "1d"
            __metatable_namespace__ = "my_provider"
            __metatable_concept_name__ = "My Provider Index Value"

    The cadence is the instance's key: the table is ``index_values__t_<cadence>`` in the
    provider's namespace, with the contract's columns, foreign keys, grain and indexes.
    Its keys point at Markets' own columns, so no Markets table enters the provider's
    metadata. The Index dataset catalog discovers it like Markets' own.
    """

    __abstract__ = True
    __core_storage__ = IndexValuesStorage

    @classmethod
    def _instance_key(cls) -> str:
        cadence = owner_attribute(cls, "__cadence__")
        if cadence in (None, ""):
            raise ValueError(
                f"{cls.__name__} must declare __cadence__: an Index-value table holds one "
                "cadence, such as 1m or 1d."
            )
        return index_values_cadence(str(cadence))

    @classmethod
    def _instance_cadence(cls) -> str:
        return cls._instance_key()

    @classmethod
    def _instance_description(cls) -> str:
        return _index_values_description(cls.__cadence__)

    @classmethod
    def _instance_table(cls, table_name: str, metadata: MetaData) -> Table:
        table = _index_values_table(cls, table_name, metadata)
        if table.schema == MARKETS_NAMESPACE:
            raise ValueError(
                f"{cls.__name__}: a provider Index-value table needs the provider's own "
                f"namespace; {MARKETS_NAMESPACE!r} holds Markets' tables."
            )
        return table


def require_cadenced_index_values_storage(
    output_table: type[PlatformTimeIndexMetaTable],
) -> str:
    """Return a storage cadence or reject a mixed/unspecified-frequency target."""

    cadence = getattr(output_table, "__cadence__", None)
    if (
        cadence in (None, "")
        or not isinstance(output_table, type)
        or not issubclass(output_table, (IndexValuesInstance, _MarketsIndexValues))
    ):
        raise ValueError(
            "canonical Index values require a cadence-specific storage table; "
            "declare one with a class statement on IndexValuesInstance and its __cadence__"
        )
    return index_values_cadence(str(cadence))


def _index_values_description(cadence: str) -> str:
    return (
        f"One row per index and time, every {cadence}. The published values of market "
        "indices, spreads and other calculated or observed series."
    )


def _index_values_table(
    model: type[PlatformTimeIndexMetaTable], table_name: str, metadata: MetaData
) -> Table:
    table = model.__table_cls__(
        table_name,
        metadata,
        *(column._copy() for column in IndexValuesStorage.__table__.columns),
        # Column objects, not names: a name resolves only inside the table's own MetaData.
        ForeignKeyConstraint(
            [INDEX_IDENTIFIER_DIMENSION],
            [IndexTable.__table__.c.unique_identifier],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["definition_uid"],
            [IndexFormulaDefinitionTable.__table__.c.uid],
            ondelete="RESTRICT",
        ),
    )
    for column_names in INDEX_VALUES_LOOKUP_INDEXES:
        add_lookup_index(table, column_names)
    return table


class _MarketsIndexValues(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Markets' own Index-value table at one cadence (ADR 0066, decision 6).

    Markets declares one class per cadence below. A cadence Markets doesn't declare has no
    Markets table: a provider that publishes another declares its own on
    :class:`IndexValuesInstance` (ADR 0047, decision 4).
    """

    __abstract__ = True
    __metatable_concept_name__ = IndexValuesStorage.__metatable_concept_name__
    __metatable_labels__ = IndexValuesStorage.__metatable_labels__
    __time_index_name__ = IndexValuesStorage.__time_index_name__
    __index_names__ = IndexValuesStorage.__index_names__

    def __init_subclass__(cls, **kwargs: Any) -> None:
        # Before the declarative mapping, which reads __table__ from the class.
        cadence = index_values_cadence(cls.__dict__["__cadence__"])
        cls.__metatable_description__ = _index_values_description(cadence)
        cls.__table__ = _index_values_table(
            cls, index_values_output_table_name(cadence=cadence), MarketsBase.metadata
        )
        super().__init_subclass__(**kwargs)


class IndexValues1m(_MarketsIndexValues):
    """Markets' ``index_values__t_1m``: Index values at a one-minute cadence."""

    __cadence__ = "1m"


class IndexValues1h(_MarketsIndexValues):
    """Markets' ``index_values__t_1h``: Index values at a one-hour cadence."""

    __cadence__ = "1h"


class IndexValues1d(_MarketsIndexValues):
    """Markets' ``index_values__t_1d``: Index values at a daily cadence."""

    __cadence__ = "1d"
    __metatable_example_queries__ = [
        {
            "name": "What is the last daily value of each market index?",
            "description": (
                "The values are in the unit of the index; the format says whether to show them as "
                "a decimal or a percentage."
            ),
            "sql": (
                "SELECT DISTINCT ON (v.index_identifier) v.index_identifier, i.display_name, v.time_index,\n"
                "  v.value, i.value_format, i.value_suffix\n"
                "FROM mainsequence_markets.index_values__t_1d AS v\n"
                "JOIN mainsequence_markets.index AS i ON i.unique_identifier = v.index_identifier\n"
                "ORDER BY v.index_identifier, v.time_index DESC"
            ),
        },
    ]


__all__ = [
    "IndexValues1d",
    "IndexValues1h",
    "IndexValues1m",
    "IndexValuesInstance",
    "IndexValuesStorage",
    "index_values_cadence",
    "index_values_output_table_name",
    "require_cadenced_index_values_storage",
]
