"""A portfolio's ledger goes on when an asset joins, and refuses corrected history (#173).

Each run books the whole ledger again and compares it with the stored one. A stored event
depends only on the assets that had a part in it: a valuation cites the assets held, a fill
its own asset's terms, and an asset's prices count from its first fill. Terms or prices of
an asset that joins later therefore change nothing stored.
"""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import pandas as pd
import pytest

from msm_portfolios.accounting import (
    MarketPriceValuationModel,
    PortfolioAccountingConfiguration,
    project_cash_flows,
    project_portfolio_values,
    project_portfolio_weights,
    project_state,
)
from msm_portfolios.rebalance_strategy import ImmediateSignal, TargetWeightExecutionModel
from msm_portfolios.recipes import delete_private_series
from msm_portfolios.time_index.portfolios.accounting import (
    PortfolioEngine,
    PortfolioEngineConfiguration,
)
from msm_portfolios.time_index.portfolios.storage import (
    PortfolioEventLedgerStorage,
    PortfolioRebalanceStateStorage,
)
from tests.support.pinned_identities import _bound
from tests.support.rebalance import (
    IncrementalRebalance,
    PublishedTable,
    calendar,
    nyse_sessions,
    signal_frame,
    stock_strategy,
    utc,
)
from tests.support.sqlite_markets import (
    _asset,
    _insert,
    _insert_many,
    _rows,
    serve_row_operations,
)

SESSIONS = nyse_sessions("2026-11-09", "2026-11-17")
FIRST_RUNS = SESSIONS[:4]
LATER_RUNS = SESSIONS[4:]
STATE_INDEX = ["time_index", "portfolio_identifier", "rebalance_intent_id", "asset_identifier"]

HOLD = [("2026-11-09T22:00:00Z", {"OLD": 0.5}), ("2026-11-10T22:00:00Z", {"OLD": 0.4})]
JOIN = [*HOLD, ("2026-11-12T22:00:00Z", {"OLD": 0.4, "NEW": 0.3})]
SELL = [*HOLD, ("2026-11-11T22:00:00Z", {"OLD": 0.0})]

CORRECTED = "Corrected source/state revisions require portfolio-tail replay"
RESTATED = "Exact replay changed canonical event records without a new revision"


class PortfolioRuns:
    """A portfolio's runs, one after each close: its rebalance, then its ledger.

    ``new_priced_at`` is how long before OLD's price NEW has its own, as on another exchange.
    """

    def __init__(self, tables, signals, strategy, *, new_priced_at=pd.Timedelta(0)) -> None:
        rows = [
            (close - early, asset, price * (1.0 + 0.01 * day))
            for day, (_, _, close) in enumerate(SESSIONS)
            for asset, price, early in (
                ("OLD", 100.0, pd.Timedelta(0)),
                ("NEW", 50.0, new_priced_at),
            )
        ]
        index = ["time_index", "asset_identifier"]
        self.prices = PublishedTable.build(
            "prices", pd.DataFrame(rows, columns=[*index, "close"]), index=index
        )
        self.state = PublishedTable.build(
            "state", pd.DataFrame(columns=STATE_INDEX), index=STATE_INDEX
        )
        self.rebalance = IncrementalRebalance(
            strategy=strategy,
            signals=PublishedTable.build(
                "signals",
                signal_frame(signals),
                index=["time_index", "signal_uid", "asset_identifier"],
            ),
            prices=self.prices,
            storage=tables.states,
            assets=("OLD", "NEW"),
        )
        self.ledger = pd.DataFrame()
        self.engine = object.__new__(PortfolioEngine)
        self.engine.output_table = tables.ledgers
        self.engine._retirement_boundary = lambda *_: None
        self.engine.get_df_between_dates = lambda **_: self.ledger

    def use(self, strategy) -> None:
        self.rebalance.strategy = strategy
        self.rebalance.node.rebalance_strategy = strategy

    def run(self, session) -> pd.DataFrame:
        """Run the portfolio after a session's close; answer the ledger rows it wrote."""
        self.rebalance.run(f"{session[0]}T21:30:00Z")
        if not self.rebalance.persisted.empty:
            self.state.rows = self.rebalance.persisted.reset_index()
        written = self.calculate()
        if not written.empty:
            self.ledger = written if self.ledger.empty else pd.concat([self.ledger, written])
        return written

    def calculate(self) -> pd.DataFrame:
        self.engine.config = PortfolioEngineConfiguration(
            portfolio_identifier="portfolio",
            valuation_asset_identifier="USD",
            valuation_source_instance=self.prices,
            valuation_column="close",
            accounting_configuration=PortfolioAccountingConfiguration(
                initial_nav=10_000.0,
                initial_state_time_index="2026-11-09T00:00:00Z",
                position_valuation_model_instance=MarketPriceValuationModel(),
            ),
            portfolio_rebalance_instance=self.state,
            rebalance_strategy_instance=self.rebalance.strategy,
        )
        return self.engine.update()

    def computed_at_once(self) -> pd.DataFrame:
        """The ledger the same state and prices give a run that finds none stored."""
        stored, self.ledger = self.ledger, pd.DataFrame()
        try:
            return self.calculate()
        finally:
            self.ledger = stored


