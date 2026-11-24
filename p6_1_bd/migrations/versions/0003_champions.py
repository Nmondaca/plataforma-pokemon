"""Vistas de la lista de Champions: Pokémon, movimientos por Pokémon y movimientos disponibles

Revision ID: 0003
Revises: 0002
"""

from ingestion.schema import run_sql_file

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    run_sql_file("0003_champions.up.sql")


def downgrade() -> None:
    run_sql_file("0003_champions.down.sql")
