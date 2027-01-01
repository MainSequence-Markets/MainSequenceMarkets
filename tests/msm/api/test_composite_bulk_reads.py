"""Holdings snapshots are read in batches (ADR 0047 remote parity)."""

from __future__ import annotations

import datetime as dt
import uuid
from typing import Any


def test_holdings_snapshots_are_one_complete_read(monkeypatch) -> None:
    from msm.services.accounts import core

    account_uid = str(uuid.uuid4())
    times = [dt.datetime(2026, 1, day, tzinfo=dt.UTC) for day in (3, 2, 1)]
    rows = [
        {"time_index": time, "account_uid": account_uid, "asset_identifier": f"A{index}",
         "holdings_set_uid": f"set-{time.day}", "quantity": 1, "direction": 1}
        for time in times
        for index in range(600)
    ]
    calls: list[dict[str, Any]] = []

    def read_snapshots(context, *, account_uid, order, holdings_dates, snapshots):
        calls.append({"order": order, "holdings_dates": holdings_dates, "snapshots": snapshots})
        selected = holdings_dates if holdings_dates is not None else times[:snapshots]
        return {"rows": [row for row in rows if row["time_index"] in selected]}

    monkeypatch.setattr(core, "read_account_holdings_snapshots", read_snapshots)
    monkeypatch.setattr(core, "get_account_by_uid", lambda context, uid: {"row": {"uid": account_uid}})

    latest_two = core.get_account_holdings_snapshots_response(object(), account_uid=account_uid, limit=2)

    assert [snapshot["holdings_date"] for snapshot in latest_two] == times[:2]
    assert [len(snapshot["holdings"]) for snapshot in latest_two] == [600, 600]
    assert calls == [{"order": "desc", "holdings_dates": None, "snapshots": 2}]

    calls.clear()
    chosen = core.get_account_holdings_snapshots_response(
        object(), account_uid=account_uid, holdings_dates=[times[2], dt.datetime(2020, 1, 1, tzinfo=dt.UTC)]
    )
    assert [snapshot["holdings_date"] for snapshot in chosen] == [times[2]]
    assert calls[0]["holdings_dates"][0] == times[2]

    calls.clear()
    # An empty list of dates selects nothing; it does not fall back to the latest.
    assert (
        core.get_account_holdings_snapshots_response(object(), account_uid=account_uid, holdings_dates=[])
        == []
    )
    assert calls == []