@pytest.fixture
def tables():
    with (
        _bound(PortfolioRebalanceStateStorage, str(uuid.uuid4())) as states,
        _bound(PortfolioEventLedgerStorage, str(uuid.uuid4())) as ledgers,
    ):
        yield SimpleNamespace(states=states, ledgers=ledgers)


def with_terms(*assets):
    return stock_strategy(calendar(), assets=assets)


def default_terms():
    """A strategy that states no execution model: the ledger builds one from its fills."""
    return ImmediateSignal(calendar_events_instance=calendar(), calendar_identifier="XNYS")


# --- An asset joins --------------------------------------------------------------------


@pytest.mark.parametrize("new_priced_at", ["0h", "4h"], ids=["same times", "another exchange"])
@pytest.mark.parametrize(
    ("signals", "before", "after"),
    [
        (HOLD, lambda: with_terms("OLD"), lambda: with_terms("OLD")),
        (JOIN, lambda: with_terms("OLD", "NEW"), lambda: with_terms("OLD", "NEW")),
        (HOLD, lambda: with_terms("OLD"), lambda: with_terms("OLD", "NEW")),
        (JOIN, lambda: with_terms("OLD"), lambda: with_terms("OLD", "NEW")),
        (JOIN, default_terms, default_terms),
    ],
    ids=["nobody joins", "terms known", "terms added only", "joins with terms", "default terms"],
)
def test_the_ledger_goes_on_when_an_asset_joins(
    tables, signals, before, after, new_priced_at
) -> None:
    portfolio = PortfolioRuns(
        tables, signals, before(), new_priced_at=pd.Timedelta(new_priced_at)
    )
    for session in FIRST_RUNS:
        portfolio.run(session)
    portfolio.use(after())

    written = [portfolio.run(session) for session in LATER_RUNS]

    assert all(not rows.empty for rows in written)
    traded = portfolio.ledger[portfolio.ledger["record_kind"] == "position_delta"]
    assert set(traded["asset_identifier"]) == {asset for _, weights in signals for asset in weights}
    # Run after run, the ledger is the one a single run books from the initial state.
    pd.testing.assert_frame_equal(portfolio.ledger, portfolio.computed_at_once())


def test_an_assets_prices_count_from_its_first_fill(tables) -> None:
    """The days in cash before the first fill are valued; NEW's hours start with NEW."""
    portfolio = PortfolioRuns(
        tables, JOIN, with_terms("OLD", "NEW"), new_priced_at=pd.Timedelta("4h")
    )
    for session in SESSIONS:
        portfolio.run(session)

    values = project_portfolio_values(portfolio.ledger, initial_nav=10_000.0)
    times = list(values.index.get_level_values("time_index"))
    closes = [close for *_, close in SESSIONS]
    joined = [close - pd.Timedelta("4h") for close in closes if close >= utc("2026-11-13")]
    assert times == sorted([utc("2026-11-09"), *closes, *joined])


