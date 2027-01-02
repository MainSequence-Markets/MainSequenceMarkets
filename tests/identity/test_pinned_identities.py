"""Identities that a rename or a module move must not change by accident.

Several persisted identities are derived from where code lives and what it is
called:

- MetaTables hashes each updater's and each configuration class's
  ``{module, qualname}`` into the producer's ``update_hash``, and refers to a
  nested updater by that nested updater's ``update_hash``.
- ``signal_uid``, the portfolio configuration hash and the rebalance strategy
  revision include class paths and nested updater hashes. ``msm.identity`` maps
  moved paths and nested hashes back to their pre-rename values before hashing.
- A table is its schema and name, ``mainsequence_markets.asset``, which each model
  states in ``__metatable_namespace__`` and ``__tablename__``.

A computed signal is a MetaTables updater (2026-11-24): its class path is pinned with
the updaters' and with the signals'.

Changing a value pinned here rotates that identity in every Environment: new
``TimeIndexTableUpdate`` records, a new ``signal_uid`` whose rows do not include
the old ones, a different strategy revision on ledger events, or a different
table. ``PINNED_UPDATE_HASHES`` are MetaTables' own hashes and change whenever a
pinned class path changes; no other pinned value may. Change a pinned value only
on purpose and record the rotation in ``CHANGELOG.md``.
"""

from __future__ import annotations

import importlib
import pkgutil
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest
from pydantic import Field

from metatables import TimeIndexTableUpdateConfig, TimeIndexTableUpdater
from msm.time_index.assets import AssetSnapshot
from msm.time_index.indices import IndexValues1d
import msm.identity as identity
from msm.identity import pre_rename_update_hash
from msm.settings import DEFAULT_MARKETS_NAMESPACE
from msm_migrations.registry import metatable_provider_models
from msm_portfolios.configuration import (
    PortfolioConfigBaseModel,
    compute_strategy_revision,
)
from msm_portfolios.contrib.prices.updaters import InterpolatedPrices, InterpolatedPricesConfig
from msm_portfolios.contrib.signals.intraday_trend import IntradayTrend, IntradayTrendConfig
from msm_portfolios.time_index import (
    SignalWeights,
    SignalWeightsSource,
    compute_portfolio_configuration_hash,
    compute_signal_uid,
)
from msm_portfolios.time_index.contract_instances import PortfolioRebalanceStateInstance
from tests.support.pinned_identities import (
    LIBRARY_SIGNALS,
    NESTED_PORTFOLIOS,
    PINNED_PRE_RENAME_UPDATE_HASHES,
    STRATEGIES,
    PinnedBase,
    PinnedInterpolatedPrices,
    _built_updaters,
    _portfolio_configuration,
    _signal,
)

MARKETS_PACKAGES = ("msm", "msm_portfolios", "msm_pricing")

