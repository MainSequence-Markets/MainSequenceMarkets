"""An asset is registered with its details and calendar, or not at all (issue 184, ADR 0057).

Run on a migrated SQLite DataSource through MetaTables' own server code. A trigger that
refuses one marked row stands for whatever the database may refuse after the first write
of an item: ``REFUSED`` in an identifier refuses its calendar link, and as a contract unit
its details.
"""

from __future__ import annotations

import datetime as dt
import uuid
from types import SimpleNamespace

import pytest
from mainsequence.client.exceptions import BadRequestError
from pydantic import ValidationError

from metatables import TransferOutcomeUnknown
from msm.api.assets import Asset, AssetType, Bond, CurrencySpot
from msm.api.calendars import Calendar
from msm.api.derivatives import Future
from msm.api.issuers import Issuer
from msm.constants import (
    ASSET_TYPE_BOND_DEFINITION,
    ASSET_TYPE_CURRENCY_SPOT_DEFINITION,
    ASSET_TYPE_FUTURE_DEFINITION,
)
from msm.repositories import asset_writes
from msm.repositories.operation_count import counting_operations
from tests.support.database_refusals import refusals_as_the_client_raises_them
from tests.support.sqlite_markets import (
    _count,
    _insert,
    _refuse_identical_rewrites,
    _rows,
    register_asset_types,
    serve_row_operations,
)
from tests.support.unanswered_calls import unanswered_transaction

REFUSED = "REFUSED"
TABLES = (
    "asset",
    "asset_type",
    "asset_calendar",
    "future_asset_details",
    "currency_spot_asset_details",
    "bond_asset_details",
)


@pytest.fixture
def sqlite_markets_prepare():
    def prepare(engine) -> None:
        _refuse_identical_rewrites(engine)
        register_asset_types(engine, "equity", "bond")
        with engine.begin() as connection:
            for event in ("INSERT", "UPDATE"):
                connection.exec_driver_sql(
                    f"CREATE TRIGGER refuse_details_{event} BEFORE {event} "
                    "ON mainsequence_markets__future_asset_details "
                    f"WHEN NEW.contract_unit = '{REFUSED}' "
                    "BEGIN SELECT RAISE(ABORT, 'CHECK constraint failed: contract_unit'); END"
                )
                connection.exec_driver_sql(
                    f"CREATE TRIGGER refuse_link_{event} BEFORE {event} ON mainsequence_markets__asset_calendar "
                    "WHEN (SELECT unique_identifier FROM mainsequence_markets__asset WHERE uid = NEW.asset_uid) "
                    f"LIKE '%{REFUSED}%' "
                    "BEGIN SELECT RAISE(ABORT, 'FOREIGN KEY constraint failed'); END"
                )

    return prepare


@pytest.fixture
def markets(sqlite_markets, monkeypatch):
    serve_row_operations(monkeypatch, sqlite_markets)
    refusals_as_the_client_raises_them(monkeypatch)
    for name in ("NYSE", "DESK"):
        Calendar.create(unique_identifier=name, display_name=name, calendar_type="CUSTOM")
    sqlite_markets.usd = Asset.get_or_create_currency("USD").uid
    index = _insert(
        sqlite_markets.engine,
        "index",
        calculation_method="custom",
        value_format="decimal",
    )
    sqlite_markets.index = uuid.UUID(index["uid"])
    sqlite_markets.issuer = Issuer.upsert(unique_identifier="ACME", display_name="Acme").uid
    return sqlite_markets


def future(markets, identifier: str, **values) -> dict:
    return {
        "unique_identifier": identifier,
        "kind": "PERPETUAL",
        "underlying_index_uid": markets.index,
        "quote_unit": "USD",
        "settlement_asset": markets.usd,
        "margin_asset": markets.usd,
        "settlement_model": "LINEAR",
        "settlement_method": "CASH",
        "contract_size": "1",
        "contract_unit": "BTC",
        "calendar_identifier": "NYSE",
        **values,
    }


def spot(markets, identifier: str, **values) -> dict:
    base = Asset.get_or_create_currency(f"BASE-{identifier}").uid
    return {
        "unique_identifier": identifier,
        "base_currency_uid": base,
        "quote_currency_uid": markets.usd,
        "calendar_identifier": "NYSE",
        **values,
    }


def bond(markets, identifier: str, **values) -> dict:
    return {
        "unique_identifier": identifier,
        "issuer_uid": markets.issuer,
        "currency_asset_uid": markets.usd,
        "issue_date": dt.date(2020, 1, 1),
        "status": "ACTIVE",
        "calendar_identifier": "NYSE",
        **values,
    }


