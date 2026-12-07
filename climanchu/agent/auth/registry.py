"""Registro de tipos de proveedor y construcción a partir de variables de entorno.

Configuración (todas las variables empiezan con CLIMANCHU_AUTH_):
  CLIMANCHU_AUTH_PROVIDERS=claude,apikey            nombres de las instancias activas (separadas por comas)
  CLIMANCHU_AUTH_<NOMBRE>_KIND=jwt|api_key          tipo (por defecto jwt)
  jwt:      _ISSUER, _AUDIENCE (por defecto la URL del recurso), _JWKS_URL (opcional; si falta se descubre),
            _ALGORITHMS (por defecto RS256,ES256)
  api_key:  _KEYS=etiqueta:sha256hex,otra:sha256hex
  oauth_server (servidor de autorización de un solo dueño, embebido): _PASSWORD_HASH (o, solo demos, _PASSWORD en claro), _SESSION_SECRET
            (recomendada, >= 16 caracteres), _DB (ruta SQLite; por defecto .climanchu/oauth.db)
"""
from __future__ import annotations

import re
from collections.abc import Callable, Mapping

from mcp.server.auth.provider import AccessToken

from .base import AuthConfigError, AuthProvider
from .jwt_provider import JWTProvider
from .static_token import StaticKeyProvider

_NOMBRE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,30}$")
Factory = Callable[[str, Callable[[str, str | None], str | None], str | None], AuthProvider]
KINDS: dict[str, Factory] = {}


def register_kind(kind: str) -> Callable[[Factory], Factory]:
    def deco(fn: Factory) -> Factory:
        KINDS[kind] = fn
        return fn
    return deco


@register_kind("jwt")
def _jwt(name: str, get, recurso: str | None) -> AuthProvider:
    algs = tuple(a.strip() for a in (get("ALGORITHMS", "RS256,ES256") or "").split(",") if a.strip())
    return JWTProvider(name, get("ISSUER", "") or "", get("AUDIENCE", recurso) or "", jwks_url=get("JWKS_URL", None) or None,
                       algorithms=algs or ("RS256", "ES256"))


@register_kind("api_key")
def _api_key(name: str, get, recurso: str | None) -> AuthProvider:
    return StaticKeyProvider(name, [k for k in (get("KEYS", "") or "").split(",") if k.strip()])


@register_kind("oauth_server")
def _oauth_server(name: str, get, recurso: str | None) -> AuthProvider:
    """Servidor de autorización de UN SOLO DUEÑO embebido (login con contraseña + consentimiento por conector)."""
    import os
    import secrets
    import warnings

    from ..oauth.provider import OwnerOAuthProvider
    from ..oauth.store import Almacen
    if not recurso:
        raise AuthConfigError(f"'{name}' (oauth_server) requiere CLIMANCHU_PUBLIC_URL")
    ph = get("PASSWORD_HASH", "") or ""
    if not ph:
        # Atajo para demos: contraseña en claro en el entorno; se convierte en hash al arrancar y no se guarda en disco.
        # PASSWORD_HASH tiene prioridad; para producción usa el hash (así la contraseña no vive en el entorno).
        from ..oauth.passwords import hash_password
        claro = get("PASSWORD", "") or ""
        if not claro:
            raise AuthConfigError(f"'{name}' (oauth_server) requiere PASSWORD_HASH (python -m climanchu.agent owner hash-password) "
                                  "o, solo para demos, PASSWORD (12-128 caracteres)")
        ph = hash_password(claro)
    sec = get("SESSION_SECRET", "") or ""
    if not sec:
        warnings.warn(f"'{name}': sin SESSION_SECRET; las sesiones del dueño se reinician con cada arranque", stacklevel=2)
        sec = secrets.token_urlsafe(32)
    publica = recurso[:-4] if recurso.endswith("/mcp") else recurso
    ruta = get("DB", os.path.join(".climanchu", "oauth.db")) or os.path.join(".climanchu", "oauth.db")
    return OwnerOAuthProvider(name, public_url=publica, resource_url=recurso, almacen=Almacen(ruta), password_hash=ph,
                              session_secret=sec.encode("utf-8"))


def build_providers(env: Mapping[str, str], recurso: str | None) -> list[AuthProvider]:
    """Construye los proveedores activos. Lanza AuthConfigError si algo es inválido (fallar fuerte, no abrir)."""
    nombres = [n.strip().lower() for n in (env.get("CLIMANCHU_AUTH_PROVIDERS", "") or "").split(",") if n.strip()]
    if len(set(nombres)) != len(nombres):
        raise AuthConfigError("CLIMANCHU_AUTH_PROVIDERS tiene nombres repetidos")
    out: list[AuthProvider] = []
    for n in nombres:
        if not _NOMBRE.match(n):
            raise AuthConfigError(f"Nombre de proveedor inválido: {n!r}")
        pref = "CLIMANCHU_AUTH_" + n.upper().replace("-", "_") + "_"
        get = lambda sufijo, defecto=None, _p=pref: env.get(_p + sufijo, defecto)          # noqa: E731
        kind = (get("KIND", "jwt") or "jwt").lower()
        if kind not in KINDS:
            raise AuthConfigError(f"Tipo de proveedor desconocido {kind!r} para '{n}'. Disponibles: {sorted(KINDS)}")
        out.append(KINDS[kind](n, get, recurso))
    return out


class CompositeVerifier:
    """Prueba los proveedores en orden y devuelve el primer resultado válido."""

    def __init__(self, providers: list[AuthProvider]) -> None:
        self.providers = providers

    def routes(self) -> list:
        return [r for p in self.providers for r in p.routes()]

    @property
    def public_prefixes(self) -> tuple[str, ...]:
        return tuple(x for p in self.providers for x in p.public_prefixes())

    @property
    def issuers(self) -> list[str]:
        vistos: list[str] = []
        for p in self.providers:
            if p.issuer and p.issuer not in vistos:
                vistos.append(p.issuer)
        return vistos

    async def verify_token(self, token: str) -> AccessToken | None:
        for p in self.providers:
            r = await p.verify(token)
            if r is not None:
                return r
        return None
