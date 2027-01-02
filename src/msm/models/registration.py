from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

from metatables import (
    MetaTable,
    MetaTableRegistrationRequest,
    TimeIndexMetaTable,
    PlatformTimeIndexMetaTable,
    external_registered_registration_request_from_sqlalchemy_model,
    platform_managed_registration_request_from_sqlalchemy_model,
    time_indexed_registration_request_from_sqlalchemy_model,
)
from mainsequence.logconf import logger as _mainsequence_logger
from sqlalchemy import Table

from msm.base import (
    MARKETS_NAMESPACE,
    MarketsBase,
    MarketsMetaTableMixin,
    MarketsTimeIndexMetaTableMixin,
    table_identifier,
    table_relation,
)
from msm.models import markets_sqlalchemy_models


MarketsManagementMode = Literal["platform_managed", "external_registered"]
MarketsModelSelector = str | type[Any]
logger = _mainsequence_logger.bind(sub_application="markets", component="meta_tables")


@dataclass(frozen=True)
class MarketsMetaTableRegistrationResult:
    meta_tables: list[MetaTable]
    models: list[type[MarketsBase]]
    meta_table_by_model: dict[type[MarketsBase], MetaTable]


def markets_meta_table_models() -> list[type[MarketsBase]]:
    return list(markets_sqlalchemy_models())


def find_model(name: str, models: Sequence[type[MarketsBase]]) -> type[MarketsBase] | None:
    """The model with a table name (``asset``) or class name (``AssetTable``), if any."""

    return next((model for model in models if name in (model.__table__.name, model.__name__)), None)


def resolve_markets_meta_table_model(model: MarketsModelSelector) -> type[MarketsBase]:
    """Resolve a markets MetaTable model by class, row API, table name or class name."""

    if isinstance(model, type):
        return _normalize_markets_meta_table_model_class(model)

    found = find_model(str(model), markets_meta_table_models())
    if found is None:
        raise ValueError(f"Unknown markets MetaTable model {str(model)!r}.")
    return found


def resolve_markets_meta_table_models(
    models: Sequence[MarketsModelSelector] | None = None,
) -> list[type[MarketsBase]]:
    """Resolve selected markets MetaTable models in dependency order."""

    if models is None:
        return markets_meta_table_models()

    requested_models = [resolve_markets_meta_table_model(model) for model in models]
    return _dependency_ordered_markets_meta_table_models(requested_models)


def _normalize_markets_meta_table_model_class(model: type[Any]) -> type[MarketsBase]:
    if _is_markets_model(model):
        return model

    table_model = getattr(model, "__table__", None)
    if _is_markets_model(table_model):
        return table_model

    raise ValueError(
        "Markets MetaTable model selectors must be built-in names, models mapped with the "
        "Markets mixins on any declarative base, or row API classes with __table__ pointing "
        f"to such a model. Got {model.__module__}.{model.__qualname__}."
    )


def _is_markets_model(model: Any) -> bool:
    """A built-in model, or a project's model or instance on the project's own base.

    A project's table carries a Markets mixin and lives on the project's base, so that
    its migration provider sees no Markets table.
    """

    if not isinstance(model, type):
        return False
    if issubclass(model, MarketsBase):
        return True
    return issubclass(
        model, (MarketsMetaTableMixin, MarketsTimeIndexMetaTableMixin)
    ) and isinstance(getattr(model, "__table__", None), Table)


