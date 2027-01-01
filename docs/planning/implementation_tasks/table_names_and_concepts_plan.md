# Table Names And Concepts Plan

## Status

Proposed, 2027-01-01. Gap analysis of the 66 ms-markets tables against MetaTables 0.1.102,
whose [ADR 0041](https://github.com/MainSequenceCorp/MetaTables/blob/v0.1.102/docs/adr/api/0041-a-project-declares-its-concepts-in-code.md)
lets a project declare its business concepts in code. The library now requires that
release. No table, name or description has changed yet.

## What MetaTables Asks For

A table has two names, both written by hand, and the identifier goes away:

| Attribute | What it says | Example |
| --- | --- | --- |
| `__tablename__` | Where the data is: `application__concept`, in full words | `ms_markets__asset_category` |
| `__metatable_concept_name__` | What one row is, as people say it. Every table has one | `Asset Category` |
| `ForeignKey` on a column | How two concepts are related. The column's description says what the relationship means | `Organization that issued the bond.` |
| `__metatable_description__` | What one row is, then the subject, the source and the timing | see [Descriptions](#descriptions) |
| `__metatable_labels__` | Two to six labels to find it by | `assets`, `reference-data` |
| `__metatable_example_queries__` | Optional questions with the SQL that answers them | |

At each deployment, where Auto Ontology runs beside the MetaTables API, MetaTables builds the
concepts from this code. Tables with the same concept name form one concept. Foreign keys
become the links between concepts, and agents use the links to know how to join two tables.

- **A link needs a concept name on both sides.** A producer's prices can link to an asset only
  once Markets' own `Asset` table has one.
- **Two tables with the same concept name are not linked to each other.**
- **Nothing warns about a missing name or a missing foreign key.**

## The Gap

| Area | Today | Needed |
| --- | --- | --- |
| Table names | All 66 are built from the identifier | Written by hand |
| Table name form | 55 run words together or end in `ts`: `accountallocationlinests` | Full words: `account_allocation_lines` |
| Concept names | None | On all 66 tables |
| Labels | None | Two to six on each table |
| Table descriptions | None says first what one row is. 30 name a class or an implementation detail, 11 another table | Rewritten for people who do not know the code |
| Column labels and descriptions | All 537 columns have both | About 120 descriptions name a class or an implementation detail. About 165 nullable columns do not say what null means. Labels use capitals on every word, and the rule is `Clean price` |
| Example queries | None | A few, where the columns do not show how to ask |
| Cadence | 6 of the 25 time-index tables declare one | Nothing: the rows of the other 19 have no fixed interval |
| Foreign keys | 102 columns. 3 more columns hold another table's key without one | See [Relationships](#relationships) |
| Foreign key descriptions | 76 of the 102 name a class or a table, or say only that the column is an identifier | What the relationship means |
| Table lookups | Registered tables are bound by table name. Index values and two updaters still use the identifier | Table name everywhere |

The column counts come from a word search and are approximate.

### Three things in the code to change first

1. **The identifier names the table.** `msm.base` builds `__tablename__` from
   `__metatable_identifier__` and refuses a model without one. Improving that text today would
   create a new, empty table.
2. **Our table names also name the producers' tables.** An instance such as
   `class MyTrades(TradesInstance, MyBase)` takes the middle of its name from Markets' own table:
   `tradests` gives `my_provider__tradests__main`. Renaming ours to `trades` changes the
   producer's to `my_provider__trades__main`, a table that does not exist. Each contract must
   first state the text its instances use, so that it no longer follows our table.
3. **Instances inherit our description**, followed by `Instance 'main' of TradesTS.`, which
   tells a reader nothing. A producer must write its own description, concept name and labels
   on its class. Concept names are not inherited, and that must stay: two projects cannot use the
   same one. Column texts are copied from our tables, so correcting ours corrects theirs.

## Proposed Names For Every Table

Every name starts with `ms_markets__`, left out here. The rule is the same words as today,
separated, without the `ts` ending. Two names differ, because without `ts` they would be too
close to another table: `ordersts` becomes `order_state`, next to `order`, and `portfoliosts`
becomes `portfolio_values`, next to `portfolio`.

The 62 concept names follow these choices:

- **Every table has one**, also link tables, lists of allowed types and the tables of the portfolio
  run. Without it, agents are usually not told how to join the table.
- **The name says what one row is.** `asset_category_membership` is an `Asset Category Member`, and
  `order_events` is a `Trading Order Event`, because `Trading Order` would mix the events with the orders.
- **Tables share a name only when they hold the same thing**: the Index values per minute, hour and
  day, and the current and past pricing terms of an asset.
- **No bare `Account`, `Order`, `Asset`, `Index`, `Portfolio`, `Trade` or `Calendar`.** Other
  applications have their own, and only the first project to use a name gets it.

`index_values` is the empty base table of the Index values. It shares their name, and its
description must say that it holds no rows.

### Assets

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `asset` | keep | Financial Asset | `assets`, `reference-data` |
| `assetsnapshotsts` | `asset_snapshots` | Asset Listing | `assets`, `reference-data` |
| `openfigiassetdetails` | `openfigi_asset_details` | OpenFIGI Security | `assets`, `reference-data`, `openfigi` |
| `bondassetdetails` | `bond_asset_details` | Bond | `fixed-income`, `assets`, `reference-data` |
| `currencyspotassetdetails` | `currency_spot_asset_details` | Currency Pair | `fx`, `assets`, `reference-data` |
| `futureassetdetails` | `future_asset_details` | Futures Contract | `derivatives`, `assets`, `reference-data` |
| `issuer` | keep | Securities Issuer | `fixed-income`, `reference-data` |
| `assetcategory` | `asset_category` | Asset Category | `assets`, `reference-data` |
| `assetcategorymembership` | `asset_category_membership` | Asset Category Member | `assets`, `reference-data` |
| `assettype` | `asset_type` | Financial Asset Type | `assets`, `reference-data` |
| `externalpricests` | `external_prices` | Daily Asset Price | `prices`, `market-data` |

### Calendars

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `calendar` | keep | Trading Calendar | `calendars`, `reference-data` |
| `calendarsessionrule` | `calendar_session_rule` | Regular Trading Hours | `calendars`, `reference-data` |
| `calendarexception` | `calendar_exception` | Trading Calendar Exception | `calendars`, `reference-data` |
| `assetcalendar` | `asset_calendar` | Asset Trading Calendar | `calendars`, `assets`, `reference-data` |

### Indices

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `index` | keep | Market Index | `indices`, `reference-data` |
| `index_values__t_1m` | keep | Index Value | `indices`, `market-data` |
| `index_values__t_1h` | keep | Index Value | `indices`, `market-data` |
| `index_values__t_1d` | keep | Index Value | `indices`, `market-data` |
| `indexvaluests` | `index_values` | Index Value | `indices`, `market-data` |
| `indexfixingsts` | `index_fixings` | Interest Rate Fixing | `fixed-income`, `interest-rates`, `market-data` |
| `indexformuladefinition` | `index_formula_definition` | Index Formula | `indices`, `formulas` |
| `indexformulainput` | `index_formula_input` | Index Formula Input | `indices`, `formulas` |
| `indexdatasetavailability` | `index_dataset_availability` | Index Data Availability | `indices`, `data-quality` |
| `indextype` | `index_type` | Market Index Type | `indices`, `reference-data` |

### Accounts and virtual funds

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `account` | keep | Investment Account | `accounts`, `reference-data` |
| `accountgroup` | `account_group` | Account Group | `accounts`, `reference-data` |
| `accountholdingsset` | `account_holdings_set` | Account Holdings Snapshot | `accounts`, `positions` |
| `accountholdingsts` | `account_holdings` | Account Holding | `accounts`, `positions` |
| `accountallocationmodel` | `account_allocation_model` | Account Allocation Model | `accounts`, `allocation` |
| `accounttargetallocation` | `account_target_allocation` | Account Target Allocation | `accounts`, `allocation`, `positions` |
| `positionset` | `position_set` | Account Target Snapshot | `accounts`, `allocation`, `positions` |
| `targetpositionsts` | `target_positions` | Account Target Position | `accounts`, `allocation`, `positions` |
| `accountallocationlinests` | `account_allocation_lines` | Account Holding Allocation | `accounts`, `allocation`, `positions` |
| `virtualfund` | `virtual_fund` | Virtual Fund | `accounts`, `portfolios`, `reference-data` |
| `virtualfundholdingsset` | `virtual_fund_holdings_set` | Virtual Fund Holdings Snapshot | `accounts`, `portfolios`, `positions` |
| `virtualfundholdingsts` | `virtual_fund_holdings` | Virtual Fund Holding | `accounts`, `portfolios`, `positions` |

### Execution

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `order` | keep | Trading Order | `execution`, `transactions` |
| `ordersts` | `order_state` | Trading Order Status | `execution`, `transactions` |
| `ordereventsts` | `order_events` | Trading Order Event | `execution`, `transactions` |
| `ordermanager` | `order_manager` | Order Batch | `execution`, `transactions` |
| `tradests` | `trades` | Executed Trade | `execution`, `transactions` |

### Portfolios

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `portfolio` | keep | Investment Portfolio | `portfolios`, `reference-data` |
| `portfoliometadata` | `portfolio_metadata` | Portfolio Description | `portfolios`, `reference-data` |
| `portfoliogroup` | `portfolio_group` | Portfolio Group | `portfolios`, `reference-data` |
| `portfoliogroupmembership` | `portfolio_group_membership` | Portfolio Group Member | `portfolios`, `reference-data` |
| `portfoliosts` | `portfolio_values` | Portfolio Value | `portfolios`, `performance` |
| `portfolioanalyticsts` | `portfolio_analytics` | Portfolio Performance | `portfolios`, `performance` |
| `portfolioweightsts` | `portfolio_weights` | Portfolio Weight | `portfolios`, `positions` |
| `portfoliostatets` | `portfolio_state` | Portfolio Balance | `portfolios`, `positions`, `accounting` |
| `portfolioeventledgerts` | `portfolio_event_ledger` | Portfolio Ledger Entry | `portfolios`, `accounting`, `transactions` |
| `portfoliocashflowsts` | `portfolio_cash_flows` | Portfolio Cash Flow | `portfolios`, `accounting`, `transactions` |
| `signalmetadata` | `signal_metadata` | Portfolio Signal | `portfolios`, `signals` |
| `signalweightsts` | `signal_weights` | Portfolio Signal Weight | `portfolios`, `signals` |
| `rebalancestrategymetadata` | `rebalance_strategy_metadata` | Rebalance Strategy | `portfolios`, `execution` |
| `portfoliorebalancestatets` | `portfolio_rebalance_state` | Portfolio Rebalance Progress | `portfolios`, `execution` |
| `portfoliocalendareventsts` | `portfolio_calendar_events` | Trading Session Event | `portfolios`, `calendars` |

### Pricing

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `curve` | keep | Pricing Curve | `fixed-income`, `curves`, `reference-data` |
| `curvebuildingdetails` | `curve_building_details` | Pricing Curve Construction | `fixed-income`, `curves`, `reference-data` |
| `discountcurvests` | `discount_curves` | Discount Curve | `fixed-income`, `curves`, `market-data` |
| `indexconventiondetails` | `index_convention_details` | Index Convention | `fixed-income`, `interest-rates`, `reference-data` |
| `assetpricingdetailsts` | `asset_pricing_details` | Asset Pricing Terms | `fixed-income`, `pricing` |
| `assetcurrentpricingdetails` | `asset_current_pricing_details` | Asset Pricing Terms | `fixed-income`, `pricing` |
| `pricingmarketdataset` | `pricing_market_data_set` | Pricing Market Data Set | `pricing`, `market-data` |
| `pricingmarketdatasetbinding` | `pricing_market_data_set_binding` | Pricing Data Source | `pricing`, `market-data` |
| `pricingmarketdatasetcurvebinding` | `pricing_market_data_set_curve_binding` | Pricing Curve Selection | `pricing`, `market-data`, `curves` |

## Relationships

With these names, 101 of the 102 foreign key columns link two concepts. The other one is the order
that another order replaces: both are a `Trading Order`, so only its description can say it.

### Say what each relationship means

76 descriptions need new text. On a trade, the account, the asset, the commission asset and the
settlement asset all read the same today, so nothing tells them apart. A new text needs no revision.

| Column | Today | Proposed |
| --- | --- | --- |
| `trades.commission_asset_identifier` | Execution storage field commission_asset_identifier published by the execution TimeIndexTableUpdater. | Asset or currency the commission was paid in. |
| `trades.settlement_asset_identifier` | Execution storage field settlement_asset_identifier published by the execution TimeIndexTableUpdater. | Asset or currency the settlement cost was paid in. |
| `bond_asset_details.issuer_uid` | Foreign key to IssuerTable.uid for the instrument issuer. | Organization that issued the bond. |
| `account_holdings.holdings_set_uid` | AccountHoldingsSetTable.uid shared by rows in one account snapshot. | Snapshot of the account that this holding belongs to. |

### Keys without a foreign key

| Column | Holds the key of | Effect today |
| --- | --- | --- |
| `asset.asset_type` | `asset_type.asset_type` | `Financial Asset` has no link to its type |
| `index.index_type` | `index_type.index_type` | `Market Index` has no link to its type |
| `portfolio_metadata.unique_identifier` | `portfolio.unique_identifier` | A portfolio has no link to its description |

Adding these keys changes the database. It needs a revision, and that revision fails where a row
holds a value the other table does not have. Those rows must be counted first. From then on, a
type must be registered before an asset or an index uses it.

Three cases need nothing now:

- **`Rebalance Strategy` has no link.** No table has a column that says which portfolio uses which
  strategy. Recording that would be a new feature.
- **Eight columns hold the uid of a MetaTables table or update**, such as
  `account.holdings_storage_table_uid`. They point at MetaTables' catalog, not at one of our tables.
- **Cash flows and balances name a ledger event.** An event is several ledger rows, so no single
  column is its key.

## Descriptions

One to three sentences, at most 500 characters: what one row is, the subject in plain words,
the source, and when rows arrive. No class names, no other table's name, no `keyed by`.

| Table | Today | Proposed |
| --- | --- | --- |
| `account_holdings` | Timestamped account holdings storage keyed by (time_index, account_uid, asset_identifier). Each row is one asset position in an account holdings set. ... | One row per account, asset and time. The positions an investment account holds: the quantity of each stock, bond, currency or other asset, and whether it is long or short. |
| `bond_asset_details` | One-to-one bond detail table keyed by AssetTable.uid. Stores issuer, currency, coupon, maturity, status, and bond identifiers for assets whose AssetType is bond. | One row per bond. Who issued a bond, its currency, its issue and maturity dates, and its status. |
| `index_fixings` | Timestamped interest-rate index fixing storage keyed by (time_index, index_identifier). ... | One row per interest rate index and fixing date. The observed fixings of reference interest rates, used to value floating-rate bonds and swaps. |

Each text must be checked against the columns: today's bond description promises a coupon and
identifiers, and the table has neither.

With the concept name and labels, a model then reads:

```python
class BondAssetDetailsTable(MarketsMetaTableMixin, MarketsBase):
    __tablename__ = "ms_markets__bond_asset_details"
    __metatable_description__ = (
        "One row per bond. Who issued a bond, its currency, its issue and maturity dates, "
        "and its status."
    )
    __metatable_concept_name__ = "Bond"
    __metatable_labels__ = ["fixed-income", "assets", "reference-data"]
```

The next `metatables migrations upgrade` stores these texts. They need no revision.

## Order Of Work

1. **Write today's names by hand.** Put the current name on every model, state the text each of
   the 16 instance contracts uses, and stop building names in `msm.base`. No table changes: the
   names before and after must be identical, and a generated revision must be empty.
2. **Rename the 55 tables**, if approved. One revision with `op.rename_table`, and a second one
   that gives the indexes their new names. A renamed table keeps its rows, uid, access and
   history.
3. **Find tables by name.** These places still depend on the identifier:
   - the discovery of Index-value tables, which also reads the cadence from it (`msm.services.indices.catalog`);
   - the check of an Index-value output table (`msm.time_index.indices.storage`), and the formula
     updater's check for a table given twice (`msm.time_index.indices.formula`);
   - the choice of a model by text (`msm.models.registration`, and the same code in `msm_pricing` and `msm_portfolios`);
   - the curve updater's source table (`msm_pricing.time_index.curves`);
   - the market-cap signal's source table (`msm_portfolios.contrib.signals.market_cap`);
   - the identifier an updater takes from its output table (`msm.time_index.utils.output_metadata`).
4. **Write the concept names, descriptions and labels**, and correct the column texts, first those of
   the foreign keys. Add a test that every table has a concept name, because nothing warns when one
   is missing. The MetaTables API must run 0.1.101 or later in each Environment, or it does not store
   the concept names.
5. **Add the three foreign keys**, if approved, in their own revision.
6. **Update the shipped skills**, which still teach `__metatable_identifier__`, and tell
   producers to write a concept name on each of their tables, such as `Acme Trade`.
7. **Remove the identifiers**, once no project looks a Markets table up by one. Existing tables
   keep theirs in the catalog. The contract names stored with the producers' tables come from
   the identifier and must keep their text.

## What A Rename Costs

- **The running Markets API fails** on the renamed tables from the migration until its new version is
  up.
- **Projects that name a renamed table must change with it.** Applied revisions of dependent
  projects name eight of the 55: `assetcategory`, `ordermanager`, `signalmetadata`,
  `accountholdingsset`, `positionset`, `virtualfund`, `virtualfundholdingsset` and
  `indexformuladefinition`. Databases where those revisions ran are not affected. A new database
  is: the old name no longer exists when the revision runs, so its text must be corrected.
- **MetaTables tests renames only on SQLite.** Its guidance asks for a trial on a PostgreSQL test
  database first. That trial has not been done.

It is cheapest now. After step 3 the code finds tables by these names, and after step 4 a rename
can leave old attributes behind in Auto Ontology.

## Decisions Needed

1. **Rename the 55 tables, some, or none?** Recommended: all of them, before steps 3 and 4.
2. **Are the 62 concept names right?** They are business names, so they need the owner's approval.
3. **Add the three missing foreign keys?** Recommended: yes, after counting the rows that would fail.
