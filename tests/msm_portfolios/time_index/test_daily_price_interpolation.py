from __future__ import annotations

import datetime as dt
import uuid
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from msm_portfolios.contrib.prices import updaters
from msm_portfolios.contrib.prices.updaters import (
    UpsampleAndInterpolation,
    interpolate_daily_bars,
    interpolate_intraday_bars,
)
from msm_portfolios.rebalance_strategy import ImmediateSignal
from msm_portfolios.time_index.portfolios.storage import PortfolioRebalanceStateStorage
from tests.support.pinned_identities import _bound
from tests.support.rebalance import (
    NYSE,
    IncrementalRebalance,
    PublishedTable,
    calendar,
    signal_frame,
    utc,
)


def schedule_frame(sessions: list[tuple[str, str, str]]) -> pd.DataFrame:
    """A stored calendar's computed sessions: local date, open and close in UTC."""

    return pd.DataFrame(
        {
            "market_open": pd.to_datetime([opens for _, opens, _ in sessions], utc=True),
            "market_close": pd.to_datetime([closes for _, _, closes in sessions], utc=True),
        },
        index=pd.Index([dt.date.fromisoformat(day) for day, _, _ in sessions], name="local_date"),
    )


def always_open(first: str, days: int) -> pd.DataFrame:
    """A stored 24/7 calendar: every day runs from midnight to the next midnight."""

    starts = pd.date_range(first, periods=days, freq="D", tz="UTC")
    return schedule_frame(
        [
            (start.date().isoformat(), start.isoformat(), (start + pd.Timedelta(days=1)).isoformat())
            for start in starts
        ]
    )


def daily_bars(closes: dict[str, float]) -> pd.DataFrame:
    """Daily source bars, each stamped at its time of observation."""

    index = pd.to_datetime(list(closes), utc=True)
    values = list(closes.values())
    return pd.DataFrame(
        {
            "asset_identifier": "PROVIDER::asset",
            "open": [value - 1.0 for value in values],
            "high": [value + 0.5 for value in values],
            "low": [value - 1.5 for value in values],
            "close": values,
            "volume": 10.0,
            "vwap": values,
        },
        index=pd.DatetimeIndex(index),
    )


NYSE_SESSION = ("2026-09-04", "2026-09-04T13:30:00Z", "2026-09-04T20:00:00Z")


def test_daily_interpolation_derives_open_time_when_source_omits_it() -> None:
    market_open = pd.Timestamp("2026-09-04T13:30:00Z")
    market_close = pd.Timestamp("2026-09-04T20:00:00Z")
    source = pd.DataFrame(
        {
            "asset_identifier": ["PROVIDER::asset"],
            "open": [100.0],
            "high": [102.0],
            "low": [99.0],
            "close": [101.0],
            "volume": [1_000.0],
        },
        index=pd.DatetimeIndex([market_close]),
    )

    result = interpolate_daily_bars(
        bars_df=source,
        interpolation_rule="ffill",
        schedule=schedule_frame([NYSE_SESSION]),
    )

    assert list(result.index) == [market_close]
    assert result.loc[market_close, "open_time"] == market_open


def test_daily_interpolation_preserves_microsecond_timestamp_columns() -> None:
    market_open = pd.Timestamp("2026-09-04T13:30:00Z")
    market_close = pd.Timestamp("2026-09-04T20:00:00Z")
    timestamp_dtype = "datetime64[us, UTC]"
    source = pd.DataFrame(
        {
            "asset_identifier": ["PROVIDER::asset"],
            "open_time": pd.array([market_open], dtype=timestamp_dtype),
            "first_trade_time": pd.array([market_open], dtype=timestamp_dtype),
            "last_trade_time": pd.array([market_close], dtype=timestamp_dtype),
            "open": [100.0],
            "high": [102.0],
            "low": [99.0],
            "close": [101.0],
            "volume": [1_000.0],
            "trade_count": [10.0],
            "vwap": [100.5],
        },
        index=pd.DatetimeIndex([market_close]),
    )

    result = UpsampleAndInterpolation(
        bar_frequency_id="1d",
        upsample_frequency_id="1d",
        intraday_bar_interpolation_rule="ffill",
    ).get_interpolated_upsampled_bars(
        schedule=schedule_frame([NYSE_SESSION]),
        tmp_df=source,
    )

    expected = {
        "open_time": market_open,
        "first_trade_time": market_open,
        "last_trade_time": market_close,
    }
    for column_name, expected_timestamp in expected.items():
        assert str(result[column_name].dtype) == "datetime64[ns, UTC]"
        assert result.loc[market_close, column_name] == expected_timestamp


