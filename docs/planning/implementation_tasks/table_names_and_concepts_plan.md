# Table Names And Concepts Plan

## Status

Approved by the owner on 2027-01-02, and the library part is done on `development` for 6.7.0: the 66
names, the 62 concepts, the three foreign keys, and one first migration. The decision is
[ADR 0070](../../ADR/0070-markets-tables-are-named-by-hand-in-their-own-schema.md).

The owner also decided not to move the existing tables: every database starts again from empty
tables. No Environment has been changed yet.

The tables below are the record of what was renamed. Their first column is the name until 6.6,
without `ms_markets__`.

## What MetaTables 0.1.103 Changed

A namespace is now a schema of the database, so the application is no longer part of a table's name:

| Engine | Until 6.6 | From 6.7 |
| --- | --- | --- |
| PostgreSQL, TimescaleDB | `public.ms_markets__asset` | `mainsequence_markets.asset` |
| SQLite | `ms_markets__asset` | `mainsequence_markets__asset` |

Until an Environment starts again:

- **It cannot be migrated by a library or a MetaTables API on 0.1.103.** 0.1.103 refuses a database
  whose tables are outside their schema, and stops before it changes anything.
- **A running application keeps working** after only the API is upgraded, because its tables are
  found by name.

## What MetaTables Asks For

A table has two names, both written by hand, and the identifier goes away:

| Attribute | What it says | Example |
| --- | --- | --- |
| `__metatable_namespace__` | Whose table it is: its schema in the database | `mainsequence_markets` |
| `__tablename__` | Where the data is: the concept, in full words, without the application | `asset_category` |
| `__metatable_concept_name__` | What one row is, as people say it. Every table has one | `Asset Category` |
| `ForeignKey` on a column | How two concepts are related. The column's description says what the relationship means | `Organization that issued the bond.` |
| `__metatable_description__` | What one row is, then the subject, the source and the timing | `One row per bond. Who issued a bond, its currency, its issue and maturity dates, and its status.` |
| `__metatable_labels__` | Two to six labels to find it by | `assets`, `reference-data` |
| `__metatable_example_queries__` | Questions that the columns do not show how to answer, with the SQL that answers them. 32 tables have them | `What does each investment account hold now?` |

At each deployment, where Auto Ontology runs beside the MetaTables API, MetaTables builds the
concepts from this code. Tables with the same concept name form one concept. Foreign keys
become the links between concepts, and agents use the links to know how to join two tables.

- **A link needs a concept name on both sides.** A producer's prices can link to an asset only
  once Markets' own `Asset` table has one.
- **Two tables with the same concept name are not linked to each other.**
- **Nothing warns about a missing name or a missing foreign key.**

## Names Of Every Table

Every name started with `ms_markets__`, left out here. It went away for all 66 tables, so `asset`
became `mainsequence_markets.asset`, and `keep` means that the rest of the name stayed. The rule for the
others is the same words, separated, without the `ts` ending. Two names differ, because without `ts` they would be too
close to another table: `ordersts` became `order_state`, next to `order`, and `portfoliosts`
became `portfolio_values`, next to `portfolio`.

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
description says that it holds no rows.

### Assets

| Until 6.6 | Table name | Concept name | Labels |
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

| Until 6.6 | Table name | Concept name | Labels |
| --- | --- | --- | --- |
| `calendar` | keep | Trading Calendar | `calendars`, `reference-data` |
| `calendarsessionrule` | `calendar_session_rule` | Regular Trading Hours | `calendars`, `reference-data` |
| `calendarexception` | `calendar_exception` | Trading Calendar Exception | `calendars`, `reference-data` |
| `assetcalendar` | `asset_calendar` | Asset Trading Calendar | `calendars`, `assets`, `reference-data` |

### Indices

| Until 6.6 | Table name | Concept name | Labels |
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

| Until 6.6 | Table name | Concept name | Labels |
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

| Until 6.6 | Table name | Concept name | Labels |
| --- | --- | --- | --- |
| `order` | keep | Trading Order | `execution`, `transactions` |
| `ordersts` | `order_state` | Trading Order Status | `execution`, `transactions` |
| `ordereventsts` | `order_events` | Trading Order Event | `execution`, `transactions` |
| `ordermanager` | `order_manager` | Order Batch | `execution`, `transactions` |
| `tradests` | `trades` | Executed Trade | `execution`, `transactions` |

### Portfolios

| Until 6.6 | Table name | Concept name | Labels |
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

| Until 6.6 | Table name | Concept name | Labels |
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

### Keys that had no foreign key

| Column | Holds the key of | Effect until 6.6 |
| --- | --- | --- |
| `asset.asset_type` | `asset_type.asset_type` | `Financial Asset` has no link to its type |
| `index.index_type` | `index_type.index_type` | `Market Index` has no link to its type |
| `portfolio_metadata.unique_identifier` | `portfolio.unique_identifier` | A portfolio has no link to its description |

They are foreign keys now. A type must be registered before an asset or an index uses it.

Three cases need nothing now:

- **`Rebalance Strategy` has no link.** No table has a column that says which portfolio uses which
  strategy. Recording that would be a new feature.
- **Eight columns hold the uid of a MetaTables table or update**, such as
  `account.holdings_storage_table_uid`. They point at MetaTables' catalog, not at one of our tables.
- **Cash flows and balances name a ledger event.** An event is several ledger rows, so no single
  column is its key.

## Order Of Work

1. **The library**: done on `development`, not released.
2. **The projects that install ms-markets and keep tables with foreign keys to ours**: each gets
   names, concepts and one first migration of its own, the same way. Not started.
3. **Each Environment, development first**: list the Markets tables and the dependent tables with
   their rows, and get the owner's yes for that list in that Environment. Then drop them, upgrade
   the MetaTables API and the Markets API, migrate, and load the data again. Not started.

Every project that names a Markets table changes it: SQL, foreign keys in revisions, and lookups. SQL
that must also run on SQLite takes the name from the model with `AssetTable.sql_name()`. Local SQLite
databases are created again.
