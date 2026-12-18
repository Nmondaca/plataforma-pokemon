"""Cabeceras de caché HTTP.

Los datos solo cambian cuando se recarga la base (P6.1), así que las respuestas GET exitosas
se pueden cachear en el cliente (navegador, app Android, desktop) y en proxies intermedios.
`/health` nunca se cachea: debe reflejar el estado real de la base en cada consulta.
"""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

CACHE_MAX_AGE = 3600  # 1 hora: compromiso entre ahorro de peticiones y frescura tras una recarga
CACHEABLE = f"public, max-age={CACHE_MAX_AGE}"
NO_STORE = "no-store"
NEVER_CACHED_PATHS = ("/health",)


def cache_control_for(method: str, path: str, status: int) -> str | None:
    """Valor de Cache-Control para una respuesta, o None para no tocarla."""
    if method not in {"GET", "HEAD"}:
        return None
    if path in NEVER_CACHED_PATHS:
        return NO_STORE
    if status == 200:
        return CACHEABLE
    return None  # errores (404, 422, 503...): sin caché explícita


class CacheControlMiddleware:
    """Middleware ASGI puro (sin BaseHTTPMiddleware: no copia el cuerpo de la respuesta)."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_cache(message: Message) -> None:
            if message["type"] == "http.response.start":
                value = cache_control_for(scope["method"], scope["path"], message["status"])
                headers = list(message.get("headers", []))
                if value is not None and not any(k.lower() == b"cache-control"
                                                 for k, _ in headers):
                    headers.append((b"cache-control", value.encode()))
                    message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_cache)