def test_a_24_7_daily_bar_stays_at_its_midnight_close() -> None:
    """ADR 0056 4a: the window is chosen by close instant, not by date.

    Monday's bar is observed at Tuesday 00:00, where Monday's session closes. No
    bar is dropped at the start, moved a day, or invented after the last one.
    """

    source = daily_bars(
        {
            "2026-03-03T00:00:00Z": 101.0,  # Monday's close
            "2026-03-04T00:00:00Z": 102.0,
            "2026-03-05T00:00:00Z": 103.0,
            "2026-03-06T00:00:00Z": 104.0,  # Thursday's close
        }
    )

    result = interpolate_daily_bars(
        bars_df=source,
        interpolation_rule="ffill",
        # A day wider at both ends, as the updater asks for it.
        schedule=always_open("2026-03-01", 7),
    )

    assert list(result.index) == list(source.index)
    assert result["close"].tolist() == [101.0, 102.0, 103.0, 104.0]
    assert not result["interpolated"].any()
    # Monday's session opened at Monday 00:00.
    assert result["open_time"].iloc[0] == pd.Timestamp("2026-03-02T00:00:00Z")


def test_no_daily_bar_is_written_after_the_last_source_bar() -> None:
    source = daily_bars({"2026-09-03T20:00:00Z": 100.0, "2026-09-04T20:00:00Z": 101.0})
    schedule = schedule_frame(
        [
            ("2026-09-03", "2026-09-03T13:30:00Z", "2026-09-03T20:00:00Z"),
            NYSE_SESSION,
            ("2026-09-08", "2026-09-08T13:30:00Z", "2026-09-08T20:00:00Z"),
        ]
    )

    result = interpolate_daily_bars(bars_df=source, interpolation_rule="ffill", schedule=schedule)

    assert list(result.index) == list(source.index)


def test_a_session_the_source_missed_is_filled_and_flagged() -> None:
    """A hand-corrected calendar: the session closes later than the source's bar."""

    source = daily_bars(
        {
            "2024-12-23T21:00:00Z": 100.0,
            "2024-12-24T18:00:00Z": 101.0,  # the exchange's early close
            "2024-12-26T21:00:00Z": 102.0,
        }
    )
    schedule = schedule_frame(
        [
            ("2024-12-23", "2024-12-23T14:30:00Z", "2024-12-23T21:00:00Z"),
            ("2024-12-24", "2024-12-24T14:30:00Z", "2024-12-24T21:00:00Z"),  # a user's full day
            ("2024-12-26", "2024-12-26T14:30:00Z", "2024-12-26T21:00:00Z"),
        ]
    )

    result = interpolate_daily_bars(
        bars_df=source,
        interpolation_rule="ffill",
        schedule=schedule,
        last_observation=None,
    )

    filled = pd.Timestamp("2024-12-24T21:00:00Z")
    assert list(result.index) == [
        pd.Timestamp("2024-12-23T21:00:00Z"),
        filled,
        pd.Timestamp("2024-12-26T21:00:00Z"),
    ]
    assert result.loc[filled, "close"] == 101.0
    assert bool(result.loc[filled, "interpolated"])
    assert not bool(result.loc[pd.Timestamp("2024-12-26T21:00:00Z"), "interpolated"])


