"""What `PortfolioWeights` publishes does not depend on how many runs it takes (issue 190)."""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd

from msm_portfolios.api import PortfolioWeightsSeries
from msm_portfolios.time_index.portfolios import weights as weights_module
from msm_portfolios.time_index.portfolios.weights import PortfolioWeights
from tests.support.sqlite_markets import _asset, _insert, serve_row_operations

INDEX = ["time_index", "portfolio_identifier", "asset_identifier"]
# One change each, except the first: AAA then waits for two changes of BBB.
CHANGES = [
    ("2026-01-05T21:00Z", "AAA", 0.5, 100.0, 10.0),
    ("2026-01-05T21:00Z", "BBB", 0.5, 50.0, 20.0),
    ("2026-01-06T21:00Z", "BBB", 0.4, 51.0, 21.0),
    ("2026-01-07T21:00Z", "BBB", 0.3, 52.0, 22.0),
    ("2026-01-08T21:00Z", "AAA", 0.6, 103.0, 13.0),
]


class _Ledger:
    """A ledger's rows and observed volumes up to the time the run has reached."""

    def __init__(self, identifier: str) -> None:
        rows = [(pd.Timestamp(time), identifier, *row) for time, *row in CHANGES]
        columns = [*INDEX, "weight", "price_current", "observed_volume"]
        self.rows = pd.DataFrame(rows, columns=columns).assign(weight_before=0.0)
        self.reached = self.rows["time_index"].max()

    def _between(self, start, end) -> pd.DataFrame:
        times = self.rows["time_index"]
        return self.rows[(times >= start) & (times <= min(end, self.reached))].set_index(INDEX)

    def ledger_rows(self, *, start, end):
        return self._between(start, end).drop(columns="observed_volume")

    def rebalance_state_rows(self, *, start, end):
        return self._between(start, end)[["observed_volume"]]


def _published(markets, identifier: str, *, reached) -> pd.DataFrame:
    """The rows published by one run at each of the ``reached`` times."""
    _insert(
        markets.engine,
        "portfolio",
        unique_identifier=identifier,
        calendar_uid=_insert(markets.engine, "calendar")["uid"],
    )
    ledger = _Ledger(identifier)
    node = object.__new__(PortfolioWeights)
    node._portfolio_configuration = SimpleNamespace()
    node._portfolio = SimpleNamespace(unique_identifier=identifier, retired_at=None)
    node.ensure_portfolio_engine = lambda: ledger
    node._upsert_portfolio_metadata_if_available = lambda _frame: None
    for time in reached:
        ledger.reached = pd.Timestamp(time)
        node.run()
    return PortfolioWeightsSeries.window([identifier]).frame().droplevel("portfolio_identifier")


def test_a_change_keeps_the_price_and_volume_of_the_assets_change_before(
    sqlite_markets, monkeypatch
) -> None:
    for asset in ("AAA", "BBB"):
        _asset(sqlite_markets.engine, asset)
    serve_row_operations(monkeypatch, sqlite_markets)
    monkeypatch.setattr(weights_module, "project_portfolio_weights", lambda ledger: ledger)
    times = list(dict.fromkeys(time for time, *_ in CHANGES))

    at_once = _published(sqlite_markets, "at-once", reached=times[-1:])
    day_by_day = _published(sqlite_markets, "day-by-day", reached=times)

    last = at_once.loc[(pd.Timestamp(times[-1]), "AAA")]
    assert (last["price_before"], last["volume_before"]) == (100.0, 10.0)
    pd.testing.assert_frame_equal(day_by_day, at_once)
