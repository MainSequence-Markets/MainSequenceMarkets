from __future__ import annotations

import datetime as dt
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import (
    DateTime,
    Float,
    Integer,
    SmallInteger,
    String,
    Uuid,
    bindparam,
    cast,
    delete,
    false,
    func,
    insert,
    literal,
    null,
    or_,
    select,
    union_all,
    update,
)
from sqlalchemy import and_
from sqlalchemy.orm import aliased

from metatables import MetaTableCompiledSQLDialect, MetaTableCompiledSQLOperation
from metatables.compiled_sql.v1 import GuardedStatement
from msm.time_index.accounts.constants import TARGET_TYPE_PORTFOLIO
from msm.time_index.accounts.storage import AccountHoldingsStorage, TargetPositionsStorage
from msm.time_index.assets.storage import AssetSnapshotsStorage
from msm.models import (
    AccountHoldingsSetTable,
    AccountAllocationModelTable,
    AccountTable,
    AccountTargetAllocationTable,
    AssetTable,
    PortfolioTable,
    PositionSetTable,
    VirtualFundTable,
)

from .base import (
    MarketsCompiledWrite,
    MarketsRepositoryContext,
    compile_markets_statement,
    compile_markets_statements,
    execute_markets_operation,
    execute_markets_write,
    resolve_markets_sql_target,
    with_max_rows,
)
from .asset_registration import dialect_insert
from .complete_reads import answering_a_write, page_context, whole_page
from .write_inputs import input_rows as write_input_rows
from .crud import (
    build_create_model_operation,
    build_get_model_by_uid_operation,
    build_search_model_operation,
)

# Labels of the guards that refuse a snapshot write; a refused write changes nothing.
LIVE_PORTFOLIOS_GUARD = "live_portfolios"
POSITION_SET_GUARD = "position_set"
HOLDINGS_SET_GUARD = "holdings_set"


def build_create_account_operation(
    context: MarketsRepositoryContext,
    *,
    unique_identifier: str,
    account_name: str,
    is_paper: bool = True,
    account_is_active: bool = False,
    account_group_uid: uuid.UUID | str | None = None,
    holdings_storage_table_uid: uuid.UUID | str | None = None,
    metadata_json: MappingOrDict | None = None,
) -> MetaTableCompiledSQLOperation:
    statement = (
        insert(AccountTable)
        .values(
            unique_identifier=unique_identifier,
            account_name=account_name,
            is_paper=is_paper,
            account_is_active=account_is_active,
            account_group_uid=account_group_uid,
            holdings_storage_table_uid=holdings_storage_table_uid,
            metadata_json=metadata_json,
        )
        .returning(AccountTable)
    )
    return compile_markets_statement(
        statement,
        context=context,
        operation="insert",
    )


def create_account(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_create_account_operation(context, **kwargs),
        context=context,
    )


def build_get_account_by_unique_identifier_operation(
    context: MarketsRepositoryContext,
    *,
    unique_identifier: str,
) -> MetaTableCompiledSQLOperation:
    statement = (
        select(AccountTable).where(AccountTable.unique_identifier == unique_identifier).limit(1)
    )
    return compile_markets_statement(
        statement,
        context=context,
        operation="select",
    )


def get_account_by_unique_identifier(
    context: MarketsRepositoryContext,
    *,
    unique_identifier: str,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_get_account_by_unique_identifier_operation(
            context,
            unique_identifier=unique_identifier,
        ),
        context=context,
    )


def build_get_account_by_uid_operation(
    context: MarketsRepositoryContext,
    *,
    uid: uuid.UUID | str,
) -> MetaTableCompiledSQLOperation:
    return build_get_model_by_uid_operation(context, model=AccountTable, uid=uid)


def get_account_by_uid(
    context: MarketsRepositoryContext,
    *,
    uid: uuid.UUID | str,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_get_account_by_uid_operation(context, uid=uid),
        context=context,
    )


def build_search_accounts_operation(
    context: MarketsRepositoryContext,
    *,
    unique_identifier_contains: str | None = None,
    account_name_contains: str | None = None,
    account_is_active: bool | None = None,
    account_group_uid: uuid.UUID | str | None = None,
    limit: int = 500,
) -> MetaTableCompiledSQLOperation:
    statement = select(AccountTable).limit(limit)
    if unique_identifier_contains not in (None, ""):
        statement = statement.where(
            AccountTable.unique_identifier.contains(str(unique_identifier_contains))
        )
    if account_name_contains not in (None, ""):
        statement = statement.where(AccountTable.account_name.contains(str(account_name_contains)))
    if account_is_active is not None:
        statement = statement.where(AccountTable.account_is_active.is_(bool(account_is_active)))
    if account_group_uid is not None:
        statement = statement.where(AccountTable.account_group_uid == account_group_uid)
    return compile_markets_statement(
        statement,
        context=context,
        operation="select",
    )