def asset(_markets, identifier: str, **values) -> dict:
    return {
        "unique_identifier": identifier,
        "asset_type": "equity",
        "calendar_identifier": "NYSE",
        **values,
    }


SINGLE_CALLS = [
    pytest.param(Asset.create, asset, id="Asset.create"),
    pytest.param(Asset.upsert, asset, id="Asset.upsert"),
    pytest.param(CurrencySpot.upsert, spot, id="CurrencySpot.upsert"),
    pytest.param(Bond.upsert, bond, id="Bond.upsert"),
    pytest.param(Future.upsert, future, id="Future.upsert"),
]
BULK_CALLS = [
    pytest.param(Asset.upsert_many, asset, id="Asset.upsert_many"),
    pytest.param(CurrencySpot.upsert_many, spot, id="CurrencySpot.upsert_many"),
    pytest.param(Future.upsert_many, future, id="Future.upsert_many"),
]


def stored(markets) -> dict[str, list[dict]]:
    return {table: _rows(markets.engine, f"SELECT * FROM mainsequence_markets__{table} ORDER BY 1") for table in TABLES}


def calendars(markets, prefix: str = "") -> dict[str, str]:
    """Each asset whose identifier starts with ``prefix`` with its calendar's identifier."""

    return {
        row["asset"]: row["calendar"]
        for row in _rows(
            markets.engine,
            "SELECT a.unique_identifier AS asset, c.unique_identifier AS calendar "
            "FROM mainsequence_markets__asset a LEFT JOIN mainsequence_markets__asset_calendar l ON l.asset_uid = a.uid "
            "LEFT JOIN mainsequence_markets__calendar c ON c.uid = l.calendar_uid "
            "WHERE a.unique_identifier LIKE :prefix ORDER BY 1",
            prefix=f"{prefix}%",
        )
    }


def failures(answer) -> dict[str, str]:
    return {failure.unique_identifier: failure.detail for failure in answer.failed}


def identifiers(answer) -> list[str]:
    return [row.unique_identifier for row in answer.upserted]


@pytest.mark.parametrize(("call", "payload"), SINGLE_CALLS)
@pytest.mark.parametrize(
    "calendar",
    [
        {"calendar_identifier": "MISSING"},
        {"calendar_identifier": None, "calendar_uid": uuid.uuid4()},
    ],
    ids=["identifier", "uid"],
)
def test_an_unknown_calendar_writes_nothing(markets, call, payload, calendar) -> None:
    values = payload(markets, "X", **calendar)
    before = stored(markets)

    with pytest.raises(LookupError, match="Calendar .* was not found"):
        call(values)

    assert stored(markets) == before


@pytest.mark.parametrize(("call", "payload"), BULK_CALLS)
def test_a_bulk_call_writes_the_valid_items_and_names_the_refused_ones(
    markets, call, payload
) -> None:
    unknown = uuid.uuid4()
    values = [
        payload(markets, "X1"),
        payload(markets, "X2", calendar_identifier="MISSING"),
        payload(markets, "X3", calendar_identifier=None, calendar_uid=unknown),
        payload(markets, f"X4-{REFUSED}"),
        payload(markets, "X5", calendar_identifier="DESK"),
        payload(markets, "X6", calendar_identifier=None),
    ]

    answer = call(values)

    assert identifiers(answer) == ["X1", "X5", "X6"]
    assert failures(answer) == {
        "X2": "Calendar 'MISSING' was not found.",
        "X3": f"Calendar {unknown} was not found.",
        f"X4-{REFUSED}": "FOREIGN KEY constraint failed",
    }
    assert calendars(markets, "X") == {"X1": "NYSE", "X5": "DESK", "X6": None}


@pytest.mark.parametrize(
    ("call", "payload", "field"),
    [
        (Future.upsert_many, future, "settlement_asset"),
        (Future.upsert_many, future, "margin_asset"),
        (Future.upsert_many, future, "underlying_index_uid"),
        (CurrencySpot.upsert_many, spot, "base_currency_uid"),
        (CurrencySpot.upsert_many, spot, "quote_currency_uid"),
    ],
)
def test_a_missing_reference_refuses_only_the_item_that_names_it(
    markets, call, payload, field
) -> None:
    missing = uuid.uuid4()
    values = [
        payload(markets, "X1"),
        payload(markets, "X2", **{field: missing}),
        payload(markets, "X3"),
    ]

    with counting_operations() as count:
        answer = call(values)

    assert identifiers(answer) == ["X1", "X3"]
    kind = call.__self__.__name__
    assert failures(answer) == {
        "X2": f"{kind} {field}={missing} does not reference an existing row."
    }
    assert set(calendars(markets, "X")) == {"X1", "X3"}
    # Found by the reads before the write, so refusing it costs no other operation.
    assert count.operations <= 4


