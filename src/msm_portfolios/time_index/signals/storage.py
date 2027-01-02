"""Signal time-index-table output contracts."""

from __future__ import annotations

import datetime
from typing import ClassVar

from sqlalchemy import DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from msm.base import MarketsBase, MarketsTimeIndexMetaTableMixin
from msm.models.assets import AssetTable
from msm.settings import ASSET_IDENTIFIER_DIMENSION
from msm.storage_instances import TimeIndexInstance
from msm_portfolios.models.signals import SignalMetadataTable


class SignalWeightsStorage(MarketsTimeIndexMetaTableMixin, MarketsBase):
    """Raw signal weights keyed by signal UID and signaled asset."""

    __tablename__ = "signal_weights"
    __metatable_description__ = (
        "One row per signal, asset and time. The weight an investment signal wants each asset to "
        "have, before any trade. Added when the signal is calculated."
    )
    __metatable_concept_name__ = "Portfolio Signal Weight"
    __metatable_labels__ = ["portfolios", "signals"]
    __metatable_example_queries__ = [
        {
            "name": "Which weights does each portfolio signal want now?",
            "description": "All the weights of each signal's last time.",
            "sql": (
                "SELECT m.signal_description, w.signal_uid, w.time_index, w.asset_identifier, w.signal_weight\n"
                "FROM mainsequence_markets.signal_weights AS w\n"
                "JOIN (\n"
                "  SELECT signal_uid, MAX(time_index) AS time_index\n"
                "  FROM mainsequence_markets.signal_weights\n"
                "  GROUP BY signal_uid\n"
                ") AS latest ON latest.signal_uid = w.signal_uid AND latest.time_index = w.time_index\n"
                "JOIN mainsequence_markets.signal_metadata AS m ON m.signal_uid = w.signal_uid\n"
                "ORDER BY w.signal_uid, w.signal_weight DESC"
            ),
        },
    ]
    # The unique index leads with time, so it cannot find one signal's rows or its
    # last time without walking other signals' rows. This one can (issue 77).
    __table_args__ = (Index(None, "signal_uid", "time_index"),)
    __time_index_name__: ClassVar[str] = "time_index"
    __index_names__: ClassVar[list[str]] = ["time_index", "signal_uid", ASSET_IDENTIFIER_DIMENSION]

    time_index: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        info={
            "label": "Time index",
            "description": "UTC time of the signal.",
        },
    )
    signal_uid: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{SignalMetadataTable.__table__.fullname}.signal_uid",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Signal UID",
            "description": "Signal that gives the weight.",
        },
    )
    asset_identifier: Mapped[str] = mapped_column(
        String(255),
        ForeignKey(
            f"{AssetTable.__table__.fullname}.unique_identifier",
            ondelete="RESTRICT",
        ),
        nullable=False,
        info={
            "label": "Asset identifier",
            "description": "Asset that the signal wants to hold.",
        },
    )
    signal_weight: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        info={
            "label": "Signal weight",
            "description": (
                "Weight the signal wants, as a decimal, before any trade; null when it gives none."
            ),
        },
    )


class SignalWeightsInstance(TimeIndexInstance):
    """The base of an owner's own ``signal_weights`` table (``msm.storage_instances``).

    A computed signal writes it, keyed by ``signal_uid``; Markets' own ``signal_weights``
    is written only by publishing (ADR 0060).
    """

    __abstract__ = True
    __core_storage__ = SignalWeightsStorage


__all__ = ["SignalWeightsInstance", "SignalWeightsStorage"]
