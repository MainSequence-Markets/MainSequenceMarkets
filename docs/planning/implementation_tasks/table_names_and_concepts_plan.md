# Table Names And Concepts Plan

## Status

Proposed, 2027-01-02. Gap analysis of the 66 ms-markets tables against MetaTables 0.1.103. Two of
its decisions matter here: a project declares its business concepts in code
([ADR 0041](https://github.com/MainSequenceCorp/MetaTables/blob/v0.1.103/docs/adr/api/0041-a-project-declares-its-concepts-in-code.md)),
and a namespace is a database schema
([ADR 0042](https://github.com/MainSequenceCorp/MetaTables/blob/v0.1.103/docs/adr/api/0042-a-namespace-is-a-database-schema.md)).

The library still uses MetaTables 0.1.102, because it does not run on 0.1.103 yet. No table, name or
description has changed.

## What MetaTables 0.1.103 Changed

**A namespace is now a schema of the database**, so the application is no longer part of the table's
name. Our namespace `mainsequence.markets` is read as `mainsequence_markets`:

| Engine | Today | With 0.1.103 |
| --- | --- | --- |
| PostgreSQL, TimescaleDB | `public.ms_markets__asset` | `mainsequence_markets.asset` |
| SQLite | `ms_markets__asset` | `mainsequence_markets__asset` |

This changes the name of all 66 tables and of our Alembic version table, on every engine. Four things
follow:

1. **ms-markets does not import with 0.1.103.** `msm.base` uses `schema_table_name`, which was removed.
   Our requirement is `<0.2`, also in the published 6.6.3, so a new install without a lock file gets
   0.1.103 and fails.
2. **Existing databases cannot migrate.** While our tables are outside the schema, 0.1.103 refuses to
   create it, and the migration stops before it changes anything. MetaTables asks to move the tables
   first and has no way to do it. A revision of ours cannot, because the migration stops before it
   runs one.
3. **The library on 0.1.102 cannot migrate through an API on 0.1.103.** It reads and sends the list of
   namespaces that 0.1.103 removed. In each Environment, migration `0041` must therefore run before the
   MetaTables API is upgraded.
4. **A running application keeps working** after only the API is upgraded, because the tables stay where
   they are and are found by name. The preflight of an account delete would then list our own tables as
   another application's.

Points 2 to 4 were read in the code of 0.1.103, not tried. Point 1 was tried.

## What MetaTables Asks For

A table has two names, both written by hand, and the identifier goes away:

| Attribute | What it says | Example |
| --- | --- | --- |
| `__metatable_namespace__` | Whose table it is: its schema in the database | `mainsequence_markets` |
| `__tablename__` | Where the data is: the concept, in full words, without the application | `asset_category` |
| `__metatable_concept_name__` | What one row is, as people say it. Every table has one | `Asset Category` |
| `ForeignKey` on a column | How two concepts are related. The column's description says what the relationship means | `Organization that issued the bond.` |
| `__metatable_description__` | What one row is, then the subject, the source and the timing | see [Descriptions](#descriptions) |
| `__metatable_labels__` | Two to six labels to find it by | `assets`, `reference-data` |
| `__metatable_example_queries__` | Optional questions with the SQL that answers them, with the schema in it | |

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
| Schema | All 66 tables and the version table are in `public` | In `mainsequence_markets` |
| Table names | All 66 are built from the identifier and start with `ms_markets__` | Written by hand, without the application |
| Table name form | 55 run words together or end in `ts`: `accountallocationlinests` | Full words: `account_allocation_lines` |
| Index and key names | 362 contain `ms_markets__` | Contain `mainsequence_markets__` |
| Migrations | None of the 25 revisions names a schema. Eight run SQL written as text | Every operation names the schema, and the SQL runs on SQLite too |
| Concept names | None | On all 66 tables |
| Labels | None | Two to six on each table |
| Table descriptions | None says first what one row is. 30 name a class or an implementation detail, 11 another table | Rewritten for people who do not know the code |
| Column labels and descriptions | All 537 columns have both | About 120 descriptions name a class or an implementation detail. About 165 nullable columns do not say what null means. Labels use capitals on every word, and the rule is `Clean price` |
| Example queries | None | A few, where the columns do not show how to ask |
| Cadence | 6 of the 25 time-index tables declare one | Nothing: the rows of the other 19 have no fixed interval |
| Foreign keys | 102 columns. 3 more columns hold another table's key without one | See [Relationships](#relationships) |
| Foreign key descriptions | 76 of the 102 name a class or a table, or say only that the column is an identifier | What the relationship means |
| Table lookups | By table name alone. Index values and two updaters still use the identifier | By namespace and table name |
| Encrypted columns | None | Nothing |

The column counts come from a word search and are approximate.

Our foreign keys need no change: all of them take the other table's name from its model.

### What the code needs for 0.1.103

1. **Names written by hand.** `msm.base` builds `__tablename__` from `__metatable_identifier__` with the
   removed function, and refuses a model without an identifier. Each model gets its own name instead.
2. **Producers' tables** (`msm.storage_instances`, `msm.time_index.indices.storage`). Their names are
   built with the same function, from the middle of ours: `tradests` gives
   `my_provider__tradests__main`. Each of the 16 contracts must state its own text, so that
   `class MyTrades(TradesInstance, MyBase)` gives `my_provider.trades__main` whatever our table is
   called. They also build their own `Table`, which must now name the schema, or the table is created
   in `public`. `__markets_storage_app__` then repeats the namespace and can go.
3. **The migration environment** (`msm_migrations.env`) looks only at `public`.
4. **Lookups by table name alone** are no longer safe: two namespaces can each have a `trades`, and
   SQLite returns the name with its namespace in front. `msm.models.registration`,
   `msm.storage_copies`, `msm.services.related_meta_tables` and `msm.services.indices.catalog` must
   compare namespace and name (`MetaTable.relation`).
5. **The tables of `InterpolatedPrices`.** Their key is computed from the source table's name, so it
   changes for every producer. It must be computed from namespace and name, or two providers' `daily_bars`
   would give the same key. Each producer then renames these tables in its own revision.
6. **The account-delete preflight** (`msm.services.accounts.deletion`) reads `namespaces`, now
   `namespace`.
7. **Identities that must not change.** The text `mainsequence.markets` is also the default hash
   namespace of our updaters and part of the migration provider's key. Both keep the old text, or every
   updater would start a new history and the applied revisions would belong to nobody.
8. **The 25 revisions** are rewritten in place, with the same revision ids: every operation names the
   schema, and the text SQL becomes SQLAlchemy.
9. **Instances inherit our description**, followed by `Instance 'main' of TradesTS.`, which tells a
   reader nothing. A producer must write its own description, concept name and labels on its class.
   Concept names are not inherited, and that must stay: two projects cannot use the same one. Column
   texts are copied from our tables, so correcting ours corrects theirs.

In the tests, 75 files contain today's table names.

## Proposed Names For Every Table

Today every name starts with `ms_markets__`, left out here. It goes away for all 66 tables, so `asset`
becomes `mainsequence_markets.asset`, and `keep` means that the rest of the name stays. The rule for the
others is the same words as today, separated, without the `ts` ending. Two names differ, because without `ts` they would be too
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

The namespace keeps its name. A shorter one, such as `ms_markets`, would be a different namespace: to
MetaTables its tables would be new ones, and the access people and deployments have today would have to
be granted again.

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
    __tablename__ = "bond_asset_details"  # mainsequence_markets.bond_asset_details
    __metatable_description__ = (
        "One row per bond. Who issued a bond, its currency, its issue and maturity dates, "
        "and its status."
    )
    __metatable_concept_name__ = "Bond"
    __metatable_labels__ = ["fixed-income", "assets", "reference-data"]
```

The next `metatables migrations upgrade` stores these texts. They need no revision.

## Order Of Work

1. **Release what is on `development` with MetaTables 0.1.102**, and run migration `0041` in each
   Environment before its MetaTables API is upgraded to 0.1.103.
2. **Write the concept names, descriptions and labels**, and correct the column texts, first those of
   the foreign keys. Add a test that every table has a concept name, because nothing warns when one
   is missing. This changes no table, needs no revision and works on 0.1.102. The MetaTables API must
   run 0.1.101 or later in each Environment, or it does not store the concept names.
3. **Port the library to 0.1.103**, as listed in
   [What the code needs](#what-the-code-needs-for-01103). New databases then work. The check: the names
   of every table before and after differ only in `public.ms_markets__` becoming
   `mainsequence_markets.`, and a generated revision is empty.
4. **Move the tables of existing databases** into the schema, with the version table. This waits for
   MetaTables: each table must keep its rows, uid, access and history.
5. **Rename the 55 tables**, if approved, in the same release as the move: one revision with
   `op.rename_table(..., schema="mainsequence_markets")`, and a second one that gives the indexes their
   new names.
6. **Add the three foreign keys**, if approved, in their own revision.
7. **Stop using the identifier.** These places still depend on it:
   - the discovery of Index-value tables, which also reads the cadence from it (`msm.services.indices.catalog`);
   - the check of an Index-value output table (`msm.time_index.indices.storage`), and the formula
     updater's check for a table given twice (`msm.time_index.indices.formula`);
   - the choice of a model by text (`msm.models.registration`, and the same code in `msm_pricing` and `msm_portfolios`);
   - the curve updater's source table (`msm_pricing.time_index.curves`);
   - the market-cap signal's source table (`msm_portfolios.contrib.signals.market_cap`);
   - the identifier an updater takes from its output table (`msm.time_index.utils.output_metadata`).

   The identifiers can go once no project looks a Markets table up by one. Existing tables keep theirs
   in the catalog. The contract names stored with the producers' tables come from the identifier and
   must keep their text.
8. **Update the shipped skills and the documentation.** They still teach `__metatable_identifier__`,
   `__markets_storage_app__` and namespaces such as `com.my_project`, which is now read as
   `com_my_project`. They must tell producers to write a concept name on each of their tables, such as
   `Acme Trade`.

Steps 1 and 2 can start now. Steps 3 to 5 belong in one release, because after step 3 the library no
longer finds the tables of a database that has not been moved.

## What The Move Costs

- **Every project that names a Markets table must change it**: SQL, foreign keys in revisions, and
  lookups. `ms_markets__asset` becomes `mainsequence_markets.asset`. SQL that must also run on SQLite takes
  the name from the model with `AssetTable.sql_name()`.
- **Renaming the 55 tables in the same release adds no second change for them.** Renaming later
  would.
- **The running Markets API fails** from the move until its new version is up.
- **Local SQLite databases must be created again**, unless the move also covers them.
- **Producers have the same work**: their own tables move into their own schemas, and their
  revisions that reference ours must name the new schema.
- **A rename has not been tried on PostgreSQL.** MetaTables' guidance asks for a trial on a test
  database first.

## Decisions Needed

1. **Are the 62 concept names right?** They are business names, so they need the owner's approval.
   Step 2 waits only for this.
2. **Rename the 55 tables, some, or none?** Recommended: all of them, in the same release as the move,
   because every table changes its name then.
3. **Add the three missing foreign keys?** Recommended: yes, after counting the rows that would fail.