def search_accounts(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_search_accounts_operation(context, **kwargs),
        context=context,
    )


def build_update_account_operation(
    context: MarketsRepositoryContext,
    *,
    uid: uuid.UUID | str,
    account_name: str | None = None,
    is_paper: bool | None = None,
    account_is_active: bool | None = None,
    account_group_uid: uuid.UUID | str | None = None,
    holdings_storage_table_uid: uuid.UUID | str | None = None,
    metadata_json: MappingOrDict | None = None,
) -> MetaTableCompiledSQLOperation:
    values = {
        key: value
        for key, value in {
            "account_name": account_name,
            "is_paper": is_paper,
            "account_is_active": account_is_active,
            "account_group_uid": account_group_uid,
            "holdings_storage_table_uid": holdings_storage_table_uid,
            "metadata_json": metadata_json,
        }.items()
        if value is not None
    }
    statement = (
        update(AccountTable).where(AccountTable.uid == uid).values(**values).returning(AccountTable)
    )
    return compile_markets_statement(
        statement,
        context=context,
        operation="update",
    )


def update_account(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_update_account_operation(context, **kwargs),
        context=context,
    )


def build_create_account_target_allocation_operation(
    context: MarketsRepositoryContext,
    *,
    unique_identifier: str,
    account_uid: uuid.UUID | str,
    account_allocation_model_uid: uuid.UUID | str,
    display_name: str | None = None,
    is_active: bool = True,
    source: str | None = None,
    metadata_json: MappingOrDict | None = None,
) -> MetaTableCompiledSQLOperation:
    return build_create_model_operation(
        context,
        model=AccountTargetAllocationTable,
        values={
            "unique_identifier": unique_identifier,
            "account_uid": account_uid,
            "account_allocation_model_uid": account_allocation_model_uid,
            "display_name": display_name,
            "is_active": is_active,
            "source": source,
            "metadata_json": metadata_json,
        },
    )


def create_account_target_allocation(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_create_account_target_allocation_operation(context, **kwargs),
        context=context,
    )


def build_search_account_target_allocations_operation(
    context: MarketsRepositoryContext,
    *,
    unique_identifier: str | None = None,
    account_uid: uuid.UUID | str | None = None,
    account_allocation_model_uid: uuid.UUID | str | None = None,
    is_active: bool | None = None,
    limit: int = 500,
) -> MetaTableCompiledSQLOperation:
    filters: dict[str, Any] = {}
    for key, value in {
        "unique_identifier": unique_identifier,
        "account_uid": account_uid,
        "account_allocation_model_uid": account_allocation_model_uid,
        "is_active": is_active,
    }.items():
        if value is not None and value != "":
            filters[key] = value
    return build_search_model_operation(
        context,
        model=AccountTargetAllocationTable,
        filters=filters,
        limit=limit,
    )


def search_account_target_allocations(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_search_account_target_allocations_operation(context, **kwargs),
        context=context,
    )


def build_search_account_target_allocation_candidates_operation(
    context: MarketsRepositoryContext,
    *,
    search: str = "",
    target_type: str = "all",
    limit: int = 25,
    offset: int = 0,
    include_retired: bool = False,
) -> MetaTableCompiledSQLOperation:
    normalized_target_type = target_type.lower()
    if normalized_target_type not in {"all", "asset", "portfolio"}:
        raise ValueError("target_type must be one of: all, asset, portfolio.")
    if limit < 1:
        raise ValueError("limit must be greater than or equal to 1.")
    if offset < 0:
        raise ValueError("offset must be greater than or equal to 0.")

    branches = []
    if normalized_target_type in {"all", "asset"}:
        branches.append(_account_target_asset_candidate_select(search=search))
    if normalized_target_type in {"all", "portfolio"}:
        branches.append(
            _account_target_portfolio_candidate_select(
                search=search,
                include_retired=include_retired,
            )
        )

    if len(branches) == 1:
        candidates = branches[0].cte("account_target_allocation_candidates")
    else:
        candidates = union_all(*branches).cte("account_target_allocation_candidates")

    candidate_columns = [
        candidates.c.target_type,
        candidates.c.target_uid,
        candidates.c.asset_uid,
        candidates.c.portfolio_uid,
        candidates.c.identifier,
        candidates.c.display_label,
        candidates.c.secondary_label,
        candidates.c.snapshot_name,
        candidates.c.snapshot_ticker,
        candidates.c.asset_type,
        candidates.c.published_index_uid,
    ]
    paged_candidates = (
        select(*candidate_columns)
        .select_from(candidates)
        .order_by(
            candidates.c.target_type,
            candidates.c.display_label,
            candidates.c.identifier,
            candidates.c.target_uid,
        )
        .limit(limit)
        .offset(offset)
        .cte("paged_account_target_allocation_candidates")
    )
    count_branch = select(
        literal("__count__").label("row_kind"),
        cast(null(), String).label("target_type"),
        cast(null(), String).label("target_uid"),
        cast(null(), String).label("asset_uid"),
        cast(null(), String).label("portfolio_uid"),
        cast(null(), String).label("identifier"),
        cast(null(), String).label("display_label"),
        cast(null(), String).label("secondary_label"),
        cast(null(), String).label("snapshot_name"),
        cast(null(), String).label("snapshot_ticker"),
        cast(null(), String).label("asset_type"),
        cast(null(), String).label("published_index_uid"),
        func.count().label("total_count"),
    ).select_from(candidates)
    data_branch = select(
        literal("data").label("row_kind"),
        paged_candidates.c.target_type,
        paged_candidates.c.target_uid,
        paged_candidates.c.asset_uid,
        paged_candidates.c.portfolio_uid,
        paged_candidates.c.identifier,
        paged_candidates.c.display_label,
        paged_candidates.c.secondary_label,
        paged_candidates.c.snapshot_name,
        paged_candidates.c.snapshot_ticker,
        paged_candidates.c.asset_type,
        paged_candidates.c.published_index_uid,
        cast(null(), Integer).label("total_count"),
    ).select_from(paged_candidates)
    statement = union_all(count_branch, data_branch)
    return compile_markets_statement(
        statement,
        context=context,
        operation="select",
    )


