"""Exporta un snapshot SQLite de solo lectura para el modo offline de las apps nativas
(P6.4 desktop, P6.5 Android).

Diseño híbrido:
* Fichas y listados se guardan como documentos JSON IDÉNTICOS a las respuestas de la API
  (se generan con la propia app FastAPI, en proceso). Así los clientes deserializan los mismos
  modelos online y offline, y no se duplica en cada cliente la lógica de debilidades,
  cadenas evolutivas o fallback de idioma.
* Los learnsets se guardan normalizados (pokemon_moves + catálogo de movimientos): como JSON
  por juego ocuparían ~150 MB (12 mil combinaciones Pokémon/juego); normalizados, unos pocos MB.
  El cliente arma la misma forma `Learnset` que devuelve la API.

Uso (desde p6_2_api/, con la base de P6.1 levantada):
    uv run python -m snapshot.export [--out ../data/pokedex_snapshot.sqlite]
"""

import argparse
import json
import sqlite3
import time
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from fastapi.testclient import TestClient
from psycopg.rows import dict_row

from app.config import CONNINFO, ROOT
from app.main import app

SCHEMA_VERSION = 1
DEFAULT_OUT = ROOT.parent / "data" / "pokedex_snapshot.sqlite"
LANG = "es"
PAGE = 200

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE documents (key TEXT PRIMARY KEY, json TEXT NOT NULL);
CREATE TABLE pokemon (
    id INTEGER PRIMARY KEY,
    identifier TEXT NOT NULL UNIQUE,
    species_id INTEGER NOT NULL,
    is_default INTEGER NOT NULL,
    generation INTEGER NOT NULL,
    base_total INTEGER NOT NULL,
    name TEXT NOT NULL,          -- en el idioma del snapshot (es)
    name_en TEXT NOT NULL,       -- para buscar también en inglés
    type_1 TEXT NOT NULL,
    type_2 TEXT,
    list_json TEXT NOT NULL,     -- = item de GET /pokemon
    detail_json TEXT NOT NULL    -- = GET /pokemon/{id}
);
CREATE TABLE version_groups (id INTEGER PRIMARY KEY, identifier TEXT NOT NULL UNIQUE,
                             sort_order INTEGER NOT NULL);
