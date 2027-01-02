"""Under the remote backend a provider attaches only its own tables (ADR 0047).

Its tables keep physical foreign keys to Markets registries, but a Markets table
that is only a foreign-key target is referenced by name, not attached: the
provider holds no grant on ``mainsequence_markets``.
"""

from __future__ import annotations

import uuid
from typing import ClassVar

from sqlalchemy import ForeignKey, MetaData, String, Uuid
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from msm.api.assets import Asset
from msm.api.base import MarketsMetaTableRow
from msm.api.remote import (
    is_markets_owned,
    remote_backend_for,
    use_remote_backend,
    use_runtime_backend,
)
from msm.base import MarketsMetaTableMixin
from msm.models import AssetTable, AssetTypeTable
from msm.models.registration import resolve_markets_meta_table_models


class ProviderBase(DeclarativeBase):
    metadata = MetaData()


class ProviderAssetNotesTable(MarketsMetaTableMixin, ProviderBase):
    __tablename__ = "asset_notes_remote_attach"
    __metatable_namespace__: ClassVar[str] = "my_provider"
    __metatable_description__ = "Provider-owned notes keyed by a Markets asset."

    asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(AssetTable.__table__.c.uid, ondelete="CASCADE"),
        primary_key=True,
    )
    note: Mapped[str] = mapped_column(String(200))


class ProviderAssetNote(MarketsMetaTableRow):
    __table__: ClassVar[type[ProviderAssetNotesTable]] = ProviderAssetNotesTable

    asset_uid: uuid.UUID
    note: str


class _Backend:
    def call(self, resource, operation, arguments):  # pragma: no cover - never called
        raise AssertionError("attachment must not call the API")


def test_runtime_backend_attaches_markets_foreign_key_targets() -> None:
    assert resolve_markets_meta_table_models([ProviderAssetNotesTable]) == [
        AssetTypeTable,
        AssetTable,
        ProviderAssetNotesTable,
    ]


def test_remote_backend_attaches_only_the_providers_own_tables() -> None:
    use_remote_backend(_Backend())
    try:
        assert resolve_markets_meta_table_models([ProviderAssetNotesTable]) == [
            ProviderAssetNotesTable
        ]
        # A Markets table the caller asks for explicitly is still attached.
        assert resolve_markets_meta_table_models([AssetTable, ProviderAssetNotesTable]) == [
            AssetTypeTable,
            AssetTable,
            ProviderAssetNotesTable,
        ]
    finally:
        use_runtime_backend()


def test_remote_backend_serves_only_markets_rows() -> None:
    """A provider's row class keeps the runtime: the Markets API has no resource for it."""

    assert is_markets_owned(Asset) and not is_markets_owned(ProviderAssetNote)
    backend = _Backend()
    use_remote_backend(backend)
    try:
        assert remote_backend_for(Asset) is backend
        assert remote_backend_for(ProviderAssetNote) is None
    finally:
        use_runtime_backend()
