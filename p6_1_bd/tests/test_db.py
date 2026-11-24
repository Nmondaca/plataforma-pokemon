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
    try:
        bad_rows = run_checks(conn, {name: CHECKS[name]})[name]
    except (psycopg.errors.UndefinedTable, psycopg.errors.UndefinedColumn):
        conn.rollback()
        pytest.skip("la base principal aún no está migrada a head (alembic upgrade head)")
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


# --- Contra una base desechable cargada con los CSV reales (no tocan `pokedex`) ---


@pytest.mark.parametrize("name", list(CHECKS))
def test_validation_check_on_loaded_scratch_db(loaded_scratch_db, name):
    with psycopg.connect(conninfo(loaded_scratch_db)) as other:
        bad_rows = run_checks(other, {name: CHECKS[name]})[name]
    assert not bad_rows, f"{name}: {bad_rows[:5]}"


def test_load_all_committed_by_itself(loaded_scratch_db):
    """Una conexión NUEVA ve los datos: load_all hace su propio commit."""
    with psycopg.connect(conninfo(loaded_scratch_db)) as other:
        counts = other.execute("SELECT row_counts FROM load_log ORDER BY id DESC LIMIT 1")
        row_counts = counts.fetchone()[0]
        for table in ("pokemon", "natures", "items", "pokemon_forms", "item_flavor_text"):
            actual = other.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            assert actual > 0 and actual == row_counts[table], table


def test_flavor_text_is_clean_single_line(loaded_scratch_db):
    """Los textos de los juegos traen saltos de línea y guiones blandos: deben quedar limpios."""
    pattern = "[" + chr(10) + chr(12) + chr(13) + chr(0xAD) + "]|  |^ | $"
    with psycopg.connect(conninfo(loaded_scratch_db)) as other:
        for table in ("item_flavor_text", "move_flavor_text", "ability_flavor_text"):
            dirty = other.execute(
                f"SELECT count(*) FROM {table} WHERE flavor_text ~ %s", (pattern,)
            ).fetchone()[0]
            assert dirty == 0, table


def test_descriptions_views_cover_both_languages(loaded_scratch_db):
    with psycopg.connect(conninfo(loaded_scratch_db)) as other:
        for view, key in (("v_item_description", "item_id"), ("v_move_description", "move_id"),
                          ("v_ability_description", "ability_id")):
            rows = other.execute(
                f"SELECT language_id, count(*), count(DISTINCT {key}) FROM {view}"
                " GROUP BY language_id ORDER BY language_id"
            ).fetchall()
            assert [r[0] for r in rows] == [7, 9], view
            assert all(r[1] == r[2] for r in rows), f"{view}: más de una fila por id e idioma"


class _Champions:
    """Consultas de ayuda sobre las vistas de Champions de la base desechable."""

    def __init__(self, dbname: str):
        self.dbname = dbname

    def scalar(self, sql: str, params=()):
        with psycopg.connect(conninfo(self.dbname)) as other:
            return other.execute(sql, params).fetchone()[0]

    def roster_identifiers(self) -> set[str]:
        with psycopg.connect(conninfo(self.dbname)) as other:
            rows = other.execute("SELECT identifier FROM v_champions_pokemon").fetchall()
        return {r[0] for r in rows}

    def move_count(self, identifier: str) -> int:
        return self.scalar(
            "SELECT count(*) FROM v_champions_learnset l"
            " JOIN pokemon p ON p.id = l.pokemon_id WHERE p.identifier = %s",
            (identifier,),
        )


@pytest.fixture(scope="module")
def champions(loaded_scratch_db):
    return _Champions(loaded_scratch_db)


def test_champions_roster_includes_megas_and_inherits_moves(champions):
    ids = champions.roster_identifiers()
    assert {"charizard", "charizard-mega-x", "garchomp-mega-z", "salamence"} <= ids
    assert champions.move_count("garchomp-mega-z") == champions.move_count("garchomp")
    assert champions.move_count("charizard-mega-x") > 0


def test_champions_roster_covers_all_dex_species(champions):
    assert champions.scalar("SELECT count(DISTINCT species_id) FROM v_champions_pokemon") == 231


def test_champions_moves_view_is_distinct_move_ids(champions):
    assert champions.scalar("SELECT count(*) - count(DISTINCT move_id) FROM v_champions_moves") == 0
    assert champions.scalar("SELECT count(*) FROM v_champions_moves") > 0
