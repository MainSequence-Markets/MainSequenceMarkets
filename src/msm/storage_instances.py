"""An owner's instances of Markets time-index storages, declared as classes (ADR 0047, 0066).

A provider that produces a Markets time series (discount curves, index fixings,
pricing details, index values, orders, trades ...) writes it into its own
instance of the Markets storage, in its own MetaTables namespace, migrated by
its own Alembic provider, and binds its updater with ``output_table=``. Markets
keeps owning the storage contract: the instance has the core storage's columns,
dtypes, nullability, time index, index names and foreign keys to the Markets
registries. Portfolio values and weights are never instances: they are published
to Markets' own tables (ADR 0060). A computed signal writes an instance of
``signal_weights``, its node's own table, and publishes the same rows to Markets'.

The owner declares each instance with a ``class`` statement at the top level of a
module of its repository (ADR 0066). The class inherits the contract's base, named
``<Contract>Instance`` next to the core storage (``TradesInstance``,
``InterpolatedPricesInstance``, ``PortfolioEventLedgerInstance`` ...), and the owner's
own declarative base, whose metadata its migration provider targets. Its own
attributes say which instance it is:

- ``__instance_key__``: the instance's key, 1-63 lowercase letters, digits or
  underscores (an Index-value table is keyed by its cadence instead);
- ``__metatable_namespace__``: the owner's MetaTables namespace, which is the schema the
  table is in;
- ``__metatable_concept_name__``: what the owner calls one row, such as ``Acme Trade``.
  Two projects cannot use the same one, and MetaTables reports the second only in its own
  log. So the instance states it itself: one that does not, or that inherits it from a
  base, is refused;
- ``__metatable_example_queries__``: the instance's own, never a base's, for the same reason;
- ``__metatable_description__`` and ``__metatable_labels__``: the contract's when the owner
  states none;
- ``__cadence__``: only where the core declares none and the instance has one, as
  an interpolated-price table's upsample frequency.

The class statement builds the table when the module is imported, so the class
has that module's import address (``module:qualname``), which a node Job run in
another process imports (MetaTables ADR 0032). Nothing builds a table class while
a run is going.

The table is named ``<core table>__<instance_key>`` in the owner's namespace:
``my_provider.trades__main``. MetaTables' ``bounded_identifier`` writes the name: it
puts ``t_`` before a key that starts with a digit and shortens a name longer than 63
characters. Its foreign keys point at Markets' own ``Column`` objects, so no
Markets table is copied into the owner's metadata, and ``target_metadata=<its
base>.metadata`` migrates the owner's tables only.

```python
class MyTrades(TradesInstance, MyBase):
    __instance_key__ = "main"
    __metatable_namespace__ = "my_provider"  # my_provider.trades__main
    __metatable_description__ = "One row per trade My Provider executed."
    __metatable_concept_name__ = "My Provider Trade"
```
"""

from __future__ import annotations

import re
from typing import Any, ClassVar

from sqlalchemy import ForeignKeyConstraint, Index, MetaData, Table
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.orm import DeclarativeBase

from metatables import (
    PlatformManagedMetaTable,
    PlatformTimeIndexMetaTable,
    bounded_identifier,
    schema_index_name,
)
from msm.base import MarketsTimeIndexMetaTableMixin

INSTANCE_KEY_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_]{0,62}$")

# Defaults that Markets' and MetaTables' own bases give every table. An instance never
# takes its owner from them (#95): the owner states its namespace.
_LIBRARY_BASES = (
    MarketsTimeIndexMetaTableMixin,
    PlatformTimeIndexMetaTable,
    PlatformManagedMetaTable,
)
# What the contract gives the class. An owner that states one would change the contract.
_CONTRACT_ATTRIBUTES = (
    "__table__",
    "__tablename__",
    "__time_index_name__",
    "__index_names__",
    "__storage_layout__",
)


class TimeIndexInstance(MarketsTimeIndexMetaTableMixin):
    """The base of every contract's instance base (``<Contract>Instance``).

    A contract's base names its core storage in ``__core_storage__`` and stays
    abstract. A class that inherits it and is not abstract is an instance: its
    ``class`` statement builds its table on the owner's declarative base, from the
    contract and the owner's attributes (see the module docstring). A contract with
    its own rules (the portfolio contracts, Index values) overrides the
    ``_instance_*`` class methods.
    """

    __abstract__ = True
    __core_storage__: ClassVar[type[PlatformTimeIndexMetaTable]]
    __instance_key__: ClassVar[str]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        # Before the declarative mapping, which reads __table__ from the class.
        if not cls.__dict__.get("__abstract__", False):
            _declare_instance(cls)
        super().__init_subclass__(**kwargs)

    @classmethod
    def _instance_key(cls) -> str:
        return instance_key(owner_attribute(cls, "__instance_key__"))

    @classmethod
    def _instance_cadence(cls) -> str | None:
        """The core's cadence, or the owner's where the core declares none."""

        core = cls.__core_storage__
        declared = getattr(core, "__cadence__", None) or None
        requested = owner_attribute(cls, "__cadence__")
        if requested is None:
            return declared
        cadence = normalized_cadence(requested)
        if declared and normalized_cadence(declared) != cadence:
            raise ValueError(
                f"{cls.__name__}: {core.__name__} declares cadence {declared!r}, which "
                f"its instances keep; got __cadence__ = {requested!r}."
            )
        return declared or cadence

    @classmethod
    def _instance_table_name(cls, key: str) -> str:
        return bounded_identifier(cls.__core_storage__.__table__.name, key)

    @classmethod
    def _instance_description(cls) -> str:
        return str(getattr(cls.__core_storage__, "__metatable_description__", None) or "")

    @classmethod
    def _instance_table(cls, table_name: str, metadata: MetaData) -> Table:
        """The core's columns and foreign keys, with the unique index on its index names."""

        core_table: Table = cls.__core_storage__.__table__
        # Column objects, not names: a name resolves only inside the table's own MetaData.
        # In the order of their columns, so the DDL is the same in every process: the
        # core's keys are a set.
        constraints = [
            ForeignKeyConstraint(
                list(foreign_key.column_keys),
                [element.column for element in foreign_key.elements],
                ondelete=foreign_key.ondelete,
            )
            for foreign_key in sorted(
                core_table.foreign_key_constraints, key=lambda item: list(item.column_keys)
            )
        ]
        return cls._new_table(table_name, metadata, constraints)

    @classmethod
    def _new_table(
        cls, table_name: str, metadata: MetaData, constraints: list[ForeignKeyConstraint]
    ) -> Table:
        """A table of the core's columns, in the schema MetaTables gives the owner's namespace."""

        try:
            return cls.__table_cls__(
                table_name,
                metadata,
                *(column._copy() for column in cls.__core_storage__.__table__.columns),
                *constraints,
            )
        except InvalidRequestError as exc:
            raise ValueError(
                f"{table_name} is already declared on this base, and one table has one "
                "declaration. Use that class, or give another table another instance key."
            ) from exc

    @classmethod
    def _instance_attributes(cls) -> dict[str, Any]:
        """Further attributes the contract gives every instance."""

        return {}


