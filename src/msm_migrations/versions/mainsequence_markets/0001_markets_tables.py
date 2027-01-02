"""Create every Markets table, in the ``mainsequence_markets`` schema."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "account_allocation_model",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("allocation_model_name", sa.String(length=100), nullable=False),
        sa.Column("allocation_model_description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__account_allocation_model")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "account_allocation_model", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__account_allocation_model_44cc26dfa7"),
            ["allocation_model_name"],
            unique=True,
        )

    op.create_table(
        "account_group",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("group_name", sa.String(length=100), nullable=True),
        sa.Column("group_description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__account_group")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("account_group", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__account_group__group_name"),
            ["group_name"],
            unique=True,
        )

    op.create_table(
        "asset_category",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__asset_category")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("asset_category", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset_category__display_name"),
            ["display_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__asset_category__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "asset_type",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("asset_type", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("event_types", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__asset_type")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("asset_type", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset_type__display_name"),
            ["display_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__asset_type__asset_type"),
            ["asset_type"],
            unique=True,
        )

    op.create_table(
        "calendar",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("calendar_type", sa.String(length=64), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=128), nullable=True),
        sa.Column("source_identifier", sa.String(length=255), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__calendar")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("calendar", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__calendar__calendar_type"),
            ["calendar_type"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__calendar__source__source_identifier"),
            ["source", "source_identifier"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__calendar__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "curve",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("curve_type", sa.String(length=64), nullable=False),
        sa.Column("currency_code", sa.String(length=16), nullable=True),
        sa.Column("quote_side", sa.String(length=32), nullable=True),
        sa.Column("interpolation_method", sa.String(length=64), nullable=True),
        sa.Column("compounding", sa.String(length=64), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__curve")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("curve", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve__currency_code"),
            ["currency_code"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve__curve_type"), ["curve_type"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve__quote_side"), ["quote_side"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve__source"), ["source"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve__status"), ["status"], unique=False
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__curve__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "index_type",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("index_type", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__index_type")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_type", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_type__display_name"),
            ["display_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_type__index_type"),
            ["index_type"],
            unique=True,
        )

    op.create_table(
        "issuer",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__issuer")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("issuer", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__issuer__display_name"),
            ["display_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__issuer__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_group",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__portfolio_group")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_group", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_group__display_name"),
            ["display_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__portfolio_group__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "pricing_market_data_set",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("set_key", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__pricing_market_data_set")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("pricing_market_data_set", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set__status"),
            ["status"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__pricing_market_data_set__set_key"),
            ["set_key"],
            unique=True,
        )

    op.create_table(
        "rebalance_strategy_metadata",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("rebalance_strategy_uid", sa.String(length=255), nullable=False),
        sa.Column("rebalance_strategy_description", sa.Text(), nullable=True),
        sa.Column("configuration_json", sa.JSON(), nullable=True),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__rebalance_strategy_metadata")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "rebalance_strategy_metadata", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__rebalance_strategy_metada_a1879ceef1"),
            ["rebalance_strategy_uid"],
            unique=True,
        )

    op.create_table(
        "signal_metadata",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("signal_uid", sa.String(length=255), nullable=False),
        sa.Column("signal_description", sa.Text(), nullable=True),
        sa.Column("managed_by", sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__signal_metadata")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("signal_metadata", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__signal_metadata__signal_uid"),
            ["signal_uid"],
            unique=True,
        )

    op.create_table(
        "account",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("account_name", sa.String(length=255), nullable=False),
        sa.Column("is_paper", sa.Boolean(), nullable=False),
        sa.Column("account_is_active", sa.Boolean(), nullable=False),
        sa.Column("account_group_uid", sa.Uuid(), nullable=True),
        sa.Column("holdings_storage_table_uid", sa.Uuid(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_group_uid"],
            ["mainsequence_markets.account_group.uid"],
            name=op.f("fk__mainsequence_markets__account__account_group_uid_a427585f4d"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__account")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("account", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account__account_group_uid"),
            ["account_group_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account__account_is_active"),
            ["account_is_active"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account__account_name"),
            ["account_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__account__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "asset",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("asset_type", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_type"],
            ["mainsequence_markets.asset_type.asset_type"],
            name=op.f("fk__mainsequence_markets__asset__asset_type__mainseq_c01683b0a8"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__asset")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("asset", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset__asset_type"), ["asset_type"], unique=False
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__asset__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "calendar_exception",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("calendar_uid", sa.Uuid(), nullable=False),
        sa.Column("local_date", sa.Date(), nullable=False),
        sa.Column("session_label", sa.String(length=64), nullable=False),
        sa.Column("exception_type", sa.String(length=32), nullable=False),
        sa.Column("opens_at_local", sa.String(length=8), nullable=True),
        sa.Column("closes_at_local", sa.String(length=8), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("source", sa.String(length=128), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["calendar_uid"],
            ["mainsequence_markets.calendar.uid"],
            name=op.f("fk__mainsequence_markets__calendar_exception__calend_9440ccde41"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__calendar_exception")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("calendar_exception", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__calendar_exception__calen_01b60f6c57"),
            ["calendar_uid", "local_date", "session_label", "exception_type", "source"],
            unique=True,
        )

    op.create_table(
        "calendar_session_rule",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("calendar_uid", sa.Uuid(), nullable=False),
        sa.Column("session_label", sa.String(length=64), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("weekdays", sa.String(length=7), nullable=False),
        sa.Column("opens_at_local", sa.String(length=8), nullable=True),
        sa.Column("closes_at_local", sa.String(length=8), nullable=True),
        sa.Column("open_day_offset", sa.SmallInteger(), nullable=False),
        sa.Column("close_day_offset", sa.SmallInteger(), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(
            ["calendar_uid"],
            ["mainsequence_markets.calendar.uid"],
            name=op.f("fk__mainsequence_markets__calendar_session_rule__cal_1bb816748b"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__calendar_session_rule")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("calendar_session_rule", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__calendar_session_rule__ca_acc5e50512"),
            ["calendar_uid", "session_label", "effective_from"],
            unique=True,
        )

    op.create_table(
        "curve_building_details",
        sa.Column("curve_uid", sa.Uuid(), nullable=False),
        sa.Column("builder_type", sa.String(length=64), nullable=False),
        sa.Column("quote_convention", sa.String(length=64), nullable=False),
        sa.Column("rate_unit", sa.String(length=32), nullable=False),
        sa.Column("day_counter_code", sa.String(length=64), nullable=False),
        sa.Column("calendar_code", sa.String(length=64), nullable=False),
        sa.Column("interpolation_method", sa.String(length=64), nullable=False),
        sa.Column("compounding", sa.String(length=64), nullable=False),
        sa.Column("compounding_frequency", sa.String(length=64), nullable=True),
        sa.Column("extrapolation_policy", sa.String(length=64), nullable=False),
        sa.Column("bootstrap_method", sa.String(length=64), nullable=True),
        sa.Column("builder_payload", sa.JSON(), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["curve_uid"],
            ["mainsequence_markets.curve.uid"],
            name=op.f("fk__mainsequence_markets__curve_building_details__cu_be677f0f50"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "curve_uid", name=op.f("pk__mainsequence_markets__curve_building_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("curve_building_details", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve_building_details__builder_type"),
            ["builder_type"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve_building_details__qu_04ed43a427"),
            ["quote_convention"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__curve_building_details__source"),
            ["source"],
            unique=False,
        )

    op.create_table(
        "discount_curves",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("curve_identifier", sa.String(length=255), nullable=False),
        sa.Column("curve", sa.String(), nullable=False),
        sa.Column("key_nodes", sa.Text(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["curve_identifier"],
            ["mainsequence_markets.curve.unique_identifier"],
            name=op.f("fk__mainsequence_markets__discount_curves__curve_ide_c7bbcf0633"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("discount_curves", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "uix__mainsequence_markets__discount_curves__time_ind_c649731cbb",
            ["time_index", "curve_identifier"],
            unique=True,
        )

    op.create_table(
        "index",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("index_type", sa.String(length=64), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("calculation_method", sa.String(length=16), nullable=False),
        sa.Column("value_format", sa.String(length=16), nullable=False),
        sa.Column("value_suffix", sa.String(length=32), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.CheckConstraint(
            "calculation_method IN ('formula', 'custom')",
            name=op.f("ck__mainsequence_markets__index__index_calculation_method_valid"),
        ),
        sa.CheckConstraint(
            "value_format IN ('decimal', 'percent')",
            name=op.f("ck__mainsequence_markets__index__index_value_format_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["index_type"],
            ["mainsequence_markets.index_type.index_type"],
            name=op.f("fk__mainsequence_markets__index__index_type__mainseq_271ba7edb6"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__index")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index__display_name"),
            ["display_name"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index__index_type"), ["index_type"], unique=False
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_calendar_events",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("calendar_identifier", sa.String(length=255), nullable=False),
        sa.Column("session_label", sa.String(length=64), nullable=False),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("local_date", sa.String(length=10), nullable=False),
        sa.ForeignKeyConstraint(
            ["calendar_identifier"],
            ["mainsequence_markets.calendar.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_calendar_events_337647b66a"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "portfolio_calendar_events", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_calendar_events_27e951a2ea",
            ["time_index", "calendar_identifier", "session_label", "event_type"],
            unique=True,
        )

    op.create_table(
        "pricing_market_data_set_binding",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("market_data_set_uid", sa.Uuid(), nullable=False),
        sa.Column("concept_key", sa.String(length=128), nullable=False),
        sa.Column("storage_table_uid", sa.Uuid(), nullable=False),
        sa.Column("storage_table_identifier", sa.String(length=255), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["market_data_set_uid"],
            ["mainsequence_markets.pricing_market_data_set.uid"],
            name=op.f("fk__mainsequence_markets__pricing_market_data_set_bi_edef0e85d0"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__pricing_market_data_set_binding")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "pricing_market_data_set_binding", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_bi_6828b6ae9e"),
            ["storage_table_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_bi_9775378cf8"),
            ["concept_key"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__pricing_market_data_set_b_4de7c851ea"),
            ["market_data_set_uid", "concept_key"],
            unique=True,
        )

    op.create_table(
        "pricing_market_data_set_curve_binding",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("market_data_set_uid", sa.Uuid(), nullable=False),
        sa.Column("binding_key", sa.String(length=255), nullable=False),
        sa.Column("role_key", sa.String(length=64), nullable=False),
        sa.Column("selector_type", sa.String(length=64), nullable=False),
        sa.Column("selector_key", sa.String(length=255), nullable=False),
        sa.Column("quote_side", sa.String(length=32), nullable=True),
        sa.Column("curve_uid", sa.Uuid(), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["curve_uid"],
            ["mainsequence_markets.curve.uid"],
            name=op.f("fk__mainsequence_markets__pricing_market_data_set_cu_d95053ce9d"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["market_data_set_uid"],
            ["mainsequence_markets.pricing_market_data_set.uid"],
            name=op.f("fk__mainsequence_markets__pricing_market_data_set_cu_fe0baac0af"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__pricing_market_data_set_curve_binding")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "pricing_market_data_set_curve_binding", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_1f79867707"),
            ["curve_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_81bf092aad"),
            ["role_key"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_97eaacd1c3"),
            ["selector_type", "selector_key"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_e35a532db8"),
            ["quote_side"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_e99b640b61"),
            ["status"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__pricing_market_data_set_c_1ab0375841"),
            ["market_data_set_uid", "binding_key"],
            unique=True,
        )

    op.create_table(
        "account_holdings_set",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("account_uid", sa.Uuid(), nullable=False),
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_storage_table_uid", sa.Uuid(), nullable=True),
        sa.Column(
            "is_flat",
            sa.Boolean(),
            server_default=sa.text("0" if op.get_context().dialect.name == "sqlite" else "false"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["account_uid"],
            ["mainsequence_markets.account.uid"],
            name=op.f("fk__mainsequence_markets__account_holdings_set__acco_1d06f31b08"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__account_holdings_set")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("account_holdings_set", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_holdings_set__account_uid"),
            ["account_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_holdings_set__time_index"),
            ["time_index"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__account_holdings_set__acc_f0aea4556b"),
            ["account_uid", "time_index"],
            unique=True,
        )

    op.create_table(
        "account_target_allocation",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("account_uid", sa.Uuid(), nullable=False),
        sa.Column("account_allocation_model_uid", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_allocation_model_uid"],
            ["mainsequence_markets.account_allocation_model.uid"],
            name=op.f("fk__mainsequence_markets__account_target_allocation_271eec9dff"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["account_uid"],
            ["mainsequence_markets.account.uid"],
            name=op.f("fk__mainsequence_markets__account_target_allocation_cfb0000d74"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__account_target_allocation")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "account_target_allocation", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_target_allocation__is_active"),
            ["is_active"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_target_allocation_c30920117b"),
            ["account_allocation_model_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_target_allocation_d7ec0241b4"),
            ["account_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__account_target_allocation_b98d26a1ae"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "asset_calendar",
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.Column("calendar_uid", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__asset_calendar__asset_uid_8abed27b43"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["calendar_uid"],
            ["mainsequence_markets.calendar.uid"],
            name=op.f("fk__mainsequence_markets__asset_calendar__calendar_u_df13f2741b"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("asset_uid", name=op.f("pk__mainsequence_markets__asset_calendar")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("asset_calendar", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset_calendar__calendar_uid"),
            ["calendar_uid"],
            unique=False,
        )

    op.create_table(
        "asset_category_membership",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("category_uid", sa.Uuid(), nullable=False),
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__asset_category_membership_db31b02db3"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["category_uid"],
            ["mainsequence_markets.asset_category.uid"],
            name=op.f("fk__mainsequence_markets__asset_category_membership_a401e58492"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__asset_category_membership")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "asset_category_membership", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset_category_membership__asset_uid"),
            ["asset_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__asset_category_membership_746281113f"),
            ["category_uid", "asset_uid"],
            unique=True,
        )

    op.create_table(
        "asset_current_pricing_details",
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.Column("instrument_type", sa.String(length=128), nullable=False),
        sa.Column("instrument_dump", sa.JSON(), nullable=False),
        sa.Column("pricing_details_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("serialization_format", sa.String(length=128), nullable=False),
        sa.Column("pricing_package_version", sa.String(length=64), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__asset_current_pricing_deta_885db5f12b"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "asset_uid", name=op.f("pk__mainsequence_markets__asset_current_pricing_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "asset_current_pricing_details", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset_current_pricing_deta_4cea65c46e"),
            ["pricing_details_date"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__asset_current_pricing_deta_b6d0d3ff5a"),
            ["instrument_type"],
            unique=False,
        )

    op.create_table(
        "asset_pricing_details",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("instrument_dump", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("instrument_type", sa.String(length=128), nullable=False),
        sa.Column("serialization_format", sa.String(length=128), nullable=False),
        sa.Column("pricing_package_version", sa.String(length=64), nullable=True),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__asset_pricing_details__ass_0d8b967701"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("asset_pricing_details", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "uix__mainsequence_markets__asset_pricing_details__ti_8ba10606e6",
            ["time_index", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "asset_snapshots",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("ticker", sa.String(), nullable=True),
        sa.Column("exchange_code", sa.String(), nullable=True),
        sa.Column("asset_ticker_group_id", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__asset_snapshots__asset_ide_57276b56ef"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("asset_snapshots", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "uix__mainsequence_markets__asset_snapshots__time_ind_712e460349",
            ["time_index", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "bond_asset_details",
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.Column("issuer_uid", sa.Uuid(), nullable=False),
        sa.Column("currency_asset_uid", sa.Uuid(), nullable=False),
        sa.Column("issue_date", sa.Date(), nullable=False),
        sa.Column("maturity_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__bond_asset_details__asset_f21fb2521c"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["currency_asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__bond_asset_details__curren_f1a5fd530e"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["issuer_uid"],
            ["mainsequence_markets.issuer.uid"],
            name=op.f("fk__mainsequence_markets__bond_asset_details__issuer_e0caa9d5ce"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "asset_uid", name=op.f("pk__mainsequence_markets__bond_asset_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("bond_asset_details", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__bond_asset_details__curren_8f932568e9"),
            ["currency_asset_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__bond_asset_details__issuer_uid"),
            ["issuer_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__bond_asset_details__maturity_date"),
            ["maturity_date"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__bond_asset_details__status"),
            ["status"],
            unique=False,
        )

    op.create_table(
        "currency_spot_asset_details",
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.Column("base_currency_uid", sa.Uuid(), nullable=False),
        sa.Column("quote_currency_uid", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__currency_spot_asset_detail_b2e6d92e95"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["base_currency_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__currency_spot_asset_detail_9fcc45e78a"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["quote_currency_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__currency_spot_asset_detail_e642865166"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "asset_uid", name=op.f("pk__mainsequence_markets__currency_spot_asset_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "currency_spot_asset_details", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__currency_spot_asset_detail_b944f9e83a"),
            ["quote_currency_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__currency_spot_asset_detail_e05132bc67"),
            ["base_currency_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__currency_spot_asset_detai_b581778524"),
            ["base_currency_uid", "quote_currency_uid"],
            unique=True,
        )

    op.create_table(
        "external_prices",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("open", sa.Float(), nullable=True),
        sa.Column("high", sa.Float(), nullable=True),
        sa.Column("low", sa.Float(), nullable=True),
        sa.Column("close", sa.Float(), nullable=True),
        sa.Column("volume", sa.Float(), nullable=True),
        sa.Column("trade_count", sa.Float(), nullable=True),
        sa.Column("vwap", sa.Float(), nullable=True),
        sa.Column("interpolated", sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__external_prices__asset_ide_9e334b27d2"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("external_prices", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "uix__mainsequence_markets__external_prices__time_ind_27d445c042",
            ["time_index", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "future_asset_details",
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("underlying_index_uid", sa.Uuid(), nullable=False),
        sa.Column("quote_unit", sa.String(length=64), nullable=False),
        sa.Column("settlement_asset", sa.Uuid(), nullable=False),
        sa.Column("margin_asset", sa.Uuid(), nullable=False),
        sa.Column("settlement_model", sa.String(length=32), nullable=False),
        sa.Column("settlement_method", sa.String(length=32), nullable=False),
        sa.Column("contract_size", sa.Numeric(precision=38, scale=18), nullable=False),
        sa.Column("contract_unit", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("settles_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__future_asset_details__asse_565bd2dbec"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["margin_asset"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__future_asset_details__marg_b31b73a0ca"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["settlement_asset"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__future_asset_details__sett_f905d23c37"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["underlying_index_uid"],
            ["mainsequence_markets.index.uid"],
            name=op.f("fk__mainsequence_markets__future_asset_details__unde_4eaad928ac"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "asset_uid", name=op.f("pk__mainsequence_markets__future_asset_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("future_asset_details", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__expires_at"),
            ["expires_at"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__margin_asset"),
            ["margin_asset"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__sett_20c9560298"),
            ["settlement_asset"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__unde_322b1e0eea"),
            ["underlying_index_uid"],
            unique=False,
        )

    op.create_table(
        "index_convention_details",
        sa.Column("index_uid", sa.Uuid(), nullable=False),
        sa.Column("index_family", sa.String(length=64), nullable=False),
        sa.Column("convention_dump", sa.JSON(), nullable=False),
        sa.Column("serialization_format", sa.String(length=128), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["index_uid"],
            ["mainsequence_markets.index.uid"],
            name=op.f("fk__mainsequence_markets__index_convention_details_abfc3640e0"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "index_uid", name=op.f("pk__mainsequence_markets__index_convention_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "index_convention_details", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_convention_details_71b14547d6"),
            ["index_family"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_convention_details__source"),
            ["source"],
            unique=False,
        )

    op.create_table(
        "index_dataset_availability",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("index_uid", sa.Uuid(), nullable=False),
        sa.Column("meta_table_uid", sa.String(length=255), nullable=False),
        sa.Column("cadence", sa.String(length=32), nullable=False),
        sa.Column("population_state", sa.String(length=32), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("earliest_time_index", sa.DateTime(timezone=True), nullable=True),
        sa.Column("latest_time_index", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reconciled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("error_code", sa.String(length=128), nullable=True),
        sa.Column("error_message", sa.String(length=1024), nullable=True),
        sa.CheckConstraint(
            "(population_state = 'populated' AND row_count > 0 AND error_code IS NULL AND error_message IS NULL) OR (population_state = 'compatible_empty' AND row_count = 0 AND earliest_time_index IS NULL AND latest_time_index IS NULL AND error_code IS NULL AND error_message IS NULL) OR (population_state = 'unavailable' AND row_count IS NULL AND earliest_time_index IS NULL AND latest_time_index IS NULL)",
            name=op.f("ck__mainsequence_markets__index_dataset_availability_ea5f89d21a"),
        ),
        sa.ForeignKeyConstraint(
            ["index_uid"],
            ["mainsequence_markets.index.uid"],
            name=op.f("fk__mainsequence_markets__index_dataset_availability_2807f46696"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__index_dataset_availability")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "index_dataset_availability", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_dataset_availability_6349cb4308"),
            ["population_state", "cadence", "index_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_dataset_availability_b7604fad8e"),
            ["index_uid", "population_state", "cadence"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_dataset_availabilit_cb54a9d89a"),
            ["index_uid", "meta_table_uid"],
            unique=True,
        )

    op.create_table(
        "index_fixings",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("index_identifier", sa.String(length=255), nullable=False),
        sa.Column("rate", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["index_identifier"],
            ["mainsequence_markets.index.unique_identifier"],
            name=op.f("fk__mainsequence_markets__index_fixings__index_ident_e7b972f5bb"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_fixings", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "uix__mainsequence_markets__index_fixings__time_index_8c81308bef",
            ["time_index", "index_identifier"],
            unique=True,
        )

    op.create_table(
        "index_formula_definition",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("index_uid", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_to", sa.DateTime(timezone=True), nullable=True),
        sa.Column("formula", sa.Text(), nullable=False),
        sa.Column("alignment_policy", sa.String(length=16), nullable=False),
        sa.Column("alignment_parameters_json", sa.JSON(), nullable=True),
        sa.Column("missing_data_policy", sa.String(length=16), nullable=False),
        sa.Column("definition_hash", sa.String(length=64), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.CheckConstraint(
            "alignment_policy IN ('exact', 'asof')",
            name=op.f("ck__mainsequence_markets__index_formula_definition_8f060cfb3e"),
        ),
        sa.CheckConstraint(
            "missing_data_policy IN ('drop', 'fail')",
            name=op.f("ck__mainsequence_markets__index_formula_definition_aad087486f"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'active', 'retired')",
            name=op.f("ck__mainsequence_markets__index_formula_definition_fffcdd61ca"),
        ),
        sa.CheckConstraint(
            "valid_to IS NULL OR valid_to > valid_from",
            name=op.f("ck__mainsequence_markets__index_formula_definition_832c91a5d1"),
        ),
        sa.CheckConstraint(
            "version > 0",
            name=op.f("ck__mainsequence_markets__index_formula_definition_423e66c62f"),
        ),
        sa.ForeignKeyConstraint(
            ["index_uid"],
            ["mainsequence_markets.index.uid"],
            name=op.f("fk__mainsequence_markets__index_formula_definition_6e558e7929"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__index_formula_definition")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "index_formula_definition", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_definition__index_uid"),
            ["index_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_definition__status"),
            ["status"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_definition__valid_from"),
            ["valid_from"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_formula_definition__index_uid"),
            ["index_uid"],
            unique=True,
            postgresql_where=sa.text("status = 'active'"),
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_formula_definition_d7b1bddf20"),
            ["index_uid", "definition_hash"],
            unique=True,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_formula_definition_f1ac51c5c9"),
            ["index_uid", "version"],
            unique=True,
        )

    op.create_table(
        "openfigi_asset_details",
        sa.Column("asset_uid", sa.Uuid(), nullable=False),
        sa.Column("figi", sa.String(length=12), nullable=True),
        sa.Column("composite", sa.String(length=12), nullable=True),
        sa.Column("share_class", sa.String(length=12), nullable=True),
        sa.Column("isin", sa.String(length=12), nullable=True),
        sa.Column("ticker", sa.String(length=50), nullable=True),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("exchange_code", sa.String(length=50), nullable=True),
        sa.Column("security_type", sa.String(length=50), nullable=True),
        sa.Column("security_type_2", sa.String(length=50), nullable=True),
        sa.Column("security_market_sector", sa.String(length=50), nullable=True),
        sa.Column("security_description", sa.String(length=255), nullable=True),
        sa.Column("unique_id", sa.String(length=255), nullable=True),
        sa.Column("unique_id_fut_opt", sa.String(length=255), nullable=True),
        sa.Column("metadata", sa.Text(), nullable=True),
        sa.Column("raw_payload", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__openfigi_asset_details__as_1c1f02ec84"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "asset_uid", name=op.f("pk__mainsequence_markets__openfigi_asset_details")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("openfigi_asset_details", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__openfigi_asset_details__figi"),
            ["figi"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__openfigi_asset_details__isin"),
            ["isin"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__openfigi_asset_details__ticker"),
            ["ticker"],
            unique=False,
        )

    op.create_table(
        "order_manager",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("target_account_uid", sa.Uuid(), nullable=False),
        sa.Column("target_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("order_received_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("execution_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=64), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["target_account_uid"],
            ["mainsequence_markets.account.uid"],
            name=op.f("fk__mainsequence_markets__order_manager__target_acco_bfb9434a29"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__order_manager")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("order_manager", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order_manager__status"), ["status"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order_manager__target_account_uid"),
            ["target_account_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__order_manager__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("calendar_uid", sa.Uuid(), nullable=False),
        sa.Column("published_index_uid", sa.Uuid(), nullable=True),
        sa.Column("portfolio_weights_table_update_uid", sa.Uuid(), nullable=True),
        sa.Column("signal_weights_table_update_uid", sa.Uuid(), nullable=True),
        sa.Column("signal_uid", sa.String(length=255), nullable=True),
        sa.Column("portfolio_table_update_uid", sa.Uuid(), nullable=True),
        sa.Column("backtest_table_price_column_name", sa.String(length=20), nullable=False),
        sa.Column("managed_by", sa.String(length=255), nullable=True),
        sa.Column("retired_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["calendar_uid"],
            ["mainsequence_markets.calendar.uid"],
            name=op.f("fk__mainsequence_markets__portfolio__calendar_uid__m_29948995cd"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["published_index_uid"],
            ["mainsequence_markets.index.uid"],
            name=op.f("fk__mainsequence_markets__portfolio__published_index_81c4eea2aa"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["signal_uid"],
            ["mainsequence_markets.signal_metadata.signal_uid"],
            name=op.f("fk__mainsequence_markets__portfolio__signal_uid__mai_85300375ae"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__portfolio")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio__calendar_uid"),
            ["calendar_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio__published_index_uid"),
            ["published_index_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio__signal_uid"),
            ["signal_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__portfolio__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "signal_weights",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("signal_uid", sa.String(length=255), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("signal_weight", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__signal_weights__asset_iden_79dea6d8a2"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["signal_uid"],
            ["mainsequence_markets.signal_metadata.signal_uid"],
            name=op.f("fk__mainsequence_markets__signal_weights__signal_uid_7cef2acf3f"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("signal_weights", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__signal_weights__signal_uid_7fd9cc765e"),
            ["signal_uid", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__signal_weights__time_inde_5546dd2d53",
            ["time_index", "signal_uid", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "account_holdings",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("account_uid", sa.Uuid(), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("holdings_set_uid", sa.Uuid(), nullable=False),
        sa.Column("is_trade_snapshot", sa.Boolean(), nullable=True),
        sa.Column("quantity", sa.Float(), nullable=True),
        sa.Column("direction", sa.SmallInteger(), nullable=False),
        sa.Column("target_trade_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("extra_details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint(
            "direction IN (1, -1)",
            name=op.f("ck__mainsequence_markets__account_holdings__ck_accou_4787dc5f0f"),
        ),
        sa.ForeignKeyConstraint(
            ["account_uid"],
            ["mainsequence_markets.account.uid"],
            name=op.f("fk__mainsequence_markets__account_holdings__account_d2c4b42353"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__account_holdings__asset_id_6a58f038f9"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["holdings_set_uid"],
            ["mainsequence_markets.account_holdings_set.uid"],
            name=op.f("fk__mainsequence_markets__account_holdings__holdings_330e64b1d9"),
            ondelete="CASCADE",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("account_holdings", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_holdings__account_04f14b0290"),
            ["account_uid", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_holdings__holdings_set_uid"),
            ["holdings_set_uid"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__account_holdings__time_in_c55aeb8dab",
            ["time_index", "account_uid", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "index_formula_input",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("definition_uid", sa.Uuid(), nullable=False),
        sa.Column("asset_uid", sa.Uuid(), nullable=True),
        sa.Column("component_index_uid", sa.Uuid(), nullable=True),
        sa.Column("meta_table_uid", sa.Uuid(), nullable=False),
        sa.Column("observable", sa.String(length=255), nullable=False),
        sa.CheckConstraint(
            "(CASE WHEN asset_uid IS NOT NULL THEN 1 ELSE 0 END + CASE WHEN component_index_uid IS NOT NULL THEN 1 ELSE 0 END) = 1",
            name=op.f("ck__mainsequence_markets__index_formula_input__formu_466d00f6b4"),
        ),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__index_formula_input__asset_3a9aff44a6"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["component_index_uid"],
            ["mainsequence_markets.index.uid"],
            name=op.f("fk__mainsequence_markets__index_formula_input__compo_a03774653d"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["definition_uid"],
            ["mainsequence_markets.index_formula_definition.uid"],
            name=op.f("fk__mainsequence_markets__index_formula_input__defin_9364f08661"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__index_formula_input")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_formula_input", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__asset_uid"),
            ["asset_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__compo_830104c1c0"),
            ["component_index_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__definition_uid"),
            ["definition_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__meta_table_uid"),
            ["meta_table_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_formula_input__defi_bb80f471e3"),
            ["definition_uid", "component_index_uid", "observable"],
            unique=True,
            postgresql_where=sa.text("component_index_uid IS NOT NULL"),
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__index_formula_input__defi_c5b1c7ba09"),
            ["definition_uid", "asset_uid", "observable"],
            unique=True,
            postgresql_where=sa.text("asset_uid IS NOT NULL"),
        )

    op.create_table(
        "index_values",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("index_identifier", sa.String(length=255), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("definition_uid", sa.Uuid(), nullable=True),
        sa.Column("observation_status", sa.String(length=32), nullable=True),
        sa.Column("source_as_of", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["definition_uid"],
            ["mainsequence_markets.index_formula_definition.uid"],
            name=op.f("fk__mainsequence_markets__index_values__definition_u_b230459a31"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["index_identifier"],
            ["mainsequence_markets.index.unique_identifier"],
            name=op.f("fk__mainsequence_markets__index_values__index_identi_671f43ec18"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_values", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_values__definition_uid"),
            ["definition_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_values__index_identi_6f1a8db05e"),
            ["index_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__index_values__observation_status"),
            ["observation_status"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__index_values__time_index_0242d0bdce",
            ["time_index", "index_identifier"],
            unique=True,
        )

    op.create_table(
        "index_values__t_1d",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("index_identifier", sa.String(length=255), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("definition_uid", sa.Uuid(), nullable=True),
        sa.Column("observation_status", sa.String(length=32), nullable=True),
        sa.Column("source_as_of", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["definition_uid"],
            ["mainsequence_markets.index_formula_definition.uid"],
            name=op.f("fk__mainsequence_markets__index_values__t_1d__defini_5096c1e352"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["index_identifier"],
            ["mainsequence_markets.index.unique_identifier"],
            name=op.f("fk__mainsequence_markets__index_values__t_1d__index_07125f2eb6"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_values__t_1d", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1d__definition_uid",
            ["definition_uid"],
            unique=False,
        )
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1d__index_6db8997aa2",
            ["index_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1d__observ_e6a0612fbf",
            ["observation_status"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__index_values__t_1d__time_cfea6878eb",
            ["time_index", "index_identifier"],
            unique=True,
        )

    op.create_table(
        "index_values__t_1h",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("index_identifier", sa.String(length=255), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("definition_uid", sa.Uuid(), nullable=True),
        sa.Column("observation_status", sa.String(length=32), nullable=True),
        sa.Column("source_as_of", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["definition_uid"],
            ["mainsequence_markets.index_formula_definition.uid"],
            name=op.f("fk__mainsequence_markets__index_values__t_1h__defini_4f6e52779c"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["index_identifier"],
            ["mainsequence_markets.index.unique_identifier"],
            name=op.f("fk__mainsequence_markets__index_values__t_1h__index_ff2a328e18"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_values__t_1h", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1h__definition_uid",
            ["definition_uid"],
            unique=False,
        )
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1h__index_f0ff8369b6",
            ["index_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1h__observ_fcf01560f3",
            ["observation_status"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__index_values__t_1h__time_4949a7d441",
            ["time_index", "index_identifier"],
            unique=True,
        )

    op.create_table(
        "index_values__t_1m",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("index_identifier", sa.String(length=255), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("definition_uid", sa.Uuid(), nullable=True),
        sa.Column("observation_status", sa.String(length=32), nullable=True),
        sa.Column("source_as_of", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["definition_uid"],
            ["mainsequence_markets.index_formula_definition.uid"],
            name=op.f("fk__mainsequence_markets__index_values__t_1m__defini_302d5b5682"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["index_identifier"],
            ["mainsequence_markets.index.unique_identifier"],
            name=op.f("fk__mainsequence_markets__index_values__t_1m__index_2098290bd3"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("index_values__t_1m", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1m__definition_uid",
            ["definition_uid"],
            unique=False,
        )
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1m__index_35c9e0be98",
            ["index_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "ix__mainsequence_markets__index_values__t_1m__observ_e3407f17ee",
            ["observation_status"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__index_values__t_1m__time_4a139054e2",
            ["time_index", "index_identifier"],
            unique=True,
        )

    op.create_table(
        "order",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("account_identifier", sa.String(length=255), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("order_manager_identifier", sa.String(length=255), nullable=True),
        sa.Column("replaces_order_uid", sa.Uuid(), nullable=True),
        sa.Column("order_side", sa.BigInteger(), nullable=True),
        sa.Column("order_type", sa.String(), nullable=True),
        sa.Column("quantity", sa.Float(), nullable=True),
        sa.Column("limit_price", sa.Float(), nullable=True),
        sa.Column("time_in_force", sa.String(), nullable=True),
        sa.Column("expires_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("client_order_id", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_identifier"],
            ["mainsequence_markets.account.unique_identifier"],
            name=op.f("fk__mainsequence_markets__order__account_identifier_2725d7d49d"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__order__asset_identifier__m_fe0f71f896"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["order_manager_identifier"],
            ["mainsequence_markets.order_manager.unique_identifier"],
            name=op.f("fk__mainsequence_markets__order__order_manager_ident_11f0461056"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__order")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("order", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order__account_identifier"),
            ["account_identifier"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order__order_manager_identifier"),
            ["order_manager_identifier"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order__replaces_order_uid"),
            ["replaces_order_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__order__uid__account_ident_7fef1edaa8"),
            ["uid", "account_identifier", "asset_identifier"],
            unique=True,
        )
    # The replaced order's key targets the unique index above, which must exist first.
    with op.batch_alter_table("order", schema="mainsequence_markets") as batch_op:
        batch_op.create_foreign_key(
            batch_op.f("fk__mainsequence_markets__order__replaces_order_uid_1162980e7d"),
            "order",
            ["replaces_order_uid", "account_identifier", "asset_identifier"],
            ["uid", "account_identifier", "asset_identifier"],
            referent_schema="mainsequence_markets",
        )

    op.create_table(
        "portfolio_analytics",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("analysis_identifier", sa.String(length=255), nullable=False),
        sa.Column("close", sa.Float(), nullable=True),
        sa.Column("return", sa.Float(), nullable=True),
        sa.Column("source_time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_analytics__portf_3847bfce1e"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_analytics", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_analytics__portf_f8a5dbf992"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_analytics__time_94eb7eb669",
            ["time_index", "portfolio_identifier", "analysis_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_cash_flows",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("cash_flow_identifier", sa.String(length=64), nullable=False),
        sa.Column("ledger_state_identifier", sa.String(length=64), nullable=False),
        sa.Column("event_identifier", sa.String(length=64), nullable=False),
        sa.Column("cash_flow_type", sa.String(length=64), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("valuation_amount", sa.Float(), nullable=True),
        sa.Column("valuation_asset_identifier", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_cash_flows__asse_f96866cfa8"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_cash_flows__port_1474593b56"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["valuation_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_cash_flows__valu_6cb8027c84"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_cash_flows", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_cash_flows__port_94e8dcbd30"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_cash_flows__tim_67eee2b329",
            ["time_index", "portfolio_identifier", "cash_flow_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_event_ledger",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("event_identifier", sa.String(length=64), nullable=False),
        sa.Column("event_revision", sa.String(length=64), nullable=False),
        sa.Column("record_identifier", sa.String(length=64), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("event_status", sa.String(length=32), nullable=False),
        sa.Column("phase", sa.String(length=32), nullable=False),
        sa.Column("event_sequence", sa.BigInteger(), nullable=False),
        sa.Column("record_sequence", sa.BigInteger(), nullable=False),
        sa.Column("event_record_count", sa.Integer(), nullable=False),
        sa.Column("event_digest", sa.String(length=64), nullable=False),
        sa.Column("source_identifier", sa.String(length=255), nullable=False),
        sa.Column("source_revision", sa.String(length=255), nullable=False),
        sa.Column("model_identifier", sa.String(length=255), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("supersedes_event_revision", sa.String(length=64), nullable=True),
        sa.Column("causal_event_identifiers", sa.Text(), nullable=True),
        sa.Column("input_state_identifier", sa.String(length=64), nullable=False),
        sa.Column("ledger_state_identifier", sa.String(length=64), nullable=False),
        sa.Column("terms_version", sa.String(length=255), nullable=True),
        sa.Column("valuation_references", sa.Text(), nullable=False),
        sa.Column("record_kind", sa.String(length=32), nullable=False),
        sa.Column("position_identifier", sa.String(length=255), nullable=True),
        sa.Column("obligation_identifier", sa.String(length=255), nullable=True),
        sa.Column("state_identifier", sa.String(length=255), nullable=True),
        sa.Column("asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("balance_role", sa.String(length=64), nullable=True),
        sa.Column("quantity_delta", sa.Float(), nullable=True),
        sa.Column("quantity_unit", sa.String(length=64), nullable=True),
        sa.Column("amount_delta", sa.Float(), nullable=True),
        sa.Column("amount_asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("price_asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("eligible_quantity", sa.Float(), nullable=True),
        sa.Column("recognized_pnl", sa.Float(), nullable=True),
        sa.Column("nav_before", sa.Float(), nullable=True),
        sa.Column("nav_after", sa.Float(), nullable=True),
        sa.Column("valuation_asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("state_schema_version", sa.Integer(), nullable=True),
        sa.Column("extension_payload", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["amount_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_event_ledger__am_fcbc590c36"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_event_ledger__as_5de6503f9c"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_event_ledger__po_77c9f49048"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["price_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_event_ledger__pr_fd3d50cd36"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["valuation_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_event_ledger__va_7be48f86da"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_event_ledger", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_event_ledger__po_f8172882bf"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_event_ledger__t_b46aa4fe22",
            [
                "time_index",
                "portfolio_identifier",
                "event_identifier",
                "event_revision",
                "record_identifier",
            ],
            unique=True,
        )

    op.create_table(
        "portfolio_group_membership",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("portfolio_group_uid", sa.Uuid(), nullable=False),
        sa.Column("portfolio_uid", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["portfolio_group_uid"],
            ["mainsequence_markets.portfolio_group.uid"],
            name=op.f("fk__mainsequence_markets__portfolio_group_membership_e52babce7b"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_uid"],
            ["mainsequence_markets.portfolio.uid"],
            name=op.f("fk__mainsequence_markets__portfolio_group_membership_3404ad655b"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__portfolio_group_membership")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "portfolio_group_membership", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_group_membership_13b5096a0b"),
            ["portfolio_group_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_group_membership_9c26382a01"),
            ["portfolio_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__portfolio_group_membershi_dc02018521"),
            ["portfolio_group_uid", "portfolio_uid"],
            unique=True,
        )

    op.create_table(
        "portfolio_metadata",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["unique_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_metadata__unique_c458b07a8b"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__portfolio_metadata")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_metadata", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__portfolio_metadata__uniqu_3c7a85742a"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_rebalance_state",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("rebalance_intent_id", sa.String(length=64), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("target_signal_time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event_source", sa.String(length=255), nullable=False),
        sa.Column("execution_status", sa.String(length=32), nullable=False),
        sa.Column("target_weight", sa.Float(), nullable=False),
        sa.Column("weight_before", sa.Float(), nullable=False),
        sa.Column("weight_after", sa.Float(), nullable=False),
        sa.Column("executed_weight_delta", sa.Float(), nullable=False),
        sa.Column("remaining_weight_delta", sa.Float(), nullable=False),
        sa.Column("execution_price", sa.Float(), nullable=True),
        sa.Column("executed_quantity", sa.Float(), nullable=True),
        sa.Column("executed_notional", sa.Float(), nullable=True),
        sa.Column("observed_volume", sa.Float(), nullable=True),
        sa.Column("observed_available_liquidity", sa.Float(), nullable=True),
        sa.Column("strategy_state", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_rebalance_state_bdc7d45d8b"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_rebalance_state_793a349002"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "portfolio_rebalance_state", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_rebalance_state_2916eb2ed1"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_rebalance_state_164334fc54",
            ["time_index", "portfolio_identifier", "rebalance_intent_id", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_state",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("state_identifier", sa.String(length=255), nullable=False),
        sa.Column("ledger_state_identifier", sa.String(length=64), nullable=False),
        sa.Column("originating_event_identifier", sa.String(length=64), nullable=False),
        sa.Column("state_kind", sa.String(length=32), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("balance_role", sa.String(length=64), nullable=True),
        sa.Column("quantity", sa.Float(), nullable=True),
        sa.Column("quantity_unit", sa.String(length=64), nullable=True),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("valuation_asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("is_closed", sa.Boolean(), nullable=False),
        sa.Column("extension_payload", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_state__asset_ide_d0f7dc27d0"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_state__portfolio_05ba906ecc"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["valuation_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_state__valuation_9a949b9398"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_state", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_state__portfolio_f7e19731da"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_state__time_ind_da91a663c3",
            ["time_index", "portfolio_identifier", "state_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_values",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("close", sa.Float(), nullable=True),
        sa.Column("return", sa.Float(), nullable=True),
        sa.Column("calculated_close", sa.Float(), nullable=True),
        sa.Column("close_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valuation_stale", sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_values__portfoli_973e5ea93d"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_values", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_values__portfoli_43c56afa37"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_values__time_in_67a3f51bdf",
            ["time_index", "portfolio_identifier"],
            unique=True,
        )

    op.create_table(
        "portfolio_weights",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("portfolio_identifier", sa.String(length=255), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("weight", sa.Float(), nullable=True),
        sa.Column("weight_before", sa.Float(), nullable=True),
        sa.Column("price_current", sa.Float(), nullable=True),
        sa.Column("price_before", sa.Float(), nullable=True),
        sa.Column("volume_current", sa.Float(), nullable=True),
        sa.Column("volume_before", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_weights__asset_i_d7c1d73305"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_identifier"],
            ["mainsequence_markets.portfolio.unique_identifier"],
            name=op.f("fk__mainsequence_markets__portfolio_weights__portfol_980a914b20"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("portfolio_weights", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__portfolio_weights__portfol_d52f65855b"),
            ["portfolio_identifier", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__portfolio_weights__time_i_369d07f8fc",
            ["time_index", "portfolio_identifier", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "position_set",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("account_target_allocation_uid", sa.Uuid(), nullable=False),
        sa.Column("position_set_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=255), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_target_allocation_uid"],
            ["mainsequence_markets.account_target_allocation.uid"],
            name=op.f("fk__mainsequence_markets__position_set__account_targ_b02ffd8e45"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__position_set")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("position_set", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__position_set__account_targ_696b0d1630"),
            ["account_target_allocation_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__position_set__position_set_time"),
            ["position_set_time"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__position_set__account_tar_2220cfa51c"),
            ["account_target_allocation_uid", "position_set_time"],
            unique=True,
        )

    op.create_table(
        "virtual_fund",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("unique_identifier", sa.String(length=255), nullable=False),
        sa.Column("account_uid", sa.Uuid(), nullable=False),
        sa.Column("account_target_allocation_uid", sa.Uuid(), nullable=False),
        sa.Column("target_portfolio_uid", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["account_target_allocation_uid"],
            ["mainsequence_markets.account_target_allocation.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund__account_targ_3e39ba826b"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["account_uid"],
            ["mainsequence_markets.account.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund__account_uid_44e88dfcd2"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_portfolio_uid"],
            ["mainsequence_markets.portfolio.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund__target_portf_b79a9424ac"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("uid", name=op.f("pk__mainsequence_markets__virtual_fund")),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("virtual_fund", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund__account_uid"),
            ["account_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund__target_portfolio_uid"),
            ["target_portfolio_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__virtual_fund__account_tar_786dd4d276"),
            ["account_target_allocation_uid", "target_portfolio_uid"],
            unique=True,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__virtual_fund__unique_identifier"),
            ["unique_identifier"],
            unique=True,
        )

    op.create_table(
        "account_allocation_lines",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("holdings_set_uid", sa.Uuid(), nullable=False),
        sa.Column("owner_type", sa.String(length=16), nullable=False),
        sa.Column("owner_uid", sa.Uuid(), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("account_uid", sa.Uuid(), nullable=False),
        sa.Column("virtual_fund_uid", sa.Uuid(), nullable=True),
        sa.Column("target_quantity", sa.Float(), nullable=False),
        sa.Column("target_direction", sa.SmallInteger(), nullable=False),
        sa.Column("assigned_quantity", sa.Float(), nullable=False),
        sa.Column("assigned_direction", sa.SmallInteger(), nullable=False),
        sa.Column("allocation_strategy", sa.String(length=64), nullable=False),
        sa.Column("extra_details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint(
            "(owner_type = 'fund' AND virtual_fund_uid IS NOT NULL AND owner_uid = virtual_fund_uid) OR (owner_type = 'direct' AND virtual_fund_uid IS NULL AND owner_uid = account_uid)",
            name=op.f("ck__mainsequence_markets__account_allocation_lines_52cdf95e9a"),
        ),
        sa.CheckConstraint(
            "owner_type IN ('fund', 'direct')",
            name=op.f("ck__mainsequence_markets__account_allocation_lines_37ddcd0c7a"),
        ),
        sa.CheckConstraint(
            "target_direction IN (1, -1) AND assigned_direction IN (1, -1)",
            name=op.f("ck__mainsequence_markets__account_allocation_lines_2bc8d098fd"),
        ),
        sa.CheckConstraint(
            "target_quantity >= 0 AND assigned_quantity >= 0",
            name=op.f("ck__mainsequence_markets__account_allocation_lines_6837347325"),
        ),
        sa.ForeignKeyConstraint(
            ["account_uid"],
            ["mainsequence_markets.account.uid"],
            name=op.f("fk__mainsequence_markets__account_allocation_lines_9efe2b0005"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__account_allocation_lines_e0bb2abc2a"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["holdings_set_uid"],
            ["mainsequence_markets.account_holdings_set.uid"],
            name=op.f("fk__mainsequence_markets__account_allocation_lines_b8fb3bca14"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["virtual_fund_uid"],
            ["mainsequence_markets.virtual_fund.uid"],
            name=op.f("fk__mainsequence_markets__account_allocation_lines_576cf18999"),
            ondelete="CASCADE",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "account_allocation_lines", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_allocation_lines_562d44d0fd"),
            ["virtual_fund_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_allocation_lines_64aafdc662"),
            ["account_uid", "time_index"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__account_allocation_lines_78f451253e"),
            ["holdings_set_uid"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__account_allocation_lines_e26cbb168c",
            ["time_index", "holdings_set_uid", "owner_type", "owner_uid", "asset_identifier"],
            unique=True,
        )

    op.create_table(
        "order_events",
        sa.Column("event_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("order_uid", sa.Uuid(), nullable=False),
        sa.Column("order_status", sa.String(), nullable=True),
        sa.Column("event_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["order_uid"],
            ["mainsequence_markets.order.uid"],
            name=op.f("fk__mainsequence_markets__order_events__order_uid__m_2db7593f9d"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("order_events", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order_events__order_uid__event_time"),
            ["order_uid", "event_time"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__order_events__event_time__order_uid",
            ["event_time", "order_uid"],
            unique=True,
        )

    op.create_table(
        "order_state",
        sa.Column("order_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("order_uid", sa.Uuid(), nullable=False),
        sa.Column("order_remote_id", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("filled_quantity", sa.Float(), nullable=True),
        sa.Column("filled_price", sa.Float(), nullable=True),
        sa.Column("comments", sa.String(), nullable=True),
        sa.Column("venue_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["order_uid"],
            ["mainsequence_markets.order.uid"],
            name=op.f("fk__mainsequence_markets__order_state__order_uid__ma_ad38ddb0c8"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("order_state", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__order_state__order_uid__order_time"),
            ["order_uid", "order_time"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__order_state__order_time__order_uid",
            ["order_time", "order_uid"],
            unique=True,
        )

    op.create_table(
        "target_positions",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("position_set_uid", sa.Uuid(), nullable=False),
        sa.Column("target_type", sa.String(length=32), nullable=False),
        sa.Column("target_uid", sa.Uuid(), nullable=False),
        sa.Column("asset_uid", sa.Uuid(), nullable=True),
        sa.Column("portfolio_uid", sa.Uuid(), nullable=True),
        sa.Column("weight_notional_exposure", sa.Float(), nullable=True),
        sa.Column("single_asset_quantity", sa.Float(), nullable=True),
        sa.Column("metadata_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint(
            "(target_type = 'asset' AND asset_uid IS NOT NULL AND portfolio_uid IS NULL AND target_uid = asset_uid) OR (target_type = 'portfolio' AND portfolio_uid IS NOT NULL AND asset_uid IS NULL AND target_uid = portfolio_uid)",
            name=op.f("ck__mainsequence_markets__target_positions__ck_targe_71bbee9cf2"),
        ),
        sa.CheckConstraint(
            "target_type IN ('asset', 'portfolio')",
            name=op.f("ck__mainsequence_markets__target_positions__ck_targe_e2c4e907e3"),
        ),
        sa.CheckConstraint(
            "(CASE WHEN weight_notional_exposure IS NOT NULL THEN 1 ELSE 0 END) + (CASE WHEN single_asset_quantity IS NOT NULL THEN 1 ELSE 0 END) = 1",
            name=op.f("ck__mainsequence_markets__target_positions__ck_targe_b82fa8b952"),
        ),
        sa.ForeignKeyConstraint(
            ["asset_uid"],
            ["mainsequence_markets.asset.uid"],
            name=op.f("fk__mainsequence_markets__target_positions__asset_ui_a7a8878e6b"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["portfolio_uid"],
            ["mainsequence_markets.portfolio.uid"],
            name=op.f("fk__mainsequence_markets__target_positions__portfoli_f030e28363"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["position_set_uid"],
            ["mainsequence_markets.position_set.uid"],
            name=op.f("fk__mainsequence_markets__target_positions__position_e24644265c"),
            ondelete="CASCADE",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("target_positions", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__target_positions__asset_uid"),
            ["asset_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__target_positions__portfolio_uid"),
            ["portfolio_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__target_positions__position_68555898c6"),
            ["position_set_uid", "target_type", "target_uid"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__target_positions__time_in_8c06cd5e56",
            ["time_index", "position_set_uid", "target_type", "target_uid"],
            unique=True,
        )

    op.create_table(
        "trades",
        sa.Column("trade_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("trade_identifier", sa.String(), nullable=False),
        sa.Column("account_identifier", sa.String(length=255), nullable=False),
        sa.Column("order_uid", sa.Uuid(), nullable=True),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("trade_side", sa.BigInteger(), nullable=True),
        sa.Column("quantity", sa.Float(), nullable=True),
        sa.Column("price", sa.Float(), nullable=True),
        sa.Column("commission", sa.Float(), nullable=True),
        sa.Column("commission_asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("settlement_cost", sa.Float(), nullable=True),
        sa.Column("settlement_asset_identifier", sa.String(length=255), nullable=True),
        sa.Column("comments", sa.String(), nullable=True),
        sa.Column("venue_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ["account_identifier"],
            ["mainsequence_markets.account.unique_identifier"],
            name=op.f("fk__mainsequence_markets__trades__account_identifier_c9befa9403"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__trades__asset_identifier_a64e8918ae"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["commission_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__trades__commission_asset_i_2aa6b19f63"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["order_uid", "account_identifier", "asset_identifier"],
            [
                "mainsequence_markets.order.uid",
                "mainsequence_markets.order.account_identifier",
                "mainsequence_markets.order.asset_identifier",
            ],
            name=op.f("fk__mainsequence_markets__trades__order_uid__account_fb5da4437e"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["settlement_asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__trades__settlement_asset_i_3f4b26dd91"),
            ondelete="RESTRICT",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("trades", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__trades__account_identifier_2d16e78096"),
            ["account_identifier", "trade_time"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__trades__order_uid"), ["order_uid"], unique=False
        )
        batch_op.create_index(
            "uix__mainsequence_markets__trades__trade_time__trade_identifier",
            ["trade_time", "trade_identifier"],
            unique=True,
        )

    op.create_table(
        "virtual_fund_holdings_set",
        sa.Column("uid", sa.Uuid(), nullable=False),
        sa.Column("virtual_fund_uid", sa.Uuid(), nullable=False),
        sa.Column("source_account_holdings_set_uid", sa.Uuid(), nullable=False),
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_account_holdings_set_uid"],
            ["mainsequence_markets.account_holdings_set.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund_holdings_set_25492c0e76"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["virtual_fund_uid"],
            ["mainsequence_markets.virtual_fund.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund_holdings_set_b73c4d1381"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "uid", name=op.f("pk__mainsequence_markets__virtual_fund_holdings_set")
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table(
        "virtual_fund_holdings_set", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings_set_ae9c5000d8"),
            ["virtual_fund_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings_set_bc9f508bab"),
            ["source_account_holdings_set_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("uix__mainsequence_markets__virtual_fund_holdings_set_dfb7578d85"),
            ["virtual_fund_uid", "source_account_holdings_set_uid"],
            unique=True,
        )

    op.create_table(
        "virtual_fund_holdings",
        sa.Column("time_index", sa.DateTime(timezone=True), nullable=False),
        sa.Column("virtual_fund_uid", sa.Uuid(), nullable=False),
        sa.Column("asset_identifier", sa.String(length=255), nullable=False),
        sa.Column("virtual_fund_holdings_set_uid", sa.Uuid(), nullable=False),
        sa.Column("source_account_holdings_set_uid", sa.Uuid(), nullable=False),
        sa.Column("allocated_quantity", sa.Float(), nullable=False),
        sa.Column("allocation_strategy", sa.String(length=64), nullable=False),
        sa.Column("direction", sa.SmallInteger(), nullable=False),
        sa.Column("target_trade_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("extra_details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.CheckConstraint(
            "direction IN (1, -1)",
            name=op.f("ck__mainsequence_markets__virtual_fund_holdings__ck_4c0958d88f"),
        ),
        sa.ForeignKeyConstraint(
            ["asset_identifier"],
            ["mainsequence_markets.asset.unique_identifier"],
            name=op.f("fk__mainsequence_markets__virtual_fund_holdings__ass_949f4361d0"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_account_holdings_set_uid"],
            ["mainsequence_markets.account_holdings_set.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund_holdings__sou_d5804b5008"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["virtual_fund_holdings_set_uid"],
            ["mainsequence_markets.virtual_fund_holdings_set.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund_holdings__vir_15f9fe662f"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["virtual_fund_uid"],
            ["mainsequence_markets.virtual_fund.uid"],
            name=op.f("fk__mainsequence_markets__virtual_fund_holdings__vir_e9fccca6be"),
            ondelete="CASCADE",
        ),
        schema="mainsequence_markets",
    )
    with op.batch_alter_table("virtual_fund_holdings", schema="mainsequence_markets") as batch_op:
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings__sou_1ba14b42f5"),
            ["source_account_holdings_set_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings__vir_4201526ed9"),
            ["virtual_fund_uid", "source_account_holdings_set_uid"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings__vir_e7b6b86dd3"),
            ["virtual_fund_holdings_set_uid"],
            unique=False,
        )
        batch_op.create_index(
            "uix__mainsequence_markets__virtual_fund_holdings__ti_844603830f",
            ["time_index", "virtual_fund_uid", "asset_identifier"],
            unique=True,
        )


def downgrade() -> None:
    with op.batch_alter_table("virtual_fund_holdings", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__virtual_fund_holdings__ti_844603830f")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings__vir_e7b6b86dd3")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings__vir_4201526ed9")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings__sou_1ba14b42f5")
        )

    op.drop_table("virtual_fund_holdings", schema="mainsequence_markets")
    with op.batch_alter_table(
        "virtual_fund_holdings_set", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__virtual_fund_holdings_set_dfb7578d85")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings_set_bc9f508bab")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund_holdings_set_ae9c5000d8")
        )

    op.drop_table("virtual_fund_holdings_set", schema="mainsequence_markets")
    with op.batch_alter_table("trades", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__trades__trade_time__trade_identifier")
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__trades__order_uid"))
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__trades__account_identifier_2d16e78096")
        )

    op.drop_table("trades", schema="mainsequence_markets")
    with op.batch_alter_table("target_positions", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__target_positions__time_in_8c06cd5e56")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__target_positions__position_68555898c6")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__target_positions__portfolio_uid"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__target_positions__asset_uid"))

    op.drop_table("target_positions", schema="mainsequence_markets")
    with op.batch_alter_table("order_state", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__order_state__order_time__order_uid")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__order_state__order_uid__order_time")
        )

    op.drop_table("order_state", schema="mainsequence_markets")
    with op.batch_alter_table("order_events", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__order_events__event_time__order_uid")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__order_events__order_uid__event_time")
        )

    op.drop_table("order_events", schema="mainsequence_markets")
    with op.batch_alter_table(
        "account_allocation_lines", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__account_allocation_lines_e26cbb168c")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_allocation_lines_78f451253e")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_allocation_lines_64aafdc662")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_allocation_lines_562d44d0fd")
        )

    op.drop_table("account_allocation_lines", schema="mainsequence_markets")
    with op.batch_alter_table("virtual_fund", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__virtual_fund__unique_identifier")
        )
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__virtual_fund__account_tar_786dd4d276")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__virtual_fund__target_portfolio_uid")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__virtual_fund__account_uid"))

    op.drop_table("virtual_fund", schema="mainsequence_markets")
    with op.batch_alter_table("position_set", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__position_set__account_tar_2220cfa51c")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__position_set__position_set_time"))
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__position_set__account_targ_696b0d1630")
        )

    op.drop_table("position_set", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_weights", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_weights__time_i_369d07f8fc")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_weights__portfol_d52f65855b")
        )

    op.drop_table("portfolio_weights", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_values", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_values__time_in_67a3f51bdf")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_values__portfoli_43c56afa37")
        )

    op.drop_table("portfolio_values", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_state", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_state__time_ind_da91a663c3")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_state__portfolio_f7e19731da")
        )

    op.drop_table("portfolio_state", schema="mainsequence_markets")
    with op.batch_alter_table(
        "portfolio_rebalance_state", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_rebalance_state_164334fc54")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_rebalance_state_2916eb2ed1")
        )

    op.drop_table("portfolio_rebalance_state", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_metadata", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__portfolio_metadata__uniqu_3c7a85742a")
        )

    op.drop_table("portfolio_metadata", schema="mainsequence_markets")
    with op.batch_alter_table(
        "portfolio_group_membership", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__portfolio_group_membershi_dc02018521")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_group_membership_9c26382a01")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_group_membership_13b5096a0b")
        )

    op.drop_table("portfolio_group_membership", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_event_ledger", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_event_ledger__t_b46aa4fe22")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_event_ledger__po_f8172882bf")
        )

    op.drop_table("portfolio_event_ledger", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_cash_flows", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_cash_flows__tim_67eee2b329")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_cash_flows__port_94e8dcbd30")
        )

    op.drop_table("portfolio_cash_flows", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_analytics", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_analytics__time_94eb7eb669")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__portfolio_analytics__portf_f8a5dbf992")
        )

    op.drop_table("portfolio_analytics", schema="mainsequence_markets")
    with op.batch_alter_table("order", schema="mainsequence_markets") as batch_op:
        batch_op.drop_constraint(
            batch_op.f("fk__mainsequence_markets__order__replaces_order_uid_1162980e7d"),
            type_="foreignkey",
        )
    with op.batch_alter_table("order", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__order__uid__account_ident_7fef1edaa8")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__order__replaces_order_uid"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__order__order_manager_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__order__account_identifier"))

    op.drop_table("order", schema="mainsequence_markets")
    with op.batch_alter_table("index_values__t_1m", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__index_values__t_1m__time_4a139054e2")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1m__observ_e3407f17ee")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1m__index_35c9e0be98")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1m__definition_uid")

    op.drop_table("index_values__t_1m", schema="mainsequence_markets")
    with op.batch_alter_table("index_values__t_1h", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__index_values__t_1h__time_4949a7d441")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1h__observ_fcf01560f3")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1h__index_f0ff8369b6")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1h__definition_uid")

    op.drop_table("index_values__t_1h", schema="mainsequence_markets")
    with op.batch_alter_table("index_values__t_1d", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__index_values__t_1d__time_cfea6878eb")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1d__observ_e6a0612fbf")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1d__index_6db8997aa2")
        batch_op.drop_index("ix__mainsequence_markets__index_values__t_1d__definition_uid")

    op.drop_table("index_values__t_1d", schema="mainsequence_markets")
    with op.batch_alter_table("index_values", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__index_values__time_index_0242d0bdce")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_values__observation_status")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_values__index_identi_6f1a8db05e")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__index_values__definition_uid"))

    op.drop_table("index_values", schema="mainsequence_markets")
    with op.batch_alter_table("index_formula_input", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__index_formula_input__defi_c5b1c7ba09"),
            postgresql_where=sa.text("asset_uid IS NOT NULL"),
        )
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__index_formula_input__defi_bb80f471e3"),
            postgresql_where=sa.text("component_index_uid IS NOT NULL"),
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__meta_table_uid")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__definition_uid")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_formula_input__compo_830104c1c0")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__index_formula_input__asset_uid"))

    op.drop_table("index_formula_input", schema="mainsequence_markets")
    with op.batch_alter_table("account_holdings", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__account_holdings__time_in_c55aeb8dab")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_holdings__holdings_set_uid")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_holdings__account_04f14b0290")
        )

    op.drop_table("account_holdings", schema="mainsequence_markets")
    with op.batch_alter_table("signal_weights", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__signal_weights__time_inde_5546dd2d53")
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__signal_weights__signal_uid_7fd9cc765e")
        )

    op.drop_table("signal_weights", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__portfolio__unique_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__portfolio__signal_uid"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__portfolio__published_index_uid"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__portfolio__calendar_uid"))

    op.drop_table("portfolio", schema="mainsequence_markets")
    with op.batch_alter_table("order_manager", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__order_manager__unique_identifier")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__order_manager__target_account_uid")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__order_manager__status"))

    op.drop_table("order_manager", schema="mainsequence_markets")
    with op.batch_alter_table("openfigi_asset_details", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__openfigi_asset_details__ticker"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__openfigi_asset_details__isin"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__openfigi_asset_details__figi"))

    op.drop_table("openfigi_asset_details", schema="mainsequence_markets")
    with op.batch_alter_table(
        "index_formula_definition", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__index_formula_definition_f1ac51c5c9")
        )
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__index_formula_definition_d7b1bddf20")
        )
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__index_formula_definition__index_uid"),
            postgresql_where=sa.text("status = 'active'"),
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_formula_definition__valid_from")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_formula_definition__status")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_formula_definition__index_uid")
        )

    op.drop_table("index_formula_definition", schema="mainsequence_markets")
    with op.batch_alter_table("index_fixings", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__index_fixings__time_index_8c81308bef")

    op.drop_table("index_fixings", schema="mainsequence_markets")
    with op.batch_alter_table(
        "index_dataset_availability", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__index_dataset_availabilit_cb54a9d89a")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_dataset_availability_b7604fad8e")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_dataset_availability_6349cb4308")
        )

    op.drop_table("index_dataset_availability", schema="mainsequence_markets")
    with op.batch_alter_table(
        "index_convention_details", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_convention_details__source")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__index_convention_details_71b14547d6")
        )

    op.drop_table("index_convention_details", schema="mainsequence_markets")
    with op.batch_alter_table("future_asset_details", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__unde_322b1e0eea")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__sett_20c9560298")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__margin_asset")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__future_asset_details__expires_at")
        )

    op.drop_table("future_asset_details", schema="mainsequence_markets")
    with op.batch_alter_table("external_prices", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__external_prices__time_ind_27d445c042")

    op.drop_table("external_prices", schema="mainsequence_markets")
    with op.batch_alter_table(
        "currency_spot_asset_details", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__currency_spot_asset_detai_b581778524")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__currency_spot_asset_detail_e05132bc67")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__currency_spot_asset_detail_b944f9e83a")
        )

    op.drop_table("currency_spot_asset_details", schema="mainsequence_markets")
    with op.batch_alter_table("bond_asset_details", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__bond_asset_details__status"))
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__bond_asset_details__maturity_date")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__bond_asset_details__issuer_uid"))
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__bond_asset_details__curren_8f932568e9")
        )

    op.drop_table("bond_asset_details", schema="mainsequence_markets")
    with op.batch_alter_table("asset_snapshots", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__asset_snapshots__time_ind_712e460349")

    op.drop_table("asset_snapshots", schema="mainsequence_markets")
    with op.batch_alter_table("asset_pricing_details", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__asset_pricing_details__ti_8ba10606e6")

    op.drop_table("asset_pricing_details", schema="mainsequence_markets")
    with op.batch_alter_table(
        "asset_current_pricing_details", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__asset_current_pricing_deta_b6d0d3ff5a")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__asset_current_pricing_deta_4cea65c46e")
        )

    op.drop_table("asset_current_pricing_details", schema="mainsequence_markets")
    with op.batch_alter_table(
        "asset_category_membership", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__asset_category_membership_746281113f")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__asset_category_membership__asset_uid")
        )

    op.drop_table("asset_category_membership", schema="mainsequence_markets")
    with op.batch_alter_table("asset_calendar", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__asset_calendar__calendar_uid"))

    op.drop_table("asset_calendar", schema="mainsequence_markets")
    with op.batch_alter_table(
        "account_target_allocation", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__account_target_allocation_b98d26a1ae")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_target_allocation_d7ec0241b4")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_target_allocation_c30920117b")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_target_allocation__is_active")
        )

    op.drop_table("account_target_allocation", schema="mainsequence_markets")
    with op.batch_alter_table("account_holdings_set", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__account_holdings_set__acc_f0aea4556b")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_holdings_set__time_index")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__account_holdings_set__account_uid")
        )

    op.drop_table("account_holdings_set", schema="mainsequence_markets")
    with op.batch_alter_table(
        "pricing_market_data_set_curve_binding", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__pricing_market_data_set_c_1ab0375841")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_e99b640b61")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_e35a532db8")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_97eaacd1c3")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_81bf092aad")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_cu_1f79867707")
        )

    op.drop_table("pricing_market_data_set_curve_binding", schema="mainsequence_markets")
    with op.batch_alter_table(
        "pricing_market_data_set_binding", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__pricing_market_data_set_b_4de7c851ea")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_bi_9775378cf8")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__pricing_market_data_set_bi_6828b6ae9e")
        )

    op.drop_table("pricing_market_data_set_binding", schema="mainsequence_markets")
    with op.batch_alter_table(
        "portfolio_calendar_events", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__portfolio_calendar_events_27e951a2ea")

    op.drop_table("portfolio_calendar_events", schema="mainsequence_markets")
    with op.batch_alter_table("index", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__index__unique_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__index__index_type"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__index__display_name"))

    op.drop_table("index", schema="mainsequence_markets")
    with op.batch_alter_table("discount_curves", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index("uix__mainsequence_markets__discount_curves__time_ind_c649731cbb")

    op.drop_table("discount_curves", schema="mainsequence_markets")
    with op.batch_alter_table("curve_building_details", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__curve_building_details__source"))
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__curve_building_details__qu_04ed43a427")
        )
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__curve_building_details__builder_type")
        )

    op.drop_table("curve_building_details", schema="mainsequence_markets")
    with op.batch_alter_table("calendar_session_rule", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__calendar_session_rule__ca_acc5e50512")
        )

    op.drop_table("calendar_session_rule", schema="mainsequence_markets")
    with op.batch_alter_table("calendar_exception", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__calendar_exception__calen_01b60f6c57")
        )

    op.drop_table("calendar_exception", schema="mainsequence_markets")
    with op.batch_alter_table("asset", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__asset__unique_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__asset__asset_type"))

    op.drop_table("asset", schema="mainsequence_markets")
    with op.batch_alter_table("account", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__account__unique_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__account__account_name"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__account__account_is_active"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__account__account_group_uid"))

    op.drop_table("account", schema="mainsequence_markets")
    with op.batch_alter_table("signal_metadata", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__signal_metadata__signal_uid"))

    op.drop_table("signal_metadata", schema="mainsequence_markets")
    with op.batch_alter_table(
        "rebalance_strategy_metadata", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__rebalance_strategy_metada_a1879ceef1")
        )

    op.drop_table("rebalance_strategy_metadata", schema="mainsequence_markets")
    with op.batch_alter_table("pricing_market_data_set", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__pricing_market_data_set__set_key")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__pricing_market_data_set__status"))

    op.drop_table("pricing_market_data_set", schema="mainsequence_markets")
    with op.batch_alter_table("portfolio_group", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__portfolio_group__unique_identifier")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__portfolio_group__display_name"))

    op.drop_table("portfolio_group", schema="mainsequence_markets")
    with op.batch_alter_table("issuer", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__issuer__unique_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__issuer__display_name"))

    op.drop_table("issuer", schema="mainsequence_markets")
    with op.batch_alter_table("index_type", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__index_type__index_type"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__index_type__display_name"))

    op.drop_table("index_type", schema="mainsequence_markets")
    with op.batch_alter_table("curve", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__curve__unique_identifier"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__curve__status"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__curve__source"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__curve__quote_side"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__curve__curve_type"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__curve__currency_code"))

    op.drop_table("curve", schema="mainsequence_markets")
    with op.batch_alter_table("calendar", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__calendar__unique_identifier"))
        batch_op.drop_index(
            batch_op.f("ix__mainsequence_markets__calendar__source__source_identifier")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__calendar__calendar_type"))

    op.drop_table("calendar", schema="mainsequence_markets")
    with op.batch_alter_table("asset_type", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__asset_type__asset_type"))
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__asset_type__display_name"))

    op.drop_table("asset_type", schema="mainsequence_markets")
    with op.batch_alter_table("asset_category", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__asset_category__unique_identifier")
        )
        batch_op.drop_index(batch_op.f("ix__mainsequence_markets__asset_category__display_name"))

    op.drop_table("asset_category", schema="mainsequence_markets")
    with op.batch_alter_table("account_group", schema="mainsequence_markets") as batch_op:
        batch_op.drop_index(batch_op.f("uix__mainsequence_markets__account_group__group_name"))

    op.drop_table("account_group", schema="mainsequence_markets")
    with op.batch_alter_table(
        "account_allocation_model", schema="mainsequence_markets"
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("uix__mainsequence_markets__account_allocation_model_44cc26dfa7")
        )

    op.drop_table("account_allocation_model", schema="mainsequence_markets")
