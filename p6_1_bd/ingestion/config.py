"""Configuración compartida de la ingesta (leída desde .env)."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # p6_1_bd/
load_dotenv(ROOT.parent / ".env")  # .env compartido en la raíz de P6

POKEAPI_REF = os.getenv("POKEAPI_REF", "master")
CSV_BASE_URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/{ref}/data/v2/csv/{name}.csv"
RAW_DIR = ROOT / "data" / "raw" / POKEAPI_REF
SCHEMA_FILE = ROOT / "db" / "schema.sql"


def conninfo() -> str:
    """Cadena de conexión para psycopg a partir de las variables PG*."""
    return (
        f"host={os.getenv('PGHOST', 'localhost')} port={os.getenv('PGPORT', '5434')} "
        f"user={os.getenv('PGUSER', 'pokedex')} password={os.getenv('PGPASSWORD', 'pokedex')} "
        f"dbname={os.getenv('PGDATABASE', 'pokedex')}"
    )
