"""Endpoints de movimientos."""

from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, Query

from app.catalog import Catalog
from app.db import DB, uses_db
from app.deps import Pagination, get_catalog, get_lang
from app.schemas import MoveDetail, MoveListItem, Page
from app.sqlutil import (
    NAME_COLLATION,
    key_filter,
    like_patterns,
    localized_name,
    not_found,
    total_from_window,
)

router = APIRouter(prefix="/moves", tags=["moves"])

SHADOW_MOVES_MIN_ID = 10000  # movimientos oscuros de Colosseum/XD: fuera del listado

_FILTERED = f"""
WITH terms AS (
    SELECT n.move_id, n.name AS term
    FROM move_names n JOIN languages l ON l.id = n.language_id
    WHERE l.identifier IN ('es', 'en')
    UNION ALL
    SELECT id, identifier FROM moves
),
matches AS (
    SELECT move_id,
           bool_or(lower(term) = lower(%(q)s)) AS exact,
           bool_or(term ILIKE %(prefix)s)      AS is_prefix,
           max(similarity(term, %(q)s))        AS score
    FROM terms
    WHERE %(q)s::text IS NOT NULL AND (term ILIKE %(contains)s OR term %% %(q)s)
    GROUP BY move_id
)
SELECT m.*, mt.exact, mt.is_prefix, mt.score
FROM moves m
JOIN move_damage_classes dc ON dc.id = m.damage_class_id
LEFT JOIN matches mt ON mt.move_id = m.id
WHERE m.id < {SHADOW_MOVES_MIN_ID}
  AND (%(q)s::text IS NULL OR mt.move_id IS NOT NULL)
  AND (%(type_id)s::int IS NULL OR m.type_id = %(type_id)s)
  AND (%(damage_class)s::text IS NULL OR dc.identifier = %(damage_class)s)
"""


def _move_item(r: dict, catalog: Catalog, lang: str) -> dict:
    return {
        **{k: r[k] for k in ("id", "identifier", "name", "damage_class", "power", "accuracy",
                             "pp", "priority")},
        "type": catalog.types[r["type_id"]].ref(lang),
    }


@router.get("", response_model=Page[MoveListItem])
@uses_db
def list_moves(
    q: str | None = Query(None, max_length=50),
    type: str | None = Query(None, description="Identificador de tipo, p. ej. 'ground'"),
    damage_class: Literal["physical", "special", "status"] | None = None,
    page: Pagination = Depends(),
    lang: str = Depends(get_lang),
    conn: psycopg.Connection = DB,
    catalog: Catalog = Depends(get_catalog),
):
    type_id = None
    if type is not None:
        type_info = catalog.by_identifier(type.lower())
        if type_info is None:
            raise not_found("Tipo", type)
        type_id = type_info.id

    params = {**like_patterns(q), "lang": lang, "type_id": type_id,
              "damage_class": damage_class, "limit": page.limit, "offset": page.offset}
    rows = conn.execute(
        f"""SELECT f.*, count(*) OVER () AS total,
                   COALESCE(mn.name, f.identifier) AS name, dc.identifier AS damage_class
            FROM ({_FILTERED}) f
            JOIN move_damage_classes dc ON dc.id = f.damage_class_id
            {localized_name("move_names", "move_id", "f.id", "mn")}
            ORDER BY f.exact DESC NULLS LAST, f.is_prefix DESC NULLS LAST,
                     f.score DESC NULLS LAST, COALESCE(mn.name, f.identifier) {NAME_COLLATION}, f.id
            LIMIT %(limit)s OFFSET %(offset)s""",
        params,
    ).fetchall()
    total = total_from_window(
        rows, page.offset,
        lambda: conn.execute(f"SELECT count(*) AS n FROM ({_FILTERED}) f", params).fetchone()["n"],
    )
    return {"items": [_move_item(r, catalog, lang) for r in rows], "total": total,
            "limit": page.limit, "offset": page.offset}


@router.get("/{key}", response_model=MoveDetail)
@uses_db
def get_move(
    key: str,
    lang: str = Depends(get_lang),
    conn: psycopg.Connection = DB,
    catalog: Catalog = Depends(get_catalog),
):
    where, params = key_filter("m", key)
    params["lang"] = lang
    r = conn.execute(
        f"""SELECT m.*, COALESCE(mn.name, m.identifier) AS name, dc.identifier AS damage_class,
                   t.identifier AS target,
                   (SELECT count(DISTINCT pokemon_id) FROM pokemon_moves
                    WHERE move_id = m.id) AS learned_by_count
            FROM moves m
            JOIN move_damage_classes dc ON dc.id = m.damage_class_id
            JOIN move_targets t ON t.id = m.target_id
            {localized_name("move_names", "move_id", "m.id", "mn")}
            WHERE {where}""",
        params,
    ).fetchone()
    if r is None:
        raise not_found("Movimiento", key)
    return {
        **_move_item(r, catalog, lang),
        "generation": r["generation_id"],
        "target": r["target"],
        "effect_chance": r["effect_chance"],
        "learned_by_count": r["learned_by_count"],
    }
