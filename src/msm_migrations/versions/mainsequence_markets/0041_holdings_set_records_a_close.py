"""A holdings set records that the account closed every position (ADR 0051, issue 185).

``ms_markets__accountholdingsset`` gains ``is_flat``, false by default. A set with no rows
is either a close or a write that never finished; the column tells them apart. Every
stored set gets false: nothing stored says that one of them was a close. The database
keeps the default, so a release still deployed during the rollout goes on writing sets.

The table has keys into it (holdings, virtual-fund holdings sets and holdings, allocation
lines), so the column is added and dropped in place and the table is never rebuilt on
SQLite: a rebuilt table is created last, and SQLite runs the actions of the keys into a
deleted row in reverse creation order (revision 0035).
"""

from alembic import op
import sqlalchemy as sa

revision: str = "0041"
down_revision: str = "0040"
branch_labels = None
depends_on = None

TABLE = "ms_markets__accountholdingsset"
COLUMN = "is_flat"


def upgrade() -> None:
    with op.batch_alter_table(TABLE, schema=None, recreate="never") as batch_op:
        batch_op.add_column(
            sa.Column(COLUMN, sa.Boolean(), server_default=sa.false(), nullable=False)
        )


def downgrade() -> None:
    with op.batch_alter_table(TABLE, schema=None, recreate="never") as batch_op:
        batch_op.drop_column(COLUMN)
