from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from msm.api.derivatives import (
    Future,
    FutureKind,
    FutureSettlementMethod,
    FutureSettlementModel,
    FutureUpsert,
)
from msm.models import (
    AssetTable,
    AssetTypeTable,
    FutureAssetDetailsTable,
    IndexTable,
    IndexTypeTable,
)


def test_future_api_declares_required_table_contract() -> None:
    assert Future.__required_tables__ == [
        AssetTypeTable,
        AssetTable,
        IndexTypeTable,
        IndexTable,
        FutureAssetDetailsTable,
    ]


def test_future_payload_normalizes_enum_and_unit_values() -> None:
    payload = FutureUpsert(
        unique_identifier="CME:ESZ6",
        kind="expiring",
        underlying_index_uid=uuid.uuid4(),
        quote_unit=" index_point ",
        settlement_asset=uuid.uuid4(),
        margin_asset=uuid.uuid4(),
        settlement_model="linear",
        settlement_method="cash",
        contract_size=Decimal("50"),
        contract_unit=" index_point ",
        expires_at=dt.datetime(2026, 12, 18, 22, tzinfo=dt.UTC),
    )

    assert payload.kind == FutureKind.EXPIRING.value
    assert payload.quote_unit == "INDEX_POINT"
    assert payload.settlement_model == FutureSettlementModel.LINEAR.value
    assert payload.settlement_method == FutureSettlementMethod.CASH.value
    assert payload.contract_unit == "INDEX_POINT"


def test_future_payload_rejects_invalid_contract_terms() -> None:
    base_payload = {
        "unique_identifier": "CME:ESZ6",
        "underlying_index_uid": uuid.uuid4(),
        "quote_unit": "INDEX_POINT",
        "settlement_asset": uuid.uuid4(),
        "margin_asset": uuid.uuid4(),
        "settlement_model": "LINEAR",
        "settlement_method": "CASH",
        "contract_size": Decimal("50"),
        "contract_unit": "INDEX_POINT",
    }

    with pytest.raises(ValueError, match="PERPETUAL"):
        FutureUpsert(
            **base_payload,
            kind="PERPETUAL",
            expires_at=dt.datetime(2026, 12, 18, 22, tzinfo=dt.UTC),
        )

    with pytest.raises(ValueError, match="EXPIRING"):
        FutureUpsert(
            **base_payload,
            kind="EXPIRING",
        )

    with pytest.raises(ValueError, match="contract_size"):
        FutureUpsert(
            **{**base_payload, "contract_size": Decimal("0")},
            kind="PERPETUAL",
        )
