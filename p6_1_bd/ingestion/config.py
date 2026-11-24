"""Configuración compartida de la ingesta (leída desde .env)."""

import os
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # p6_1_bd/
load_dotenv(ROOT.parent / ".env")  # .env compartido en la raíz de P6

POKEAPI_REF = os.getenv("POKEAPI_REF", "master")
CSV_BASE_URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/{ref}/data/v2/csv/{name}.csv"
RAW_DIR = ROOT / "data" / "raw" / POKEAPI_REF


def _params(dbname: str | None) -> tuple[str, str, str, str, str]:
    return (
        os.getenv("PGHOST", "localhost"),
        os.getenv("PGPORT", "5434"),
        os.getenv("PGUSER", "pokedex"),
        os.getenv("PGPASSWORD", "pokedex"),
        dbname or os.getenv("PGDATABASE", "pokedex"),
    )


def conninfo(dbname: str | None = None) -> str:
    """Cadena de conexión para psycopg a partir de las variables PG* (dbname opcional)."""
    host, port, user, password, db = _params(dbname)
    return f"host={host} port={port} user={user} password={password} dbname={db}"


def sqlalchemy_url(dbname: str | None = None) -> str:
    """URL de SQLAlchemy (driver psycopg 3) para Alembic."""
    host, port, user, password, db = _params(dbname)
    return f"postgresql+psycopg://{quote(user)}:{quote(password)}@{host}:{port}/{db}"
