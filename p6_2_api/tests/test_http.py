"""Tests sin base de datos de la capa HTTP: caché, /health degradado y total paginado."""

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from psycopg_pool import PoolTimeout

from app.cache import CACHEABLE, NO_STORE, CacheControlMiddleware, cache_control_for
from app.routers import meta
from app.sqlutil import total_from_window


@pytest.mark.parametrize(("method", "path", "status", "expected"), [
    ("GET", "/pokemon/25", 200, CACHEABLE),
    ("HEAD", "/moves", 200, CACHEABLE),
    ("GET", "/pokemon/no-existe", 404, None),
    ("GET", "/health", 200, NO_STORE),
    ("GET", "/health", 503, NO_STORE),
    ("POST", "/pokemon", 200, None),
])
def test_cache_control_policy(method, path, status, expected):
    assert cache_control_for(method, path, status) == expected


def test_middleware_adds_header_and_respects_existing():
    app = FastAPI()
    app.add_middleware(CacheControlMiddleware)

    @app.get("/data")
    def data():
        return {"ok": True}

    @app.get("/custom")
    def custom():
        return JSONResponse({"ok": True}, headers={"Cache-Control": "private"})

    client = TestClient(app)
    assert client.get("/data").headers["cache-control"] == CACHEABLE
    assert client.get("/custom").headers["cache-control"] == "private"
    assert "cache-control" not in client.get("/no-existe").headers


def test_health_returns_503_when_db_unavailable(monkeypatch):
    def failing_connection(*args, **kwargs):
        raise PoolTimeout("sin conexión")

    monkeypatch.setattr(meta.pool, "connection", failing_connection)
    app = FastAPI()
    app.include_router(meta.router)
    app.add_middleware(CacheControlMiddleware)

    response = TestClient(app).get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "data": None}
    assert response.headers["cache-control"] == NO_STORE


def _never_called() -> int:
    raise AssertionError("no debía ejecutarse la consulta de conteo")


def test_total_from_window_uses_first_row():
    assert total_from_window([{"total": 1025}, {"total": 1025}], 0, _never_called) == 1025


def test_total_from_window_empty_first_page_is_zero():
    assert total_from_window([], 0, _never_called) == 0


def test_total_from_window_past_the_end_falls_back_to_count():
    assert total_from_window([], 5000, lambda: 1025) == 1025
