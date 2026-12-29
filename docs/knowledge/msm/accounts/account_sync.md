# Account Sync

Every venue connector captures an account's holdings into ms-markets as one
`AccountHoldingsSet`, and an application that holds accounts asks any
connector for that in the same way. The shared types, in
`msm.api.http`, are `AccountSyncRequest`, `AccountSyncResult` and
`AccountSyncOperation = ObservableOperation[AccountSyncRequest, AccountSyncResult]`
with `action = "account_sync"`.

`ObservableOperation`, the store below and the error bodies are not about markets. They come
from [`mainsequence-command-center`](https://github.com/mainsequence-sdk/command-center-sdk/tree/main/command-center-python),
which `ms-markets` installs:

```python
from mainsequence_command_center import InMemoryOperationStore

from msm.api.http import AccountSyncOperation, AccountSyncRequest, AccountSyncResult
```

## The result

| `AccountSyncResult` field | |
| --- | --- |
| `account_uid` | Required. The synced `Account.uid`; it must match the request's. |
| `holdings_set_uid` | Required. The `AccountHoldingsSet` the sync published, or `null` when it published none. |
| `time_index` | Required. The snapshot's time, normalized to UTC. |
| `holdings_rows` | Required. How many holding rows the snapshot has. |
| `position_set_uid` | Optional. The `PositionSet` the snapshot was allocated against, or `null` when it was allocated against none. |
| `allocation_applied` | Optional, `false` by default. Whether this sync wrote the allocation. It is `false` too when the same allocation was already written. |
| `lines` | Optional list of `AccountVirtualFundAllocationLine`: per owner and asset, the `target`, what was `assigned` and `delta = target - assigned`. |
| `allocation_deferred` | Optional `AccountSyncAllocationDeferred`: why nothing was allocated yet. |
| `extra` | Optional object. Anything one venue adds, such as `unresolved_symbols`. Callers never depend on it. |

A connector that also allocates the snapshot to the account's virtual funds fills the four
allocation fields; one that only captures the holdings leaves them out. An allocation that
has to wait does not fail the sync: the operation is `succeeded`, the holdings are published,
and `allocation_deferred` has:

| `AccountSyncAllocationDeferred` field | |
| --- | --- |
| `code` | The reason. `portfolio_rebalance_pending`: portfolios of the account target wait for their first rebalance. |
| `message` | The reason in words. |
| `portfolios` | The portfolios it waits for, each an `AccountSyncPendingRebalance`: `portfolio_uid`, `first_rebalance_at` in UTC, and `recorded`, whether a portfolio run has recorded that rebalance. |

`AccountSyncResult` ignores fields it does not know, so a connector on a newer release does
not break its callers.

## The convention

- `POST /v1/accounts/{account_uid}/actions/sync` (`ACCOUNT_SYNC_PATH`) takes no
  body. `AccountSyncRequest.account_uid` records which account the operation
  syncs.
- The connector answers `200` with a terminal operation when it finishes the
  sync inside the request.
- It answers `202` with a `queued` operation when it queues the sync;
  `GET /v1/operations/{operation_uid}` (`OPERATION_PATH`) then returns the
  operation until it is terminal.
- A sync that ran and failed is `failed` with its `error`. A `succeeded`
  operation must carry its `AccountSyncResult`.
- A refused request, such as an unknown account or an account that is not the
  caller's, is an HTTP error with an `ApiErrorResponse` body, not an operation.

A connector that queues syncs in one process can keep them in an
`InMemoryOperationStore[AccountSyncRequest, AccountSyncResult]`; the route
returns the stored operation as an `AccountSyncOperation`.