def search_account_target_allocation_candidates(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_search_account_target_allocation_candidates_operation(context, **kwargs),
        context=context,
    )


def _account_target_asset_candidate_select(*, search: str):
    latest_snapshots = _latest_asset_snapshots_subquery()
    statement = select(
        literal("asset").label("target_type"),
        cast(AssetTable.uid, String).label("target_uid"),
        cast(AssetTable.uid, String).label("asset_uid"),
        cast(null(), String).label("portfolio_uid"),
        AssetTable.unique_identifier.label("identifier"),
        func.coalesce(
            latest_snapshots.c.snapshot_name,
            AssetTable.unique_identifier,
        ).label("display_label"),
        latest_snapshots.c.snapshot_ticker.label("secondary_label"),
        latest_snapshots.c.snapshot_name.label("snapshot_name"),
        latest_snapshots.c.snapshot_ticker.label("snapshot_ticker"),
        AssetTable.asset_type.label("asset_type"),
        cast(null(), String).label("published_index_uid"),
    ).select_from(
        AssetTable.__table__.outerjoin(
            latest_snapshots,
            latest_snapshots.c.asset_identifier == AssetTable.unique_identifier,
        )
    )
    normalized_search = search.strip().lower()
    if normalized_search:
        needle = f"%{normalized_search}%"
        statement = statement.where(
            or_(
                func.lower(cast(AssetTable.uid, String)).like(needle),
                func.lower(AssetTable.unique_identifier).like(needle),
                func.lower(cast(AssetTable.asset_type, String)).like(needle),
                func.lower(cast(latest_snapshots.c.snapshot_name, String)).like(needle),
                func.lower(cast(latest_snapshots.c.snapshot_ticker, String)).like(needle),
            )
        )
    return statement


def _account_target_portfolio_candidate_select(*, search: str, include_retired: bool = False):
    statement = select(
        literal("portfolio").label("target_type"),
        cast(PortfolioTable.uid, String).label("target_uid"),
        cast(null(), String).label("asset_uid"),
        cast(PortfolioTable.uid, String).label("portfolio_uid"),
        PortfolioTable.unique_identifier.label("identifier"),
        PortfolioTable.unique_identifier.label("display_label"),
        cast(null(), String).label("secondary_label"),
        cast(null(), String).label("snapshot_name"),
        cast(null(), String).label("snapshot_ticker"),
        cast(null(), String).label("asset_type"),
        cast(PortfolioTable.published_index_uid, String).label("published_index_uid"),
    )
    if not include_retired:
        statement = statement.where(PortfolioTable.retired_at.is_(None))
    normalized_search = search.strip().lower()
    if normalized_search:
        needle = f"%{normalized_search}%"
        statement = statement.where(
            or_(
                func.lower(cast(PortfolioTable.uid, String)).like(needle),
                func.lower(PortfolioTable.unique_identifier).like(needle),
                func.lower(cast(PortfolioTable.published_index_uid, String)).like(needle),
            )
        )
    return statement


