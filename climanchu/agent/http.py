"""Transporte HTTP: aplica la autenticación OAuth/clave de API delante del servidor MCP.

El servidor es un "servidor de recursos OAuth" (RFC 9728): publica dónde está el servidor de autorización y verifica
tokens; NO emite tokens ni guarda contraseñas. Sin credenciales válidas responde 401 con `WWW-Authenticate` apuntando a
los metadatos, que es lo que usan los clientes MCP (p. ej. Claude) para iniciar el flujo OAuth.
"""
from __future__ import annotations

import json
import logging
import time

from mcp.server.auth.routes import build_resource_metadata_url, create_protected_resource_routes
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AnyHttpUrl
from starlette.applications import Starlette
from starlette.types import ASGIApp, Receive, Scope, Send

from .auth import AuthConfigError, CompositeVerifier
from .config import Settings
from .context import Principal, current_principal
from .server import build_server
from .tools import AgentTools

log = logging.getLogger("climanchu.agent.http")
RUTAS_PUBLICAS = ("/health",)
PREFIJO_PUBLICO = "/.well-known/"


class BearerAuthMiddleware:
    """ASGI puro. Exige `Authorization: Bearer` válido en todo salvo /health y /.well-known/*."""

    def __init__(self, app: ASGIApp, verifier: CompositeVerifier, *, required_scope: str = "",
                 resource_metadata_url: str | None = None, public_prefixes: tuple[str, ...] = ()) -> None:
        self.app, self.verifier, self.scope_req, self.prm = app, verifier, required_scope, resource_metadata_url
        self.public_prefixes = tuple(public_prefixes)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        if path in RUTAS_PUBLICAS or path.startswith(PREFIJO_PUBLICO) or any(path.startswith(x) for x in self.public_prefixes):
            await self.app(scope, receive, send)
            return
        token = _bearer(scope)
        acceso = await self.verifier.verify_token(token) if token else None
        if acceso is None:
            await self._error(send, 401, "invalid_token", "Se requiere un token valido")
            return
        if acceso.expires_at is not None and acceso.expires_at < time.time():
            await self._error(send, 401, "invalid_token", "Token expirado")
            return
        if self.scope_req and self.scope_req not in acceso.scopes:
            await self._error(send, 403, "insufficient_scope", f"Se requiere el scope {self.scope_req}")
            return
        iss = (acceso.claims or {}).get("iss")
        pr = Principal(acceso.client_id, acceso.subject, str(iss) if iss else None, tuple(acceso.scopes))
        marca = current_principal.set(pr)
        try:
            await self.app(scope, receive, send)
        finally:
            current_principal.reset(marca)

    async def _error(self, send: Send, status: int, error: str, descripcion: str) -> None:
        descripcion = descripcion.encode("ascii", "ignore").decode("ascii").replace('"', "'")   # las cabeceras HTTP son ASCII
        partes = [f'error="{error}"', f'error_description="{descripcion}"']
        if self.prm:
            partes.append(f'resource_metadata="{self.prm}"')
        cuerpo = json.dumps({"error": error, "error_description": descripcion}).encode()
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(cuerpo)).encode()),
                                (b"www-authenticate", ("Bearer " + ", ".join(partes)).encode()), (b"cache-control", b"no-store")]})
        await send({"type": "http.response.body", "body": cuerpo})


def _bearer(scope: Scope) -> str | None:
    for k, v in scope.get("headers", []):
        if k == b"authorization":
            valor = v.decode("latin-1")
            if valor[:7].lower() == "bearer ":
                return valor[7:].strip() or None
    return None


def build_http_app(settings: Settings, tools: AgentTools, verifier: CompositeVerifier | None, *,
                   permitir_sin_autenticacion: bool = False) -> ASGIApp:
    """App ASGI lista para uvicorn. Falla (no abre) si no hay autenticación y no se pidió expresamente."""
    if verifier is None or not verifier.providers:
        if not permitir_sin_autenticacion:
            raise AuthConfigError("Modo HTTP sin proveedores de autenticación: configura CLIMANCHU_AUTH_PROVIDERS "
                                  "(o usa --insecure-no-auth SOLO en localhost para pruebas)")
        if settings.host not in ("127.0.0.1", "localhost", "::1"):
            raise AuthConfigError("--insecure-no-auth solo se permite en 127.0.0.1/localhost")
    if verifier and verifier.providers and not settings.resource_url:
        raise AuthConfigError("Con autenticación activa se requiere CLIMANCHU_PUBLIC_URL (la URL pública del servidor)")

    hosts = [f"127.0.0.1:{settings.port}", f"localhost:{settings.port}", f"[::1]:{settings.port}"]
    origenes = []
    if settings.public_url:
        pu = settings.public_url.rstrip("/")
        hosts += [settings.public_host]
        origenes += [pu]
    ts = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts, allowed_origins=origenes)

    mcp = build_server(tools)
    app: Starlette = mcp.streamable_http_app(stateless_http=True, json_response=True, transport_security=ts, host=settings.host)

    # /health sin datos, para el healthcheck del contenedor
    async def health(request):  # noqa: ANN001
        from starlette.responses import JSONResponse
        return JSONResponse({"status": "ok"})
    app.add_route("/health", health, methods=["GET"])

    prm_url = None
    if verifier and verifier.issuers:
        recurso = AnyHttpUrl(settings.resource_url)
        # Metadatos de recurso protegido con TODOS los emisores activos (el SDK solo publica uno).
        app.router.routes[:0] = create_protected_resource_routes(
            recurso, [AnyHttpUrl(i) for i in verifier.issuers],
            scopes_supported=[settings.required_scope] if settings.required_scope else None,
            resource_name="Climanchu (solo lectura)")
        prm_url = str(build_resource_metadata_url(recurso))

    if verifier and verifier.providers:
        # Rutas propias de los proveedores (p. ej. login y /token del servidor de autorización embebido)
        app.router.routes[:0] = verifier.routes()
        return BearerAuthMiddleware(app, verifier, required_scope=settings.required_scope, resource_metadata_url=prm_url,
                                    public_prefixes=verifier.public_prefixes)
    log.warning("SERVIDOR SIN AUTENTICACIÓN (solo localhost): úsalo únicamente para pruebas")
    return app