def _dependency_ordered_markets_meta_table_models(
    requested_models: Sequence[type[MarketsBase]],
) -> list[type[MarketsBase]]:
    built_in_models = markets_meta_table_models()
    candidate_models = _dependency_candidate_models(built_in_models, requested_models)
    built_in_order = {model: index for index, model in enumerate(built_in_models)}
    caller_order = _model_order(requested_models)
    discovery_order: dict[type[MarketsBase], int] = {}

    referenced_only = _remote_backend_references_markets_targets()

    def collect(model: type[MarketsBase]) -> None:
        if model in discovery_order:
            return
        discovery_order[model] = len(discovery_order)
        for dependency in _metatable_foreign_key_target_models(
            model,
            candidate_models=candidate_models,
        ):
            if referenced_only and _crosses_into_markets(model, dependency):
                continue
            collect(dependency)

    for model in requested_models:
        collect(model)

    resolved_models = list(discovery_order)
    _validate_unique_tables(resolved_models)

    # A key into the model's own table (an order naming the order it replaces) orders
    # nothing.
    dependencies = {
        model: {
            dependency
            for dependency in _metatable_foreign_key_target_models(
                model,
                candidate_models=candidate_models,
            )
            if dependency in discovery_order and dependency is not model
        }
        for model in resolved_models
    }
    ordered: list[type[MarketsBase]] = []
    ready = [model for model, model_dependencies in dependencies.items() if not model_dependencies]

    def sort_key(model: type[MarketsBase]) -> tuple[int, int]:
        if model in built_in_order:
            return (0, built_in_order[model])
        if model in caller_order:
            return (1, caller_order[model])
        return (2, discovery_order[model])

    while ready:
        ready.sort(key=sort_key)
        model = ready.pop(0)
        ordered.append(model)
        for candidate, candidate_dependencies in dependencies.items():
            if model not in candidate_dependencies:
                continue
            candidate_dependencies.remove(model)
            if not candidate_dependencies and candidate not in ordered and candidate not in ready:
                ready.append(candidate)

    if len(ordered) != len(resolved_models):
        remaining = [model for model in resolved_models if model not in ordered]
        raise ValueError(
            "Markets MetaTable dependency cycle detected: "
            f"{_dependency_cycle_message(remaining, dependencies)}."
        )

    return ordered


def _remote_backend_references_markets_targets() -> bool:
    """Whether this process reaches Markets tables through the API (ADR 0047).

    Such a process holds no grant on ``mainsequence_markets``. Its own tables
    reference Markets registries by physical name and ``uid`` only, so a Markets
    table that is merely a foreign-key target of another namespace's table is not
    attached. A Markets model the caller requests explicitly still is.
    """

    from msm.api.remote import active_remote_backend

    return active_remote_backend() is not None


def _crosses_into_markets(model: type[MarketsBase], dependency: type[MarketsBase]) -> bool:
    return (
        dependency.__table__.schema == MARKETS_NAMESPACE
        and model.__table__.schema != MARKETS_NAMESPACE
    )


def _model_order(models: Sequence[type[MarketsBase]]) -> dict[type[MarketsBase], int]:
    order: dict[type[MarketsBase], int] = {}
    for model in models:
        order.setdefault(model, len(order))
    return order


def _validate_unique_tables(models: Sequence[type[MarketsBase]]) -> None:
    models_by_table: dict[tuple[str, str], type[MarketsBase]] = {}
    for model in models:
        existing = models_by_table.setdefault(table_relation(model), model)
        if existing is not model:
            raise ValueError(
                f"{existing.__name__} and {model.__name__} both declare the table "
                f"{model.__table__.fullname!r}."
            )


def _dependency_candidate_models(
    *model_groups: Sequence[type[MarketsBase]],
) -> list[type[MarketsBase]]:
    candidates: list[type[MarketsBase]] = []
    seen: set[type[MarketsBase]] = set()
    for model in [
        *_loaded_markets_meta_table_models(),
        *(model for group in model_groups for model in group),
    ]:
        if model in seen:
            continue
        seen.add(model)
        candidates.append(model)
    return candidates


def _loaded_markets_meta_table_models() -> list[type[MarketsBase]]:
    models: list[type[MarketsBase]] = []
    for mapper in MarketsBase.registry.mappers:
        model = mapper.class_
        if isinstance(model, type) and issubclass(model, MarketsBase):
            models.append(model)
    return models