def test_intraday_interpolation_reads_sessions_from_the_schedule() -> None:
    """The intraday path takes computed sessions; a date with no session is skipped."""

    def minute_bars(day: str, times: list[str]) -> pd.DataFrame:
        index = pd.to_datetime([f"{day}T{time}:00Z" for time in times], utc=True)
        return pd.DataFrame(
            {
                "asset_identifier": "PROVIDER::asset",
                "open_time": index - pd.Timedelta(minutes=30),
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.5,
                "volume": 5.0,
                "vwap": 100.2,
            },
            index=pd.DatetimeIndex(index),
        )

    source = pd.concat(
        [
            minute_bars("2026-09-03", ["14:00", "15:00"]),
            minute_bars("2026-09-05", ["14:00"]),  # a Saturday: the calendar has no session
        ]
    )
    schedule = schedule_frame(
        [
            ("2026-09-03", "2026-09-03T13:30:00Z", "2026-09-03T15:00:00Z"),
            NYSE_SESSION,
        ]
    )

    result = interpolate_intraday_bars(
        bars_df=source,
        interpolation_rule="ffill",
        bars_frequency_min=30,
        schedule=schedule,
    )

    assert set(result["trade_day"]) == {pd.Timestamp("2026-09-03T00:00:00Z")}
    assert list(result.index) == list(
        pd.date_range("2026-09-03T13:30:00Z", "2026-09-03T15:00:00Z", freq="30min")
    )
    # 14:30 had no source bar: it is filled from 14:00 and flagged.
    assert bool(result.loc[pd.Timestamp("2026-09-03T14:30:00Z"), "interpolated"])


# Consecutive runs (#172) ----------------------------------------------------------------


BAR_VALUES = [
    "open_time", "open", "high", "low", "close", "volume", "trade_count", "vwap", "interpolated",
]
HALF_HOUR = pd.Timedelta(minutes=30)


def half_hours(sessions) -> list[pd.Timestamp]:
    """The closes of every 30-minute bar of the sessions."""

    return [
        time
        for _, opens, closes in sessions
        for time in pd.date_range(opens + HALF_HOUR, closes, freq=HALF_HOUR)
    ]


def nyse_schedule() -> pd.DataFrame:
    return schedule_frame(
        [(day.isoformat(), opens.isoformat(), closes.isoformat()) for day, opens, closes in NYSE]
    )


def source_bars(times, length, *, asset="A", missing=(), without=(), empty=()) -> pd.DataFrame:
    """One asset's bars stamped at ``times``, with no bar at ``missing``.

    The source has no column of ``without``, and nothing in its columns of ``empty``.
    """

    times = pd.DatetimeIndex(times).as_unit("ns")
    close = 100.0 + np.arange(len(times))
    bars = pd.DataFrame(
        {
            "open_time": times - pd.Timedelta(length),
            "open": close - 1.0,
            "high": close + 2.0,
            "low": close - 3.0,
            "close": close,
            "volume": 10.0,
            "vwap": close - 0.5,
            "trade_count": 7.0,
        },
        index=pd.MultiIndex.from_product([times, [asset]], names=["time_index", "asset_identifier"]),
    )
    bars[list(empty)] = np.nan
    return bars.drop(columns=list(without)).drop(index=list(missing), level="time_index")


