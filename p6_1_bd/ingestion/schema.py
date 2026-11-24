"""Migraciones de esquema con Alembic (SQL explícito en migrations/sql/)."""

import psycopg
from alembic import command, op
from alembic.config import Config
from alembic.script import ScriptDirectory

from ingestion.config import ROOT, sqlalchemy_url

MIGRATIONS_DIR = ROOT / "migrations"


class SchemaNotReady(RuntimeError):
    """La base no está en la última revisión del esquema."""


def alembic_config(dbname: str | None = None) -> Config:
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(MIGRATIONS_DIR))
    # '%' se escapa porque ConfigParser interpola
    cfg.set_main_option("sqlalchemy.url", sqlalchemy_url(dbname).replace("%", "%%"))
    return cfg


def upgrade(dbname: str | None = None, revision: str = "head") -> None:
    command.upgrade(alembic_config(dbname), revision)


def downgrade(dbname: str | None, revision: str) -> None:
    command.downgrade(alembic_config(dbname), revision)


def head_revision() -> str:
    return ScriptDirectory.from_config(alembic_config()).get_current_head()


def current_revision(conn: psycopg.Connection) -> str | None:
    """Revisión aplicada en la base, o None si no existe alembic_version."""
    if conn.execute("SELECT to_regclass('public.alembic_version')").fetchone()[0] is None:
        return None
    row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
    return row[0] if row else None


def ensure_at_head(conn: psycopg.Connection) -> None:
    current = current_revision(conn)
    head = head_revision()
    if current == head:
        return
    if current is None:
        if conn.execute("SELECT to_regclass('public.pokemon')").fetchone()[0] is not None:
            raise SchemaNotReady(
                "La base tiene el esquema anterior a Alembic. Ejecuta "
                "'uv run alembic stamp 0001' y luego 'uv run alembic upgrade head'."
            )
        raise SchemaNotReady("La base está vacía. Ejecuta 'uv run alembic upgrade head'.")
    raise SchemaNotReady(
        f"El esquema está en la revisión {current} y la última es {head}. "
        "Ejecuta 'uv run alembic upgrade head'."
    )


def run_sql_file(name: str) -> None:
    """Ejecuta migrations/sql/<name> dentro de una revisión.

    Usa la conexión psycopg sin parámetros para que '%' y ':' del SQL no se interpreten.
    """
    script = (MIGRATIONS_DIR / "sql" / name).read_text(encoding="utf-8")
    op.get_bind().connection.driver_connection.execute(script)