PINNED_TABLE_NAMES = {
    "AccountAllocationLinesStorage": "account_allocation_lines",
    "AccountAllocationModelTable": "account_allocation_model",
    "AccountGroupTable": "account_group",
    "AccountHoldingsSetTable": "account_holdings_set",
    "AccountHoldingsStorage": "account_holdings",
    "AccountTable": "account",
    "AccountTargetAllocationTable": "account_target_allocation",
    "AssetCalendarTable": "asset_calendar",
    "AssetCategoryMembershipTable": "asset_category_membership",
    "AssetCategoryTable": "asset_category",
    "AssetCurrentPricingDetailsTable": "asset_current_pricing_details",
    "AssetPricingDetailsStorage": "asset_pricing_details",
    "AssetSnapshotsStorage": "asset_snapshots",
    "AssetTable": "asset",
    "AssetTypeTable": "asset_type",
    "BondAssetDetailsTable": "bond_asset_details",
    "CalendarExceptionTable": "calendar_exception",
    "CalendarSessionRuleTable": "calendar_session_rule",
    "CalendarTable": "calendar",
    "CurrencySpotAssetDetailsTable": "currency_spot_asset_details",
    "CurveBuildingDetailsTable": "curve_building_details",
    "CurveTable": "curve",
    "DiscountCurvesStorage": "discount_curves",
    "ExternalPricesStorage": "external_prices",
    "FutureAssetDetailsTable": "future_asset_details",
    "IndexConventionDetailsTable": "index_convention_details",
    "IndexDatasetAvailabilityTable": "index_dataset_availability",
    "IndexFixingsStorage": "index_fixings",
    "IndexFormulaDefinitionTable": "index_formula_definition",
    "IndexFormulaInputTable": "index_formula_input",
    "IndexTable": "index",
    "IndexTypeTable": "index_type",
    "IndexValuesStorage": "index_values",
    "IndexValues1m": "index_values__t_1m",
    "IndexValues1h": "index_values__t_1h",
    "IndexValues1d": "index_values__t_1d",
    "IssuerTable": "issuer",
    "OpenFigiAssetDetailsTable": "openfigi_asset_details",
    "OrderEventsStorage": "order_events",
    "OrderManagerTable": "order_manager",
    "OrderTable": "order",
    "OrdersStorage": "order_state",
    "PortfolioAnalyticsStorage": "portfolio_analytics",
    "PortfolioCalendarEventsStorage": "portfolio_calendar_events",
    "PortfolioCashFlowsStorage": "portfolio_cash_flows",
    "PortfolioEventLedgerStorage": "portfolio_event_ledger",
    "PortfolioGroupMembershipTable": "portfolio_group_membership",
    "PortfolioGroupTable": "portfolio_group",
    "PortfolioMetadataTable": "portfolio_metadata",
    "PortfolioRebalanceStateStorage": "portfolio_rebalance_state",
    "PortfolioStateStorage": "portfolio_state",
    "PortfolioTable": "portfolio",
    "PortfolioWeightsStorage": "portfolio_weights",
    "PortfoliosStorage": "portfolio_values",
    "PositionSetTable": "position_set",
    "PricingMarketDataSetBindingTable": "pricing_market_data_set_binding",
    "PricingMarketDataSetCurveBindingTable": "pricing_market_data_set_curve_binding",
    "PricingMarketDataSetTable": "pricing_market_data_set",
    "RebalanceStrategyMetadataTable": "rebalance_strategy_metadata",
    "SignalMetadataTable": "signal_metadata",
    "SignalWeightsStorage": "signal_weights",
    "TargetPositionsStorage": "target_positions",
    "TradesStorage": "trades",
    "VirtualFundHoldingsSetTable": "virtual_fund_holdings_set",
    "VirtualFundHoldingsStorage": "virtual_fund_holdings",
    "VirtualFundTable": "virtual_fund",
}

PINNED_UPDATER_PATHS = (
    "msm.storage_copies:TimeIndexRowsCopy",
    "msm.time_index.accounts.virtual_funds:VirtualFundHoldings",
    "msm.time_index.accounts:AccountHoldings",
    "msm.time_index.accounts:HoldingsUpdater",
    "msm.time_index.accounts:TargetPositions",
    "msm.time_index.assets.asset_indexed:AssetIndexedUpdater",
    "msm.time_index.assets.snapshots:AssetSnapshot",
    "msm.time_index.assets.snapshots:AssetTimestampedUpdater",
    "msm.time_index.execution:ExecutionUpdater",
    "msm.time_index.execution:OrderEvents",
    "msm.time_index.execution:Orders",
    "msm.time_index.execution:Trades",
    "msm.time_index.indices.formula:FormulaIndexUpdater",
    "msm.time_index.indices.timestamped:IndexTimestampedUpdater",
    "msm.time_index.indices.values:IndexValuesUpdater",
    "msm.time_index.utils.stamped:StampedUpdater",
    "msm_portfolios.contrib.prices.updaters:InterpolatedPrices",
    # A computed signal is its own node, with its producer's table (2026-11-24).
    "msm_portfolios.contrib.signals.external_weights:ExternalWeights",
    "msm_portfolios.contrib.signals.fixed_weights:FixedWeights",
    "msm_portfolios.contrib.signals.intraday_trend:IntradayTrend",
    "msm_portfolios.contrib.signals.market_cap:MarketCap",
    "msm_portfolios.contrib.signals.portfolio_replicator:ETFReplicator",
    "msm_portfolios.time_index.base:AssetScopedPortfolioCanonicalUpdater",
    "msm_portfolios.time_index.base:PortfolioCanonicalUpdater",
    "msm_portfolios.time_index.portfolios.accounting:PortfolioEngine",
    "msm_portfolios.time_index.portfolios.analytics:PortfolioAnalytics",
    "msm_portfolios.time_index.portfolios.calendar_events:PortfolioCalendarEvents",
    "msm_portfolios.time_index.portfolios.rebalance:PortfolioRebalance",
    "msm_portfolios.time_index.signals.weights:SignalWeights",
    "msm_pricing.time_index.curves:CurveTimestampedUpdater",
    "msm_pricing.time_index.curves:DiscountCurvesUpdater",
    "msm_pricing.time_index.index_fixings:FixingRatesUpdater",
    "msm_pricing.time_index.pricing_details:AssetPricingDetail",
)

