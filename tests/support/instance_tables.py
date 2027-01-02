"""Instance tables declared with class statements, one per contract (ADR 0066).

``tests/identity/instance_tables.json`` holds what each builds: table name, DDL and
registration request. ``tests/identity/test_storage_instances.py`` checks them, and that
each class imports back by its ``module:qualname``.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from metatables import sqlalchemy_naming_convention
from msm.settings import DEFAULT_MARKETS_NAMESPACE
from msm.time_index.accounts.storage import AccountHoldingsInstance, TargetPositionsInstance
from msm.time_index.accounts.virtual_funds.storage import VirtualFundHoldingsInstance
from msm.time_index.assets.storage import AssetSnapshotsStorage
from msm.time_index.execution.storage import OrderEventsInstance, OrdersInstance, TradesInstance
from msm.time_index.indices.storage import IndexValuesInstance
from msm_portfolios.time_index.contract_instances import (
    PortfolioCalendarEventsInstance,
    PortfolioEventLedgerInstance,
    PortfolioRebalanceStateInstance,
)
from msm_portfolios.time_index.prices.storage import (
    ExternalPricesInstance,
    ExternalPricesStorage,
    InterpolatedPricesInstance,
    interpolated_prices_instance_key,
)
from msm_portfolios.time_index.signals.storage import SignalWeightsInstance
from msm_pricing.time_index.curves.storage import DiscountCurvesInstance
from msm_pricing.time_index.index_fixings.storage import IndexFixingsInstance
from msm_pricing.time_index.pricing_details.storage import AssetPricingDetailsInstance


class PinnedOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class ExampleOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class ProviderOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class CurvesOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class AppOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class CadenceOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class IndexOwnerBase(DeclarativeBase):
    metadata = MetaData(naming_convention=sqlalchemy_naming_convention())


class PinnedOwner:
    __metatable_namespace__ = "pinned_app"


class EqualWeightsExampleOwner:
    __metatable_namespace__ = "equal_weight_example"


class Provider:
    __metatable_namespace__ = "my_provider"


class App:
    __metatable_namespace__ = "my_app"


class IndexProvider:
    __metatable_namespace__ = "index_values_example"


class PinnedInterpolatedPrices(InterpolatedPricesInstance, PinnedOwner, PinnedOwnerBase):
    __instance_key__ = interpolated_prices_instance_key(
        source_table=AssetSnapshotsStorage.__table__.fullname,
        source_cadence="1d",
        upsample_frequency_id="1d",
        intraday_bar_interpolation_rule="ffill",
    )
    __metatable_concept_name__ = "Pinned Interpolated Prices"
    __cadence__ = "1d"


class PinnedRebalanceState(PortfolioRebalanceStateInstance, PinnedOwnerBase):
    __instance_key__ = "pinned_identity"
    __metatable_concept_name__ = "Pinned Rebalance State"
    __metatable_namespace__ = DEFAULT_MARKETS_NAMESPACE


class EqualWeightsInterpolatedPrices(
    InterpolatedPricesInstance, EqualWeightsExampleOwner, ExampleOwnerBase
):
    __instance_key__ = interpolated_prices_instance_key(
        source_table=ExternalPricesStorage.__table__.fullname,
        source_cadence=ExternalPricesStorage.__cadence__,
        upsample_frequency_id="1d",
        intraday_bar_interpolation_rule="ffill",
    )
    __metatable_concept_name__ = "Equal Weights Interpolated Prices"
    __cadence__ = "1d"


class EqualWeightsSignalWeights(SignalWeightsInstance, EqualWeightsExampleOwner, ExampleOwnerBase):
    __instance_key__ = "signals"
    __metatable_concept_name__ = "Equal Weights Signal Weights"


class ProviderDiscountCurves(DiscountCurvesInstance, Provider, ProviderOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Provider Discount Curves"


class ProviderIndexFixings(IndexFixingsInstance, Provider, ProviderOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Provider Index Fixings"


class ProviderAssetPricingDetails(AssetPricingDetailsInstance, Provider, ProviderOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Provider Asset Pricing Details"


class ExampleProviderDiscountCurves(DiscountCurvesInstance, CurvesOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Example Provider Discount Curves"
    __metatable_namespace__ = "example_provider"


class AppOrders(OrdersInstance, App, AppOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "App Orders"


class AppOrderEvents(OrderEventsInstance, App, AppOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "App Order Events"


class AppTrades(TradesInstance, App, AppOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "App Trades"


class KeptExternalPrices(ExternalPricesInstance, CadenceOwnerBase):
    __instance_key__ = "kept"
    __metatable_concept_name__ = "Kept External Prices"
    __metatable_namespace__ = "ns_cadence"


class ProviderRebalanceState(PortfolioRebalanceStateInstance, Provider, ProviderOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Provider Rebalance State"


class ProviderCalendarEvents(PortfolioCalendarEventsInstance, Provider, ProviderOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Provider Calendar Events"


class ProviderEventLedger(PortfolioEventLedgerInstance, Provider, ProviderOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "Provider Event Ledger"


class ProviderOneMinuteIndexValues(IndexValuesInstance, IndexProvider, IndexOwnerBase):
    __cadence__ = "1m"
    __metatable_concept_name__ = "Provider One Minute Index Values"


class ProviderDailyIndexValues(IndexValuesInstance, IndexProvider, IndexOwnerBase):
    __cadence__ = "1d"
    __metatable_concept_name__ = "Provider Daily Index Values"


class MyProviderDailyIndexValues(IndexValuesInstance, Provider, ProviderOwnerBase):
    __cadence__ = "1d"
    __metatable_concept_name__ = "My Provider Daily Index Values"


class AppAccountHoldings(AccountHoldingsInstance, App, AppOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "App Account Holdings"


class AppTargetPositions(TargetPositionsInstance, App, AppOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "App Target Positions"


class AppVirtualFundHoldings(VirtualFundHoldingsInstance, App, AppOwnerBase):
    __instance_key__ = "main"
    __metatable_concept_name__ = "App Virtual Fund Holdings"


DECLARED_TABLES: dict[str, type] = {
    "interpolated_prices_pinned": PinnedInterpolatedPrices,
    "interpolated_prices_equal_weights_example": EqualWeightsInterpolatedPrices,
    "signal_weights_equal_weights_example": EqualWeightsSignalWeights,
    "discount_curves": ProviderDiscountCurves,
    "index_fixings": ProviderIndexFixings,
    "asset_pricing_details": ProviderAssetPricingDetails,
    "discount_curves_example_provider": ExampleProviderDiscountCurves,
    "orders": AppOrders,
    "order_events": AppOrderEvents,
    "trades": AppTrades,
    "external_prices": KeptExternalPrices,
    "portfolio_rebalance_state": ProviderRebalanceState,
    "portfolio_calendar_events": ProviderCalendarEvents,
    "portfolio_event_ledger": ProviderEventLedger,
    "portfolio_rebalance_state_pinned": PinnedRebalanceState,
    "provider_index_values_1m": ProviderOneMinuteIndexValues,
    "provider_index_values_1d": ProviderDailyIndexValues,
    "my_provider_index_values_1d": MyProviderDailyIndexValues,
    "account_holdings": AppAccountHoldings,
    "target_positions": AppTargetPositions,
    "virtual_fund_holdings": AppVirtualFundHoldings,
}
"""Each class by its name in ``instance_tables.json``."""
