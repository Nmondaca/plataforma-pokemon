"""Endpoints de habilidades."""

import psycopg
from fastapi import APIRouter, Depends

from app.db import DB, uses_db
from app.deps import get_lang
from app.schemas import AbilityDetail
from app.sqlutil import key_filter, localized_name, not_found

router = APIRouter(prefix="/abilities", tags=["abilities"])


@router.get("/{key}", response_model=AbilityDetail)
@uses_db
def get_ability(
    key: str,
    lang: str = Depends(get_lang),
    conn: psycopg.Connection = DB,
):
    """Habilidad con la lista de Pokémon que pueden tenerla."""
    where, params = key_filter("a", key)
    params["lang"] = lang
    ability = conn.execute(
        f"""SELECT a.id, a.identifier, COALESCE(an.name, a.identifier) AS name,
                   a.generation_id, a.is_main_series
            FROM abilities a
            {localized_name("ability_names", "ability_id", "a.id", "an")}
            WHERE {where}""",
        params,
    ).fetchone()
    if ability is None:
        raise not_found("Habilidad", key)

    pokemon = conn.execute(
        f"""SELECT p.id, p.identifier, COALESCE(sn.name, p.identifier) AS name, pa.is_hidden
            FROM pokemon_abilities pa JOIN pokemon p ON p.id = pa.pokemon_id
            {localized_name("pokemon_species_names", "species_id", "p.species_id", "sn")}
            WHERE pa.ability_id = %(id)s
            ORDER BY p.species_id, p.is_default DESC, p.id""",
        {"id": ability["id"], "lang": lang},
    ).fetchall()
    return {
        **{k: ability[k] for k in ("id", "identifier", "name", "is_main_series")},
        "generation": ability["generation_id"],
        "pokemon": [
            {"pokemon": {"id": p["id"], "identifier": p["identifier"], "name": p["name"]},
             "is_hidden": p["is_hidden"]}
            for p in pokemon
        ],
    }