class PriceRuns:
    """The real ``update()`` run after run, with its reads and its table replaced."""

    update = updaters.InterpolatedPrices.update
    get_upsampled_data = updaters.InterpolatedPrices.get_upsampled_data
    _transform_raw_data_to_upsampled_df = (
        updaters.InterpolatedPrices._transform_raw_data_to_upsampled_df
    )
    _schedule_frames = updaters.InterpolatedPrices._schedule_frames
    logger = SimpleNamespace(info=lambda *a, **k: None, warning=lambda *a, **k: None)

    def __init__(
        self,
        monkeypatch,
        source: pd.DataFrame,
        cadence: str,
        upsampled: str | None = None,
        sessions: pd.DataFrame | None = None,
    ) -> None:
        sessions = nyse_schedule() if sessions is None else sessions
        self.source = source
        self.stored = pd.DataFrame()
        self.assets = list(source.index.unique("asset_identifier"))
        self.bars_ts = SimpleNamespace(get_df_between_dates=self._source_rows)
        self.bar_frequency_id = cadence
        self.interpolator = UpsampleAndInterpolation(cadence, upsampled or cadence, "ffill")
        stored_calendar = SimpleNamespace(
            calendar=SimpleNamespace(uid="stored"), schedule=lambda start, end: sessions
        )
        monkeypatch.setattr(
            updaters, "_asset_schedule_map", lambda assets: dict.fromkeys(assets, stored_calendar)
        )

    def run(self, until) -> pd.DataFrame:
        """One run when the source holds its bars up to ``until``; everything stored so far."""

        self.until = utc(until)
        self.update_statistics = SimpleNamespace(
            are_all_identities_on_fallback_date=self.stored.empty,
            filter_df_by_latest_value=self._after_the_last_stored_row,
        )
        self.stored = pd.concat([self.stored, self.update()]).sort_index()
        return self.stored

    def get_update_asset_list(self):
        return self.assets

    def get_asset_dimension_range_map_great_or_equal(self):
        return [
            {
                "coordinate": {"asset_identifier": asset},
                "start_date_operand": ">=",
                "start_date": self._last_stored(asset),
            }
            for asset in self.assets
        ]

    def get_df_between_dates(self, *, dimension_range_map):
        return self._rows(self.stored, dimension_range_map)

    def _source_rows(self, *, dimension_range_map, page_size):
        visible = self.source[self.source.index.get_level_values("time_index") <= self.until]
        return self._rows(visible, dimension_range_map)

    def _last_stored(self, asset):
        if self.stored.empty:
            return updaters.InterpolatedPrices.OFFSET_START
        return self.stored.xs(asset, level="asset_identifier").index.max().to_pydatetime()

    def _after_the_last_stored_row(self, frame):
        if self.stored.empty:
            return frame
        times = frame.index.get_level_values("time_index")
        assets = frame.index.get_level_values("asset_identifier")
        return frame[times > pd.DatetimeIndex([self._last_stored(asset) for asset in assets])]

    @staticmethod
    def _rows(frame, dimension_range_map):
        if frame.empty:
            return frame
        times = frame.index.get_level_values("time_index")
        assets = frame.index.get_level_values("asset_identifier")
        return pd.concat(
            [
                frame[
                    (assets == entry["coordinate"]["asset_identifier"])
                    & (times >= entry["start_date"])
                ]
                for entry in dimension_range_map
            ]
        )


OPTIONAL_COLUMNS = {
    "every column": {},
    "no vwap": {"without": ["vwap"]},
    "no trade_count": {"without": ["trade_count"]},
    "neither": {"without": ["vwap", "trade_count"]},
    "both empty": {"empty": ["vwap", "trade_count"]},
}


@pytest.mark.parametrize("columns", OPTIONAL_COLUMNS.values(), ids=OPTIONAL_COLUMNS)
def test_consecutive_daily_runs_match_one_run_over_the_same_bars(monkeypatch, columns) -> None:
    """A stored row has every column of the table; the source's bars may not (#172)."""

    times = [closes for _, _, closes in NYSE[:7]]
    source = source_bars(times, "6h30min", missing=[times[4]], **columns)

    one = PriceRuns(monkeypatch, source, "1d").run(times[-1])
    runs = PriceRuns(monkeypatch, source, "1d")
    for until in (times[2], times[3], times[-1]):
        stored = runs.run(until)

    pd.testing.assert_frame_equal(stored[BAR_VALUES], one[BAR_VALUES])
    # Every source bar is published as it is, and only the session without one is filled.
    prices = ["open", "high", "low", "close"]
    pd.testing.assert_frame_equal(stored.loc[source.index, prices], source[prices])
    filled = stored[stored["interpolated"]]
    assert list(filled.index) == [(times[4], "A")]
    assert filled[prices].iloc[0].tolist() == [source["close"].iloc[3]] * 4


