from __future__ import annotations

import datetime as dt
import uuid

from sqlalchemy import Date, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from msm.base import (
    MarketsBase,
    MarketsMetaTableMixin,
)

from ..issuers import IssuerTable
from .core import AssetTable


class BondAssetDetailsTable(MarketsMetaTableMixin, MarketsBase):
    """Bond detail row linked to a canonical markets asset."""

    __tablename__ = "bond_asset_details"
    __metatable_description__ = (
        "One row per bond. Who issued a bond, its currency, its issue and maturity dates, and its "
        "status."
    )
    __metatable_concept_name__ = "Bond"
    __metatable_labels__ = ["fixed-income", "assets", "reference-data"]
    __table_args__ = (
        Index(
            None,
            "issuer_uid",
        ),
        Index(
            None,
            "currency_asset_uid",
        ),
        Index(
            None,
            "status",
        ),
        Index(
            None,
            "maturity_date",
        ),
    )

    asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="CASCADE",
        ),
        primary_key=True,
        nullable=False,
        info={
            "label": "Asset UID",
            "description": "Asset that this bond is, as something that can be priced and traded.",
        },
    )
    issuer_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{IssuerTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Issuer UID",
            "description": "Organization that issued the bond.",
        },
    )
    currency_asset_uid: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Currency asset UID",
            "description": "Currency the bond is denominated in.",
        },
    )
    issue_date: Mapped[dt.date] = mapped_column(
        Date,
        nullable=False,
        info={
            "label": "Issue date",
            "description": "Date on which the bond was issued.",
        },
    )
    maturity_date: Mapped[dt.date | None] = mapped_column(
        Date,
        nullable=True,
        info={
            "label": "Maturity date",
            "description": (
                "Date on which the bond is repaid; null when it has no maturity or it is not known."
            ),
        },
    )
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        info={
            "label": "Status",
            "description": (
                "Where the bond is in its life: ACTIVE, MATURED, DEFAULTED, CALLED, REDEEMED or "
                "UNKNOWN."
            ),
        },
    )


__all__ = ["BondAssetDetailsTable"]
