from __future__ import annotations

from collections.abc import Sequence

from msm.base import MarketsBase
from msm.models.registration import (
    MarketsManagementMode,
    MarketsMetaTableRegistrationResult,
    find_model,
)
from msm.models.assets import AssetTable, AssetTypeTable
from msm.models.indices import IndexTable, IndexTypeTable

from .models.curve_building_details import CurveBuildingDetailsTable
from .models.curves import CurveTable
from .models.index_convention_details import IndexConventionDetailsTable
from .models.market_data_bindings import (
    PricingMarketDataSetBindingTable,
    PricingMarketDataSetCurveBindingTable,
    PricingMarketDataSetTable,
)
from .models.pricing_details import AssetCurrentPricingDetailsTable

PricingManagementMode = MarketsManagementMode
PricingMetaTableRegistrationResult = MarketsMetaTableRegistrationResult
PricingModelSelector = str | type[MarketsBase]


def pricing_sqlalchemy_models() -> list[type[MarketsBase]]:
    """Return pricing SQLAlchemy models in MetaTable dependency order.

    Includes the ADR 0017 pricing TimeIndexTableUpdater output storage MetaTables after their
    FK target MetaTables (``AssetTable``, ``IndexTable``, ``CurveTable``).
    """

    return [
        AssetTypeTable,
        AssetTable,
        IndexTypeTable,
        IndexTable,
        IndexConventionDetailsTable,
        CurveTable,
        CurveBuildingDetailsTable,
        AssetCurrentPricingDetailsTable,
        PricingMarketDataSetTable,
        PricingMarketDataSetBindingTable,
        PricingMarketDataSetCurveBindingTable,
        *_pricing_time_index_storage_models(),
    ]


def _pricing_time_index_storage_models() -> list[type[MarketsBase]]:
    """Return ADR 0017 pricing TimeIndexTableUpdater output storage MetaTables in FK order.

    Imported lazily to avoid an import cycle: the pricing storage module imports
    domain/pricing MetaTables for its FK targets.
    """

    from msm_pricing.time_index.curves.storage import DiscountCurvesStorage
    from msm_pricing.time_index.index_fixings.storage import IndexFixingsStorage
    from msm_pricing.time_index.pricing_details.storage import AssetPricingDetailsStorage

    return [
        DiscountCurvesStorage,
        IndexFixingsStorage,
        AssetPricingDetailsStorage,
    ]


def resolve_pricing_meta_table_model(model: PricingModelSelector) -> type[MarketsBase]:
    """Resolve a pricing MetaTable model by class, table name or class name."""

    if isinstance(model, type):
        return model

    found = find_model(str(model), pricing_sqlalchemy_models())
    if found is None:
        raise ValueError(f"Unknown pricing MetaTable model {str(model)!r}.")
    return found


def resolve_pricing_meta_table_models(
    models: Sequence[PricingModelSelector] | None = None,
) -> list[type[MarketsBase]]:
    """Resolve selected pricing MetaTable models in pricing dependency order."""

    all_models = pricing_sqlalchemy_models()
    if models is None:
        return all_models

    selected = {resolve_pricing_meta_table_model(model) for model in models}
    resolved = [model for model in all_models if model in selected]
    missing = selected.difference(resolved)
    if missing:
        missing_names = ", ".join(sorted(model.__name__ for model in missing))
        raise ValueError(f"Unsupported pricing MetaTable model selection: {missing_names}.")
    return resolved


__all__ = [
    "PricingManagementMode",
    "PricingMetaTableRegistrationResult",
    "PricingModelSelector",
    "pricing_sqlalchemy_models",
    "resolve_pricing_meta_table_model",
    "resolve_pricing_meta_table_models",
]