PINNED_PUBLISHED_NODE_PATHS = (
    # Nodes of the published portfolio series (ADR 0060): no MetaTables update hash.
    "msm_portfolios.time_index.portfolios.weights:PortfolioWeights",
    "msm_portfolios.time_index.portfolios:PortfolioValues",
)

PINNED_SIGNAL_PATHS = (
    # Every signal, computed or published: its class path is hashed into its signal_uid.
    "msm_portfolios.contrib.signals.application_weights:ApplicationWeights",
    "msm_portfolios.contrib.signals.external_weights:ExternalWeights",
    "msm_portfolios.contrib.signals.fixed_weights:FixedWeights",
    "msm_portfolios.contrib.signals.intraday_trend:IntradayTrend",
    "msm_portfolios.contrib.signals.market_cap:MarketCap",
    "msm_portfolios.contrib.signals.portfolio_replicator:ETFReplicator",
    "msm_portfolios.time_index.signals.weights:SignalWeights",
)

PINNED_CONFIGURATION_PATHS = (
    "msm.time_index.accounts:HoldingsUpdaterConfiguration",
    "msm.time_index.accounts:TargetPositionsConfiguration",
    "msm.time_index.assets.asset_indexed:AssetIndexedUpdaterConfiguration",
    "msm.time_index.assets.snapshots:AssetUpdaterConfiguration",
    "msm.time_index.assets.snapshots:AssetSnapshotConfiguration",
    "msm.time_index.execution:ExecutionUpdaterConfiguration",
    "msm.time_index.indices.formula:FormulaIndexUpdaterConfiguration",
    "msm.time_index.indices.timestamped:IndexUpdaterConfiguration",
    "msm.time_index.utils.stamped:StampedUpdaterConfiguration",
    "msm_portfolios.contrib.prices.updaters:InterpolatedPricesConfig",
    "msm_portfolios.time_index.base:PortfolioCanonicalUpdaterConfiguration",
    "msm_portfolios.time_index.portfolios.accounting:PortfolioEngineConfiguration",
    "msm_portfolios.time_index.portfolios.analytics:PortfolioAnalyticsConfiguration",
    "msm_portfolios.time_index.portfolios.calendar_events:PortfolioCalendarEventsConfiguration",
    "msm_portfolios.time_index.portfolios.rebalance:PortfolioRebalanceConfiguration",
    "msm_pricing.time_index.curves:CurveConfig",
    "msm_pricing.time_index.curves:CurveUpdaterConfiguration",
    "msm_pricing.time_index.index_fixings:IndexFixingConfiguration",
    "msm_pricing.time_index.pricing_details:AssetPricingDetailConfiguration",
)

PINNED_SIGNAL_UIDS = {
    "library_signal_weights": "bae957552a8ef090996db67ef64e846a",
    # Rotated when FixedWeightsConfig gained signal_time_index (#134).
    "library_fixed_weights": "f7544fc3893593aafb4bb83d29e56f0d",
    "library_application_weights": "18737141b453a2a42ea24500673fdc29",
    "application_signal": "278f13bd9d683932451e5f4087fec5a7",
}

PINNED_PORTFOLIO_CONFIGURATION_HASHES = {
    # Rotated by the next-observed-price fill rule (issue #89, ADR 0058).
    "library_signal_weights": "7bc09bfb4b3c8d0c7b02dbf5980ee435",
    # Rotated again with the FixedWeights signal_uid (#134).
    "library_fixed_weights": "5949c5708874269eee666ff45a7c68a9",
}

PINNED_UPDATE_HASHES = {
    # Rotated in 3.0.0 when the classes moved to msm.time_index and
    # msm_portfolios.contrib.prices.updaters (ADR 0048).
    "asset_snapshot": "assetsnapshot_2c23328aa435dea1f0c8a8cc11b86b54",
    # Rotated in 5.0.0 for the positional configuration this is built with (MetaTables#130),
    # and in 6.2.0 when InterpolatedPricesConfig lost source_time_index_meta_table_uid: a
    # source is an instance or a table reference (ADR 0066, decision 4). Both rotated in
    # 6.7.0 with the namespace MetaTables hashes, mainsequence_markets.
    "interpolated_prices": "interpolatedprices_66c5a25e44b8d69262c97f67f757c7d4",
}