def _latest_asset_snapshots_subquery():
    ranked = (
        select(
            AssetSnapshotsStorage.asset_identifier.label("asset_identifier"),
            AssetSnapshotsStorage.name.label("snapshot_name"),
            AssetSnapshotsStorage.ticker.label("snapshot_ticker"),
            func.row_number()
            .over(
                partition_by=AssetSnapshotsStorage.asset_identifier,
                order_by=AssetSnapshotsStorage.time_index.desc(),
            )
            .label("snapshot_rank"),
        )
        .select_from(AssetSnapshotsStorage)
        .subquery("ranked_asset_snapshots")
    )
    return (
        select(
            ranked.c.asset_identifier,
            ranked.c.snapshot_name,
            ranked.c.snapshot_ticker,
        )
        .where(ranked.c.snapshot_rank == 1)
        .subquery("latest_asset_snapshots")
    )


def build_create_position_set_operation(
    context: MarketsRepositoryContext,
    *,
    account_target_allocation_uid: uuid.UUID | str,
    position_set_time: dt.datetime | str,
    source: str | None = None,
    metadata_json: MappingOrDict | None = None,
) -> MetaTableCompiledSQLOperation:
    return build_create_model_operation(
        context,
        model=PositionSetTable,
        values={
            "account_target_allocation_uid": account_target_allocation_uid,
            "position_set_time": _utc_timestamp(
                position_set_time,
                field_name="position_set_time",
            ),
            "source": source,
            "metadata_json": metadata_json,
        },
    )


def create_position_set(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_create_position_set_operation(context, **kwargs),
        context=context,
    )


def build_search_position_sets_operation(
    context: MarketsRepositoryContext,
    *,
    account_target_allocation_uid: uuid.UUID | str | None = None,
    position_set_time: dt.datetime | str | None = None,
    limit: int = 500,
) -> MetaTableCompiledSQLOperation:
    filters: dict[str, Any] = {}
    for key, value in {
        "account_target_allocation_uid": account_target_allocation_uid,
        "position_set_time": (
            _utc_timestamp(position_set_time, field_name="position_set_time")
            if position_set_time is not None
            else None
        ),
    }.items():
        if value is not None and value != "":
            filters[key] = value
    return build_search_model_operation(
        context,
        model=PositionSetTable,
        filters=filters,
        limit=limit,
    )


def search_position_sets(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_search_position_sets_operation(context, **kwargs),
        context=context,
    )


def current_portfolio_target_rows_select(*, portfolio_uid: Any):
    """Select the target rows that name a portfolio in each account's current target.

    An account's current target is the latest ``PositionSet`` across its active
    ``AccountTargetAllocation`` rows, ties broken by the higher ``PositionSet`` uid,
    which is what ``GET /api/v1/account/{account_uid}/target-positions/`` reads.
    An account that named the portfolio only in an earlier snapshot, or whose
    target was cleared, has no row. The scan starts from the ``portfolio_uid``
    index of ``TargetPositionsStorage``.

    ``portfolio_uid`` is a value or a SQL expression. Each result row carries
    ``account_uid``, ``account_target_allocation_uid``, ``position_set_uid``,
    ``target_positions_date`` and the row's exposure columns.
    """

    later_position_set = aliased(PositionSetTable, name="later_position_set")
    later_allocation = aliased(AccountTargetAllocationTable, name="later_allocation")
    later_snapshot = (
        select(later_position_set.uid)
        .join(
            later_allocation,
            later_position_set.account_target_allocation_uid == later_allocation.uid,
        )
        .where(later_allocation.account_uid == AccountTargetAllocationTable.account_uid)
        .where(later_allocation.is_active.is_(True))
        .where(
            or_(
                later_position_set.position_set_time > PositionSetTable.position_set_time,
                and_(
                    later_position_set.position_set_time == PositionSetTable.position_set_time,
                    later_position_set.uid > PositionSetTable.uid,
                ),
            )
        )
    )
    return (
        select(
            AccountTargetAllocationTable.account_uid.label("account_uid"),
            AccountTargetAllocationTable.uid.label("account_target_allocation_uid"),
            PositionSetTable.uid.label("position_set_uid"),
            PositionSetTable.position_set_time.label("target_positions_date"),
            TargetPositionsStorage.weight_notional_exposure.label("weight_notional_exposure"),
        )
        .select_from(TargetPositionsStorage)
        .join(PositionSetTable, PositionSetTable.uid == TargetPositionsStorage.position_set_uid)
        .join(
            AccountTargetAllocationTable,
            AccountTargetAllocationTable.uid == PositionSetTable.account_target_allocation_uid,
        )
        .where(TargetPositionsStorage.target_type == TARGET_TYPE_PORTFOLIO)
        .where(TargetPositionsStorage.portfolio_uid == portfolio_uid)
        .where(TargetPositionsStorage.time_index == PositionSetTable.position_set_time)
        .where(AccountTargetAllocationTable.is_active.is_(True))
        .where(~later_snapshot.exists())
    )


def _portfolio_uid_param(portfolio_uid: uuid.UUID | str):
    return bindparam(
        "portfolio_uid",
        value=uuid.UUID(str(portfolio_uid)),
        type_=Uuid(as_uuid=True),
    )


