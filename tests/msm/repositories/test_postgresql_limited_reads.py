"""A read with a limit answers every row asked for on PostgreSQL (#189).

Set ``MS_MARKETS_REGISTRATION_TEST_POSTGRES_URL`` to an empty, disposable ``markets_*``
database on localhost to run this test; it is skipped otherwise. `test_sqlite_limited_reads`
checks each case; this checks that PostgreSQL runs the statements and keeps the order.
"""

from __future__ import annotations

import uuid
from types import SimpleNamespace

from msm.api.assets import Asset, AssetCalendar
from msm.models import AssetTable
from tests.support.markets_runtime import serve_runtime


def test_rows_are_answered_up_to_the_limit(postgresql_markets, monkeypatch) -> None:
    engine, context, operations = postgresql_markets
    serve_runtime(monkeypatch, lambda **_kwargs: SimpleNamespace(context=context))
    names = [f"A{number:05d}" for number in range(10_500)]
    with engine.begin() as connection:
        connection.execute(
            AssetTable.__table__.insert(),
            [{"uid": uuid.uuid4(), "unique_identifier": name} for name in names],
        )

    def read(limit, **arguments):
        operations.clear()
        rows = Asset.filter(limit=limit, **arguments)
        return [row.unique_identifier for row in rows], len(operations)

    assert read(1_000, order_by="unique_identifier") == (names[:1_000], 1)
    assert read(1_500, order_by="unique_identifier", offset=1_000) == (names[1_000:2_500], 1)
    assert read(10_000, order_by="-unique_identifier") == (names[:-10_001:-1], 1)
    assert read(20_000, order_by="unique_identifier") == (names, 4)
    tied, _requests = read(20_000, order_by="asset_type")
    assert sorted(tied) == names
    assert sorted(Asset.get_many_by_unique_identifier(names[:1_500])) == names[:1_500]
    unlinked = AssetCalendar.unlinked_assets(limit=1_500)
    assert [asset.unique_identifier for asset in unlinked] == names[:1_500]