def _dependency_cycle_message(
    remaining_models: Sequence[type[MarketsBase]],
    dependencies: Mapping[type[MarketsBase], set[type[MarketsBase]]],
) -> str:
    remaining = set(remaining_models)
    start = remaining_models[0]
    path: list[type[MarketsBase]] = []
    visiting: set[type[MarketsBase]] = set()

    def visit(model: type[MarketsBase]) -> list[type[MarketsBase]] | None:
        if model in visiting:
            if model in path:
                return [*path[path.index(model) :], model]
            return [model, model]
        if model in path:
            return None
        visiting.add(model)
        path.append(model)
        for dependency in dependencies.get(model, set()):
            if dependency not in remaining:
                continue
            cycle = visit(dependency)
            if cycle is not None:
                return cycle
        path.pop()
        visiting.remove(model)
        return None

    cycle = visit(start) or list(remaining_models)
    return " -> ".join(model.__name__ for model in cycle)


def markets_foreign_key_target_identifiers(model: type[MarketsBase]) -> list[str]:
    candidate_models = _dependency_candidate_models(markets_meta_table_models(), [model])
    targets: set[str] = set()
    for foreign_key_constraint in model.__table__.foreign_key_constraints:
        for element in foreign_key_constraint.elements:
            target_model = _metatable_foreign_key_target_model(
                element,
                source=model,
                candidate_models=candidate_models,
            )
            targets.add(table_identifier(target_model))
    return sorted(targets)


def is_time_index_meta_table_model(model: type[MarketsBase]) -> bool:
    """True for ADR 0017 TimeIndexTableUpdater output storage classes.

    `PlatformTimeIndexMetaTable` subclasses derive their own time-index/storage
    layout and register without the ``introspect`` argument accepted by domain
    `PlatformManagedMetaTable` models.
    """

    return isinstance(model, type) and issubclass(model, PlatformTimeIndexMetaTable)


def _platform_registration_kwargs(
    model: type[MarketsBase],
    *,
    base_kwargs: Mapping[str, Any],
    introspect: bool | None,
) -> dict[str, Any]:
    """Shape platform-managed register/build kwargs for one model.

    time-index-table output classes (`PlatformTimeIndexMetaTable`) reject ``introspect``;
    domain MetaTables require ``introspect``.
    """

    request_kwargs = {
        key: value for key, value in base_kwargs.items() if key != "open_for_everyone"
    }
    if is_time_index_meta_table_model(model):
        return request_kwargs
    return {**request_kwargs, "introspect": False if introspect is None else introspect}


def build_markets_registration_requests(
    *,
    data_source_uid: str | None = None,
    management_mode: MarketsManagementMode = "platform_managed",
    labels: Sequence[str] | None = None,
    open_for_everyone: bool = False,
    introspect: bool | None = None,
    models: Sequence[MarketsModelSelector] | None = None,
) -> list[MetaTableRegistrationRequest]:
    """Build MetaTable registration requests for all markets SQLAlchemy models.

    Platform-managed foreign keys are declared with normal SQLAlchemy
    ``ForeignKey`` targets. Explicit target UIDs are needed only when
    constructing external registered contracts outside the SDK-managed
    lifecycle.
    """

    resolved_models = resolve_markets_meta_table_models(models)
    if management_mode == "external_registered" and not data_source_uid:
        raise ValueError("external_registered MetaTables require data_source_uid.")
    requests: list[MetaTableRegistrationRequest] = []

    for model in resolved_models:
        platform_kwargs = {"labels": labels}
        external_kwargs = {
            **platform_kwargs,
            "data_source_uid": data_source_uid,
        }
        if management_mode == "platform_managed":
            registration_builder = (
                time_indexed_registration_request_from_sqlalchemy_model
                if is_time_index_meta_table_model(model)
                else platform_managed_registration_request_from_sqlalchemy_model
            )
            requests.append(
                registration_builder(
                    model,
                    **_platform_registration_kwargs(
                        model, base_kwargs=platform_kwargs, introspect=introspect
                    ),
                )
            )
            continue
        if management_mode == "external_registered":
            if is_time_index_meta_table_model(model):
                requests.append(
                    time_indexed_registration_request_from_sqlalchemy_model(
                        model,
                        **_platform_registration_kwargs(
                            model,
                            base_kwargs=platform_kwargs,
                            introspect=introspect,
                        ),
                    )
                )
                continue
            requests.append(
                external_registered_registration_request_from_sqlalchemy_model(
                    model,
                    introspect=True if introspect is None else introspect,
                    **external_kwargs,
                )
            )
            continue
        raise ValueError("management_mode must be 'platform_managed' or 'external_registered'.")

    return requests