def test_an_asset_no_longer_held_makes_no_valuation_stale(tables) -> None:
    """NEW's prices stop after it is sold; the portfolio holds OLD, priced every day."""
    signals = [
        ("2026-11-09T22:00:00Z", {"OLD": 0.5, "NEW": 0.3}),
        ("2026-11-10T22:00:00Z", {"OLD": 0.5, "NEW": 0.0}),
    ]
    portfolio = PortfolioRuns(tables, signals, with_terms("OLD", "NEW"))
    rows = portfolio.prices.rows
    after_sale = (rows["asset_identifier"] == "NEW") & (rows["time_index"] > SESSIONS[2][2])
    portfolio.prices.rows = rows[~after_sale]
    for session in SESSIONS:
        portfolio.run(session)

    sold = portfolio.ledger.query("record_kind == 'position_delta' and asset_identifier == 'NEW'")
    assert sold["quantity_delta"].sum() == 0.0
    values = project_portfolio_values(portfolio.ledger, initial_nav=10_000.0)
    assert not values["valuation_stale"].any()


# --- History is corrected --------------------------------------------------------------


def correct_price(portfolio, asset: str, session, price: float) -> None:
    rows = portfolio.prices.rows
    at = (rows["asset_identifier"] == asset) & (rows["time_index"] == session[2])
    assert at.sum() == 1
    rows.loc[at, "close"] = price


def correct_fill(portfolio) -> None:
    state = portfolio.rebalance.persisted
    first = state["execution_price"].first_valid_index()
    state.loc[first, "execution_price"] *= 1.01


def new_terms(strategy, asset: str, **terms):
    """``strategy`` with other terms for one asset."""
    model = strategy.execution_model_instance
    specs = tuple(
        spec.model_copy(update=terms) if spec.asset_identifier == asset else spec
        for spec in model.instrument_specs
    )
    return strategy.model_copy(
        update={"execution_model_instance": TargetWeightExecutionModel(instrument_specs=specs)}
    )


@pytest.mark.parametrize(
    ("signals", "correct", "error", "message"),
    [
        (
            JOIN,
            lambda runs: runs.use(new_terms(runs.rebalance.strategy, "OLD", quantity_step=5.0)),
            NotImplementedError,
            CORRECTED,
        ),
        (
            JOIN,
            lambda runs: runs.use(
                new_terms(runs.rebalance.strategy, "NEW", terms_version="stock-v2")
            ),
            NotImplementedError,
            CORRECTED,
        ),
        (JOIN, correct_fill, NotImplementedError, CORRECTED),
        # A price that sized a later trade, the price of the last trade, and one that only
        # valued the position.
        (
            JOIN,
            lambda runs: correct_price(runs, "OLD", SESSIONS[2], 90.0),
            NotImplementedError,
            CORRECTED,
        ),
        (
            SELL,
            lambda runs: correct_price(runs, "OLD", SESSIONS[3], 90.0),
            NotImplementedError,
            CORRECTED,
        ),
        (JOIN, lambda runs: correct_price(runs, "NEW", SESSIONS[5], 40.0), ValueError, RESTATED),
    ],
    ids=["old terms", "new terms", "fill", "sizing price", "price it sold at", "held price"],
)
def test_a_correction_of_an_assets_own_history_is_refused(
    tables, signals, correct, error, message
) -> None:
    portfolio = PortfolioRuns(tables, signals, with_terms("OLD", "NEW"))
    for session in SESSIONS[:6]:
        portfolio.run(session)
    stored = portfolio.ledger.copy()
    correct(portfolio)

    with pytest.raises(error, match=message):
        portfolio.run(SESSIONS[6])

    pd.testing.assert_frame_equal(portfolio.ledger, stored)


# --- A ledger with other revisions is recomputed ---------------------------------------


