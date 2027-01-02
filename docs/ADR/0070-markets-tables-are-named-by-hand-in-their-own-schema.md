# 0070. Markets Tables Are Named By Hand In Their Own Schema

## Status

Accepted (2027-01-02) and implemented on `development` for 6.7.0. The owner approved the names, the
concepts and the three keys, and decided to start again from empty tables instead of moving the
existing ones (decision 4). No Environment has been changed.

- It supersedes the naming rules of [ADR 0023](0023-deterministic-alembic-naming.md) and the
  migration history of [ADR 0045](0045-squashed-initial-schema-and-namespaced-packages.md).
- It amends [ADR 0066](0066-a-producer-declares-its-tables-as-classes.md): how a producer's table is
  named, and what its class states.

## Context

Since MetaTables 0.1.103 a namespace is a schema of the database
([MetaTables ADR 0042](https://github.com/MainSequenceCorp/MetaTables/blob/v0.1.103/docs/adr/api/0042-a-namespace-is-a-database-schema.md)),
and a project declares its business concepts in code
([MetaTables ADR 0041](https://github.com/MainSequenceCorp/MetaTables/blob/v0.1.103/docs/adr/api/0041-a-project-declares-its-concepts-in-code.md)).

Markets' 66 tables were in `public`, under names built from an identifier:
`ms_markets__accountallocationlinests`. None had a concept name or labels, and 30 descriptions named
a class or an implementation detail. MetaTables 0.1.103 refuses to migrate a database whose tables
are outside their schema, and has no operation that moves them.

## Decision

1. **A table's identity is its namespace and its name.** Markets' namespace is
   `mainsequence_markets`. Each model writes `__tablename__` by hand, the concept in full words
   without the application: `mainsequence_markets.account_allocation_lines`. There is no
   `__metatable_identifier__`, `__markets_base_identifier__` or `__markets_storage_app__` any more.
2. **Every table says what one row is**, with a concept name, a description that starts with "One
   row per", and two to six labels. Tables share a concept only when they hold the same thing: the
   Index values of each cadence, and the current and past pricing terms of an asset. The 66 tables
   have 62 concepts.
   32 tables also state example queries: questions that their columns do not show how to answer,
   with the SQL that does.
3. **Every relationship is a foreign key, and its description says what it means.** Three were
   missing: `asset.asset_type`, `index.index_type` and `portfolio_metadata.unique_identifier`. A
   type must be registered before an asset or an index has it, and cannot be deleted while one
   does. A portfolio's description is deleted with the portfolio.
4. **The migration history starts again** at `0001_markets_tables`, which creates every table. It
   replaces the 25 earlier revisions and takes over no table of theirs.
5. **A producer's instance is `<contract>__<instance_key>` in the producer's own schema**, such as
   `my_provider.trades__main`. Its class states its own concept name and description, because two
   projects cannot use the same concept. MetaTables reports the second project's only in its own log,
   so an instance that does not state a concept name on the class itself is refused. It takes no
   example queries from a base either. A library whose classes other projects turn into tables gives
   the description and labels, and leaves those two to each project. The key of an
   interpolated-price table comes from its source's namespace and name.

## Consequences

- An existing database cannot be upgraded. Its Markets tables, and the tables of other projects that
  have foreign keys to them, are dropped, created again and loaded again. That is one step per
  Environment, done by a person and confirmed for that Environment.
- Every project that names a Markets table changes it: in its SQL, its revisions and its lookups.
- Text that selects a model is the table's name, `models=["asset"]`, or the class itself.
- MetaTables hashes an updater's namespace into its update identity, so every updater starts a new
  one.
- The upgrade helper of ADR 0064, `msm.time_index.execution.upgrade`, is removed with the revision
  it repeated.

## Checks

`tests/msm_migrations/test_metatable_models.py` checks the rules of decisions 1 to 3 on every table,
because MetaTables warns about none of them. `tests/identity/test_storage_instances.py` checks the
concept name of decision 5. `tests/msm_migrations/test_markets_tables_migration.py`
checks that the revision creates exactly what the models declare, on SQLite and on PostgreSQL.