def resolve_registered_markets_meta_tables(
    *,
    data_source_uid: str | None = None,
    management_mode: MarketsManagementMode = "platform_managed",
    timeout: int | float | tuple[float, float] | None = None,
    models: Sequence[MarketsModelSelector] | None = None,
) -> MarketsMetaTableRegistrationResult:
    """Resolve already-registered markets MetaTables without creating schemas.

    Each table is looked up by its namespace and name, with one request per namespace for
    the plain tables and one for the time-indexed ones.
    """

    resolved_models = resolve_markets_meta_table_models(models)
    filters: dict[str, Any] = {"management_mode": management_mode}
    if management_mode == "external_registered" and data_source_uid:
        filters["data_source__uid"] = data_source_uid
    logger.info(
        "Resolving registered markets MetaTable schemas",
        management_mode=management_mode,
        model_count=len(resolved_models),
        data_source_uid=data_source_uid,
    )
    registered = {
        **_registered_tables(
            MetaTable,
            [model for model in resolved_models if not is_time_index_meta_table_model(model)],
            filters=filters,
            timeout=timeout,
        ),
        **_registered_tables(
            TimeIndexMetaTable,
            [model for model in resolved_models if is_time_index_meta_table_model(model)],
            filters={},
            timeout=timeout,
        ),
    }
    missing = [
        str(model.__table__.fullname)
        for model in resolved_models
        if table_relation(model) not in registered
    ]
    if missing:
        raise LookupError(f"Could not resolve registered markets MetaTables for {missing!r}.")

    meta_table_by_model = {model: registered[table_relation(model)] for model in resolved_models}
    for model, meta_table in meta_table_by_model.items():
        _bind_model_meta_table(model, meta_table)
    logger.info(
        "Resolved registered markets MetaTable schemas",
        management_mode=management_mode,
        meta_table_count=len(meta_table_by_model),
    )

    return MarketsMetaTableRegistrationResult(
        meta_tables=list(meta_table_by_model.values()),
        models=resolved_models,
        meta_table_by_model=meta_table_by_model,
    )


def _registered_tables(
    resource: type[MetaTable],
    models: Sequence[type[MarketsBase]],
    *,
    filters: Mapping[str, Any],
    timeout: int | float | tuple[float, float] | None,
) -> dict[tuple[str, str], MetaTable]:
    """The registered tables of ``models``, by namespace and name."""

    names_by_namespace: dict[str, set[str]] = {}
    for model in models:
        namespace, name = table_relation(model)
        names_by_namespace.setdefault(namespace, set()).add(name)

    registered: dict[tuple[str, str], MetaTable] = {}
    for namespace, names in names_by_namespace.items():
        for meta_table in resource.filter_by_body(
            timeout=timeout,
            namespace=namespace,
            physical_table_name__in=sorted(names),
            limit=max(5000, len(names)),
            offset=0,
            **filters,
        ):
            relation = meta_table.relation
            if relation[0] != namespace or relation[1] not in names:
                raise LookupError(
                    f"The lookup of {namespace!r} tables {sorted(names)!r} returned "
                    f"{'.'.join(relation)!r}."
                )
            if relation in registered:
                raise LookupError(
                    f"{'.'.join(relation)!r} is registered more than once. Repair the "
                    "duplicate platform registrations."
                )
            registered[relation] = meta_table
    return registered