PINNED_NESTED_SIGNAL_UIDS = {
    "intraday_trend_on_interpolated_prices": "c94254b4ab5f0cf1a5faa0c0751c6737",
}

PINNED_NESTED_PORTFOLIO_CONFIGURATION_HASHES = {
    # Rotated by the next-observed-price fill rule (issue #89, ADR 0058). All four
    # rotated again with their bar strategies' execution_policy (#90), and with the
    # FixedWeights signal_uid they hold (#134).
    "interpolated_prices_valuation": "47b0f796d3b52a0bf0839875c5a0882a",
    # Execution windows are datetime.time values, which hash as ISO strings.
    "time_weighted_rebalance": "34ca96b85ea7a2d559b5beb4b05242e4",
    "volume_participation_rebalance": "27141c729e29e26698159da23facc199",
    "trailing_average_daily_volume_rebalance": "26ef20d2d8004c7237f3ed45decb3cde",
}

PINNED_STRATEGY_REVISIONS = {
    # Every revision rotated with the next-observed-price fill rule (issue #89, ADR 0058).
    # The three on interpolated prices rotated again in 5.0.0, with that updater's hash.
    # The four bar strategies rotated again with their execution_policy (#90). The three on
    # interpolated prices rotated again in 6.2.0, with that updater's hash (ADR 0066,
    # decision 4). The four with an updater inside rotated in 6.7.0 with its namespace.
    "immediate_signal": "4bb1737493f36ab0a848c48692c2308f5cd370e997f18e32636af967d80ce409",
    "liquidity_constrained_on_asset_snapshot": (
        "b3cb657744a65501259aa0deeba3b3d29a475b2c30cd051ba4f7de55e97cb794"
    ),
    "time_weighted_on_interpolated_prices": (
        "176a30531cb1eabd21fb59489643c7ec9643dfba2397ded2c1c713a4c7725788"
    ),
    "volume_participation_on_interpolated_prices": (
        "b3c49283f6db336b6f507a28357e41ecb3a85341e68e1cd5a6a003cdc0f82499"
    ),
    "trailing_average_daily_volume_on_asset_snapshot": (
        "0c5d132209e43afd074df82b2134109a3ec59a5a4ce1a001fa8751447c15ac0b"
    ),
}

PINNED_CONFIGURED_STORAGE = {
    "index_values_1d": "mainsequence_markets.index_values__t_1d",
    "interpolated_prices_1d_ffill": (
        # Keyed by its source table (#95), which is named with its schema (6.7.0).
        "pinned_app.interpolated_prices__a7b31d395f93934a"
    ),
    "rebalance_state_contract_instance": (
        "mainsequence_markets.portfolio_rebalance_state__pinned_identity"
    ),
}


class ApplicationSignalConfiguration(PortfolioConfigBaseModel):
    """A signal configuration declared by an application, outside ms-markets."""

    lookback_days: int = Field(20, description="Days of history the signal reads.")


class ApplicationSignal(SignalWeights):
    """A signal declared by an application, outside ms-markets."""


# The application signal's uid hashes its class path in this module; keep it here.
SIGNALS: dict[str, Callable[[], SignalWeights]] = {
    **LIBRARY_SIGNALS,
    "application_signal": lambda: _signal(
        ApplicationSignal,
        ApplicationSignalConfiguration(lookback_days=20),
    ),
}


@contextmanager
def _renamed(cls: type, name: str) -> Iterator[type]:
    """Rename a class in place; type slots cannot be restored by monkeypatch."""

    original = cls.__name__, cls.__qualname__
    cls.__name__ = cls.__qualname__ = name
    try:
        yield cls
    finally:
        cls.__name__, cls.__qualname__ = original


@pytest.fixture
def updaters() -> Iterator[dict[str, TimeIndexTableUpdater]]:
    with _built_updaters() as built:
        yield built


