"""Proveedor de autenticación `oauth_server`: servidor de autorización de un solo dueño + verificación de sus tokens.

Implementa el contrato `OAuthAuthorizationServerProvider` del SDK de MCP (registro dinámico de clientes, código + PKCE,
refresco, revocación) y, a la vez, `AuthProvider.verify` para que el servidor acepte los tokens que él mismo emite.
"""
from __future__ import annotations

import re
import time
from collections.abc import Callable
from urllib.parse import urlparse

from mcp.server.auth.provider import (
    AccessToken, AuthorizationCode, AuthorizationParams, AuthorizeError, RefreshToken, RegistrationError, TokenError,
    construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

from ..auth.base import AuthConfigError, AuthProvider
from ..ratelimit import RateLimiter, RateLimitExceeded
from .passwords import parse_hash
from .session import BloqueoLogin, Sesiones
from . import store as _store
from .store import Almacen

SCOPE = "climanchu:read"
SUJETO = "dueno"
ACCESO_TTL_S = 3600
REFRESCO_TTL_S = 30 * 24 * 3600
_LOOPBACK = ("localhost", "127.0.0.1", "[::1]", "::1")
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f‪-‮⁦-⁩]")      # control y marcas de dirección (suplantación visual)


def redirect_permitido(valor: str) -> bool:
    """https, o http solo en localhost/127.0.0.1/[::1]; sin fragmento; longitud acotada."""
    if not isinstance(valor, str) or len(valor) > 300 or _CONTROL.search(valor):
        return False
    try:
        u = urlparse(valor)
        host = u.hostname
    except ValueError:
        return False
    if u.fragment or not u.netloc or not host or u.username or u.password:
        return False
    if u.scheme == "https":
        return True
    return u.scheme == "http" and (host in _LOOPBACK or f"[{host}]" in _LOOPBACK)


def limpiar_nombre(nombre: str | None) -> str:
    n = _CONTROL.sub("", (nombre or "")).strip()[:80]
    return n or "Aplicación sin nombre"


def _mismo_recurso(a: str | None, b: str) -> bool:
    return a is not None and a.rstrip("/") == b.rstrip("/")


