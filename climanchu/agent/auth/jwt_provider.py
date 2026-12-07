"""OAuth 2.x / OIDC: verifica tokens de acceso JWT emitidos por un servidor de autorización EXTERNO.

Este servidor es solo "servidor de recursos" (RFC 9728): no emite tokens ni guarda contraseñas. El inicio de sesión
lo hace el servidor de autorización (Keycloak, Authentik, Auth0, Zitadel...), al que el cliente (p. ej. Claude)
llega siguiendo los metadatos publicados en `/.well-known/oauth-protected-resource/mcp`.

Validaciones: firma (JWKS), emisor (`iss`), audiencia (`aud` = URL de este recurso, RFC 8707/9068), expiración
(`exp`, obligatoria), `nbf` y algoritmo dentro de una lista blanca (nunca `none` ni HS*: evita la confusión de algoritmos).
"""
from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from urllib.parse import urlparse

import httpx
import jwt
from mcp.server.auth.provider import AccessToken

from .base import AuthConfigError, AuthProvider

log = logging.getLogger("climanchu.agent.auth")

ASIMETRICOS = ("RS256", "RS384", "RS512", "ES256", "ES384", "ES512", "PS256", "PS384", "PS512", "EdDSA")
JwksFetcher = Callable[[], Awaitable[dict]]


def _es_local(url: str) -> bool:
    return (urlparse(url).hostname or "") in ("localhost", "127.0.0.1", "::1")


class JWTProvider(AuthProvider):
    kind = "jwt"

    def __init__(self, name: str, issuer: str, audience: str, *, jwks_url: str | None = None,
                 algorithms: tuple[str, ...] = ("RS256", "ES256"), leeway_s: int = 30, jwks_ttl_s: float = 3600.0,
                 min_refetch_s: float = 30.0, jwks_fetcher: JwksFetcher | None = None,
                 allow_insecure_http: bool = False) -> None:
        if not issuer or not audience:
            raise AuthConfigError(f"El proveedor '{name}' (jwt) necesita ISSUER y AUDIENCE")
        malos = [a for a in algorithms if a not in ASIMETRICOS]
        if malos or not algorithms:
            raise AuthConfigError(f"Algoritmos no permitidos para '{name}': {malos or 'lista vacía'} (solo asimétricos)")
        for u in (issuer, jwks_url):
            if u and not (u.startswith("https://") or allow_insecure_http or _es_local(u)):
                raise AuthConfigError(f"'{name}': la URL {u!r} debe ser https (o localhost para pruebas)")
        self.name, self._issuer, self._aud = name, issuer, audience     # el emisor se compara EXACTO (RFC 8414/9207)
        self._jwks_url, self._algs = jwks_url, tuple(algorithms)
        self._leeway, self._ttl, self._min_refetch = int(leeway_s), float(jwks_ttl_s), float(min_refetch_s)
        self._fetcher = jwks_fetcher
        self._claves: dict[str, object] = {}
        self._cargado_en = 0.0
        self._ultimo_intento = 0.0

    @property
    def issuer(self) -> str:
        return self._issuer

    # ------------------------------------------------------------------ JWKS
    async def _descubrir_jwks_url(self, http: httpx.AsyncClient) -> str:
        for ruta in ("/.well-known/openid-configuration", "/.well-known/oauth-authorization-server"):
            r = await http.get(self._issuer.rstrip("/") + ruta)
            if r.status_code == 200 and r.json().get("jwks_uri"):
                return r.json()["jwks_uri"]
        raise AuthConfigError(f"No se encontró jwks_uri para el emisor de '{self.name}'")

    async def _traer_jwks(self) -> dict:
        if self._fetcher is not None:
            return await self._fetcher()
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as http:
            if not self._jwks_url:
                self._jwks_url = await self._descubrir_jwks_url(http)
            r = await http.get(self._jwks_url)
            r.raise_for_status()
            return r.json()

    async def _recargar(self) -> None:
        ahora = time.monotonic()
        if ahora - self._ultimo_intento < self._min_refetch:     # evita que un token falso fuerce descargas en bucle
            return
        self._ultimo_intento = ahora
        try:
            datos = await self._traer_jwks()
        except Exception as e:                                    # red o JSON inválido: se conserva lo que haya
            log.warning("No se pudo actualizar el JWKS de '%s': %s", self.name, type(e).__name__)
            return
        claves = {}
        for jwk in datos.get("keys", []):
            if jwk.get("kty") in ("RSA", "EC", "OKP") and jwk.get("kid"):   # nunca claves simétricas ("oct")
                try:
                    claves[jwk["kid"]] = jwt.PyJWK(jwk).key
                except Exception:
                    continue
        if claves:
            self._claves, self._cargado_en = claves, ahora

    async def _clave(self, kid: str):
        if kid not in self._claves or time.monotonic() - self._cargado_en > self._ttl:
            await self._recargar()
        return self._claves.get(kid)

    # ------------------------------------------------------------------ verificación
    async def verify(self, token: str) -> AccessToken | None:
        if token.count(".") != 2:
            return None
        try:
            cab = jwt.get_unverified_header(token)
            alg, kid = cab.get("alg"), cab.get("kid")
            if alg not in self._algs or not kid:
                return None
            clave = await self._clave(kid)
            if clave is None:
                return None
            c = jwt.decode(token, clave, algorithms=[alg], audience=self._aud, issuer=self._issuer,
                           leeway=self._leeway, options={"require": ["exp", "iss", "aud"]})
        except jwt.PyJWTError:
            return None
        except Exception as e:                                    # cualquier otra cosa = rechazo, sin detalle
            log.warning("Fallo inesperado verificando un token en '%s': %s", self.name, type(e).__name__)
            return None
        return AccessToken(token="", client_id=str(c.get("client_id") or c.get("azp") or c.get("cid") or c.get("sub") or "desconocido"),
                           scopes=_scopes(c), expires_at=int(c["exp"]), resource=self._aud,
                           subject=str(c["sub"]) if c.get("sub") is not None else None,
                           claims={"iss": c["iss"]})


def _scopes(c: dict) -> list[str]:
    for k in ("scope", "scp"):
        v = c.get(k)
        if isinstance(v, str):
            return v.split()
        if isinstance(v, list):
            return [str(x) for x in v]
    return []
