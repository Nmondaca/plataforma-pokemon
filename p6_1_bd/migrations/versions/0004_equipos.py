"""Equipos guardados en el esquema teams, que la recarga del catálogo no toca

Revision ID: 0004
Revises: 0003
"""

from ingestion.schema import run_sql_file

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file("0004_equipos.up.sql")


def downgrade() -> None:
    run_sql_file("0004_equipos.down.sql")
