"""Carga los CSV descargados en Postgres.

Recarga completa en UNA transacción: TRUNCATE de todas las tablas de datos y COPY en orden de
dependencias. Si cualquier fila viola una restricción (FK, CHECK, PK), se revierte todo y la base
queda como estaba. Al final se registra la carga en load_log.

Uso:
    python -m ingestion.load                 # recarga los datos
    python -m ingestion.load --reset-schema  # borra y recrea el esquema antes de cargar
"""

import argparse
import csv
import json
import time
from pathlib import Path

import psycopg
from psycopg import sql

from ingestion.config import POKEAPI_REF, RAW_DIR, conninfo
from ingestion.schema import ensure_at_head, upgrade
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


def reset_schema(conn: psycopg.Connection) -> None:
    """Borra el esquema public y lo recrea con las migraciones (en la base de esta conexión)."""
    with conn.transaction():
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")
    upgrade(conn.info.dbname)


def load_all(conn: psycopg.Connection, raw_dir: Path = RAW_DIR) -> dict[str, int]:
    if not raw_dir.exists():
        raise FileNotFoundError(f"{raw_dir} no existe: ejecuta antes python -m ingestion.download")
    start = time.perf_counter()
    counts: dict[str, int] = {}
    with conn.transaction(), conn.cursor() as cur:
        ensure_at_head(conn)  # dentro de la transacción: load_all hace su propio commit
        cur.execute(sql.SQL("TRUNCATE {}").format(
            sql.SQL(", ").join(sql.Identifier(s.table) for s in TABLES)
        ))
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
    args = parser.parse_args()

    with psycopg.connect(conninfo()) as conn:
        if args.reset_schema:
            reset_schema(conn)
            print("esquema recreado")
        t0 = time.perf_counter()
        counts = load_all(conn)
        print(f"{sum(counts.values()):,} filas en {time.perf_counter() - t0:.1f} s "
              f"(PokeAPI ref {POKEAPI_REF[:12]})")


if __name__ == "__main__":
    main()
