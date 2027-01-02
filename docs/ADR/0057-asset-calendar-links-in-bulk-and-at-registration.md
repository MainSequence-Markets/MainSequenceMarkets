# 0057. Asset Calendar Links In Bulk And At Registration

## Status

Accepted (2026-11-17). The owner asked for both parts on 2026-11-17. Implemented on
`development`; see "Implementation Notes".

Amended (2027-01-01, #184): decision 4. An asset, its details and its calendar link are
written together or not at all, and the three bulk upserts answer what they wrote and what
they refused. Before, the links were written after the assets, so a failure left assets
without their calendar.

- It adds to [ADR 0056](0056-asset-trading-calendar-link.md). ADR 0056 says an asset is linked
  with the normal write on `AssetCalendar`, one asset a call. That write stays. This ADR adds
  a write for many assets and lets a registration carry the calendar.
- It amends [ADR 0051](0051-account-registration-in-one-transaction.md): an asset of an
  account registration may name its trading calendar, and `written` gains `asset_calendars`.

## Context

Since 4.0.0 a price update is refused when one of its assets has no trading calendar
(ADR 0056). After the upgrade every asset is unlinked.

Linking was one call for each asset:

```python
AssetCalendar.upsert(asset_uid=asset.uid, calendar_uid=calendar.uid)
```

What that left open:

- **Many assets on one calendar.** The inherited `AssetCalendar.upsert_many` takes rows of
  `asset_uid` and `calendar_uid`. A caller that knows its assets by `unique_identifier` reads
  their uids first and repeats the calendar uid in every row. Nothing says which identifiers
  matched no asset.
- **Registration.** `Asset.upsert_many`, the currency spot, bond and future composites, and
  the account registration of ADR 0051 create assets and take no calendar. Linking is always
  a second step, so a registered asset can be left without a calendar.
- **Finding what is missing.** The only sign of an unlinked asset was the price update's
  error.
- **Unlinking under the remote backend.** `AssetCalendar` inherited the base `delete`, which
  the rows route does not offer.
- **Deleting a calendar in use.** The foreign key refuses it and the caller saw the database's
  own error.

## Decision

### 1. One call links many assets to a calendar

```python
result = AssetCalendar.link_many(
    ["asset_us_equity_acme", "asset_us_equity_beta"],
    calendar_identifier="NYSE",
)
```

- Assets are named by `unique_identifier`. The calendar is named by `calendar_uid` or by
  `calendar_identifier`, its `unique_identifier`. Exactly one of the two is given.
- All links are written in one transaction.
- `relink` is true by default: an asset on another calendar is moved. With `relink=False`
  such an asset keeps its calendar.
- The answer says what happened to each identifier:

| Field | Meaning |
|---|---|
| `linked` | the asset had no trading calendar and now has this one |
| `moved` | the asset was on another calendar and is now on this one |
| `unchanged` | the asset was already on this calendar; nothing was written for it |
| `kept` | the asset is on another calendar and `relink` was false |
| `unknown` | no asset has that identifier; nothing was written for it |

- An unknown identifier does not fail the call. The caller reads `unknown`.
- A calendar that does not exist raises `LookupError` and nothing is written.
- When nothing would change, nothing is written.
- One call links up to about 64,000 assets: 32 statements of 2,000 identifiers. A longer list
  is refused and is sent in several calls.

### 2. The unlinked assets can be read

```python
AssetCalendar.unlinked_assets(asset_type="equity", limit=500, offset=0)
```

It returns the assets that have no trading calendar, by `unique_identifier`. These are the
assets a price update would refuse.

### 3. A link can be removed under the remote backend

`AssetCalendar` defines its own `delete`. It takes the asset's uid and removes the link.
Nothing references a link, so there is no other check.

### 4. A registration may name the asset's calendar

Every payload that writes an asset takes an optional `calendar_uid` or `calendar_identifier`:
`Asset.create`, `Asset.upsert`, `Asset.upsert_many`, `CurrencySpot.upsert` and
`upsert_many`, `Bond.upsert`, `Future.upsert` and `upsert_many`.

```python
Asset.upsert_many(
    [
        {"unique_identifier": "asset_us_equity_acme", "asset_type": "equity", "calendar_identifier": "NYSE"},
        {"unique_identifier": "asset_crypto_btc", "asset_type": "crypto", "calendar_identifier": "CRYPTO_24_7"},
        {"unique_identifier": "USD", "asset_type": "currency"},
    ]
)
```

- A payload that names a calendar links its asset to it. An asset on another calendar is
  moved: an upsert states what the asset is.
- A payload that names none leaves its asset's link as it is.
- **An asset is written whole or not at all.** Its row, its details (a currency spot, bond or
  future has them) and its link are one transaction. When any part fails, a new asset is not
  left behind and an existing one keeps its details and its calendar.
- Every calendar a call names, and every row its details reference, is looked up before the
  first write. An item that names one that does not exist is refused there.
- A call for one asset raises its refusal: `LookupError` for a calendar or a referenced row
  that does not exist, and the database's own error otherwise.
- The same call again, corrected, finishes the work. An asset keeps its uid, and a row that
  does not change is not rewritten.

`Asset.upsert_many`, `CurrencySpot.upsert_many` and `Future.upsert_many` write every valid
item and answer the others with the reason:

```python
result = Future.upsert_many([future_a, future_b])
result.upserted  # [Future(unique_identifier="FUT-A", ...)]
result.failed    # [AssetUpsertFailure(unique_identifier="FUT-B",
                 #                     detail="Calendar 'X' was not found.")]
```

- Both lists keep the order of the call. An identifier given twice is written once, with its
  last payload.
- A payload that is not valid raises before anything is written.
- An error that says nothing about one item, such as a lost permission or a write without an
  answer, is raised. What earlier transactions of the call wrote stays written.
- The other `upsert_many` calls still return a list of rows.

### 5. An account registration links in its one transaction

An asset of `AccountRegistrationRequest.assets` may carry `calendar_identifier`:

```json
{
  "unique_identifier": "venue::AAPL",
  "asset_type": {"asset_type": "venue_equity"},
  "calendar_identifier": "NYSE"
}
```

- The link is written in the registration's transaction, after the asset insert. An asset the
  registration creates is linked in it.
- **Only an asset that has no trading calendar is linked.** An asset that has one keeps it,
  as an existing asset keeps its type. A connector that names `NYSE` on every sync does not
  undo a link someone moved to another calendar.
- A calendar that does not exist refuses the registration before anything is written.
- `written` gains `asset_calendars`, with the links the registration created.
- The registration makes one more read, of the calendars, only when an asset names one, and
  a second one, of the current links, only when such an asset already exists.
- An identical repeat still needs no transaction.

### 6. A calendar in use is not deleted

Deleting a calendar that is the trading calendar of an asset, or the calendar of a portfolio,
is refused before the delete is sent. The error says how many assets and portfolios hold it.
`DELETE /api/v1/calendar/{uid}/` answers `409`, and the remote row call raises
`MarketsConflictError`.

## Not Decided Here

- **Routes for `AssetCalendar`.** ADR 0056 left the link to the row API. `link_many`,
  `unlinked_assets` and `delete` are served as row operations under
  `/api/v1/rows/asset-calendar/`.
- **Linking by exchange code or asset type.** ADR 0056 refuses to guess a calendar from
  stored data. A caller that wants "every equity on NYSE" reads
  `AssetCalendar.unlinked_assets(asset_type="equity")` and passes the identifiers to
  `link_many`.
- **Unlinking many assets in one call.**

## Rejected Alternatives

### A Default Calendar For An Asset That Names None

ADR 0056 rejects it: a calendar nobody chose is wrong for some assets, and nothing would show
it.

### One Transaction For Each Asset

It isolates a refused item without any retry, but a list of a thousand assets is then a
thousand operations. One transaction holds many assets, and is split only when the database
refuses it.

### Refuse The Whole List When One Item Is Refused

One wrong calendar name in a list of a thousand assets would stop the other 999.

### Move An Existing Asset In An Account Registration

A registration runs on every sync of a connector. Moving the asset each time would undo a
correction made by hand, with no error to show it.

## Consequences

- Linking the assets of a deployment after the 4.0.0 upgrade is one read and one call for each
  calendar.
- A connector that registers assets names their calendar in the same call, so a new asset is
  not left unlinked.
- A caller that sends a wrong calendar name to `Asset.upsert_many` finds that asset in
  `failed`, with the calendar named, and every other asset written.
- A caller of the three bulk upserts reads `failed`. Nothing raises for a refused item.
- A client and the Markets API it calls must both have the new answer, so they are upgraded
  together.
- `written` in the account registration answer has one more key.

## Implementation Notes

### 2026-11-17: `development`

- Statements: `msm.repositories.asset_calendars`. A link is an `INSERT … SELECT` over `Asset`
  by `unique_identifier`, with `ON CONFLICT (asset_uid)`: `DO UPDATE` where the calendar
  differs for a relink, `DO NOTHING` for a registration.
- Services: `msm.services.asset_calendars`. Row API: `AssetCalendar.link_many`,
  `AssetCalendar.unlinked_assets`, `AssetCalendar.delete`, `AssetCalendarLinkResult`,
  `TradingCalendarReference`.
- Account registration: `AccountRegistrationAsset.calendar_identifier`,
  `AccountRegistrationWrites.calendar_links`.
- Calendar delete: `CalendarInUseConflictError` in `msm.services.calendars`.
- Run on SQLite through the MetaTables backend code, and on PostgreSQL 16 in a local
  container: 2,500 assets linked in one transaction, a relink, a kept link, bulk
  registration with calendars, and an account registration that links one asset and keeps
  another's link.

### 2027-01-01: #184

- Statements: `msm.repositories.asset_writes`. One transaction upserts the kind's asset type,
  the assets, their details and their links, and answers the rows. Details and links find the
  asset's uid by `unique_identifier` inside the transaction. The statements are the same on
  PostgreSQL and SQLite.
- Service: `msm.services.assets.writes`. It reads the calendars once and each referenced table
  once, then sends one transaction for each batch of up to 3,000 assets, fewer for wide
  details. When the database refuses a batch for a row's values, the batch is sent again in
  halves until the refused item is alone.
- A successful call makes the same number of operations for one item and for many, up to those
  batches. With a calendar, an asset takes 2, a currency spot 3 and a future 4.
- MetaTables answers a refused statement with the database's text and no error code, so a
  refusal is recognised by that text.
- Run on SQLite through the MetaTables backend code and on PostgreSQL in a local container,
  with a failure after the first write for each kind of asset.

## Not Verified

- The same writes through a deployed MetaTables API.
- Whether the Command Center reads `written` of the account registration with a fixed list of
  keys. Its code is not in this repository.