class OwnerOAuthProvider(AuthProvider):
    kind = "oauth_server"

    def __init__(self, name: str, *, public_url: str, resource_url: str, almacen: Almacen, password_hash: str,
                 session_secret: bytes, reloj: Callable[[], float] = time.time, acceso_ttl_s: int = ACCESO_TTL_S,
                 refresco_ttl_s: int = REFRESCO_TTL_S) -> None:
        if not public_url or not resource_url:
            raise AuthConfigError(f"'{name}' (oauth_server) requiere CLIMANCHU_PUBLIC_URL")
        if not public_url.startswith("https://") and (urlparse(public_url).hostname or "") not in ("localhost", "127.0.0.1", "::1"):
            raise AuthConfigError("El servidor de autorización exige https (http solo en localhost)")
        parse_hash(password_hash)                                   # falla cerrado si el hash es inválido
        if len(session_secret) < 16:
            raise AuthConfigError("El secreto de sesión debe tener al menos 16 bytes")
        self.name = name
        self.public_url = public_url.rstrip("/")
        self.resource_url = resource_url
        self.almacen = almacen
        self.password_hash = password_hash
        self.reloj = reloj
        self.acceso_ttl, self.refresco_ttl = int(acceso_ttl_s), int(refresco_ttl_s)
        self.sesiones = Sesiones(session_secret, password_hash, reloj)
        self.bloqueo = BloqueoLogin(reloj=reloj)
        # El registro de clientes es anónimo por diseño (estándar MCP): se limita para que nadie pueda saturarlo.
        # Contador global: detrás de un proxy no se puede confiar en la IP de origen.
        self._registros = RateLimiter(20, ventana_s=3600, reloj=reloj)

    # ------------------------------------------------------------------ AuthProvider
    @property
    def issuer(self) -> str:
        """Identificador del emisor, con la MISMA forma que publican los metadatos (el SDK normaliza la URL con barra final).

        Debe coincidir exactamente en los metadatos del recurso, los del servidor de autorización y el parámetro `iss`
        del retorno (RFC 9207); si no, un cliente estricto rechaza la respuesta.
        """
        from pydantic import AnyHttpUrl
        return str(AnyHttpUrl(self.public_url))

    async def verify(self, token: str) -> AccessToken | None:
        a = await self.load_access_token(token)
        return None if a is None else a.model_copy(update={"token": ""})

    def public_prefixes(self) -> tuple[str, ...]:
        return ("/oauth/", "/authorize", "/token", "/register", "/revoke")

    def routes(self) -> list:
        from mcp.server.auth.routes import create_auth_routes
        from mcp.server.auth.settings import ClientRegistrationOptions, RevocationOptions
        from pydantic import AnyHttpUrl

        from .routes import ui_routes
        sdk = create_auth_routes(self, AnyHttpUrl(self.public_url),
                                 client_registration_options=ClientRegistrationOptions(enabled=True, valid_scopes=[SCOPE], default_scopes=[SCOPE]),
                                 revocation_options=RevocationOptions(enabled=True))
        return [*sdk, *ui_routes(self)]

    # ------------------------------------------------------------------ clientes
    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        info = self.almacen.cliente(client_id) if isinstance(client_id, str) and len(client_id) <= 100 else None
        return OAuthClientInformationFull.model_validate(info) if info else None

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        uris = [str(u) for u in (client_info.redirect_uris or [])]
        if not uris or len(uris) > 10 or not all(redirect_permitido(u) for u in uris):
            raise RegistrationError("invalid_redirect_uri", "Usa URI de retorno https (o http en localhost), sin fragmento")
        try:
            self._registros.check("registro")
        except RateLimitExceeded:
            raise RegistrationError("invalid_client_metadata", "Demasiados registros de aplicaciones; reintenta más tarde") from None
        info = client_info.model_dump(mode="json")
        info["client_name"] = limpiar_nombre(client_info.client_name)
        if not self.almacen.guardar_cliente(client_info.client_id, info):
            raise RegistrationError("invalid_client_metadata", "El registro de aplicaciones está lleno")

    # ------------------------------------------------------------------ autorización
    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        scopes = params.scopes or [SCOPE]
        if any(s != SCOPE for s in scopes):
            raise AuthorizeError("invalid_scope", f"Solo se admite el scope {SCOPE}")
        if params.resource is not None and not _mismo_recurso(params.resource, self.resource_url):
            raise AuthorizeError("invalid_target", "El recurso solicitado no es este servidor")
        if self.almacen.contar_pendientes() >= _store.MAX_PENDIENTES:        # /authorize es anónimo: tope de solicitudes en curso
            raise AuthorizeError("temporarily_unavailable", "Demasiadas solicitudes de conexión en curso; reintenta en unos minutos")
        rid = self.almacen.nueva_pendiente(client.client_id, {
            "redirect_uri": str(params.redirect_uri), "explicito": params.redirect_uri_provided_explicitly,
            "challenge": params.code_challenge, "scopes": scopes, "state": params.state, "resource": self.resource_url})
        return f"{self.public_url}/oauth/consent?request={rid}"

    def aprobar(self, rid: str) -> str | None:
        """El dueño aprobó: crea el código y devuelve la URL de retorno al cliente (consume la solicitud)."""
        p = self.almacen.pendiente(rid)
        if p is None:
            return None
        self.almacen.consumir_pendiente(rid)
        codigo = self.almacen.nuevo_codigo(client_id=p["client_id"], redirect_uri=p["redirect_uri"], explicito=p["explicito"],
                                           challenge=p["challenge"], scopes=p["scopes"], resource=p["resource"], subject=SUJETO)
        return construct_redirect_uri(p["redirect_uri"], code=codigo, state=p["state"], iss=self.issuer)

    def denegar(self, rid: str) -> str | None:
        p = self.almacen.pendiente(rid)
        if p is None:
            return None
        self.almacen.consumir_pendiente(rid)
        return construct_redirect_uri(p["redirect_uri"], error="access_denied", state=p["state"], iss=self.issuer)

    # ------------------------------------------------------------------ código -> tokens
    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str) -> AuthorizationCode | None:
        r = self.almacen.codigo(authorization_code) if isinstance(authorization_code, str) and len(authorization_code) <= 200 else None
        if r is None or r["client_id"] != client.client_id:
            return None
        if r["usado"]:                                       # código ya canjeado y presentado otra vez: robo probable
            self.almacen.revocar_familia(r["familia"])
            return None
        if r["expira"] < self.reloj():                       # no se depende de que el SDK compruebe la expiración
            return None
        import json
        return AuthorizationCode(code=authorization_code, scopes=json.loads(r["scopes"]), expires_at=r["expira"], client_id=r["client_id"],
                                 code_challenge=r["challenge"], redirect_uri=r["redirect_uri"],
                                 redirect_uri_provided_explicitly=bool(r["explicito"]), resource=r["resource"], subject=r["subject"])

    def _tokens(self, client_id: str, scopes: list[str], resource: str | None, subject: str, familia: str) -> OAuthToken:
        acceso, refresco = self.almacen.emitir_tokens(client_id=client_id, scopes=scopes, resource=resource, subject=subject,
                                                      familia=familia, acceso_ttl=self.acceso_ttl, refresco_ttl=self.refresco_ttl)
        return OAuthToken(access_token=acceso, token_type="Bearer", expires_in=self.acceso_ttl, scope=" ".join(scopes), refresh_token=refresco)

    async def exchange_authorization_code(self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode) -> OAuthToken:
        r = self.almacen.codigo(authorization_code.code)
        if r is None or not self.almacen.marcar_codigo_usado(authorization_code.code):      # atómico: canje único
            if r is not None:
                self.almacen.revocar_familia(r["familia"])
            raise TokenError("invalid_grant", "El código ya fue usado o no es válido")
        return self._tokens(client.client_id, authorization_code.scopes, authorization_code.resource, authorization_code.subject or SUJETO, r["familia"])

    # ------------------------------------------------------------------ refresco
    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str) -> RefreshToken | None:
        r = self.almacen.token(refresh_token, "refresh")
        if r is None or r.client_id != client.client_id:
            return None
        if r.usado:                                          # refresco ya consumido: reuso = posible robo; se revoca toda la familia
            self.almacen.revocar_familia(r.familia)
            return None
        if r.expira < self.reloj():
            return None
        return RefreshToken(token=refresh_token, client_id=r.client_id, scopes=r.scopes, expires_at=int(r.expira), resource=r.resource, subject=r.subject)

    async def exchange_refresh_token(self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]) -> OAuthToken:
        if any(s not in refresh_token.scopes for s in scopes):
            raise TokenError("invalid_scope", "No se pueden ampliar los permisos al refrescar")
        r = self.almacen.token(refresh_token.token, "refresh")
        if r is None or not self.almacen.marcar_refresco_usado(refresh_token.token):          # rotación: un uso por token
            if r is not None:
                self.almacen.revocar_familia(r.familia)
            raise TokenError("invalid_grant", "El token de refresco ya fue usado o no es válido")
        return self._tokens(client.client_id, scopes or refresh_token.scopes, refresh_token.resource, refresh_token.subject or SUJETO, r.familia)

    # ------------------------------------------------------------------ acceso y revocación
    async def load_access_token(self, token: str) -> AccessToken | None:
        r = self.almacen.token(token, "access")
        if r is None or r.expira < self.reloj() or not _mismo_recurso(r.resource, self.resource_url):
            return None
        return AccessToken(token=token, client_id=r.client_id, scopes=r.scopes, expires_at=int(r.expira), resource=r.resource,
                           subject=r.subject, claims={"iss": self.issuer})

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        fam = self.almacen.familia_de(token.token)
        if fam:
            self.almacen.revocar_familia(fam)