def build_search_portfolio_account_targets_operation(
    context: MarketsRepositoryContext,
    *,
    portfolio_uid: uuid.UUID | str,
    limit: int = 100,
    offset: int = 0,
) -> MetaTableCompiledSQLOperation:
    """Page the accounts whose current target names a portfolio, ordered by account uid."""

    current = current_portfolio_target_rows_select(
        portfolio_uid=_portfolio_uid_param(portfolio_uid)
    ).subquery("current_portfolio_targets")
    statement = (
        select(current)
        .order_by(current.c.account_uid, current.c.position_set_uid)
        .limit(limit)
        .offset(offset)
    )
    return compile_markets_statement(statement, context=context, operation="select")


def build_count_portfolio_account_targets_operation(
    context: MarketsRepositoryContext,
    *,
    portfolio_uid: uuid.UUID | str,
) -> MetaTableCompiledSQLOperation:
    """Count the accounts whose current target names a portfolio."""

    current = current_portfolio_target_rows_select(
        portfolio_uid=_portfolio_uid_param(portfolio_uid)
    ).subquery("current_portfolio_targets")
    statement = select(func.count().label("count")).select_from(current)
    return compile_markets_statement(statement, context=context, operation="select")


def build_read_portfolios_current_targets_operation(
    context: MarketsRepositoryContext,
    *,
    portfolio_uids: Sequence[uuid.UUID | str],
) -> MetaTableCompiledSQLOperation:
    """Each of ``portfolio_uids``' rows, with ``current_target_count``: the accounts whose
    current target names it, counted as `build_count_portfolio_account_targets_operation`
    counts them for one portfolio. A portfolio that does not exist has no row."""

    count = (
        current_portfolio_target_rows_select(portfolio_uid=PortfolioTable.uid)
        .with_only_columns(func.count())
        .scalar_subquery()
    )
    statement = select(PortfolioTable, count.label("current_target_count")).where(
        PortfolioTable.uid.in_([uuid.UUID(str(uid)) for uid in portfolio_uids])
    )
    return compile_markets_statement(
        statement,
        context=with_max_rows(context, max(len(portfolio_uids), 1)),
        operation="select",
    )


def read_portfolios_current_targets(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_read_portfolios_current_targets_operation(context, **kwargs),
        context=context,
    )


def search_portfolio_account_targets(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_search_portfolio_account_targets_operation(context, **kwargs),
        context=context,
    )


