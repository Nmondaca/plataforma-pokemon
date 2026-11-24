"""Salud del servicio y catálogos auxiliares."""

import psycopg
from fastapi import APIRouter

from app.db import DB, uses_db
from app.schemas import VersionGroup

router = APIRouter(tags=["meta"])


@router.get("/health")
@uses_db
def health(conn: psycopg.Connection = DB):
    """Estado de la API y de la última carga de datos (P6.1)."""
    last = conn.execute(
        "SELECT pokeapi_ref, loaded_at FROM load_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return {"status": "ok", "data": last}


@router.get("/version-groups", response_model=list[VersionGroup])
@uses_db
def version_groups(conn: psycopg.Connection = DB):
    """Juegos (grupos de versiones), del más reciente al más antiguo."""
    return conn.execute(
        """SELECT id, identifier, generation_id AS generation
           FROM version_groups ORDER BY sort_order DESC"""
    ).fetchall()
