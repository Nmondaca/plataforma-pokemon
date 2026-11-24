"""Fixtures compartidas: bases desechables para tests que escriben en la base."""

import uuid

import psycopg
import pytest
from psycopg import sql

from ingestion.config import RAW_DIR, conninfo
from ingestion.load import load_all
from ingestion.schema import upgrade
from ingestion.tables import TABLES


def _crear_base_desechable():
    """Crea p6_test_<uuid8> y la borra al terminar; se omite si Postgres no responde."""
    try:
        admin = psycopg.connect(conninfo(), autocommit=True, connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("Postgres no disponible (docker compose up -d)")
    name = f"p6_test_{uuid.uuid4().hex[:8]}"
    with admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            yield name
        finally:
            admin.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
            )


@pytest.fixture(scope="session")
def scratch_db():
    """Base desechable por sesión (para tests que cargan datos)."""
    yield from _crear_base_desechable()


@pytest.fixture
def scratch_db_disposable():
    """Base desechable por test (para tests de migraciones)."""
    yield from _crear_base_desechable()


@pytest.fixture(scope="session")
def loaded_scratch_db(scratch_db) -> str:
    """Base desechable de sesión migrada a head y con los CSV reales cargados."""
    faltan = [s.csv for s in TABLES if not (RAW_DIR / f"{s.csv}.csv").exists()]
    if faltan:
        pytest.skip(f"faltan CSV en {RAW_DIR} (python -m ingestion.download): {faltan[:3]}")
    upgrade(scratch_db)
    with psycopg.connect(conninfo(scratch_db)) as conn:
        load_all(conn, RAW_DIR)
    return scratch_db