def _target_meta_tables_from_bound_models(
    models: Sequence[type[MarketsBase]] | None = None,
) -> dict[type[MarketsBase], str]:
    target_meta_tables: dict[type[MarketsBase], str] = {}
    candidates: list[type[MarketsBase]] = []
    seen: set[type[MarketsBase]] = set()
    for model in [*markets_meta_table_models(), *(models or [])]:
        if model in seen:
            continue
        seen.add(model)
        candidates.append(model)
    for model in candidates:
        get_meta_table_uid = getattr(model, "get_meta_table_uid", None)
        if not callable(get_meta_table_uid):
            continue
        meta_table_uid = get_meta_table_uid()
        if meta_table_uid in (None, ""):
            continue
        target_meta_tables[model] = str(meta_table_uid)
    return target_meta_tables


def _metatable_foreign_key_target_model(
    element: Any,
    *,
    source: type[MarketsBase],
    candidate_models: Sequence[type[MarketsBase]],
) -> type[MarketsBase]:
    target_table = element.column.table
    models_by_table = _models_by_table_fullname(candidate_models)
    target_model = models_by_table.get(str(target_table.fullname))
    if target_model is None:
        target_model = _model_on_the_same_base(source, target_table)
    if target_model is None:
        raise ValueError(
            "Markets MetaTable foreign key target is not in the loaded provider model graph: "
            f"{target_table.fullname!r}."
        )
    return target_model


def _model_on_the_same_base(source: type[Any], table: Table) -> type[MarketsBase] | None:
    """The Markets-mixin model of ``table`` on the declarative base of ``source``.

    A project's tables live on the project's own base, where a key can lead from one
    to another. Only such a target is looked up there: the base's other models do not
    enter the resolution.
    """

    mapper = getattr(source, "__mapper__", None)
    if mapper is None:
        return None
    models = [
        other.class_
        for other in mapper.registry.mappers
        if other.local_table is table and _is_markets_model(other.class_)
    ]
    return _models_by_table_fullname(models).get(str(table.fullname))


def _metatable_foreign_key_target_models(
    model: type[MarketsBase],
    *,
    candidate_models: Sequence[type[MarketsBase]],
) -> list[type[MarketsBase]]:
    targets: list[type[MarketsBase]] = []
    seen: set[type[MarketsBase]] = set()
    for foreign_key_constraint in model.__table__.foreign_key_constraints:
        for element in foreign_key_constraint.elements:
            target_model = _metatable_foreign_key_target_model(
                element,
                source=model,
                candidate_models=candidate_models,
            )
            if target_model in seen:
                continue
            seen.add(target_model)
            targets.append(target_model)
    return targets


def _models_by_table_fullname(
    models: Sequence[type[MarketsBase]],
) -> dict[str, type[MarketsBase]]:
    models_by_table: dict[str, type[MarketsBase]] = {}
    for model in models:
        table_fullname = str(model.__table__.fullname)
        existing = models_by_table.get(table_fullname)
        if existing is not None and existing is not model:
            raise ValueError(
                "Duplicate markets SQLAlchemy table name "
                f"{table_fullname!r} for {existing.__name__} and {model.__name__}."
            )
        models_by_table[table_fullname] = model
    return models_by_table


def _bind_model_meta_table(model: type[MarketsBase], meta_table: MetaTable) -> None:
    model._bind_meta_table(meta_table)


__all__ = [
    "MarketsManagementMode",
    "MarketsModelSelector",
    "MarketsMetaTableRegistrationResult",
    "build_markets_registration_requests",
    "find_model",
    "markets_foreign_key_target_identifiers",
    "markets_meta_table_models",
    "resolve_registered_markets_meta_tables",
    "resolve_markets_meta_table_model",
    "resolve_markets_meta_table_models",
]