@pytest.mark.parametrize("columns", OPTIONAL_COLUMNS.values(), ids=OPTIONAL_COLUMNS)
def test_consecutive_intraday_runs_match_one_run_over_the_same_bars(monkeypatch, columns) -> None:
    """The intraday path decides in the same place, and no session is lost (#172)."""

    times = half_hours(NYSE[:4])
    second_hour = [NYSE[3][1] + 3 * HALF_HOUR, NYSE[3][1] + 4 * HALF_HOUR]
    source = source_bars(times, HALF_HOUR, missing=second_hour, **columns)

    one = PriceRuns(monkeypatch, source, "30m", "60m").run(times[-1])
    runs = PriceRuns(monkeypatch, source, "30m", "60m")
    for _, _, closes in NYSE[1:4]:
        stored = runs.run(closes)

    pd.testing.assert_frame_equal(stored[BAR_VALUES], one[BAR_VALUES])
    # Seven bars a session: six whole hours and the half hour to the close.
    assert len(stored) == 28
    assert list(stored.index[stored["interpolated"]]) == [(second_hour[-1], "A")]


def test_daily_runs_match_when_the_calendar_gives_the_open_time(monkeypatch) -> None:
    times = [closes for _, _, closes in NYSE[:5]]
    source = source_bars(times, "6h30min", without=["open_time"])

    one = PriceRuns(monkeypatch, source, "1d").run(times[-1])
    runs = PriceRuns(monkeypatch, source, "1d")
    runs.run(times[2])
    stored = runs.run(times[-1])

    pd.testing.assert_frame_equal(stored, one)
    assert not stored["interpolated"].any()
    assert list(stored["open_time"]) == [opens for _, opens, _ in NYSE[:5]]


@pytest.mark.parametrize("without", [[], ["open_time"]], ids=["open_time", "no open_time"])
def test_every_intraday_row_has_the_open_time_of_its_own_interval(monkeypatch, without) -> None:
    """On a first run over several sessions too, which refuses a row without one (#174)."""

    times = half_hours(NYSE[:3])
    gap = [times[2], times[3], times[15]]  # two bars of the first session, one of the second
    source = source_bars(times, HALF_HOUR, missing=gap, without=without)

    one = PriceRuns(monkeypatch, source, "30m").run(times[-1])
    runs = PriceRuns(monkeypatch, source, "30m")
    for _, _, closes in NYSE[:3]:
        stored = runs.run(closes)

    pd.testing.assert_frame_equal(stored, one)
    rows = one.xs("A", level="asset_identifier")
    session_opens = [opens for _, opens, _ in NYSE[:3]]
    assert list(rows.index) == sorted(times + session_opens)
    assert list(rows.index[rows["interpolated"]]) == sorted(gap + session_opens)
    # The row at a session's open closes none of its bars: it starts and ends there.
    assert list(rows["open_time"]) == [
        time if time in session_opens else time - HALF_HOUR for time in rows.index
    ]


def test_a_missing_bar_at_a_24_7_midnight_opens_in_the_day_it_closes() -> None:
    midnight = pd.Timestamp("2026-03-03T00:00:00Z")
    times = pd.date_range(midnight - 2 * HALF_HOUR, midnight + 2 * HALF_HOUR, freq=HALF_HOUR)
    source = source_bars(times, HALF_HOUR, missing=[midnight]).reset_index("asset_identifier")

    result = interpolate_intraday_bars(
        bars_df=source,
        interpolation_rule="ffill",
        bars_frequency_min=30,
        schedule=always_open("2026-03-01", 4),
    )

    assert bool(result.loc[midnight, "interpolated"])
    assert result.loc[midnight, "open_time"] == midnight - HALF_HOUR


def test_a_session_without_a_daily_bar_opens_at_its_own_open(monkeypatch) -> None:
    """On a first run it had the open of the next session with a bar (#175)."""

    times = [closes for _, _, closes in NYSE[:5]]
    source = source_bars(times, "6h30min", missing=times[2:4])

    stored = PriceRuns(monkeypatch, source, "1d").run(times[-1])

    assert list(stored["interpolated"]) == [False, False, True, True, False]
    assert list(stored["open_time"]) == [opens for _, opens, _ in NYSE[:5]]


