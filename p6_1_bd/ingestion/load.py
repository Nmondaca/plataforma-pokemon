"""Carga los CSV descargados en Postgres.

Recarga completa en UNA transacción: SET CONSTRAINTS ALL DEFERRED, DELETE de todas las tablas de
datos en orden inverso de dependencias y COPY en orden. Los equipos guardados (esquema teams) no
se tocan: sus FK hacia el catálogo son DEFERRABLE y se revisan al commit, así que si la carga nueva
deja a un equipo apuntando a algo que ya no existe, o cualquier fila viola una restricción (FK,
CHECK, PK), se revierte todo y la base queda como estaba. Al final se registra la carga en load_log.

Uso:
    python -m ingestion.load                       # recarga los datos
    python -m ingestion.load --reset-schema        # borra y recrea el esquema (pregunta si hay
                                                   # equipos guardados) antes de cargar
    python -m ingestion.load --reset-schema --yes  # ídem, sin preguntar
"""

import argparse
import csv
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

import psycopg
from psycopg import sql

from ingestion.config import POKEAPI_REF, RAW_DIR, conninfo
from ingestion.schema import SchemaNotReady, ensure_at_head, upgrade
from ingestion.tables import TABLES, TableSpec


def read_rows(path: Path, spec: TableSpec):
    """Genera tuplas ya convertidas con las columnas del spec, en su orden."""
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c.source for c in spec.columns if c.source not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name}: faltan columnas {missing} (¿cambió el formato?)")
        seen: set[tuple[str, ...]] = set()
        for line_no, row in enumerate(reader, start=2):
            if spec.keep is not None and not spec.keep(row):
                continue
            if spec.dedupe_on:
                key = tuple(row[c] for c in spec.dedupe_on)
                if key in seen:
                    continue
                seen.add(key)
            try:
                yield tuple(c.convert(row[c.source]) for c in spec.columns)
            except ValueError as exc:
                raise ValueError(f"{path.name}:{line_no}: {exc}") from exc


def copy_table(cur: psycopg.Cursor, spec: TableSpec, raw_dir: Path) -> int:
    stmt = sql.SQL("COPY {} ({}) FROM STDIN").format(
        sql.Identifier(spec.table),
        sql.SQL(", ").join(sql.Identifier(c.db_name) for c in spec.columns),
    )
    count = 0
    with cur.copy(stmt) as copy:
        for row in read_rows(raw_dir / f"{spec.csv}.csv", spec):
            copy.write_row(row)
            count += 1
    return count


def _ask(message: str) -> bool:
    return input(message).strip().lower() in ("s", "si", "sí")


def reset_schema(
    conn: psycopg.Connection,
    *,
    assume_yes: bool = False,
    confirm: Callable[[str], bool] = _ask,
) -> bool:
    """Borra los esquemas teams y public y los recrea con las migraciones (en la base de esta
    conexión).

    Si hay equipos guardados pide confirmación; sin terminal interactiva no borra nada salvo
    assume_yes. Devuelve False si se canceló (no se borró nada).
    """
    with conn.transaction():
        n_teams = 0
        if conn.execute("SELECT to_regclass('teams.team')").fetchone()[0] is not None:
            n_teams = conn.execute("SELECT count(*) FROM teams.team").fetchone()[0]
        if n_teams and not assume_yes:
            message = f"Se borrarán {n_teams} equipos guardados. ¿Continuar? [s/N] "
            if not sys.stdin.isatty() or not confirm(message):
                return False
        conn.execute("DROP SCHEMA IF EXISTS teams CASCADE")
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
    upgrade(conn.info.dbname)
    return True


def load_all(conn: psycopg.Connection, raw_dir: Path = RAW_DIR) -> dict[str, int]:
    if not raw_dir.exists():
        raise FileNotFoundError(f"{raw_dir} no existe: ejecuta antes python -m ingestion.download")
    start = time.perf_counter()
    counts: dict[str, int] = {}
    with conn.transaction(), conn.cursor() as cur:
        ensure_at_head(conn)  # dentro de la transacción: load_all hace su propio commit
        # Las FK de teams hacia el catálogo se revisan al commit; las del catálogo siguen
        # inmediatas, por eso se vacía en orden inverso de dependencias. (TRUNCATE no sirve:
        # rechaza vaciar tablas referenciadas desde teams sin vaciar también teams.)
        cur.execute("SET CONSTRAINTS ALL DEFERRED")
        for spec in reversed(TABLES):
            cur.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(spec.table)))
        for spec in TABLES:
            counts[spec.table] = copy_table(cur, spec, raw_dir)
            print(f"  {spec.table:<24} {counts[spec.table]:>9,}")
        # Tras una carga masiva el planificador no tiene estadísticas y elige barridos secuenciales.
        cur.execute("ANALYZE")
        cur.execute(
            "INSERT INTO load_log (pokeapi_ref, row_counts, duration_s) VALUES (%s, %s, %s)",
            (POKEAPI_REF, json.dumps(counts), round(time.perf_counter() - start, 2)),
        )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reset-schema", action="store_true",
                        help="borra y recrea el esquema con las migraciones de Alembic")
    parser.add_argument("--yes", action="store_true",
                        help="con --reset-schema, no pide confirmación si hay equipos guardados")
    args = parser.parse_args()

    try:
        with psycopg.connect(conninfo()) as conn:
            if args.reset_schema:
                if not reset_schema(conn, assume_yes=args.yes):
                    sys.exit("cancelado: no se borró nada "
                             "(para confirmar sin preguntar, usa --yes)")
                print("esquema recreado")
            t0 = time.perf_counter()
            counts = load_all(conn)
            print(f"{sum(counts.values()):,} filas en {time.perf_counter() - t0:.1f} s "
                  f"(PokeAPI ref {POKEAPI_REF[:12]})")
    except SchemaNotReady as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
