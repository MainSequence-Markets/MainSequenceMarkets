# Table Names And Concepts Plan

## Status

Proposed, 2027-01-01. Gap analysis of the 66 ms-markets tables against MetaTables 0.1.101,
whose [ADR 0041](https://github.com/MainSequenceCorp/MetaTables/blob/v0.1.101/docs/adr/api/0041-a-project-declares-its-concepts-in-code.md)
lets a project declare its business concepts in code. The library now requires that
release. No table, name or description has changed yet.

## What MetaTables Asks For

A table has two names, both written by hand, and the identifier goes away:

| Attribute | What it says | Example |
| --- | --- | --- |
| `__tablename__` | Where the data is: `application__concept`, in full words | `ms_markets__asset_category` |
| `__metatable_concept_name__` | What the data is about, as people say it | `Asset Category` |
| `__metatable_description__` | What one row is, then the subject, the source and the timing | see [Descriptions](#descriptions) |
| `__metatable_labels__` | Two to six labels to find it by | `assets`, `reference-data` |
| `__metatable_example_queries__` | Optional questions with the SQL that answers them | |

At each deployment, where Auto Ontology runs beside the MetaTables API, MetaTables builds the
concepts from this code. Tables with the same concept name form one concept. Foreign keys
become the links between concepts, and a link needs a concept on both sides. A producer's
prices can therefore link to an asset only once Markets' own `Asset` table has a concept name.

## The Gap

| Area | Today | Needed |
| --- | --- | --- |
| Table names | All 66 are built from the identifier | Written by hand |
| Table name form | 55 run words together or end in `ts`: `accountallocationlinests` | Full words: `account_allocation_lines` |
| Concept names | None | On the 60 tables people ask about |
| Labels | None | Two to six on each table |
| Table descriptions | None says first what one row is. 30 name a class or an implementation detail, 11 another table | Rewritten for people who do not know the code |
| Column labels and descriptions | All 537 columns have both | About 120 descriptions name a class or an implementation detail. About 165 nullable columns do not say what null means. Labels use capitals on every word, and the rule is `Clean price` |
| Example queries | None | A few, where the columns do not show how to ask |
| Cadence | 6 of the 25 time-index tables declare one | Nothing: the rows of the other 19 have no fixed interval |
| Foreign keys | 102 columns. They give 57 links between the proposed concepts | Nothing |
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
   tells a reader nothing. A producer must write its own description, concept name and labels.
   Concept names are not inherited, and that must stay: two projects cannot use the same one.

## Proposed Names For Every Table

Every name starts with `ms_markets__`, left out here. The rule is the same words as today,
separated, without the `ts` ending. Two names differ, because without `ts` they would be too
close to another table: `ordersts` becomes `order_state`, next to `order`, and `portfoliosts`
becomes `portfolio_values`, next to `portfolio`.

The 39 concept names follow these choices:

- **No bare `Account`, `Order`, `Asset`, `Index` or `Calendar`.** Other applications have
  their own, and only the first project to use a name gets it.
- **Tables about the same thing share a concept.** `asset` holds only the identity, while the
  name and ticker are in `asset_snapshots`, so both are `Financial Asset`.
- **Link tables join the concept they describe**, so that its links exist:
  `asset_category_membership` links `Asset Category` to `Financial Asset`.
- **Six technical tables get none**: two lists of allowed types, the Index values' base table, which
  no producer writes to, the availability check and two internal tables of the portfolio run.

### Assets

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `asset` | keep | Financial Asset | `assets`, `reference-data` |
| `assetsnapshotsts` | `asset_snapshots` | Financial Asset | `assets`, `reference-data` |
| `openfigiassetdetails` | `openfigi_asset_details` | Financial Asset | `assets`, `reference-data`, `openfigi` |
| `bondassetdetails` | `bond_asset_details` | Bond | `fixed-income`, `assets`, `reference-data` |
| `currencyspotassetdetails` | `currency_spot_asset_details` | Currency Pair | `fx`, `assets`, `reference-data` |
| `futureassetdetails` | `future_asset_details` | Futures Contract | `derivatives`, `assets`, `reference-data` |
| `issuer` | keep | Securities Issuer | `fixed-income`, `reference-data` |
| `assetcategory` | `asset_category` | Asset Category | `assets`, `reference-data` |
| `assetcategorymembership` | `asset_category_membership` | Asset Category | `assets`, `reference-data` |
| `assettype` | `asset_type` | (none) | `assets`, `reference-data` |
| `externalpricests` | `external_prices` | Daily Asset Price | `prices`, `market-data` |

### Calendars

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `calendar` | keep | Trading Calendar | `calendars`, `reference-data` |
| `calendarsessionrule` | `calendar_session_rule` | Trading Calendar | `calendars`, `reference-data` |
| `calendarexception` | `calendar_exception` | Trading Calendar | `calendars`, `reference-data` |
| `assetcalendar` | `asset_calendar` | Trading Calendar | `calendars`, `assets`, `reference-data` |

### Indices

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `index` | keep | Market Index | `indices`, `reference-data` |
| `index_values__t_1m` | keep | Index Value | `indices`, `market-data` |
| `index_values__t_1h` | keep | Index Value | `indices`, `market-data` |
| `index_values__t_1d` | keep | Index Value | `indices`, `market-data` |
| `indexvaluests` | `index_values` | (none) | `indices`, `market-data` |
| `indexfixingsts` | `index_fixings` | Interest Rate Fixing | `fixed-income`, `interest-rates`, `market-data` |
| `indexformuladefinition` | `index_formula_definition` | Index Formula | `indices`, `formulas` |
| `indexformulainput` | `index_formula_input` | Index Formula | `indices`, `formulas` |
| `indexdatasetavailability` | `index_dataset_availability` | (none) | `indices`, `data-quality` |
| `indextype` | `index_type` | (none) | `indices`, `reference-data` |

### Accounts and virtual funds

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `account` | keep | Investment Account | `accounts`, `reference-data` |
| `accountgroup` | `account_group` | Account Group | `accounts`, `reference-data` |
| `accountholdingsset` | `account_holdings_set` | Account Holding | `accounts`, `positions` |
| `accountholdingsts` | `account_holdings` | Account Holding | `accounts`, `positions` |
| `accountallocationmodel` | `account_allocation_model` | Account Allocation Model | `accounts`, `allocation` |
| `accounttargetallocation` | `account_target_allocation` | Account Target Position | `accounts`, `allocation`, `positions` |
| `positionset` | `position_set` | Account Target Position | `accounts`, `allocation`, `positions` |
| `targetpositionsts` | `target_positions` | Account Target Position | `accounts`, `allocation`, `positions` |
| `accountallocationlinests` | `account_allocation_lines` | Account Allocation | `accounts`, `allocation`, `positions` |
| `virtualfund` | `virtual_fund` | Virtual Fund | `accounts`, `portfolios`, `reference-data` |
| `virtualfundholdingsset` | `virtual_fund_holdings_set` | Virtual Fund Holding | `accounts`, `portfolios`, `positions` |
| `virtualfundholdingsts` | `virtual_fund_holdings` | Virtual Fund Holding | `accounts`, `portfolios`, `positions` |

### Execution

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `order` | keep | Trading Order | `execution`, `transactions` |
| `ordersts` | `order_state` | Trading Order | `execution`, `transactions` |
| `ordereventsts` | `order_events` | Trading Order | `execution`, `transactions` |
| `ordermanager` | `order_manager` | Order Batch | `execution`, `transactions` |
| `tradests` | `trades` | Trade | `execution`, `transactions` |

### Portfolios

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `portfolio` | keep | Portfolio | `portfolios`, `reference-data` |
| `portfoliometadata` | `portfolio_metadata` | Portfolio | `portfolios`, `reference-data` |
| `portfoliogroup` | `portfolio_group` | Portfolio Group | `portfolios`, `reference-data` |
| `portfoliogroupmembership` | `portfolio_group_membership` | Portfolio Group | `portfolios`, `reference-data` |
| `portfoliosts` | `portfolio_values` | Portfolio Value | `portfolios`, `performance` |
| `portfolioanalyticsts` | `portfolio_analytics` | Portfolio Performance | `portfolios`, `performance` |
| `portfolioweightsts` | `portfolio_weights` | Portfolio Weight | `portfolios`, `positions` |
| `portfoliostatets` | `portfolio_state` | Portfolio Balance | `portfolios`, `positions`, `accounting` |
| `portfolioeventledgerts` | `portfolio_event_ledger` | Portfolio Ledger Entry | `portfolios`, `accounting`, `transactions` |
| `portfoliocashflowsts` | `portfolio_cash_flows` | Portfolio Cash Flow | `portfolios`, `accounting`, `transactions` |
| `signalmetadata` | `signal_metadata` | Portfolio Signal | `portfolios`, `signals` |
| `signalweightsts` | `signal_weights` | Portfolio Signal Weight | `portfolios`, `signals` |
| `rebalancestrategymetadata` | `rebalance_strategy_metadata` | Rebalance Strategy | `portfolios`, `execution` |
| `portfoliorebalancestatets` | `portfolio_rebalance_state` | (none) | `portfolios`, `execution` |
| `portfoliocalendareventsts` | `portfolio_calendar_events` | (none) | `portfolios`, `calendars` |

### Pricing

| Today | Proposed table name | Concept name | Labels |
| --- | --- | --- | --- |
| `curve` | keep | Pricing Curve | `fixed-income`, `curves`, `reference-data` |
| `curvebuildingdetails` | `curve_building_details` | Pricing Curve | `fixed-income`, `curves`, `reference-data` |
| `discountcurvests` | `discount_curves` | Discount Curve | `fixed-income`, `curves`, `market-data` |
| `indexconventiondetails` | `index_convention_details` | Index Convention | `fixed-income`, `interest-rates`, `reference-data` |
| `assetpricingdetailsts` | `asset_pricing_details` | Asset Pricing Terms | `fixed-income`, `pricing` |
| `assetcurrentpricingdetails` | `asset_current_pricing_details` | Asset Pricing Terms | `fixed-income`, `pricing` |
| `pricingmarketdataset` | `pricing_market_data_set` | Pricing Market Data Set | `pricing`, `market-data` |
| `pricingmarketdatasetbinding` | `pricing_market_data_set_binding` | Pricing Market Data Set | `pricing`, `market-data` |
| `pricingmarketdatasetcurvebinding` | `pricing_market_data_set_curve_binding` | Pricing Market Data Set | `pricing`, `market-data`, `curves` |

## Descriptions

One to three sentences, at most 500 characters: what one row is, the subject in plain words,
the source, and when rows arrive. No class names, no other table's name, no `keyed by`.

| Table | Today | Proposed |
| --- | --- | --- |
| `account_holdings` | Timestamped account holdings storage keyed by (time_index, account_uid, asset_identifier). Each row is one asset position in an account holdings set. ... | One row per account, asset and time. The positions an investment account holds: the quantity of each stock, bond, currency or other asset, and whether it is long or short. |
| `bond_asset_details` | One-to-one bond detail table keyed by AssetTable.uid. Stores issuer, currency, coupon, maturity, status, and bond identifiers for assets whose AssetType is bond. | One row per bond. The terms of a bond: its issuer, currency, coupon, maturity date, status and identifiers. |
| `index_fixings` | Timestamped interest-rate index fixing storage keyed by (time_index, index_identifier). ... | One row per interest rate index and fixing date. The observed fixings of reference interest rates, used to value floating-rate bonds and swaps. |

With the concept name and labels, a model then reads:

```python
class BondAssetDetailsTable(MarketsMetaTableMixin, MarketsBase):
    __tablename__ = "ms_markets__bond_asset_details"
    __metatable_description__ = (
        "One row per bond. The terms of a bond: its issuer, currency, coupon, maturity date, "
        "status and identifiers."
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
4. **Write the concepts, descriptions and labels**, and correct the column texts. The MetaTables
   API must run 0.1.101 or later in each Environment, or it does not store the concept names.
5. **Update the shipped skills**, which still teach `__metatable_identifier__`, and tell
   producers to declare their own concept names, such as `Acme Trade`.
6. **Remove the identifiers**, once no project looks a Markets table up by one. Existing tables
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
2. **Are the 39 concept names right?** They are business names, so they need the owner's approval.
