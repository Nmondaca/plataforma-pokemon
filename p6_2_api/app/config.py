"""Configuración de la API (desde el .env compartido en la raíz de P6)."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent  # p6_2_api/
load_dotenv(ROOT.parent / ".env")

CONNINFO = (
    f"host={os.getenv('PGHOST', 'localhost')} port={os.getenv('PGPORT', '5434')} "
    f"user={os.getenv('PGUSER', 'pokedex')} password={os.getenv('PGPASSWORD', 'pokedex')} "
    f"dbname={os.getenv('PGDATABASE', 'pokedex')}"
)

# Sprites oficiales servidos por el repo PokeAPI/sprites (no se copian a este proyecto).
SPRITES_BASE_URL = os.getenv(
    "SPRITES_BASE_URL", "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon"
)

# Orígenes permitidos por CORS (la Pokédex web de P6.3 corre en localhost:3000).
CORS_ORIGINS = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()
]

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