@pytest.mark.parametrize(
    "refusal",
    [{"contract_unit": REFUSED}, {"unique_identifier": f"F-{REFUSED}"}],
    ids=["details", "link"],
)
def test_a_failure_after_the_first_write_leaves_no_partial_future(markets, refusal) -> None:
    before = stored(markets)

    with pytest.raises(BadRequestError, match="constraint failed"):
        Future.upsert(future(markets, "F", **refusal))

    assert stored(markets) == before


@pytest.mark.parametrize(
    ("call", "payload"),
    [
        (CurrencySpot.upsert, spot),
        (Bond.upsert, bond),
        (Asset.create, asset),
        (Asset.upsert, asset),
    ],
)
def test_a_link_that_fails_leaves_no_partial_asset(markets, call, payload) -> None:
    values = payload(markets, f"X-{REFUSED}")
    before = stored(markets)

    with pytest.raises(BadRequestError, match="constraint failed"):
        call(values)

    assert stored(markets) == before


@pytest.mark.parametrize(
    "refusal",
    [
        {"calendar_identifier": "MISSING"},
        {"contract_unit": REFUSED},
        {"settlement_asset": uuid.uuid4()},
    ],
    ids=["calendar", "details", "reference"],
)
def test_a_failed_update_keeps_the_previous_details_and_calendar(markets, refusal) -> None:
    Future.upsert_many([future(markets, "F1"), future(markets, "F2")])
    before = stored(markets)
    change = {"contract_size": "5", "calendar_identifier": "DESK", **refusal}

    with pytest.raises((LookupError, BadRequestError)):
        Future.upsert(future(markets, "F1", **change))
    assert stored(markets) == before

    answer = Future.upsert_many(
        [future(markets, "F1", **change), future(markets, "F2", contract_size="7")]
    )

    assert (identifiers(answer), list(failures(answer))) == (["F2"], ["F1"])
    assert [(row.unique_identifier, int(row.contract_size)) for row in Future.filter()] in (
        [("F1", 1), ("F2", 7)],
        [("F2", 7), ("F1", 1)],
    )
    assert calendars(markets, "F") == {"F1": "NYSE", "F2": "NYSE"}


def test_a_link_that_fails_on_update_keeps_the_previous_details(markets) -> None:
    name = f"F-{REFUSED}"
    created = Future.upsert(future(markets, name, calendar_identifier=None))

    with pytest.raises(BadRequestError):
        Future.upsert(future(markets, name, contract_size="5"))

    assert Future.filter() == [created]


def test_a_list_of_several_statements_writes_every_valid_item(markets, monkeypatch) -> None:
    monkeypatch.setattr(asset_writes, "ROWS_PER_TRANSACTION", 7)
    refused = {
        3: {"contract_unit": REFUSED},
        11: {"calendar_identifier": "MISSING"},
        20: {"contract_unit": REFUSED},
    }
    values = [future(markets, f"F{index:02d}", **refused.get(index, {})) for index in range(30)]

    answer = Future.upsert_many(values)

    valid = [f"F{index:02d}" for index in range(30) if index not in refused]
    assert identifiers(answer) == valid
    assert failures(answer) == {
        "F03": "CHECK constraint failed: contract_unit",
        "F11": "Calendar 'MISSING' was not found.",
        "F20": "CHECK constraint failed: contract_unit",
    }
    assert calendars(markets, "F") == dict.fromkeys(valid, "NYSE")
    assert _count(markets.engine, "future_asset_details") == len(valid)


def test_repeating_a_call_completes_it_under_the_same_uids(markets) -> None:
    first = Future.upsert_many(
        [future(markets, "F1"), future(markets, "F2", calendar_identifier="MISSING")]
    )
    # An asset a call before this release left without its details and calendar.
    partial = Asset.upsert(unique_identifier="F3", asset_type="future")

    again = Future.upsert_many([future(markets, name) for name in ("F1", "F2", "F3")])

    assert identifiers(again) == ["F1", "F2", "F3"]
    assert again.failed == []
    assert again.upserted[0] == first.upserted[0]
    assert again.upserted[2].uid == partial.uid
    assert calendars(markets, "F") == dict.fromkeys(("F1", "F2", "F3"), "NYSE")