NESTED_SIGNALS: dict[str, Callable[[dict[str, Any]], SignalWeights]] = {
    "intraday_trend_on_interpolated_prices": lambda updaters: _signal(
        IntradayTrend,
        IntradayTrendConfig(
            price_source_instance=updaters["interpolated_prices"],
            asset_symbols_by_exchange={"XNAS": ["ASSET_A", "ASSET_B"]},
            calendar_identifier="XNAS",
        ),
    ),
}


class PinnedRebalanceState(PortfolioRebalanceStateInstance, PinnedBase):
    __instance_key__ = "pinned_identity"
    __metatable_concept_name__ = "Pinned Rebalance State"
    __metatable_namespace__ = DEFAULT_MARKETS_NAMESPACE


CONFIGURED_STORAGE: dict[str, Callable[[], type]] = {
    "index_values_1d": lambda: IndexValues1d,
    "interpolated_prices_1d_ffill": lambda: PinnedInterpolatedPrices,
    "rebalance_state_contract_instance": lambda: PinnedRebalanceState,
}


def _import_markets_modules() -> None:
    for package_name in MARKETS_PACKAGES:
        package = importlib.import_module(package_name)
        for module in pkgutil.walk_packages(package.__path__, prefix=f"{package_name}."):
            importlib.import_module(module.name)


def _defined_subclass_paths(base: type) -> set[str]:
    """Return ``module:qualname`` for every ms-markets class importable at its own path."""

    _import_markets_modules()
    paths: set[str] = set()
    seen: set[type] = set()
    pending = [base]
    while pending:
        for subclass in pending.pop().__subclasses__():
            if subclass in seen:
                continue
            seen.add(subclass)
            pending.append(subclass)
            if subclass.__module__.split(".")[0] not in MARKETS_PACKAGES:
                continue
            try:
                module = importlib.import_module(subclass.__module__)
            except ImportError:
                continue
            if getattr(module, subclass.__qualname__, None) is subclass:
                paths.add(f"{subclass.__module__}:{subclass.__qualname__}")
    return paths


def _assert_paths_pinned(found: set[str], pinned: tuple[str, ...], kind: str) -> None:
    moved = sorted(set(pinned) - found)
    added = sorted(found - set(pinned))
    assert not moved, (
        f"These {kind} classes are no longer defined at their pinned path. MetaTables "
        f"hashes that path, so every producer built from them gets a new update_hash: "
        f"{moved}"
    )
    assert not added, (
        f"New {kind} classes are not pinned yet. Add their paths so a later move is "
        f"caught: {added}"
    )


def test_metatable_models_keep_their_schema_and_table_names() -> None:
    models = metatable_provider_models()

    assert {model.__name__: model.__table__.name for model in models} == PINNED_TABLE_NAMES
    assert {model.__table__.schema for model in models} == {"mainsequence_markets"}


def test_updater_class_paths_are_pinned() -> None:
    _assert_paths_pinned(
        _defined_subclass_paths(TimeIndexTableUpdater),
        PINNED_UPDATER_PATHS,
        "updater",
    )


def test_published_series_node_class_paths_are_pinned() -> None:
    from msm_portfolios.series_nodes import PublishedSeriesNode

    _assert_paths_pinned(
        _defined_subclass_paths(PublishedSeriesNode),
        PINNED_PUBLISHED_NODE_PATHS,
        "published series node",
    )


def test_signal_class_paths_are_pinned() -> None:
    _assert_paths_pinned(
        _defined_subclass_paths(SignalWeightsSource),
        PINNED_SIGNAL_PATHS,
        "signal",
    )


def test_updater_configuration_class_paths_are_pinned() -> None:
    _assert_paths_pinned(
        _defined_subclass_paths(TimeIndexTableUpdateConfig),
        PINNED_CONFIGURATION_PATHS,
        "configuration",
    )


@pytest.mark.parametrize("signal_name", sorted(PINNED_SIGNAL_UIDS))
def test_signal_uid_is_pinned(signal_name: str) -> None:
    assert compute_signal_uid(SIGNALS[signal_name]()) == PINNED_SIGNAL_UIDS[signal_name]


@pytest.mark.parametrize("signal_name", sorted(PINNED_PORTFOLIO_CONFIGURATION_HASHES))
def test_portfolio_configuration_hash_is_pinned(signal_name: str) -> None:
    configuration = _portfolio_configuration(SIGNALS[signal_name]())

    assert (
        compute_portfolio_configuration_hash(configuration)
        == PINNED_PORTFOLIO_CONFIGURATION_HASHES[signal_name]
    )