def _declare_instance(cls: type[TimeIndexInstance]) -> None:
    core = getattr(cls, "__core_storage__", None)
    if not isinstance(core, type) or not hasattr(core, "__table__"):
        raise TypeError(
            f"{cls.__name__} must inherit a contract's instance base, such as TradesInstance, "
            "which names its Markets core storage."
        )
    stated = sorted(name for name in _CONTRACT_ATTRIBUTES if name in cls.__dict__)
    if stated:
        raise TypeError(
            f"{cls.__name__} states {', '.join(stated)}, which its contract gives. Declare "
            "only __instance_key__, __metatable_namespace__, its concept name, description and "
            "labels and, where the contract has none, __cadence__."
        )
    namespace = str(owner_attribute(cls, "__metatable_namespace__") or "").strip()
    if not namespace:
        raise ValueError(
            f"{cls.__name__} must declare __metatable_namespace__: the MetaTables namespace of "
            "the table's owner."
        )
    if not issubclass(cls, DeclarativeBase):
        raise TypeError(
            f"{cls.__name__} must also inherit the owner's declarative base, whose metadata its "
            "migration provider targets."
        )
    key = cls._instance_key()
    cadence = cls._instance_cadence()
    if not str(cls.__dict__.get("__metatable_concept_name__") or "").strip():
        raise ValueError(
            f"{cls.__name__} must declare __metatable_concept_name__ itself: what its owner calls "
            "one row, such as 'Acme Trade'. Two projects cannot use the same concept name, so an "
            "instance inherits none."
        )
    # The base's own MetaData: a core may map a column named "metadata" (pricing details).
    metadata = next(
        klass.__dict__["metadata"]
        for klass in cls.__mro__
        if isinstance(klass.__dict__.get("metadata"), MetaData)
    )
    attributes: dict[str, Any] = {
        "__instance_key__": key,
        "__metatable_namespace__": namespace,
        "__metatable_description__": owner_attribute(cls, "__metatable_description__")
        or cls._instance_description(),
        "__metatable_labels__": owner_attribute(cls, "__metatable_labels__")
        or core.__metatable_labels__,
        "__metatable_example_queries__": cls.__dict__.get("__metatable_example_queries__"),
        "__time_index_name__": core.__time_index_name__,
        "__index_names__": list(core.__index_names__),
        **cls._instance_attributes(),
    }
    if cadence:
        attributes["__cadence__"] = cadence
    for name, value in attributes.items():
        setattr(cls, name, value)
    cls.__table__ = cls._instance_table(cls._instance_table_name(key), metadata)


def owner_attribute(cls: type, name: str) -> Any:
    """``name`` as the owner states it on the class or a base of its own, else ``None``.

    A value Markets' or MetaTables' own bases give every table does not count, wherever
    the owner's own mixin comes in the class's bases.
    """

    for klass in cls.__mro__:
        if klass not in _LIBRARY_BASES and name in klass.__dict__:
            return klass.__dict__[name]
    return None


def instance_key(value: Any) -> str:
    """A validated instance key: stripped and lower-case."""

    key = str(value or "").strip().lower()
    if not INSTANCE_KEY_PATTERN.fullmatch(key):
        raise ValueError(
            "__instance_key__ must be 1-63 lowercase letters, digits or underscores and start "
            f"with a letter or digit; got {value!r}."
        )
    return key


def normalized_cadence(cadence: str | None, *, argument: str = "cadence") -> str:
    """``cadence`` as MetaTables registers it: stripped and lower-case."""

    value = str(cadence or "").strip().lower()
    if not value:
        raise ValueError(f"{argument} must be a non-empty interval such as 5m or 1d.")
    return value


def add_lookup_index(table: Table, column_names: tuple[str, ...]) -> None:
    """An index on ``column_names``, named as Markets names its own.

    The owner's base may have no naming convention, so the name is written here. It names
    the namespace, because SQLite has one set of index names for the whole file.
    """

    Index(
        schema_index_name(f"{table.schema}__{table.name}", column_names),
        *(table.c[column_name] for column_name in column_names),
    )


__all__ = [
    "TimeIndexInstance",
    "add_lookup_index",
    "instance_key",
    "normalized_cadence",
    "owner_attribute",
]
