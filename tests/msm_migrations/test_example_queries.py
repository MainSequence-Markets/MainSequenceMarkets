"""The example queries the Markets tables declare: SQL a reader copies and runs on PostgreSQL."""

from __future__ import annotations

import re
from collections import Counter

from metatables.models.sqlalchemy_contracts import resolve_concept

from msm.base import MARKETS_NAMESPACE
from msm_migrations.registry import metatable_provider_models
from tests.support.instance_tables import DECLARED_TABLES

TABLES = {model.__table__.name for model in metatable_provider_models()}
EXAMPLES = [
    (model.__table__.name, example)
    for model in metatable_provider_models()
    for example in resolve_concept(model)["example_queries"]
]


def test_each_example_reads_its_own_table_and_names_every_table_in_full() -> None:
    for table, example in EXAMPLES:
        sql = example["sql"]
        named = set(re.findall(rf'{MARKETS_NAMESPACE}\."?(\w+)"?', sql))
        assert table in named, example["name"]
        assert named <= TABLES, example["name"]
        # Whatever else follows FROM or JOIN is defined in the query, never a bare table name.
        defined = set(re.findall(r"(\w+) AS \(", sql))
        bare = set(re.findall(r"\b(?:FROM|JOIN)\s+(\w+)(?![\w.])", sql))
        assert bare <= defined | {"LATERAL"}, example["name"]


def test_no_two_examples_have_the_same_name_or_sql() -> None:
    for key in ("name", "sql"):
        counts = Counter(example[key] for _table, example in EXAMPLES)
        assert [text for text, count in counts.items() if count > 1] == []


def test_a_projects_own_table_does_not_take_markets_examples() -> None:
    """Names and SQL are unique across projects, so an instance declares its own."""

    assert [
        key for key, model in DECLARED_TABLES.items() if resolve_concept(model)["example_queries"]
    ] == []


def test_every_example_runs_on_postgresql(postgresql_markets) -> None:
    engine, _context, _operations = postgresql_markets

    with engine.connect() as connection:
        for _table, example in EXAMPLES:
            assert connection.exec_driver_sql(example["sql"]).returns_rows, example["name"]
