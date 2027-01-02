"""What a portfolio holds as of a time, read from rows written only on a change (issue 190).

A weight row is written only for the assets a ledger event changed (ADR 0065), so each
asset's last row answers, whenever it was written. Every read runs on a migrated SQLite
file through MetaTables' own server code.
"""

from __future__ import annotations

import datetime as dt

import pytest

from msm_portfolios import recipes
from msm_portfolios.services import (
    get_portfolio_weights_snapshot_response,
    latest_portfolio_weights,
    portfolio_reads,
)
from tests.support.portfolio_delete import _identifier
from tests.support.sqlite_markets import _asset, _insert_many, _portfolio, serve_row_operations

OPENED, SOLD, TRIMMED = (dt.datetime(2026, 11, day, 21, tzinfo=dt.UTC) for day in (9, 10, 11))
DAY = dt.timedelta(days=1)

CHANGES = [
    (OPENED, "AAA", 0.5),
    (OPENED, "BBB", 0.3),
    (OPENED, "CCC", 0.2),
    (SOLD, "BBB", 0.0),
    (TRIMMED, "AAA", 0.4),
]
AT_OPENING = {"AAA": (0.5, OPENED), "BBB": (0.3, OPENED), "CCC": (0.2, OPENED)}
AFTER_THE_SALE = {"AAA": (0.5, OPENED), "CCC": (0.2, OPENED)}
NOW = {"AAA": (0.4, TRIMMED), "CCC": (0.2, OPENED)}


@pytest.fixture
def markets(sqlite_markets):
    for asset in ("AAA", "BBB", "CCC"):
        _asset(sqlite_markets.engine, asset)
    return sqlite_markets


def _holding(engine, changes) -> tuple[str, str]:
    """A portfolio with these weight changes, as its UID and identifier."""
    portfolio = _portfolio(engine)
    identifier = _identifier(engine, portfolio)
    _insert_many(
        engine,
        "portfolio_weights",
        [
            {
                "time_index": time,
                "portfolio_identifier": identifier,
                "asset_identifier": asset,
                "weight": weight,
            }
            for time, asset, weight in changes
        ],
    )
    return str(portfolio), identifier


def _utc(value) -> dt.datetime:
    time = value if isinstance(value, dt.datetime) else dt.datetime.fromisoformat(value)
    return time if time.tzinfo else time.replace(tzinfo=dt.UTC)


def _held(rows) -> dict:
    """Each asset's weight and the time of its row; one row per asset."""
    held = {row["asset_identifier"]: (row["weight"], _utc(row["time_index"])) for row in rows}
    assert len(held) == len(rows)
    return held


@pytest.mark.parametrize(
    ("question", "held"),
    [
        ({}, NOW),
        ({"weights_date": TRIMMED + DAY}, NOW),
        ({"weights_date": TRIMMED}, NOW),
        ({"weights_date": TRIMMED - dt.timedelta(microseconds=1)}, AFTER_THE_SALE),
        ({"weights_date": SOLD}, AFTER_THE_SALE),
        ({"weights_date": OPENED}, AT_OPENING),
        ({"weights_date": OPENED - DAY}, {}),
        # The first change instead of the last one.
        ({"order": "asc"}, AT_OPENING),
        ({"order": "asc", "weights_date": OPENED + dt.timedelta(hours=1)}, AFTER_THE_SALE),
        ({"order": "asc", "weights_date": TRIMMED + DAY}, {}),
        # Exactly then: what changed, not what is held.
        ({"as_of": False, "weights_date": SOLD}, {"BBB": (0.0, SOLD)}),
        ({"as_of": False, "weights_date": SOLD + DAY / 2}, {}),
        ({"as_of": False}, NOW),
    ],
)
def test_the_weights_read_answers_every_asset_held(markets, question, held) -> None:
    _, identifier = _holding(markets.engine, CHANGES)

    rows = latest_portfolio_weights(identifier, repository_context=markets.context, **question)

    assert _held(rows) == held
    assert [row["asset_identifier"] for row in rows] == sorted(held)


def test_each_portfolio_answers_its_own_last_changes(markets) -> None:
    _, first = _holding(markets.engine, CHANGES)
    _, second = _holding(markets.engine, [(OPENED - DAY, "BBB", 1.0)])
    _, emptied = _holding(markets.engine, [(OPENED, "AAA", 1.0), (SOLD, "AAA", 0.0)])

    rows = latest_portfolio_weights([first, second, emptied], repository_context=markets.context)

    assert {row["portfolio_identifier"] for row in rows} == {first, second}
    assert _held([row for row in rows if row["portfolio_identifier"] == first]) == NOW
    assert _held([row for row in rows if row["portfolio_identifier"] == second]) == {
        "BBB": (1.0, OPENED - DAY)
    }


def test_a_weight_that_is_not_known_is_still_held(markets) -> None:
    _, identifier = _holding(markets.engine, [(OPENED, "AAA", 0.5), (SOLD, "AAA", None)])

    rows = latest_portfolio_weights(identifier, repository_context=markets.context)

    assert _held(rows) == {"AAA": (None, SOLD)}


def test_more_rows_than_one_answer_holds_are_refused(markets, monkeypatch) -> None:
    """MetaTables cuts an answer without an error, which would leave out held assets."""
    _, identifier = _holding(markets.engine, CHANGES)
    monkeypatch.setattr(portfolio_reads, "READ_MAX_ROWS", 1)

    with pytest.raises(ValueError, match="at most 1 weight rows"):
        latest_portfolio_weights(identifier, repository_context=markets.context)


@pytest.mark.parametrize(
    ("changes", "question", "weights_date", "held"),
    [
        (CHANGES, {}, TRIMMED, {"AAA": "0.4", "CCC": "0.2"}),
        # The last change sold an asset: the weights are as of the sale.
        (CHANGES[:4], {}, SOLD, {"AAA": "0.5", "CCC": "0.2"}),
        ([(OPENED, "AAA", 1.0), (SOLD, "AAA", 0.0)], {}, SOLD, {}),
        (CHANGES, {"order": "asc"}, OPENED, {"AAA": "0.5", "BBB": "0.3", "CCC": "0.2"}),
        (CHANGES, {"weights_date": SOLD}, SOLD, {"BBB": "0.0"}),
        ([], {}, None, {}),
    ],
)
def test_the_snapshot_is_dated_at_the_portfolios_last_change(
    markets, changes, question, weights_date, held
) -> None:
    uid, _ = _holding(markets.engine, changes) if changes else (
        str(_portfolio(markets.engine)),
        None,
    )

    snapshot = get_portfolio_weights_snapshot_response(
        markets.context, uid=uid, include_asset_detail=False, **question
    )

    assert snapshot["weights_date"] == weights_date
    assert {row["asset_identifier"]: row["weight"] for row in snapshot["weights"]} == held


@pytest.mark.parametrize(
    ("at", "held"),
    [(None, NOW), (SOLD, AFTER_THE_SALE), (OPENED - DAY, {})],
)
def test_the_recipe_answers_every_asset_held(markets, monkeypatch, at, held) -> None:
    _, identifier = _holding(markets.engine, CHANGES)
    serve_row_operations(monkeypatch, markets)

    frame = recipes.weights_as_of([identifier], at=at)

    assert frame.index.names == ["time_index", "portfolio_identifier", "asset_identifier"]
    assert _held(frame.reset_index().to_dict(orient="records")) == held
