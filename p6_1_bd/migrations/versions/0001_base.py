"""Esquema base de P6.1 (antes db/schema.sql)

Revision ID: 0001
Revises:
"""

from alembic import op

from ingestion.schema import LEGACY_MESSAGE, run_sql_file

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    if op.get_bind().exec_driver_sql("SELECT to_regclass('public.pokemon')").scalar() is not None:
        raise RuntimeError(LEGACY_MESSAGE)
    run_sql_file("0001_base.up.sql")


def downgrade() -> None:
    run_sql_file("0001_base.down.sql")
