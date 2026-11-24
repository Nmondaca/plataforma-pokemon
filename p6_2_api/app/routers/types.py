"""Endpoints de tipos y efectividades (servidos desde el catálogo en memoria)."""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.catalog import Catalog
from app.deps import get_catalog, get_lang
from app.schemas import Ref, TypeEfficacy, TypeMatchups
from app.sqlutil import not_found

router = APIRouter(prefix="/types", tags=["types"])


@router.get("", response_model=list[Ref])
def list_types(lang: str = Depends(get_lang), catalog: Catalog = Depends(get_catalog)):
    """Los 18 tipos jugables."""
    return [t.ref(lang) for t in catalog.playable_types]


@router.get("/efficacy", response_model=TypeEfficacy)
def type_efficacy(lang: str = Depends(get_lang), catalog: Catalog = Depends(get_catalog)):
    """Matriz completa 18 x 18: `factor[atacante][defensor]` en porcentaje."""
    types = catalog.playable_types
    return {
        "types": [t.ref(lang) for t in types],
        "factor": {
            a.identifier: {d.identifier: catalog.efficacy[(a.id, d.id)] for d in types}
            for a in types
        },
    }


@router.get("/matchups", response_model=TypeMatchups)
def type_matchups(
    types: str = Query(..., description="1 o 2 tipos separados por coma, p. ej. 'fire,flying'"),
    lang: str = Depends(get_lang),
    catalog: Catalog = Depends(get_catalog),
):
    """Debilidades y resistencias de una combinación de tipos (defensiva)."""
    identifiers = [t.strip().lower() for t in types.split(",") if t.strip()]
    if not 1 <= len(identifiers) <= 2 or len(set(identifiers)) != len(identifiers):
        raise HTTPException(status_code=422, detail="Indica 1 o 2 tipos distintos")
    infos = []
    for identifier in identifiers:
        info = catalog.by_identifier(identifier)
        if info is None or info not in catalog.playable_types:
            raise not_found("Tipo", identifier)
        infos.append(info)
    return {
        "defending_types": [t.ref(lang) for t in infos],
        "matchups": catalog.defensive_matchups([t.id for t in infos], lang),
    }
