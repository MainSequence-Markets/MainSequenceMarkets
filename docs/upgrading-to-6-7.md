# Upgrading To 6.7

ms-markets 6.7 puts every Markets table in its own database schema, under a name written by hand,
and gives each table a business concept
([ADR 0070](ADR/0070-markets-tables-are-named-by-hand-in-their-own-schema.md)). This page lists what
a project that depends on ms-markets changes, coming from 6.6.

The release is breaking: **an existing database is not upgraded.** Its tables are dropped, created
again and loaded again.

Use 6.7.1 or later. 6.7.0 sends the calls of a project's own row classes to the Markets API when the
project uses the remote backend ([#192](https://github.com/MainSequence-Markets/MainSequenceMarkets/issues/192)).

## Why Nothing Is Moved

6.7 needs MetaTables 0.1.103, where a namespace is a schema of the database. Until then every table
was in `public`, with its application in its name: `public.ms_markets__asset`. MetaTables has no
operation that moves those tables. While a namespace still has a table there, its migration stops
before it changes anything.

This applies to each namespace, so it applies to your project's tables too, also to those without a
foreign key to Markets.

The skill `metatables-concept-names` of MetaTables describes how to keep existing tables and rename
them one by one. Use it here for how to choose names, and leave out its steps about existing tables:
yours are created again, so write the final name at once.

## What Changes In Your Code

### Your tables

| Until 6.6 | From 6.7 |
| --- | --- |
| `__metatable_identifier__`, `__markets_base_identifier__`, `__markets_storage_app__` | Removed. `__metatable_namespace__` and `__tablename__` identify a table |
| `__metatable_namespace__ = "my-project"` or `"com.my_project"` | A schema name: `"my_project"` |
| `__tablename__` built from the identifier, or with the project's name | The concept in full words, without the project's name: `"asset_rating"` |
| No concept name | `__metatable_concept_name__ = "My Project Asset Rating"`, which no other project uses |
| A description of the implementation | `__metatable_description__` that starts with "One row per", and two to six `__metatable_labels__` |
| A column that holds another table's key, without a foreign key | A `ForeignKey`, whose column description says what the relationship means |

```python
class AssetRating(MyProjectMixin, Base):
    __tablename__ = "asset_rating"  # my_project.asset_rating
    __metatable_concept_name__ = "My Project Asset Rating"
    __metatable_description__ = (
        "One row per asset and rating date. The credit rating the project gives an asset."
    )
    __metatable_labels__ = ["assets", "credit"]
```

- **Key to the registry's own column**, `AssetTable.__table__.c.uid`. A key to a column that is itself
  a key, such as `BondAssetDetailsTable.__table__.c.asset_uid`, does not link the two concepts.
- **Add example queries** (`__metatable_example_queries__`) where the columns do not show how to
  answer a common question. Two projects cannot use the same name or the same SQL.

[Models](knowledge/msm/models/index.md) has a complete table.

### Your instances of Markets contracts

An instance, such as a class on `TradesInstance` or `PortfolioEventLedgerInstance`, is
`<contract>__<instance_key>` in your schema: `my_project.trades__main`.

- **It states its own concept name, on the class itself.** Without one, or with one inherited from a
  base, the class statement raises `ValueError`.
- **It inherits no example queries**, from Markets or from a library.
- Its description and labels are the contract's, unless the class or a base of yours states them.
- `interpolated_prices_instance_key` takes `source_table`, the source's namespace and name
  (`"my_project.daily_bars"`), instead of `source_table_name`. Every key changes.

If you maintain a library whose classes other projects turn into their own tables, leave the concept
name and the example queries out of the library's class. Each project writes its own.

### Your migrations

Delete the revisions of your provider and generate one first revision against a new local database.
Every operation in it names your schema, and its keys to Markets name `mainsequence_markets`. Your
provider never migrates a Markets table.

### Names in SQL and lookups

- `public.ms_markets__accountallocationlinests` is `mainsequence_markets.account_allocation_lines`.
  The [list of the 66 tables](planning/implementation_tasks/table_names_and_concepts_plan.md) has each
  old and new name.
- SQL that also runs on local SQLite takes the name from the model: `AssetTable.sql_name()`.
- Text that selects a model is the table's name: `msm.start_engine(models=["asset"])`, not `"Asset"`.
- Find a table by its namespace and table name, not by its identifier.

### Registering types first

An asset's type and an index's type are foreign keys now. Register the `AssetType` before an asset has
it, and the `IndexType` before an index has it. An unknown type is refused, and a type in use cannot be
deleted.

### Other breaking changes of this release

- `Asset.upsert_many`, `CurrencySpot.upsert_many` and `Future.upsert_many` return `upserted` and
  `failed` instead of a list. Read `failed`: a refused item no longer raises.
- `msm.api.http` is removed, and `fastapi` is no longer a dependency.
- `build_markets_registration_requests` no longer takes `protect_from_deletion`.
- `msm.time_index.execution.upgrade` is removed.
- Every updater starts a new update history, because its namespace is part of its identity.

The [changelog](https://github.com/MainSequence-Markets/MainSequenceMarkets/blob/main/CHANGELOG.md)
has the details of each.

## The Order In Each Environment

Do one Environment at a time, development first. Dropping a table deletes its rows for good, so a
person decides it for that Environment, with the list in front of them.

1. **List the tables that will be dropped**, with their row counts: Markets' tables, and every table
   of each project that depends on ms-markets. Decide what is loaded again and from where. Copy what
   has no other source.

   Read the list from the database, not only from the MetaTables catalog. Earlier releases could leave
   interpolated-price tables that the catalog does not know (`ms_markets__interpolatedpricests`,
   `ms_markets__interpolated_prices__<key>`), and some hold rows:

   ```sql
   SELECT c.relname, pg_size_pretty(pg_total_relation_size(c.oid))
   FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
   WHERE n.nspname = 'public' AND c.relkind = 'r' AND c.relname LIKE 'ms\_markets\_\_%'
   ORDER BY 1;
   ```

2. **Drop them**, the projects' tables first: their foreign keys point at Markets'.
    - A table the catalog does not know is dropped in the database, by its administrator, before the
      others. Its foreign key points at Markets' asset table, which cannot be dropped while it exists.
    - MetaTables' `delete_with_cascade` deletes the rest. On TimescaleDB, delete each time-index table
      on its own first: a delete that holds one together with other tables is refused
      ([MetaTables #221](https://github.com/MainSequenceCorp/MetaTables/issues/221)).
3. **Upgrade the MetaTables API** to 0.1.103 or later, if the Environment runs an earlier one.
4. **Deploy the Markets API on 6.7.** Its migration Job creates the Markets tables.
5. **Deploy each project.** Its migration fails while the Markets tables its keys name do not exist,
   so it never goes before step 4.
6. **Load the data again**, in the order of the keys: asset and index types, calendars, assets and
   indices, accounts and portfolios, then the time series.

Upgrade the Markets API and its clients together: an older client cannot read the new answer of
`upsert_many`.

## Check Your Project

- Nothing is left of the old names:

  ```bash
  git grep -nE "ms_markets__|__metatable_identifier__|__markets_base_identifier__|__markets_storage_app__|source_table_name="
  ```

- The first revision has operations on your project's tables only, each with your schema.
- Every table has a concept name, a description, labels, and a label and a description on each column.
- No concept name is one of Markets' or of another project. MetaTables accepts only the first and
  reports the other only in its own log.
- Each example query ran on PostgreSQL.
