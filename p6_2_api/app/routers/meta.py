"""Salud del servicio y catálogos auxiliares."""

import psycopg
from fastapi import APIRouter, Response

from app.db import DB, pool, uses_db
from app.schemas import VersionGroup

router = APIRouter(tags=["meta"])

HEALTH_TIMEOUT_S = 3  # el pool espera 30 s por defecto: demasiado para un healthcheck


@router.get("/health", responses={503: {"description": "La base de datos no responde"}})
def health(response: Response):
    """Estado de la API y de la última carga de datos (P6.1).

    Si la base no responde devuelve 503 (no 500): así un healthcheck o un balanceador
    distinguen "servicio no disponible" de un error de programación.
    """
    try:
        with pool.connection(timeout=HEALTH_TIMEOUT_S) as conn:
            last = conn.execute(
                "SELECT pokeapi_ref, loaded_at FROM load_log ORDER BY id DESC LIMIT 1"
            ).fetchone()
    except psycopg.Error:  # incluye PoolTimeout y PoolClosed (subclases de OperationalError)
        response.status_code = 503
        return {"status": "unavailable", "data": None}
    return {"status": "ok", "data": last}


@router.get("/version-groups", response_model=list[VersionGroup])
@uses_db
def version_groups(conn: psycopg.Connection = DB):
    """Juegos (grupos de versiones), del más reciente al más antiguo."""
    return conn.execute(
        """SELECT id, identifier, generation_id AS generation
           FROM version_groups ORDER BY sort_order DESC"""
    ).fetchall()
