"""Dependencias comunes de los endpoints."""

from fastapi import Query, Request

from app.catalog import Catalog
from app.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.schemas import Lang


def get_catalog(request: Request) -> Catalog:
    return request.app.state.catalog


def get_lang(lang: Lang = Query("es", description="Idioma de los nombres (fallback a inglés)")):
    return lang


class Pagination:
    def __init__(
        self,
        limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
        offset: int = Query(0, ge=0),
    ):
        self.limit = limit
        self.offset = offset
