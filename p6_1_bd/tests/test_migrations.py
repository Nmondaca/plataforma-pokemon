"""Tests de las migraciones Alembic sobre bases desechables."""

import psycopg
import pytest

from ingestion.config import conninfo
from ingestion.schema import (
    MIGRATIONS_DIR,
    SchemaNotReady,
    current_revision,
    downgrade,
    ensure_at_head,
    head_revision,
    upgrade,
)

pytestmark = pytest.mark.db


def test_upgrade_from_empty_reaches_head(scratch_db_disposable):
    upgrade(scratch_db_disposable)
    with psycopg.connect(conninfo(scratch_db_disposable)) as conn:
        assert current_revision(conn) == head_revision()
        assert conn.execute("SELECT to_regclass('public.pokemon')").fetchone()[0] is not None
        ensure_at_head(conn)  # no lanza


def test_ensure_at_head_explains_stamp_for_legacy_db(scratch_db_disposable):
    downgrade(scratch_db_disposable, "base")
    with psycopg.connect(conninfo(scratch_db_disposable), autocommit=True) as conn:
        conn.execute((MIGRATIONS_DIR / "sql" / "0001_base.up.sql").read_text(encoding="utf-8"))
        with pytest.raises(SchemaNotReady, match="alembic stamp 0001"):
            ensure_at_head(conn)
        conn.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    upgrade(scratch_db_disposable)  # deja la base en head


def test_upgrade_on_legacy_db_explains_stamp(scratch_db_disposable):
    with psycopg.connect(conninfo(scratch_db_disposable), autocommit=True) as conn:
        conn.execute((MIGRATIONS_DIR / "sql" / "0001_base.up.sql").read_text(encoding="utf-8"))
    with pytest.raises(RuntimeError, match="alembic stamp 0001"):
        upgrade(scratch_db_disposable)


def test_downgrade_to_base_and_back(scratch_db_disposable):
    upgrade(scratch_db_disposable)
    downgrade(scratch_db_disposable, "base")
    with psycopg.connect(conninfo(scratch_db_disposable)) as conn:
        assert conn.execute("SELECT to_regclass('public.pokemon')").fetchone()[0] is None
        assert current_revision(conn) is None
    upgrade(scratch_db_disposable)
    with psycopg.connect(conninfo(scratch_db_disposable)) as conn:
        assert current_revision(conn) == head_revision()


def test_0002_down_and_up_again(scratch_db_disposable):
    upgrade(scratch_db_disposable, "head")
    downgrade(scratch_db_disposable, "0001")
    with psycopg.connect(conninfo(scratch_db_disposable)) as conn:
        assert conn.execute("SELECT to_regclass('public.natures')").fetchone()[0] is None
        assert conn.execute(
            "SELECT count(*) FROM information_schema.columns WHERE column_name = 'showdown_id'"
        ).fetchone()[0] == 0
    upgrade(scratch_db_disposable, "head")