def test_an_upsert_updates_an_existing_contract(markets) -> None:
    created = Future.upsert(future(markets, "F", metadata={"venue": "A"}))

    updated = Future.upsert(
        future(
            markets, "F", contract_size="2.5", calendar_identifier="DESK", metadata={"venue": "B"}
        )
    )
    # A payload that names no calendar leaves the link as it is.
    (again,) = Future.upsert_many(
        [future(markets, "F", contract_size="3", calendar_identifier=None)]
    ).upserted

    assert created.uid == updated.uid == again.uid
    assert (str(updated.contract_size.normalize()), updated.metadata) == ("2.5", {"venue": "B"})
    assert (int(again.contract_size), again.metadata) == (3, None)
    assert calendars(markets, "F") == {"F": "DESK"}


@pytest.mark.parametrize(
    ("call", "payload", "definition"),
    [
        (CurrencySpot.upsert, spot, ASSET_TYPE_CURRENCY_SPOT_DEFINITION),
        (Bond.upsert, bond, ASSET_TYPE_BOND_DEFINITION),
        (Future.upsert, future, ASSET_TYPE_FUTURE_DEFINITION),
    ],
)
def test_a_composite_answers_its_details_and_registers_its_type(
    markets, call, payload, definition
) -> None:
    values = payload(markets, "X")

    row = call(values)

    assert row == type(row)(
        **values, uid=row.uid, asset_uid=row.uid, asset_type=definition.asset_type
    )
    (registered,) = AssetType.filter(asset_type=definition.asset_type)
    assert registered.model_dump(exclude={"uid", "metadata_json"}) == definition.as_payload()


def test_a_bond_that_references_a_missing_row_writes_nothing(markets) -> None:
    before = stored(markets)

    with pytest.raises(
        LookupError, match="Bond issuer_uid=.* Bond currency_asset_uid=.* does not reference"
    ):
        Bond.upsert(bond(markets, "X", issuer_uid=uuid.uuid4(), currency_asset_uid=uuid.uuid4()))

    assert stored(markets) == before


def test_text_that_is_not_a_uid_refuses_only_its_own_item(markets) -> None:
    answer = Future.upsert_many(
        [
            future(markets, "F1", calendar_identifier=None, calendar_uid="not-a-uid"),
            future(markets, "F2", settlement_asset="not-a-uid"),
            future(markets, "F3"),
        ]
    )

    assert [row.unique_identifier for row in answer.upserted] == ["F3"]
    assert failures(answer) == {
        "F1": "Calendar not-a-uid was not found.",
        "F2": "Future settlement_asset=not-a-uid does not reference an existing row.",
    }


@pytest.mark.parametrize(
    ("text", "refused"),
    [
        ('new row violates check constraint "unit"', True),
        ('insert violates foreign key constraint "issuer"', True),
        ('null value in column "kind" violates not-null constraint', True),
        ("value too long for type character varying(64)", True),
        ("numeric field overflow", True),
        ("PostgreSQL text fields cannot contain NUL (0x00) bytes", True),
        ("UNIQUE constraint failed: mainsequence_markets__asset.unique_identifier", True),
        ("no unique or exclusion constraint matching the ON CONFLICT specification", False),
        ("ON CONFLICT clause does not match any PRIMARY KEY or UNIQUE constraint", False),
        ("permission denied for table mainsequence_markets__asset", False),
        ("deadlock detected", False),
    ],
)
def test_only_an_error_about_a_rows_values_is_a_refusal(text, refused) -> None:
    error = BadRequestError("refused")
    error.payload = {"detail": {"code": "compiled_sql_database_error", "detail": text}}

    assert asset_writes.refusal_reason(error) == (text if refused else None)


def test_an_unchanged_item_is_not_rewritten(markets) -> None:
    """The triggers of `_refuse_identical_rewrites` abort an identical rewrite."""

    values = [spot(markets, "X1"), spot(markets, "X2")]
    first = CurrencySpot.upsert_many(values)

    assert CurrencySpot.upsert_many(values) == first
    assert CurrencySpot.upsert(values[0]) == first.upserted[0]


