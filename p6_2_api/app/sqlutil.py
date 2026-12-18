"""Fragmentos SQL y utilidades compartidas por los routers."""

from collections.abc import Callable

from fastapi import HTTPException

from app.config import SPRITES_BASE_URL

# Colación para ordenar nombres. La base usa la colación libc de Alpine (musl), que en la
# práctica ordena byte a byte ("Ráfaga" quedaba después de "Ronquido"); ICU ordena como un
# diccionario español (á junto a a, ñ después de n).
NAME_COLLATION = 'COLLATE "es-x-icu"'


def localized_name(names_table: str, fk_column: str, ref: str, alias: str,
                   extra_columns: str = "") -> str:
    """LEFT JOIN LATERAL que trae el nombre en %(lang)s o, si no existe, en inglés.

    Los argumentos son siempre constantes del código (nunca entrada del usuario): el idioma
    viaja como parámetro %(lang)s.
    """
    return f"""
    LEFT JOIN LATERAL (
        SELECT n.name{extra_columns}
        FROM {names_table} n JOIN languages l ON l.id = n.language_id
        WHERE n.{fk_column} = {ref} AND l.identifier IN (%(lang)s, 'en')
        ORDER BY l.identifier = %(lang)s DESC
        LIMIT 1
    ) {alias} ON true"""


def key_filter(column_prefix: str, key: str) -> tuple[str, dict]:
    """Los endpoints de detalle aceptan id o identificador: /pokemon/25 o /pokemon/pikachu."""
    if key.isdigit():
        return f"{column_prefix}.id = %(key)s", {"key": int(key)}
    return f"{column_prefix}.identifier = %(key)s", {"key": key.lower()}


def like_patterns(q: str | None) -> dict:
    """Parámetros de búsqueda: el texto tal cual (similitud) y patrones ILIKE escapados."""
    if q is None or not q.strip():
        return {"q": None, "prefix": None, "contains": None}
    q = q.strip()
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return {"q": q, "prefix": f"{escaped}%", "contains": f"%{escaped}%"}


def total_from_window(rows: list[dict], offset: int, count_query: Callable[[], int]) -> int:
    """Total de un listado paginado a partir de `count(*) OVER () AS total`.

    La ventana se evalúa antes de LIMIT/OFFSET, así que cualquier fila de la página trae el
    total del filtro completo: una sola consulta en vez de dos (la búsqueda difusa por
    trigramas, lo más caro, se ejecutaba dos veces). Si la página viene vacía no hay de dónde
    leerlo: con offset 0 el total es 0; con offset > 0 (página más allá del final) se recurre
    a la consulta de conteo, caso raro.
    """
    if rows:
        return rows[0]["total"]
    if offset == 0:
        return 0
    return count_query()


def sprites(pokemon_id: int) -> dict:
    return {
        "default": f"{SPRITES_BASE_URL}/{pokemon_id}.png",
        "shiny": f"{SPRITES_BASE_URL}/shiny/{pokemon_id}.png",
        "official_artwork": f"{SPRITES_BASE_URL}/other/official-artwork/{pokemon_id}.png",
    }


def not_found(what: str, key: str) -> HTTPException:
    return HTTPException(status_code=404, detail=f"{what} '{key}' no existe")
