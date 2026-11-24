"""Pool de conexiones a Postgres.

Se usa el pool SÍNCRONO de psycopg con endpoints `def` (FastAPI los ejecuta en un threadpool).
El modo async de psycopg no funciona con el event loop por defecto de uvicorn en Windows
(ProactorEventLoop), y para una API de solo lectura con consultas de pocos ms no aporta.

Por qué un decorador y no una dependencia `Depends(get_conn)` con yield:
FastAPI resuelve las dependencias síncronas en un hilo del threadpool y ejecuta el endpoint
en OTRO. Con mucha concurrencia (p. ej. el build de la web, que pide cientos de páginas a la
vez), todos los hilos quedan bloqueados esperando conexión, mientras las peticiones que ya
tienen una no consiguen hilo para ejecutar el endpoint y liberarla: deadlock hasta el timeout.
Con @uses_db la conexión se toma y se devuelve en el mismo hilo que la usa.
"""

import functools
import inspect
from collections.abc import Callable
from typing import Any

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.config import CONNINFO

pool = ConnectionPool(
    CONNINFO,
    min_size=1,
    max_size=10,
    open=False,
    kwargs={"row_factory": dict_row, "autocommit": True},
)

# Valor por defecto del parámetro `conn` de los endpoints; @uses_db lo reemplaza.
DB: Any = None


def uses_db[F: Callable](func: F) -> F:
    """Inyecta `conn` (conexión del pool) y la oculta de la firma que ve FastAPI."""
    signature = inspect.signature(func)

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        with pool.connection() as conn:
            return func(*args, conn=conn, **kwargs)

    wrapper.__signature__ = signature.replace(  # type: ignore[attr-defined]
        parameters=[p for name, p in signature.parameters.items() if name != "conn"]
    )
    return wrapper  # type: ignore[return-value]
