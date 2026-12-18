"""Endpoints de Pokémon: listado con búsqueda, ficha y movimientos aprendibles."""

from typing import Literal

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query

from app.catalog import Catalog
from app.db import DB, uses_db
from app.deps import Pagination, get_catalog, get_lang
from app.schemas import Learnset, Page, PokemonDetail, PokemonListItem
from app.sqlutil import (
    NAME_COLLATION,
    key_filter,
    like_patterns,
    localized_name,
    not_found,
    sprites,
    total_from_window,
)

router = APIRouter(prefix="/pokemon", tags=["pokemon"])

# Candidatos del listado. Con búsqueda (q), un Pokémon califica si alguno de sus términos
# (nombre es/en o identificador) contiene el texto o es parecido por trigramas (typos).
_FILTERED = """
WITH matches AS (
    SELECT pokemon_id,
           bool_or(lower(term) = lower(%(q)s)) AS exact,
           bool_or(term ILIKE %(prefix)s)      AS is_prefix,
           max(similarity(term, %(q)s))        AS score
    FROM v_pokemon_search_terms
    WHERE %(q)s::text IS NOT NULL AND (term ILIKE %(contains)s OR term %% %(q)s)
    GROUP BY pokemon_id
)
SELECT p.id, p.identifier, p.species_id, p.is_default, m.exact, m.is_prefix, m.score
FROM pokemon p
JOIN pokemon_species s ON s.id = p.species_id
LEFT JOIN matches m ON m.pokemon_id = p.id
WHERE (%(include_forms)s OR p.is_default)
  AND (%(q)s::text IS NULL OR m.pokemon_id IS NOT NULL)
  AND (%(type_id)s::int IS NULL OR EXISTS (
        SELECT 1 FROM pokemon_types pt WHERE pt.pokemon_id = p.id AND pt.type_id = %(type_id)s))
  AND (%(generation)s::int IS NULL OR s.generation_id = %(generation)s)
"""

_SORTS = {
    "dex": "f.species_id, f.is_default DESC, f.id",
    "name": f"COALESCE(sn.name, f.identifier) {NAME_COLLATION}, f.id",
    "base_total": "base_total DESC, f.species_id, f.id",
}


@router.get("", response_model=Page[PokemonListItem])
@uses_db
def list_pokemon(
    q: str | None = Query(None, max_length=50, description="Búsqueda por nombre (tolera typos)"),
    type: str | None = Query(None, description="Identificador de tipo, p. ej. 'fire'"),
    generation: int | None = Query(None, ge=1, le=9),
    include_forms: bool = Query(False, description="Incluir megas, gigamax y otras formas"),
    sort: Literal["dex", "name", "base_total"] = "dex",
    page: Pagination = Depends(),
    lang: str = Depends(get_lang),
    conn: psycopg.Connection = DB,
    catalog: Catalog = Depends(get_catalog),
):
    """Listado paginado. Con `q`, los resultados se ordenan por relevancia (exacto, prefijo,
    similitud) antes que por el criterio de `sort`."""
    type_id = None
    if type is not None:
        type_info = catalog.by_identifier(type.lower())
        if type_info is None:
            raise not_found("Tipo", type)
        type_id = type_info.id

    params = {
        **like_patterns(q), "lang": lang, "include_forms": include_forms,
        "type_id": type_id, "generation": generation,
        "limit": page.limit, "offset": page.offset,
    }
    rows = conn.execute(
        f"""
        SELECT f.id, f.identifier, f.species_id, f.is_default,
               count(*) OVER () AS total,
               COALESCE(sn.name, f.identifier) AS name,
               ARRAY(SELECT type_id FROM pokemon_types
                     WHERE pokemon_id = f.id ORDER BY slot) AS type_ids,
               (SELECT sum(base_stat) FROM pokemon_stats WHERE pokemon_id = f.id) AS base_total
        FROM ({_FILTERED}) f
        {localized_name("pokemon_species_names", "species_id", "f.species_id", "sn")}
        ORDER BY f.exact DESC NULLS LAST, f.is_prefix DESC NULLS LAST, f.score DESC NULLS LAST,
                 {_SORTS[sort]}
        LIMIT %(limit)s OFFSET %(offset)s
        """,
        params,
    ).fetchall()
    total = total_from_window(
        rows, page.offset,
        lambda: conn.execute(f"SELECT count(*) AS n FROM ({_FILTERED}) f", params).fetchone()["n"],
    )

    items = [
        {
            **{k: r[k] for k in ("id", "identifier", "name", "species_id", "is_default",
                                 "base_total")},
            "types": [catalog.types[t].ref(lang) for t in r["type_ids"]],
            "sprites": sprites(r["id"]),
        }
        for r in rows
    ]
    return {"items": items, "total": total, "limit": page.limit, "offset": page.offset}