CREATE TABLE learn_methods (id INTEGER PRIMARY KEY, identifier TEXT NOT NULL UNIQUE);
CREATE TABLE moves (
    id INTEGER PRIMARY KEY, identifier TEXT NOT NULL, name TEXT NOT NULL,
    type_id INTEGER NOT NULL, damage_class TEXT NOT NULL,
    power INTEGER, accuracy INTEGER, pp INTEGER
);
CREATE TABLE pokemon_moves (
    pokemon_id INTEGER NOT NULL, version_group_id INTEGER NOT NULL, move_id INTEGER NOT NULL,
    learn_method_id INTEGER NOT NULL, level INTEGER NOT NULL
);
CREATE INDEX pokemon_moves_lookup ON pokemon_moves (pokemon_id, version_group_id);
"""


def _get(client: TestClient, url: str, **params) -> dict | list:
    resp = client.get(url, params={"lang": LANG, **params})
    resp.raise_for_status()
    return resp.json()


def _all_pokemon(client: TestClient, lang: str) -> list[dict]:
    items, offset = [], 0
    while True:
        page = _get(client, "/pokemon", include_forms=True, limit=PAGE, offset=offset, lang=lang)
        items += page["items"]
        offset += PAGE
        if offset >= page["total"]:
            return items


def export(out: Path) -> dict[str, int]:
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    counts: dict[str, int] = {}

    # closing(): el context manager de sqlite3 solo hace commit, no cierra (y Windows no
    # permite reemplazar un archivo abierto).
    with TestClient(app) as client, closing(sqlite3.connect(tmp)) as lite, lite:
        lite.executescript(SCHEMA)

        # --- Documentos pequeños (catálogos) ---
        for key, url in [("types", "/types"), ("efficacy", "/types/efficacy"),
                         ("version_groups", "/version-groups")]:
            lite.execute("INSERT INTO documents VALUES (?, ?)",
                         (key, json.dumps(_get(client, url), ensure_ascii=False)))
        # Todos los tipos, incluidos los no jugables (shadow, unknown): aparecen en learnsets
        # antiguos (Colosseum/XD) y /types solo lista los 18 jugables.
        all_types = [t.ref(LANG) for t in client.app.state.catalog.types.values()]
        lite.execute("INSERT INTO documents VALUES (?, ?)",
                     ("all_types", json.dumps(all_types, ensure_ascii=False)))

        # --- Pokémon: item de listado + ficha completa, tal cual los entrega la API ---
        names_en = {p["id"]: p["name"] for p in _all_pokemon(client, "en")}
        items = _all_pokemon(client, LANG)
        for item in items:
            detail = _get(client, f"/pokemon/{item['id']}")
            types = [t["identifier"] for t in item["types"]]
            lite.execute(
                "INSERT INTO pokemon VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (item["id"], item["identifier"], item["species_id"], int(item["is_default"]),
                 detail["generation"], item["base_total"], item["name"], names_en[item["id"]],
                 types[0], types[1] if len(types) > 1 else None,
                 json.dumps(item, ensure_ascii=False), json.dumps(detail, ensure_ascii=False)),
            )
        counts["pokemon"] = len(items)

        # --- Learnsets normalizados (directo de Postgres: no hay endpoint "en bruto") ---
        with psycopg.connect(CONNINFO, row_factory=dict_row) as pg:
            lite.executemany(
                "INSERT INTO version_groups VALUES (:id, :identifier, :sort_order)",
                pg.execute("SELECT id, identifier, sort_order FROM version_groups").fetchall())
            lite.executemany(
                "INSERT INTO learn_methods VALUES (:id, :identifier)",
                pg.execute("SELECT id, identifier FROM move_learn_methods").fetchall())
            moves = pg.execute("""
                SELECT m.id, m.identifier, COALESCE(mn.name, m.identifier) AS name, m.type_id,
                       dc.identifier AS damage_class, m.power, m.accuracy, m.pp
                FROM moves m
                JOIN move_damage_classes dc ON dc.id = m.damage_class_id
                LEFT JOIN LATERAL (
                    SELECT n.name FROM move_names n JOIN languages l ON l.id = n.language_id
                    WHERE n.move_id = m.id AND l.identifier IN (%(lang)s, 'en')
                    ORDER BY l.identifier = %(lang)s DESC LIMIT 1) mn ON true
            """, {"lang": LANG}).fetchall()
            lite.executemany(
                "INSERT INTO moves VALUES (:id, :identifier, :name, :type_id, :damage_class, "
                ":power, :accuracy, :pp)", moves)
            counts["moves"] = len(moves)
            with pg.cursor(row_factory=psycopg.rows.tuple_row) as cur:
                cur.execute("""SELECT pokemon_id, version_group_id, move_id, learn_method_id, level
                               FROM pokemon_moves""")
                rows = cur.fetchall()
            lite.executemany("INSERT INTO pokemon_moves VALUES (?,?,?,?,?)", rows)
            counts["pokemon_moves"] = len(rows)
            last_load = pg.execute(
                "SELECT pokeapi_ref FROM load_log ORDER BY id DESC LIMIT 1").fetchone()
            pokeapi_ref = last_load["pokeapi_ref"]

        meta = {"schema_version": str(SCHEMA_VERSION), "lang": LANG, "pokeapi_ref": pokeapi_ref,
                "exported_at": datetime.now(UTC).isoformat(), "api_version": app.version}
        lite.executemany("INSERT INTO meta VALUES (?, ?)", meta.items())

    with closing(sqlite3.connect(tmp)) as lite:
        lite.execute("VACUUM")
    tmp.replace(out)  # reemplazo atómico: una app abierta nunca ve un snapshot a medias
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    t0 = time.perf_counter()
    counts = export(args.out)
    size_mb = args.out.stat().st_size / 1e6
    print(f"{args.out} ({size_mb:.1f} MB) en {time.perf_counter() - t0:.1f} s: {counts}")


if __name__ == "__main__":
    main()