@pytest.mark.parametrize("upsampled", ["30m", "60m"])
def test_a_run_during_a_session_leaves_room_for_the_bars_still_to_come(
    monkeypatch, upsampled
) -> None:
    """No row is written after the last source bar, whatever day the run is made (#176)."""

    times = half_hours(NYSE[:2])
    source = source_bars(times, HALF_HOUR)

    one = PriceRuns(monkeypatch, source, "30m", upsampled).run(times[-1])
    runs = PriceRuns(monkeypatch, source, "30m", upsampled)
    for until in (times[5], times[6], times[8], times[15], times[-1]):
        stored = runs.run(until)
        assert stored.index.get_level_values("time_index").max() <= until

    pd.testing.assert_frame_equal(stored, one)
    # Every row but the one at each session's open holds the close observed at its time.
    observed = stored[~stored["interpolated"]]
    assert len(observed) == {"30m": 26, "60m": 14}[upsampled]
    assert observed["close"].tolist() == source.loc[observed.index, "close"].tolist()


@pytest.mark.parametrize("upsampled", ["30m", "60m"])
def test_a_session_that_ended_early_is_filled_once_a_later_bar_comes(
    monkeypatch, upsampled
) -> None:
    times = half_hours(NYSE[:2])
    last, close = times[9], times[12]  # the first session's bars stop at 19:30
    source = source_bars(times, HALF_HOUR, missing=times[10:13])
    runs = PriceRuns(monkeypatch, source, "30m", upsampled)

    assert runs.run(close).index[-1] == (last, "A")
    stored = runs.run(times[14]).xs("A", level="asset_identifier")

    filled = stored.loc[last + HALF_HOUR : close]
    assert filled.index[-1] == close
    assert filled["interpolated"].all()
    assert set(filled["close"]) == {source["close"].loc[(last, "A")]}


HOUR = pd.Timedelta(hours=1)
HOURLY = {
    # 15:00, 16:00 ... 21:00: the first bar is half an hour long.
    "on the clock hour": lambda opens, closes: pd.date_range(opens + HALF_HOUR, closes, freq=HOUR),
    # 15:30, 16:30 ... 20:30 and 21:00: the last one is.
    "from the open": lambda opens, closes: [
        *pd.date_range(opens + HOUR, closes, freq=HOUR), closes,
    ],
}


@pytest.mark.parametrize("bars_of", HOURLY.values(), ids=HOURLY)
def test_every_bar_of_a_session_is_kept_whatever_grid_it_is_on(monkeypatch, bars_of) -> None:
    """A session of six and a half hours is no whole number of hourly bars (#177)."""

    sessions = [(opens, list(bars_of(opens, closes))) for _, opens, closes in NYSE[:3]]
    times = [time for _, closes in sessions for time in closes]
    gap = [times[2], times[6]]  # one bar inside the first session, and its last one
    source = source_bars(times, HOUR, missing=gap, without=["open_time"])

    one = PriceRuns(monkeypatch, source, "60m").run(times[-1])
    runs = PriceRuns(monkeypatch, source, "60m")
    for until in (times[4], times[8], times[-1]):
        stored = runs.run(until)

    pd.testing.assert_frame_equal(stored, one)
    rows = one.xs("A", level="asset_identifier")
    opens = [session_open for session_open, _ in sessions]
    assert list(rows.index) == sorted(times + opens)
    assert list(rows.index[rows["interpolated"]]) == sorted(gap + opens)
    assert rows.loc[~rows["interpolated"], "close"].tolist() == source["close"].tolist()
    # Each bar starts where the one before it ends, the short one too.
    for session_open, closes in sessions:
        assert list(rows.loc[closes, "open_time"]) == [session_open, *closes[:-1]]


def test_the_last_upsampled_bar_of_a_session_has_its_closing_price(monkeypatch) -> None:
    _, opens, closes = NYSE[0]
    source = source_bars(HOURLY["from the open"](opens, closes), HOUR)

    stored = PriceRuns(monkeypatch, source, "60m", "240m").run(closes)

    assert list(stored.index) == [(opens + 4 * HOUR, "A"), (closes, "A")]
    assert stored["close"].tolist() == source.loc[stored.index, "close"].tolist()
    assert stored["volume"].sum() == source["volume"].sum()


TWO_UTC_DAYS = {
    "opens the evening before": ("2026-11-09T23:00Z", "2026-11-10T22:00Z"),
    "is mostly the day before": ("2026-11-09T21:00Z", "2026-11-10T04:00Z"),
    "closes at midnight": ("2026-11-10T14:00Z", "2026-11-11T00:00Z"),
}


