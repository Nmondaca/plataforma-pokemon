"""P6.2 · API REST de solo lectura sobre la base Pokémon de P6.1.

Ejecutar (desde p6_2_api/):  uv run uvicorn app.main:app --reload --port 8000
Documentación interactiva:   http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.cache import CacheControlMiddleware
from app.catalog import Catalog
from app.config import CORS_ORIGINS
from app.db import pool
from app.routers import abilities, meta, moves, pokemon, types


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open(wait=True, timeout=10)
    with pool.connection() as conn:
        app.state.catalog = Catalog.load(conn)
    yield
    pool.close()


app = FastAPI(
    title="P6 Pokédex API",
    version="0.1.0",
    summary="Datos de Pokémon (PokéAPI) para las Pokédex web, desktop y Android.",
    description=(
        "API de solo lectura. Los nombres se entregan en el idioma pedido (`lang=es|en`) con "
        "fallback a inglés.\n\nDatos: [PokéAPI](https://pokeapi.co) (BSD-3). Pokémon y sus "
        "nombres son marcas de Nintendo, Game Freak y The Pokémon Company. Proyecto no comercial."
    ),
    lifespan=lifespan,
)
app.add_middleware(CacheControlMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["GET"], allow_headers=["*"]
)

for module in (meta, pokemon, moves, types, abilities):
    app.include_router(module.router)
