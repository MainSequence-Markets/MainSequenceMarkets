from __future__ import annotations

DEFAULT_MARKETS_NAMESPACE = "mainsequence_markets"
ASSET_IDENTIFIER_DIMENSION = "asset_identifier"
INDEX_IDENTIFIER_DIMENSION = "index_identifier"


def markets_namespace(namespace: str | None = None) -> str:
    """Return ``namespace``, or Markets' own namespace when none is given."""

    if namespace not in (None, ""):
        return str(namespace)
    return DEFAULT_MARKETS_NAMESPACE


__all__ = [
    "ASSET_IDENTIFIER_DIMENSION",
    "DEFAULT_MARKETS_NAMESPACE",
    "INDEX_IDENTIFIER_DIMENSION",
    "markets_namespace",
]