def test_an_asset_payload_without_a_type_keeps_the_stored_one(markets) -> None:
    Asset.upsert(unique_identifier="X1", asset_type="equity")

    answer = Asset.upsert_many(
        [
            {"unique_identifier": "X1"},
            {"unique_identifier": "X2", "asset_type": "bond"},
            {"unique_identifier": "X3"},
        ]
    )

    assert [row.asset_type for row in answer.upserted] == ["equity", "bond", None]


@pytest.mark.parametrize(("call", "payload"), BULK_CALLS)
def test_the_last_payload_of_an_identifier_given_twice_is_kept(markets, call, payload) -> None:
    values = payload(markets, "X1", calendar_identifier="MISSING")

    answer = call([values, {**values, "calendar_identifier": "DESK"}])

    assert (identifiers(answer), answer.failed) == (["X1"], [])
    assert calendars(markets, "X") == {"X1": "DESK"}


@pytest.mark.parametrize(("call", "payload"), BULK_CALLS)
def test_the_operations_do_not_grow_with_the_items(markets, call, payload) -> None:
    def operations(names: list[str]) -> int:
        values = [payload(markets, name) for name in names]
        with counting_operations() as count:
            assert identifiers(call(values)) == names
        return count.operations

    # One read of the calendars, one of each referenced table, and one transaction.
    expected = {"Asset": 2, "CurrencySpot": 3, "Future": 4}[call.__self__.__name__]
    assert operations(["X0"]) == expected
    assert operations([f"X{index}" for index in range(1, 40)]) == expected


def test_an_empty_list_answers_an_empty_answer(markets) -> None:
    for call in (Asset.upsert_many, CurrencySpot.upsert_many, Future.upsert_many):
        with counting_operations() as count:
            answer = call([])
        assert (answer.upserted, answer.failed, count.operations) == ([], [], 0)


def test_an_invalid_payload_raises_before_anything_is_written(markets) -> None:
    before = stored(markets)

    with pytest.raises(ValidationError, match="contract_size"):
        Future.upsert_many([future(markets, "F1"), future(markets, "F2", contract_size="0")])

    assert stored(markets) == before


def test_a_write_with_no_answer_raises(markets, monkeypatch) -> None:
    sent = unanswered_transaction(monkeypatch, committed=True)

    with pytest.raises(TransferOutcomeUnknown):
        Future.upsert_many([future(markets, "F1"), future(markets, "F2")])

    assert sent.sent == 1


def test_an_error_that_refuses_no_item_raises(markets) -> None:
    """A table that cannot be written is not reported as every item's own refusal."""

    with markets.engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TRIGGER broken BEFORE INSERT ON mainsequence_markets__future_asset_details "
            "BEGIN SELECT RAISE(ABORT, 'disk I/O error'); END"
        )

    with counting_operations() as count, pytest.raises(BadRequestError, match="disk I/O error"):
        Future.upsert_many([future(markets, f"F{index}") for index in range(8)])

    assert count.operations == 4
    assert calendars(markets, "F") == {}


def test_a_value_the_statement_cannot_bind_refuses_its_item(markets) -> None:
    naive = {"kind": "EXPIRING", "expires_at": dt.datetime(2030, 1, 1)}

    answer = Future.upsert_many([future(markets, "F1", **naive), future(markets, "F2")])

    assert identifiers(answer) == ["F2"]
    assert failures(answer) == {"F1": "Timestamps require a UTC offset."}


def test_a_bulk_answer_is_the_same_through_the_remote_backend(markets) -> None:
    import json

    from msm.api.remote import (
        decode_arguments,
        encode_result,
        remote_operations,
        runtime_backend_only,
        use_remote_backend,
        use_runtime_backend,
    )

    rows = {"asset": Asset, "currency-spot": CurrencySpot, "future": Future}

    def call(resource, operation, arguments):
        cls = rows[resource]
        decoded = decode_arguments(cls, operation, json.loads(json.dumps(arguments)))
        assert operation in remote_operations(cls)
        with runtime_backend_only():
            return json.loads(json.dumps(encode_result(getattr(cls, operation)(**decoded))))

    for cls, payload in ((Asset, asset), (CurrencySpot, spot), (Future, future)):
        values = [payload(markets, "X1"), payload(markets, "X2", calendar_identifier="MISSING")]
        local = cls.upsert_many(values)
        use_remote_backend(SimpleNamespace(call=call))
        try:
            remote = cls.upsert_many(values)
        finally:
            use_runtime_backend()
        assert type(remote) is type(local)
        assert isinstance(remote.upserted[0], cls)
        assert remote == local