def count_portfolio_account_targets(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_operation(
        build_count_portfolio_account_targets_operation(context, **kwargs),
        context=context,
    )


def build_replace_account_holdings_snapshot_operation(
    context: MarketsRepositoryContext,
    *,
    holdings_set_uid: uuid.UUID | str,
    account_uid: uuid.UUID | str,
    holdings_date: dt.datetime | str,
    positions: Sequence[Mapping[str, Any]],
    overwrite: bool = False,
    dialect: MetaTableCompiledSQLDialect | None = None,
) -> MarketsCompiledWrite:
    """Write one account holdings snapshot: ordered statements for one transaction.

    1. Upsert the holdings set. It is flat, `is_flat`, when there are no positions. The
       `holdings_set` guard refuses the write when the set exists and `overwrite` is
       false.
    2. With `overwrite`, delete the set's rows.
    3. Insert the new rows and answer them. A flat snapshot answers its
       `holdings_set_uid` and `time_index`.

    The upsert locks the set, so of two overwrites at the same time one waits there. Its
    delete must be a later statement: a PostgreSQL statement does not see the rows that
    were committed after it started (#188).
    """

    data_source_uid, dialect = resolve_markets_sql_target(context, dialect=dialect)
    account = uuid.UUID(str(account_uid))
    when = _utc_timestamp(holdings_date, field_name="holdings_date")
    this_set = and_(
        AccountHoldingsSetTable.account_uid == account,
        AccountHoldingsSetTable.time_index == when,
    )
    set_insert = dialect_insert(AccountHoldingsSetTable, dialect).values(
        uid=uuid.UUID(str(holdings_set_uid)),
        account_uid=account,
        time_index=when,
        is_flat=not positions,
    )
    conflict_keys = [AccountHoldingsSetTable.account_uid, AccountHoldingsSetTable.time_index]
    upsert_set = (
        set_insert.on_conflict_do_update(
            index_elements=conflict_keys, set_={"is_flat": set_insert.excluded.is_flat}
        )
        if overwrite
        else set_insert.on_conflict_do_nothing(index_elements=conflict_keys)
    )
    statements: list[GuardedStatement | Any] = [
        GuardedStatement(
            upsert_set.returning(AccountHoldingsSetTable.uid),
            expect_rows=1,
            label=HOLDINGS_SET_GUARD,
        )
    ]
    if overwrite:
        statements.append(
            delete(AccountHoldingsStorage).where(
                AccountHoldingsStorage.holdings_set_uid
                == select(AccountHoldingsSetTable.uid).where(this_set).scalar_subquery()
            )
        )
    if positions:
        input_rows = write_input_rows(
            "input_rows",
            _HOLDING_INPUT_COLUMNS,
            [
                {
                    **position,
                    "target_trade_time": _utc_timestamp(
                        position.get("target_trade_time") or when,
                        field_name=f"positions[{index}].target_trade_time",
                    ),
                    "quantity": _python_scalar(position.get("quantity")),
                    "direction": int(position.get("direction", 1)),
                }
                for index, position in enumerate(positions)
            ],
            postgresql=dialect == "postgresql",
        )
        statements.append(
            insert(AccountHoldingsStorage)
            .from_select(
                [
                    "time_index",
                    "account_uid",
                    "asset_identifier",
                    "holdings_set_uid",
                    "is_trade_snapshot",
                    "quantity",
                    "direction",
                    "target_trade_time",
                    "extra_details",
                ],
                select(
                    AccountHoldingsSetTable.time_index,
                    AccountHoldingsSetTable.account_uid,
                    input_rows.c.asset_identifier,
                    AccountHoldingsSetTable.uid,
                    false(),
                    input_rows.c.quantity,
                    input_rows.c.direction,
                    input_rows.c.target_trade_time,
                    input_rows.c.extra_details,
                ).select_from(input_rows.join(AccountHoldingsSetTable, this_set)),
            )
            .returning(AccountHoldingsStorage)
        )
    else:
        statements.append(
            select(
                AccountHoldingsSetTable.uid.label("holdings_set_uid"),
                AccountHoldingsSetTable.time_index,
            ).where(this_set)
        )
    return compile_markets_statements(
        statements,
        context=context,
        operation="upsert",
        data_source_uid=data_source_uid,
        dialect=dialect,
    )


def replace_account_holdings_snapshot(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    return execute_markets_write(
        build_replace_account_holdings_snapshot_operation(context, **kwargs),
        context=context,
        refused_by=(HOLDINGS_SET_GUARD,),
    )


def build_replace_account_target_positions_snapshot_operation(
    context: MarketsRepositoryContext,
    *,
    account_allocation_model_uid: uuid.UUID | str,
    account_target_allocation_uid: uuid.UUID | str,
    position_set_uid: uuid.UUID | str,
    account_uid: uuid.UUID | str,
    account_name: str,
    target_positions_date: dt.datetime | str,
    positions: Sequence[Mapping[str, Any]],
    overwrite: bool = False,
    virtual_funds: Sequence[Mapping[str, Any]] = (),
    read_back: bool = False,
    include_asset_detail: bool = True,
    dialect: MetaTableCompiledSQLDialect | None = None,
) -> MarketsCompiledWrite:
    """Write one account target-position snapshot: ordered statements for one transaction.

    1. With portfolio positions, the `live_portfolios` guard: every named portfolio
       exists and is not retired, whatever the snapshot's date (ADR 0049). It locks them
       ``FOR SHARE``, so the write cannot interleave with a retirement of one of them. On
       SQLite the transaction holds the database's write lock instead.
    2. Upsert the account's allocation model, then its target allocation, which is active
       when the snapshot has positions.
    3. Upsert the `PositionSet`. The `position_set` guard refuses the write when it exists
       and `overwrite` is false.
    4. With `overwrite`, delete the snapshot's rows.
    5. Create the virtual funds the target requests that do not exist (ADR 0053), then
       insert the new rows and answer them.

    A refused write changes nothing. With no positions the target is cleared: the empty
    `PositionSet` records when, and the write answers its ``uid``.

    Of two writes for one account at the same time, one waits at step 2. Its delete must
    be a later statement: a PostgreSQL statement does not see the rows that were committed
    after it started (#188).

    ``virtual_funds`` are the funds the target requests, one per portfolio it
    names: ``unique_identifier``, ``target_portfolio_uid`` and a
    ``virtual_fund_uid`` to use when the fund is new. Their keys were built from
    ``account_target_allocation_uid``, so none is created when the account's stored
    target allocation has another uid.

    With ``read_back`` and positions, the transaction ends by reading the snapshot
    as ``read_account_target_snapshot`` does, so the write answers it in the same
    request (issue 94).
    """

    data_source_uid, dialect = resolve_markets_sql_target(context, dialect=dialect)
    postgresql = dialect == "postgresql"
    account = uuid.UUID(str(account_uid))
    account_key = str(account)
    when = _utc_timestamp(target_positions_date, field_name="target_positions_date")
    this_allocation = AccountTargetAllocationTable.unique_identifier == account_key
    allocation_uid = select(AccountTargetAllocationTable.uid).where(this_allocation).scalar_subquery()
    this_position_set = and_(
        PositionSetTable.account_target_allocation_uid == allocation_uid,
        PositionSetTable.position_set_time == when,
    )
    statements: list[GuardedStatement | Any] = []

    named_portfolio_uids = sorted(
        {
            uuid.UUID(str(position["portfolio_uid"]))
            for position in positions
            if position.get("portfolio_uid") not in (None, "")
        }
    )
    if named_portfolio_uids:
        statements.append(
            GuardedStatement(
                select(PortfolioTable.uid)
                .where(PortfolioTable.uid.in_(named_portfolio_uids))
                .where(PortfolioTable.retired_at.is_(None))
                .with_for_update(read=True),
                expect_rows=len(named_portfolio_uids),
                label=LIVE_PORTFOLIOS_GUARD,
            )
        )

    model_insert = dialect_insert(AccountAllocationModelTable, dialect).values(
        uid=uuid.UUID(str(account_allocation_model_uid)),
        allocation_model_name=account_key,
        allocation_model_description=f"Default target allocation model for account {account!s}",
        metadata_json={"source": "apps.v1"},
    )
    statements.append(
        model_insert.on_conflict_do_update(
            index_elements=[AccountAllocationModelTable.allocation_model_name],
            set_={
                name: model_insert.excluded[name]
                for name in ("allocation_model_description", "metadata_json")
            },
        )
    )
    allocation_insert = dialect_insert(AccountTargetAllocationTable, dialect).values(
        uid=uuid.UUID(str(account_target_allocation_uid)),
        unique_identifier=account_key,
        account_uid=account,
        account_allocation_model_uid=(
            select(AccountAllocationModelTable.uid)
            .where(AccountAllocationModelTable.allocation_model_name == account_key)
            .scalar_subquery()
        ),
        display_name=str(account_name),
        is_active=bool(positions),
        source="apps.v1",
        metadata_json={},
    )
    statements.append(
        allocation_insert.on_conflict_do_update(
            index_elements=[AccountTargetAllocationTable.unique_identifier],
            set_={
                name: allocation_insert.excluded[name]
                for name in (
                    "account_uid",
                    "account_allocation_model_uid",
                    "display_name",
                    "is_active",
                    "source",
                    "metadata_json",
                )
            },
        )
    )

    position_set_insert = dialect_insert(PositionSetTable, dialect).values(
        uid=uuid.UUID(str(position_set_uid)),
        account_target_allocation_uid=allocation_uid,
        position_set_time=when,
        source="apps.v1",
        metadata_json={"account_uid": str(account_uid)},
    )
    conflict_keys = [
        PositionSetTable.account_target_allocation_uid,
        PositionSetTable.position_set_time,
    ]
    upsert_position_set = (
        position_set_insert.on_conflict_do_update(
            index_elements=conflict_keys,
            set_={
                name: position_set_insert.excluded[name] for name in ("source", "metadata_json")
            },
        )
        if overwrite
        else position_set_insert.on_conflict_do_nothing(index_elements=conflict_keys)
    )
    statements.append(
        GuardedStatement(
            upsert_position_set.returning(PositionSetTable.uid),
            expect_rows=1,
            label=POSITION_SET_GUARD,
        )
    )
    if overwrite:
        statements.append(
            delete(TargetPositionsStorage).where(
                TargetPositionsStorage.position_set_uid
                == select(PositionSetTable.uid).where(this_position_set).scalar_subquery()
            )
        )

    if virtual_funds:
        fund_inputs = write_input_rows(
            "fund_inputs", _FUND_INPUT_COLUMNS, virtual_funds, postgresql=postgresql
        )
        statements.append(
            dialect_insert(VirtualFundTable, dialect)
            .from_select(
                [
                    "uid",
                    "unique_identifier",
                    "account_uid",
                    "account_target_allocation_uid",
                    "target_portfolio_uid",
                ],
                select(
                    fund_inputs.c.virtual_fund_uid,
                    fund_inputs.c.unique_identifier,
                    AccountTargetAllocationTable.account_uid,
                    AccountTargetAllocationTable.uid,
                    fund_inputs.c.target_portfolio_uid,
                )
                .select_from(fund_inputs.join(AccountTargetAllocationTable, this_allocation))
                .where(
                    AccountTargetAllocationTable.uid
                    == uuid.UUID(str(account_target_allocation_uid))
                ),
            )
            .on_conflict_do_nothing(index_elements=[VirtualFundTable.unique_identifier])
        )

    if positions:
        input_rows = write_input_rows(
            "input_rows",
            _TARGET_INPUT_COLUMNS,
            [
                {
                    **position,
                    **{
                        name: _python_scalar(position.get(name))
                        for name in ("weight_notional_exposure", "single_asset_quantity")
                    },
                }
                for position in positions
            ],
            postgresql=postgresql,
        )
        statements.append(
            insert(TargetPositionsStorage)
            .from_select(
                [
                    "time_index",
                    "position_set_uid",
                    "target_type",
                    "target_uid",
                    "asset_uid",
                    "portfolio_uid",
                    "weight_notional_exposure",
                    "single_asset_quantity",
                    "metadata_json",
                ],
                select(
                    PositionSetTable.position_set_time,
                    PositionSetTable.uid,
                    input_rows.c.target_type,
                    input_rows.c.target_uid,
                    input_rows.c.asset_uid,
                    input_rows.c.portfolio_uid,
                    input_rows.c.weight_notional_exposure,
                    input_rows.c.single_asset_quantity,
                    input_rows.c.metadata_json,
                ).select_from(input_rows.join(PositionSetTable, this_position_set)),
            )
            .returning(TargetPositionsStorage)
        )
    else:
        statements.append(select(PositionSetTable.uid).where(this_position_set))

    if read_back and positions:
        # Imported here: that module loads storage whose package imports the services,
        # and they import this one.
        from .account_snapshot_reads import account_target_snapshot_select

        statements.append(
            account_target_snapshot_select(
                account_uid=account_uid,
                order="desc",
                target_positions_date=when,
                include_asset_detail=include_asset_detail,
            )
        )
        context = page_context(context)
    return compile_markets_statements(
        statements,
        context=context,
        operation="upsert",
        data_source_uid=data_source_uid,
        dialect=dialect,
    )


def replace_account_target_positions_snapshot(
    context: MarketsRepositoryContext,
    **kwargs: Any,
) -> dict[str, Any]:
    """Run the target write; no rows when it was refused.

    With ``read_back`` and positions the rows are the snapshot's, as
    ``read_account_target_snapshot`` answers them, all of them: those over one answer
    are read after the commit.
    """

    result = execute_markets_write(
        build_replace_account_target_positions_snapshot_operation(context, **kwargs),
        context=context,
        refused_by=(LIVE_PORTFOLIOS_GUARD, POSITION_SET_GUARD),
    )
    if not (kwargs.get("read_back") and kwargs["positions"] and result.get("rows")):
        return result
    rows = whole_page(result["rows"])
    if rows is None:
        from .account_snapshot_reads import read_account_target_snapshot

        with answering_a_write():
            return read_account_target_snapshot(
                context,
                account_uid=kwargs["account_uid"],
                order="desc",
                target_positions_date=_utc_timestamp(
                    kwargs["target_positions_date"], field_name="target_positions_date"
                ),
                include_asset_detail=kwargs.get("include_asset_detail", True),
            )
    return {**result, "rows": rows, "row_count": len(rows)}


_HOLDING_INPUT_COLUMNS = (
    ("asset_identifier", String),
    ("quantity", Float),
    ("direction", SmallInteger),
    ("target_trade_time", DateTime),
    ("extra_details", None),
)
_TARGET_INPUT_COLUMNS = (
    ("target_type", String),
    ("target_uid", Uuid),
    ("asset_uid", Uuid),
    ("portfolio_uid", Uuid),
    ("weight_notional_exposure", Float),
    ("single_asset_quantity", Float),
    ("metadata_json", None),
)
_FUND_INPUT_COLUMNS = (
    ("unique_identifier", String),
    ("virtual_fund_uid", Uuid),
    ("target_portfolio_uid", Uuid),
)


MappingOrDict = dict[str, Any]


def _utc_timestamp(value: dt.datetime | str, *, field_name: str) -> dt.datetime:
    if isinstance(value, str):
        try:
            value = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"{field_name} must be an ISO-8601 UTC timestamp.") from exc
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be a timezone-aware UTC timestamp.")
    return value.astimezone(dt.UTC)


def _python_scalar(value: Any) -> Any:
    item = getattr(value, "item", None)
    if callable(item):
        return item()
    return value


__all__ = [
    "build_replace_account_holdings_snapshot_operation",
    "build_replace_account_target_positions_snapshot_operation",
    "build_create_account_target_allocation_operation",
    "build_create_account_operation",
    "build_create_position_set_operation",
    "build_get_account_by_uid_operation",
    "build_get_account_by_unique_identifier_operation",
    "build_search_accounts_operation",
    "build_search_account_target_allocations_operation",
    "build_search_account_target_allocation_candidates_operation",
    "build_search_position_sets_operation",
    "build_update_account_operation",
    "create_account_target_allocation",
    "create_account",
    "create_position_set",
    "get_account_by_uid",
    "get_account_by_unique_identifier",
    "replace_account_holdings_snapshot",
    "replace_account_target_positions_snapshot",
    "search_account_target_allocations",
    "search_account_target_allocation_candidates",
    "search_accounts",
    "search_position_sets",
    "update_account",
]
