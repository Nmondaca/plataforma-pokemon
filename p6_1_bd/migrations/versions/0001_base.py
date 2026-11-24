"""Esquema base de P6.1 (antes db/schema.sql)

Revision ID: 0001
Revises:
"""

from ingestion.schema import run_sql_file

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file("0001_base.up.sql")


def downgrade() -> None:
    run_sql_file("0001_base.down.sql")