@pytest.mark.parametrize("name", sorted(PINNED_UPDATE_HASHES))
def test_metatables_update_hash_is_pinned(updaters, name: str) -> None:
    assert updaters[name].update_hash == PINNED_UPDATE_HASHES[name]


@pytest.mark.parametrize("name", sorted(PINNED_PRE_RENAME_UPDATE_HASHES))
def test_pre_rename_update_hash_is_pinned(updaters, name: str) -> None:
    assert pre_rename_update_hash(updaters[name]) == PINNED_PRE_RENAME_UPDATE_HASHES[name]


@pytest.mark.parametrize("name", sorted(PINNED_NESTED_SIGNAL_UIDS))
def test_signal_uid_with_nested_updaters_is_pinned(updaters, name: str) -> None:
    assert compute_signal_uid(NESTED_SIGNALS[name](updaters)) == PINNED_NESTED_SIGNAL_UIDS[name]


@pytest.mark.parametrize("name", sorted(PINNED_NESTED_PORTFOLIO_CONFIGURATION_HASHES))
def test_portfolio_configuration_hash_with_nested_updaters_is_pinned(updaters, name: str) -> None:
    configuration = NESTED_PORTFOLIOS[name](updaters)

    assert (
        compute_portfolio_configuration_hash(configuration)
        == PINNED_NESTED_PORTFOLIO_CONFIGURATION_HASHES[name]
    )


@pytest.mark.parametrize("name", sorted(PINNED_STRATEGY_REVISIONS))
def test_rebalance_strategy_revision_is_pinned(updaters, name: str) -> None:
    assert compute_strategy_revision(STRATEGIES[name](updaters)) == PINNED_STRATEGY_REVISIONS[name]


@pytest.mark.parametrize("name", sorted(PINNED_CONFIGURED_STORAGE))
def test_configured_storage_keeps_its_schema_and_table_name(name: str) -> None:
    assert CONFIGURED_STORAGE[name]().__table__.fullname == PINNED_CONFIGURED_STORAGE[name]


def test_simulated_class_moves_keep_ms_markets_identities(monkeypatch) -> None:
    """Move and rename pinned classes, as a package rename would, and re-derive every identity."""

    monkeypatch.setattr(
        identity,
        "PRE_RENAME_MODULES",
        (
            ("msm.relocated", "msm.data_nodes"),
            ("msm_portfolios.relocated_prices", "msm_portfolios.contrib.prices.data_nodes"),
            ("msm_portfolios.relocated_signals", "msm_portfolios.data_nodes.signals.weights"),
        ),
    )
    monkeypatch.setattr(identity, "PRE_RENAME_CLASS_NAMES", {"RelocatedSnapshot": "AssetSnapshot"})
    for cls, module in (
        (AssetSnapshot, "msm.relocated.assets.snapshots"),
        (InterpolatedPrices, "msm_portfolios.relocated_prices"),
        (InterpolatedPricesConfig, "msm_portfolios.relocated_prices"),
        (SignalWeights, "msm_portfolios.relocated_signals"),
    ):
        monkeypatch.setattr(cls, "__module__", module)

    with _renamed(AssetSnapshot, "RelocatedSnapshot"), _built_updaters() as moved:
        for name in PINNED_UPDATE_HASHES:
            assert moved[name].update_hash != PINNED_UPDATE_HASHES[name]
            assert pre_rename_update_hash(moved[name]) == PINNED_PRE_RENAME_UPDATE_HASHES[name]
        for name, build in NESTED_SIGNALS.items():
            assert compute_signal_uid(build(moved)) == PINNED_NESTED_SIGNAL_UIDS[name]
        for name, build in NESTED_PORTFOLIOS.items():
            assert (
                compute_portfolio_configuration_hash(build(moved))
                == PINNED_NESTED_PORTFOLIO_CONFIGURATION_HASHES[name]
            )
        for name, build in STRATEGIES.items():
            assert compute_strategy_revision(build(moved)) == PINNED_STRATEGY_REVISIONS[name]

    signal = SIGNALS["library_signal_weights"]()
    assert compute_signal_uid(signal) == PINNED_SIGNAL_UIDS["library_signal_weights"]
    assert (
        compute_portfolio_configuration_hash(_portfolio_configuration(signal))
        == PINNED_PORTFOLIO_CONFIGURATION_HASHES["library_signal_weights"]
    )
