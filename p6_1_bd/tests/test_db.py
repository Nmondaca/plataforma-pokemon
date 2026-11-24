"""Tests de integración sobre la base cargada. Se omiten si Postgres no está disponible.

Requieren: docker compose up -d && python -m ingestion.download && python -m ingestion.load
"""

import psycopg
import pytest

from ingestion.config import conninfo
from ingestion.validate import CHECKS, run_checks

pytestmark = pytest.mark.db


@pytest.fixture(scope="module")
def conn():
    try:
        connection = psycopg.connect(conninfo(), connect_timeout=3)
    except psycopg.OperationalError:
        pytest.skip("Postgres no disponible (docker compose up -d)")
    with connection:
        if connection.execute("SELECT count(*) FROM pokemon").fetchone()[0] == 0:
            pytest.skip("base vacía: ejecutar python -m ingestion.load")
        yield connection


@pytest.mark.parametrize("name", list(CHECKS))
def test_validation_check(conn, name):
    bad_rows = run_checks(conn, {name: CHECKS[name]})[name]
    assert not bad_rows, f"{name}: {bad_rows[:5]}"


def test_power_and_accuracy_never_zero(conn):
    """La ingesta normaliza los 0 de la fuente a NULL."""
    zeros = conn.execute(
        "SELECT identifier FROM moves WHERE power = 0 OR accuracy = 0"
    ).fetchall()
    assert zeros == []


def test_load_log_registers_last_load(conn):
    ref, counts = conn.execute(
        "SELECT pokeapi_ref, row_counts FROM load_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    assert ref
    assert counts["pokemon"] == conn.execute("SELECT count(*) FROM pokemon").fetchone()[0]
