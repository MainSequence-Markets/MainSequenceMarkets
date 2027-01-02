from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    _PROJECT_ROOT = Path(__file__).resolve().parents[3]
    sys.path[:0] = [str(_PROJECT_ROOT / "src"), str(_PROJECT_ROOT)]

from msm.models import markets_sqlalchemy_models  # noqa: E402


def describe_markets_metatable_models() -> list[dict[str, str]]:
    """Return the concept and the table of each Markets model."""

    rows: list[dict[str, str]] = []
    for model in markets_sqlalchemy_models():
        rows.append(
            {
                "model": model.__name__,
                "concept": model.__metatable_concept_name__,
                "table": model.__table__.fullname,
            }
        )
    return rows


def main() -> None:
    for row in describe_markets_metatable_models():
        print(
            "{model}: {table} ({concept})".format(
                **row,
            )
        )


if __name__ == "__main__":
    main()