def economics(ledger: pd.DataFrame) -> list[pd.DataFrame]:
    """What a ledger says happened: its trades, balances, cash flows, weights and values.

    Rows are ordered by what they say: the ledger orders the records of one event by their
    identifiers, which depend on the revisions.
    """
    flat = ledger.reset_index()
    postings = flat[flat["record_kind"].isin(["position_delta", "cash_delta", "cost"])]
    frames = [
        postings[["time_index", "record_kind", "asset_identifier", "quantity_delta", "price"]],
        project_state(ledger),
        project_cash_flows(ledger),
        project_portfolio_weights(ledger),
        project_portfolio_values(ledger, initial_nav=10_000.0),
    ]
    lineage = [
        "ledger_state_identifier",
        "originating_event_identifier",
        "event_identifier",
        "cash_flow_identifier",
    ]
    said = []
    for frame in frames:
        if frame.index.names != [None]:
            frame = frame.reset_index()
        frame = frame.drop(columns=lineage, errors="ignore")
        said.append(frame.sort_values(list(frame.columns), kind="stable", ignore_index=True))
    return said


def test_a_ledger_with_other_revisions_is_refused_until_it_is_recomputed(
    tables, monkeypatch
) -> None:
    """The operator's step after a release that changes what a revision covers.

    The stored fills carry the revisions of another version of the execution model. A run
    refuses them and writes nothing. With the portfolio's ledger rows deleted, the next
    run books the same history again from the initial state, and the runs after extend it.
    """
    portfolio = PortfolioRuns(tables, JOIN, with_terms("OLD", "NEW"))
    with monkeypatch.context() as earlier:
        earlier.setattr(TargetWeightExecutionModel, "model_version", "0")
        for session in SESSIONS[:5]:
            portfolio.run(session)
    old = portfolio.ledger

    with pytest.raises(NotImplementedError, match=CORRECTED):
        portfolio.run(SESSIONS[5])
    assert portfolio.ledger is old

    portfolio.ledger = pd.DataFrame()
    recomputed = portfolio.run(SESSIONS[5])
    shared = recomputed[
        recomputed.index.get_level_values("time_index")
        <= old.index.get_level_values("time_index").max()
    ]
    assert len(shared) < len(recomputed)
    assert not set(old.reset_index()["event_digest"]) >= set(shared.reset_index()["event_digest"])
    for before, after in zip(economics(old), economics(shared), strict=True):
        pd.testing.assert_frame_equal(before, after)
    assert not portfolio.run(SESSIONS[6]).empty


def test_the_recompute_deletes_one_portfolios_ledger_rows(
    tables, sqlite_markets, monkeypatch
) -> None:
    """The delete an operator runs before the recompute: every row of that portfolio's ledger."""
    portfolio = PortfolioRuns(tables, HOLD, with_terms("OLD"))
    for session in FIRST_RUNS:
        portfolio.run(session)
    engine = sqlite_markets.engine
    for asset in ("OLD", "USD"):
        _asset(engine, asset)
    calendar_uid = _insert(engine, "calendar")["uid"]
    ledger = portfolio.ledger.reset_index().astype(object)
    rows = ledger.where(ledger.notna(), None).to_dict(orient="records")
    table = PortfolioEventLedgerStorage.__table__.name
    for identifier in ("portfolio", "another"):
        _insert(
            engine,
            "portfolio",
            unique_identifier=identifier,
            calendar_uid=calendar_uid,
        )
        _insert_many(engine, table, [{**row, "portfolio_identifier": identifier} for row in rows])
    serve_row_operations(monkeypatch, sqlite_markets)

    deleted = delete_private_series([PortfolioEventLedgerStorage], portfolios=["portfolio"])

    assert deleted == {table: len(rows)}
    left = _rows(engine, f"SELECT portfolio_identifier, count(*) AS n "
                 f"FROM mainsequence_markets__{table} GROUP BY 1")
    assert left == [{"portfolio_identifier": "another", "n": len(rows)}]