@pytest.mark.parametrize("session", TWO_UTC_DAYS.values(), ids=TWO_UTC_DAYS)
def test_a_session_on_two_utc_days_is_one_session(monkeypatch, session) -> None:
    """It was cut at midnight UTC, and the bars on one side were lost (#180)."""

    first_open, first_close = (pd.Timestamp(time) for time in session)
    day = pd.Timedelta(days=1)
    sessions = schedule_frame(
        [
            (date, (first_open + number * day).isoformat(), (first_close + number * day).isoformat())
            for number, date in enumerate(("2026-11-10", "2026-11-11", "2026-11-12"))
        ]
    )
    opens = list(sessions["market_open"])
    times = half_hours(sessions.itertuples())
    midnight = first_close.normalize() + day
    gap = [midnight - HALF_HOUR, midnight + HALF_HOUR]  # each side of the second midnight
    gap = [time for time in gap if time in times]
    source = source_bars(times, HALF_HOUR, missing=gap)

    one = PriceRuns(monkeypatch, source, "30m", sessions=sessions).run(times[-1])
    runs = PriceRuns(monkeypatch, source, "30m", sessions=sessions)
    for until in (first_open + HOUR, midnight - HOUR, midnight + HOUR, times[-1]):
        stored = runs.run(until)

    pd.testing.assert_frame_equal(stored, one)
    rows = one.xs("A", level="asset_identifier")
    assert list(rows.index) == sorted(times + opens)
    assert list(rows.index[rows["interpolated"]]) == sorted(gap + opens)

    hourly = PriceRuns(monkeypatch, source, "30m", "60m", sessions=sessions).run(times[-1])
    assert set(opens) <= set(hourly["open_time"])
    assert hourly["volume"].sum() == source["volume"].sum()


def test_a_24_7_history_starts_at_its_first_bar_when_that_is_midnight(monkeypatch) -> None:
    """That bar closes the day before, of which nothing is known. A later day is filled."""

    start = pd.Timestamp("2026-03-02T00:00Z")
    later = start + pd.Timedelta(days=2)  # closes a day without any other bar
    source = source_bars([start, start + HALF_HOUR, later, later + HALF_HOUR], HALF_HOUR)

    stored = PriceRuns(monkeypatch, source, "30m", sessions=always_open("2026-03-01", 5)).run(
        later + HALF_HOUR
    )

    assert list(stored.index.get_level_values("time_index")) == list(
        pd.date_range(start, later + HALF_HOUR, freq=HALF_HOUR)
    )
    assert list(stored.index[~stored["interpolated"]]) == list(source.index)


SPARSE_TIMES = {
    "microseconds": lambda times: times.dt.as_unit("us"),
    "epoch seconds": lambda times: times.map(lambda time: time.timestamp(), na_action="ignore"),
    "objects": lambda times: times.astype(object).where(times.notna(), None),
}


@pytest.mark.parametrize("known", [0, 1, 3])
@pytest.mark.parametrize("as_stored", SPARSE_TIMES.values(), ids=SPARSE_TIMES)
def test_an_empty_open_time_changes_no_other(as_stored, known) -> None:
    """The unit of a mostly empty column was read from its empty times (#178)."""

    sessions = nyse_schedule().iloc[:4]
    bars = source_bars(sessions["market_close"], "6h30min").reset_index("asset_identifier")
    # A known open is the source's own, ten minutes after the session's.
    late = bars["open_time"] + pd.Timedelta(minutes=10)
    bars["open_time"] = as_stored(late.where(np.arange(4) < known))

    result = UpsampleAndInterpolation("1d", "1d", "ffill").get_interpolated_upsampled_bars(
        schedule=sessions, tmp_df=bars
    )

    assert list(result["open_time"]) == [*late[:known], *sessions["market_open"][known:]]


