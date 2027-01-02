from __future__ import annotations

import uuid
from typing import Any, ClassVar

from metatables import (
    PlatformManagedMetaTable,
    PlatformTimeIndexMetaTable,
    sqlalchemy_naming_convention,
)

from msm.settings import DEFAULT_MARKETS_NAMESPACE, markets_namespace

try:
    from sqlalchemy import MetaData
    from sqlalchemy.orm import DeclarativeBase
except ImportError as exc:  # pragma: no cover - exercised only in partial envs.
    raise ImportError(
        "msm SQLAlchemy MetaTable models require SQLAlchemy in the runtime environment."
    ) from exc


MARKETS_NAMESPACE = DEFAULT_MARKETS_NAMESPACE
"""The namespace of every Markets table, and the database schema it is in."""


def table_relation(model: type[Any]) -> tuple[str, str]:
    """A model's namespace and table name, as ``MetaTable.relation`` gives them.

    ``("mainsequence_markets", "asset")`` on every engine, although SQLite, which has no
    schemas, stores the table as ``mainsequence_markets__asset``.
    """

    table = getattr(model, "__table__", None)
    if table is None:
        raise ValueError(f"{model!r} has no SQLAlchemy table.")
    return str(table.schema or "public"), str(table.name)


def table_identifier(model: type[Any]) -> str:
    """The identifier MetaTables gives a model's table: ``mainsequence_markets__asset``."""

    return "__".join(table_relation(model))


def is_model_table(model: type[Any], *, schema: str | None, table_name: str | None) -> bool:
    """Whether a stored schema and table name, as the catalog lists them, are a model's table.

    SQLite stores ``mainsequence_markets.asset`` as ``mainsequence_markets__asset``, in a
    file without schemas.
    """

    stored = (str(schema or "public"), str(table_name or ""))
    return stored in {table_relation(model), ("public", table_identifier(model))}


class MarketsBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


def _registered_identifier(model: type[Any]) -> str:
    identifier = getattr(model.get_meta_table(), "identifier", None)
    if identifier in (None, ""):
        raise RuntimeError(
            f"{model.__name__} is not attached to a registered MetaTable. Attach schemas "
            "before requesting the registered identifier."
        )
    return str(identifier)


class MarketsMetaTableMixin(PlatformManagedMetaTable):
    """What every Markets table has in common: its namespace.

    A model writes its own ``__tablename__``, ``__metatable_description__``,
    ``__metatable_concept_name__`` and ``__metatable_labels__``. MetaTables puts the table
    in the schema its namespace names. A project's model that carries this mixin declares
    the project's ``__metatable_namespace__``.
    """

    __abstract__ = True
    __metatable_namespace__: ClassVar[str] = MARKETS_NAMESPACE

    @classmethod
    def get_identifier(cls) -> str:
        """The identifier the table is registered with in the catalog."""

        return _registered_identifier(cls)


class MarketsTimeIndexMetaTableMixin(PlatformTimeIndexMetaTable):
    """The sibling of ``MarketsMetaTableMixin`` for tables with time.

    A model also declares ``__time_index_name__`` and ``__index_names__``.
    """

    __abstract__ = True
    __metatable_namespace__: ClassVar[str] = MARKETS_NAMESPACE

    @classmethod
    def get_identifier(cls) -> str:
        """The identifier the table is registered with in the catalog."""

        return _registered_identifier(cls)


def new_markets_uid() -> uuid.UUID:
    return uuid.uuid4()


__all__ = [
    "MARKETS_NAMESPACE",
    "MarketsBase",
    "MarketsMetaTableMixin",
    "MarketsTimeIndexMetaTableMixin",
    "markets_namespace",
    "new_markets_uid",
    "table_identifier",
    "table_relation",
]
