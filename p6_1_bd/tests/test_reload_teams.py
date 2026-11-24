"""Equipos guardados (esquema teams): sobreviven a la recarga del catálogo y a un reset cancelado.

Todos los tests escriben solo en bases desechables. Los que guardan un equipo lo borran al final
(fixture conn) para no afectar a los demás tests que comparten loaded_scratch_db.
"""

import csv
import shutil

import psycopg
import pytest

from ingestion.config import RAW_DIR, conninfo
from ingestion.load import load_all, reset_schema
from ingestion.schema import ensure_at_head
from ingestion.tables import TABLES

pytestmark = pytest.mark.db

STAT_POINTS = {"hp": 4, "attack": 252, "speed": 252, "defense": 0}


@pytest.fixture
def conn(loaded_scratch_db):
    """Conexión autocommit a la base cargada; borra los equipos al terminar."""
    with psycopg.connect(conninfo(loaded_scratch_db), autocommit=True) as connection:
        try:
            yield connection
        finally:
            connection.execute("DELETE FROM teams.team")


def _id(conn, table: str, identifier: str) -> int:
    return conn.execute(
        f"SELECT id FROM {table} WHERE identifier = %s", (identifier,)
    ).fetchone()[0]


def save_team(conn) -> int:
    """Charizard con Mar Llamas, Charizardita X, Firme, Lanzallamas y 4 stats con puntos."""
    with conn.transaction():
        team_id = conn.execute(
            "INSERT INTO teams.team (name) VALUES ('prueba') RETURNING id"
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO teams.member (team_id, slot, pokemon_id, ability_id, item_id, nature_id)"
            " VALUES (%s, 1, 6, %s, %s, %s)",
            (team_id, _id(conn, "abilities", "blaze"), _id(conn, "items", "charizardite-x"),
             _id(conn, "natures", "adamant")),
        )
        conn.execute(
            "INSERT INTO teams.member_move (team_id, slot, move_slot, move_id)"
            " VALUES (%s, 1, 1, %s)",
            (team_id, _id(conn, "moves", "flamethrower")),
        )
        for stat, points in STAT_POINTS.items():
            conn.execute(
                "INSERT INTO teams.member_stat (team_id, slot, stat_id, points)"
                " VALUES (%s, 1, %s, %s)",
                (team_id, _id(conn, "stats", stat), points),
            )
    return team_id


def team_snapshot(conn, team_id: int) -> dict[str, list[tuple]]:
    return {
        table: conn.execute(
            f"SELECT * FROM teams.{table} WHERE team_id = %s ORDER BY 1, 2, 3", (team_id,)
        ).fetchall()
        for table in ("member", "member_move", "member_stat")
    }


def copy_raw_without(tmp_path, nature_id: int):
    """Copia los CSV de RAW_DIR quitando la naturaleza indicada y sus nombres."""
    for spec in TABLES:
        name = f"{spec.csv}.csv"
        column = {"natures": "id", "nature_names": "nature_id"}.get(spec.csv)
        if column is None:
            shutil.copyfile(RAW_DIR / name, tmp_path / name)
            continue
        with (RAW_DIR / name).open(encoding="utf-8", newline="") as src, \
                (tmp_path / name).open("w", encoding="utf-8", newline="") as dst:
            reader = csv.DictReader(src)
            writer = csv.DictWriter(dst, fieldnames=reader.fieldnames)
            writer.writeheader()
            writer.writerows(r for r in reader if int(r[column]) != nature_id)
    return tmp_path


def test_team_survives_two_reloads(conn):
    team_id = save_team(conn)
    expected = team_snapshot(conn, team_id)
    assert all(expected.values())
    load_all(conn)
    load_all(conn)
    assert team_snapshot(conn, team_id) == expected


def test_reload_that_orphans_a_team_rolls_back(conn, tmp_path):
    team_id = save_team(conn)
    expected = team_snapshot(conn, team_id)
    raw = copy_raw_without(tmp_path, nature_id=_id(conn, "natures", "adamant"))
    before = conn.execute("SELECT row_counts FROM load_log ORDER BY id DESC LIMIT 1").fetchone()
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        load_all(conn, raw)
    assert team_snapshot(conn, team_id) == expected
    assert conn.execute("SELECT count(*) FROM natures").fetchone()[0] == 25
    assert conn.execute(
        "SELECT row_counts FROM load_log ORDER BY id DESC LIMIT 1"
    ).fetchone() == before


def test_battle_only_form_rejected_on_insert_and_update(conn):
    team_id = save_team(conn)
    with pytest.raises(psycopg.errors.CheckViolation, match="solo de combate"):
        conn.execute(
            "UPDATE teams.member SET pokemon_id = %s WHERE team_id = %s AND slot = 1",
            (_id(conn, "pokemon", "charizard-mega-x"), team_id),
        )
    with pytest.raises(psycopg.errors.CheckViolation, match="solo de combate"):
        conn.execute(
            "INSERT INTO teams.member (team_id, slot, pokemon_id, ability_id, nature_id)"
            " VALUES (%s, 2, %s, %s, %s)",
            (team_id, _id(conn, "pokemon", "aegislash-blade"),
             _id(conn, "abilities", "stance-change"), _id(conn, "natures", "adamant")),
        )


def test_reset_schema_without_tty_keeps_teams(conn, monkeypatch):
    save_team(conn)
    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    assert reset_schema(conn) is False
    assert conn.execute("SELECT count(*) FROM teams.team").fetchone()[0] == 1
    assert conn.execute("SELECT count(*) FROM pokemon").fetchone()[0] > 0


def test_reset_schema_asks_and_respects_no(conn, monkeypatch):
    save_team(conn)
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    prompts = []
    assert reset_schema(conn, confirm=lambda msg: prompts.append(msg) or False) is False
    assert prompts == ["Se borrarán 1 equipos guardados. ¿Continuar? [s/N] "]
    assert conn.execute("SELECT count(*) FROM teams.team").fetchone()[0] == 1


def test_reset_schema_with_yes_wipes_everything(scratch_db_disposable):
    # usa su propia base desechable (no la compartida): reset deja la base vacía en head
    with psycopg.connect(conninfo(scratch_db_disposable), autocommit=True) as conn:
        assert reset_schema(conn, assume_yes=True) is True
        assert conn.execute("SELECT count(*) FROM teams.team").fetchone()[0] == 0
        ensure_at_head(conn)
