from __future__ import annotations

import datetime as dt
import uuid

import pytest

from msm.api.assets import (
    Bond,
    BondStatus,
    BondUpsert,
)
from msm.models import AssetTable, AssetTypeTable, BondAssetDetailsTable, IssuerTable


def test_bond_api_declares_required_table_contract() -> None:
    assert Bond.__required_tables__ == [
        AssetTypeTable,
        AssetTable,
        IssuerTable,
        BondAssetDetailsTable,
    ]


def test_bond_payload_normalizes_status() -> None:
    payload = BondUpsert(
        unique_identifier="example-bond",
        issuer_uid=uuid.uuid4(),
        currency_asset_uid=uuid.uuid4(),
        issue_date=dt.date(2026, 5, 27),
        maturity_date=dt.date(2031, 5, 27),
        status=" active ",
    )

    assert payload.status == BondStatus.ACTIVE.value


def test_bond_payload_rejects_invalid_terms() -> None:
    base_payload = {
        "unique_identifier": "example-bond",
        "issuer_uid": uuid.uuid4(),
        "currency_asset_uid": uuid.uuid4(),
        "issue_date": dt.date(2026, 5, 27),
        "status": "ACTIVE",
    }

    with pytest.raises(ValueError, match="Bond status"):
        BondUpsert(**{**base_payload, "status": "retired"})

    with pytest.raises(ValueError, match="maturity_date"):
        BondUpsert(
            **base_payload,
            maturity_date=dt.date(2026, 5, 26),
        )