@router.get("/{key}", response_model=PokemonDetail)
@uses_db
def get_pokemon(
    key: str,
    lang: str = Depends(get_lang),
    conn: psycopg.Connection = DB,
    catalog: Catalog = Depends(get_catalog),
):
    """Ficha completa por id (`/pokemon/25`) o identificador (`/pokemon/pikachu`)."""
    where, params = key_filter("p", key)
    params["lang"] = lang
    base = conn.execute(
        f"""
        SELECT p.id, p.identifier, p.species_id, p.is_default, p.height_dm, p.weight_hg,
               p.base_experience, s.generation_id, s.capture_rate, s.gender_rate, s.is_baby,
               s.is_legendary, s.is_mythical, s.evolution_chain_id,
               COALESCE(sn.name, p.identifier) AS name, sn.genus
        FROM pokemon p
        JOIN pokemon_species s ON s.id = p.species_id
        {localized_name("pokemon_species_names", "species_id", "p.species_id", "sn", ", n.genus")}
        WHERE {where}
        """,
        params,
    ).fetchone()
    if base is None:
        raise not_found("Pokémon", key)

    pid = {"id": base["id"], "lang": lang}
    type_ids = [r["type_id"] for r in conn.execute(
        "SELECT type_id FROM pokemon_types WHERE pokemon_id = %(id)s ORDER BY slot", pid)]
    stats = conn.execute(
        """SELECT s.identifier, ps.base_stat, ps.effort
           FROM pokemon_stats ps JOIN stats s ON s.id = ps.stat_id
           WHERE ps.pokemon_id = %(id)s ORDER BY s.id""", pid).fetchall()
    abilities = conn.execute(
        f"""SELECT a.id, a.identifier, COALESCE(an.name, a.identifier) AS name,
                   pa.is_hidden, pa.slot
            FROM pokemon_abilities pa JOIN abilities a ON a.id = pa.ability_id
            {localized_name("ability_names", "ability_id", "a.id", "an")}
            WHERE pa.pokemon_id = %(id)s ORDER BY pa.slot""", pid).fetchall()
    varieties = conn.execute(
        """SELECT id, identifier, is_default FROM pokemon
           WHERE species_id = %(species_id)s ORDER BY is_default DESC, id""",
        {"species_id": base["species_id"]}).fetchall()
    chain = conn.execute(
        f"""SELECT s.id AS species_id, s.identifier, COALESCE(sn.name, s.identifier) AS name,
                   s.evolves_from_species_id,
                   (SELECT id FROM pokemon WHERE species_id = s.id AND is_default)
                       AS default_pokemon_id
            FROM pokemon_species s
            {localized_name("pokemon_species_names", "species_id", "s.id", "sn")}
            WHERE s.evolution_chain_id = %(chain)s ORDER BY s.sort_order""",
        {"chain": base["evolution_chain_id"], "lang": lang}).fetchall()

    gender_rate = base["gender_rate"]
    return {
        **{k: base[k] for k in ("id", "identifier", "name", "genus", "species_id", "is_default",
                                "base_experience", "capture_rate", "is_baby", "is_legendary",
                                "is_mythical")},
        "generation": base["generation_id"],
        "height_m": base["height_dm"] / 10,
        "weight_kg": base["weight_hg"] / 10,
        "female_ratio": None if gender_rate == -1 else gender_rate / 8,
        "types": [catalog.types[t].ref(lang) for t in type_ids],
        "stats": stats,
        "base_total": sum(s["base_stat"] for s in stats),
        "abilities": [
            {"ability": {"id": a["id"], "identifier": a["identifier"], "name": a["name"]},
             "is_hidden": a["is_hidden"], "slot": a["slot"]}
            for a in abilities
        ],
        "varieties": varieties,
        "evolution_chain": chain,
        "defensive_matchups": catalog.defensive_matchups(type_ids, lang),
        "sprites": sprites(base["id"]),
    }


@router.get("/{key}/moves", response_model=Learnset)
@uses_db
def get_learnset(
    key: str,
    version_group: str | None = Query(
        None, description="p. ej. 'scarlet-violet' o 'champions'. Por defecto, el más reciente "
                          "en el que el Pokémon tiene movimientos."),
    lang: str = Depends(get_lang),
    conn: psycopg.Connection = DB,
    catalog: Catalog = Depends(get_catalog),
):
    where, params = key_filter("p", key)
    pokemon = conn.execute(f"SELECT p.id FROM pokemon p WHERE {where}", params).fetchone()
    if pokemon is None:
        raise not_found("Pokémon", key)

    available = [r["identifier"] for r in conn.execute(
        """SELECT vg.identifier FROM version_groups vg
           WHERE EXISTS (SELECT 1 FROM pokemon_moves pm
                         WHERE pm.version_group_id = vg.id AND pm.pokemon_id = %(id)s)
           ORDER BY vg.sort_order DESC""", {"id": pokemon["id"]})]
    if not available:
        return {"pokemon_id": pokemon["id"], "version_group": "", "available_version_groups": [],
                "moves": []}
    chosen = version_group or available[0]
    if chosen not in available:
        raise HTTPException(
            status_code=404,
            detail=f"El Pokémon no tiene movimientos en '{chosen}'. Disponibles: {available}",
        )

    rows = conn.execute(
        f"""SELECT m.id, m.identifier, COALESCE(mn.name, m.identifier) AS name, m.type_id,
                   dc.identifier AS damage_class, m.power, m.accuracy, m.pp,
                   lm.identifier AS method, pm.level
            FROM pokemon_moves pm
            JOIN version_groups vg ON vg.id = pm.version_group_id
            JOIN moves m ON m.id = pm.move_id
            JOIN move_damage_classes dc ON dc.id = m.damage_class_id
            JOIN move_learn_methods lm ON lm.id = pm.learn_method_id
            {localized_name("move_names", "move_id", "m.id", "mn")}
            WHERE pm.pokemon_id = %(id)s AND vg.identifier = %(vg)s
            ORDER BY lm.id, pm.level, COALESCE(mn.name, m.identifier) {NAME_COLLATION}""",
        {"id": pokemon["id"], "vg": chosen, "lang": lang},
    ).fetchall()
    return {
        "pokemon_id": pokemon["id"],
        "version_group": chosen,
        "available_version_groups": available,
        "moves": [
            {"move": {"id": r["id"], "identifier": r["identifier"], "name": r["name"]},
             "type": catalog.types[r["type_id"]].ref(lang),
             **{k: r[k] for k in ("damage_class", "power", "accuracy", "pp", "method", "level")}}
            for r in rows
        ],
    }
