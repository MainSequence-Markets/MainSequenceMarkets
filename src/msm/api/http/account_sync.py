"""Account sync contract shared by every venue connector.

A connector captures an account's holdings into ms-markets as one
``AccountHoldingsSet``. An application that holds accounts asks any connector
for that in the same way:

``POST /v1/accounts/{account_uid}/actions/sync``
    Takes no body. The connector answers with an ``AccountSyncOperation``:

    - ``200`` with a terminal operation (``succeeded`` or ``failed``) when it
      finishes the sync inside the request;
    - ``202`` with a ``queued`` operation when it queues the sync. The caller
      then polls ``GET /v1/operations/{operation_uid}``, which returns the same
      operation until it is terminal.

A sync that ran and failed is a ``failed`` operation carrying its ``error``.
A refused request, such as an unknown account or an account that is not the
caller's, is an HTTP error in the shared error contract (``ApiErrorResponse``),
not an operation.

A connector may also allocate the snapshot to the account's virtual funds in the same
sync. The result then says what was allocated, or why nothing was allocated yet.
"""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, ConfigDict, Field, ValidationInfo, model_validator

from msm.api.accounts import AccountVirtualFundAllocationLine

from ._base import HttpContractModel
from .operations import ObservableOperation

ACCOUNT_SYNC_ACTION = "account_sync"
ACCOUNT_SYNC_PATH = "/v1/accounts/{account_uid}/actions/sync"
OPERATION_PATH = "/v1/operations/{operation_uid}"

_UID_PATTERN = r"^[0-9a-f-]{36}$"


def _as_utc(value: dt.datetime, info: ValidationInfo) -> dt.datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{info.field_name} must be timezone-aware.")
    return value.astimezone(dt.timezone.utc)


_UtcDatetime = Annotated[dt.datetime, AfterValidator(_as_utc)]


class AccountSyncRequest(HttpContractModel):
    """The account one sync operation captures; the endpoint itself takes no body."""

    account_uid: str = Field(
        pattern=_UID_PATTERN,
        description="ms-markets `Account.uid` of the synced account.",
    )


class AccountSyncPendingRebalance(HttpContractModel):
    """A portfolio of the account target that waits for its first rebalance."""

    model_config = ConfigDict(extra="ignore")

    portfolio_uid: str = Field(
        pattern=_UID_PATTERN,
        description="ms-markets `Portfolio.uid` of the portfolio the account target names.",
    )
    first_rebalance_at: _UtcDatetime = Field(
        description=(
            "When its first rebalance is due, in UTC. It can be before the sync, when no "
            "portfolio run has recorded it yet."
        )
    )
    recorded: bool = Field(
        default=False, description="Whether a portfolio run has recorded that first rebalance."
    )


class AccountSyncAllocationDeferred(HttpContractModel):
    """Why a sync that published the holdings allocated nothing yet. It is not an error."""

    model_config = ConfigDict(extra="ignore")

    code: str = Field(
        pattern=r"^[a-z][a-z0-9_]*$",
        description=(
            "The reason. `portfolio_rebalance_pending`: portfolios of the account target wait "
            "for their first rebalance."
        ),
    )
    message: str = Field(pattern=r".*\S.*", description="The reason in words, for a person.")
    portfolios: list[AccountSyncPendingRebalance] = Field(
        default_factory=list, description="The portfolios the allocation waits for."
    )


class AccountSyncResult(HttpContractModel):
    """What a succeeded account sync published, and what it allocated to the account's funds.

    Fields this release does not know are ignored, so a connector on a newer release does
    not break its callers.
    """

    model_config = ConfigDict(extra="ignore")

    account_uid: str = Field(
        pattern=_UID_PATTERN,
        description="ms-markets `Account.uid` of the synced account.",
    )
    holdings_set_uid: str | None = Field(
        pattern=_UID_PATTERN,
        description=(
            "The `AccountHoldingsSet` the sync published, or `null` when it published none."
        ),
    )
    time_index: _UtcDatetime = Field(description="The holdings snapshot's time, in UTC.")
    holdings_rows: int = Field(ge=0, description="How many holding rows the snapshot has.")
    position_set_uid: str | None = Field(
        default=None,
        pattern=_UID_PATTERN,
        description=(
            "The `PositionSet` the snapshot was allocated against: the account target in force. "
            "`null` when the sync allocated against none."
        ),
    )
    allocation_applied: bool = Field(
        default=False,
        description=(
            "True when this sync wrote the allocation. False when the same allocation was "
            "already written, or nothing was allocated."
        ),
    )
    lines: list[AccountVirtualFundAllocationLine] = Field(
        default_factory=list,
        description=(
            "The snapshot's allocation, per owner and asset: the target, what was assigned and "
            "`delta = target - assigned`."
        ),
    )
    allocation_deferred: AccountSyncAllocationDeferred | None = Field(
        default=None,
        description="Why nothing was allocated yet, or `null` when no allocation is waiting.",
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description=(
            "Anything one venue adds, such as `unresolved_symbols`. Callers never depend on it."
        ),
    )


class AccountSyncOperation(ObservableOperation[AccountSyncRequest, AccountSyncResult]):
    """``ObservableOperation`` answered by ``POST /v1/accounts/{account_uid}/actions/sync``."""

    action: Literal["account_sync"] = ACCOUNT_SYNC_ACTION

    @model_validator(mode="after")
    def validate_account_sync_result(self) -> AccountSyncOperation:
        if self.status == "succeeded" and self.result is None:
            raise ValueError("A succeeded account sync must contain its AccountSyncResult.")
        if self.result is not None and self.result.account_uid != self.request.account_uid:
            raise ValueError("An account sync result must describe the requested account.")
        return self


__all__ = [
    "ACCOUNT_SYNC_ACTION",
    "ACCOUNT_SYNC_PATH",
    "OPERATION_PATH",
    "AccountSyncAllocationDeferred",
    "AccountSyncOperation",
    "AccountSyncPendingRebalance",
    "AccountSyncRequest",
    "AccountSyncResult",
]