@pytest.mark.parametrize("cadence", ["1d", "30m"])
def test_a_bar_its_source_interpolated_is_not_observed(monkeypatch, cadence) -> None:
    """It keeps the source's prices, and no trade is priced at it (#179)."""

    daily = cadence == "1d"
    times = [closes for _, _, closes in NYSE[:5]] if daily else half_hours(NYSE[:1])
    source = source_bars(times, "6h30min" if daily else HALF_HOUR, missing=[times[1]])
    source["interpolated"] = None
    source.loc[[(times[0], "A")], "interpolated"] = False
    source.loc[[(times[3], "A")], "interpolated"] = True

    one = PriceRuns(monkeypatch, source, cadence).run(times[-1])
    runs = PriceRuns(monkeypatch, source, cadence)
    for until in (times[2], times[-1]):
        stored = runs.run(until)

    pd.testing.assert_frame_equal(stored, one)
    rows = stored.xs("A", level="asset_identifier").loc[times]
    assert list(rows.index[rows["interpolated"]]) == [times[1], times[3]]
    prices = ["open", "high", "low", "close"]
    pd.testing.assert_frame_equal(stored.loc[source.index, prices], source[prices])


def test_a_bar_with_only_a_close_is_observed(monkeypatch) -> None:
    """Its open, high and low are its own close, and no trade is priced at them (ADR 0058)."""

    times = [closes for _, _, closes in NYSE[:4]]
    source = source_bars(times, "6h30min", empty=["open", "high", "low"])
    runs = PriceRuns(monkeypatch, source, "1d")
    runs.run(times[1])
    stored = runs.run(times[-1])

    assert not stored["interpolated"].any()
    for column in ("open", "high", "low"):
        assert stored[column].tolist() == source["close"].tolist()


def test_a_vwap_is_carried_only_into_a_missing_bar(monkeypatch) -> None:
    times = [closes for _, _, closes in NYSE[:6]]
    source = source_bars(times, "6h30min", missing=[times[2]])
    source.loc[[(times[1], "A"), (times[3], "A")], "vwap"] = np.nan

    one = PriceRuns(monkeypatch, source, "1d").run(times[-1])
    runs = PriceRuns(monkeypatch, source, "1d")
    runs.run(times[1])
    stored = runs.run(times[-1])

    pd.testing.assert_frame_equal(stored[BAR_VALUES], one[BAR_VALUES])
    # The second bar has no VWAP, so neither has the missing one filled from it.
    assert list(stored["vwap"].isna()) == [False, True, True, True, False, False]


def test_a_portfolio_over_daily_bars_rebalances_on_its_second_run(monkeypatch) -> None:
    """Each run trades at its session's close, the first price observed after the signal."""

    sessions = NYSE[:4]
    times = [closes for _, _, closes in sessions]
    source = source_bars(times, "6h30min", asset="AAPL", without=["vwap", "trade_count"])
    prices = PriceRuns(monkeypatch, source, "1d")
    valuations = PublishedTable.build(
        "prices", prices.run(times[1]), index=["time_index", "asset_identifier"]
    )
    # One signal after the close of each of the first three sessions.
    signals = PublishedTable.build(
        "signals",
        signal_frame(
            [
                (closes + pd.Timedelta(hours=1), {"AAPL": weight})
                for closes, weight in zip(times[:3], (0.5, 0.2, 0.8), strict=True)
            ]
        ),
        index=["time_index", "signal_uid", "asset_identifier"],
    )
    strategy = ImmediateSignal(calendar_events_instance=calendar(), calendar_identifier="XNYS")

    fills = []
    with _bound(PortfolioRebalanceStateStorage, str(uuid.uuid4())) as storage:
        rebalance = IncrementalRebalance(
            strategy=strategy,
            signals=signals,
            prices=valuations,
            storage=storage,
            assets=("AAPL",),
        )
        for closes in times[1:]:
            valuations.rows = prices.run(closes).reset_index()
            written = rebalance.run(closes + pd.Timedelta(minutes=30)).reset_index()
            fills += [
                (row.time_index, row.execution_price, row.target_weight)
                for row in written.itertuples()
            ]

    observed = source["close"].tolist()
    assert fills == [
        (times[1], observed[1], 0.5),
        (times[2], observed[2], 0.2),
        (times[3], observed[3], 0.8),
    ]
