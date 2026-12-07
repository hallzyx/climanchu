"""Claves de API estáticas (para agentes locales, scripts o pruebas). Solo se guardan HASHES.

La clave en claro se muestra una única vez al crearla (`python -m climanchu.agent keys new`); en la configuración
solo vive su SHA-256. La comparación es de tiempo constante.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets

from mcp.server.auth.provider import AccessToken

from .base import AuthConfigError, AuthProvider

PREFIJO = "clm_"
_ETIQUETA = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def nueva_clave(etiqueta: str) -> tuple[str, str]:
    """Genera (clave_en_claro, entrada_de_configuracion 'etiqueta:sha256')."""
    if not _ETIQUETA.match(etiqueta):
        raise AuthConfigError("La etiqueta debe tener 1-40 caracteres: letras, números, '.', '_' o '-'")
    clave = PREFIJO + secrets.token_urlsafe(32)
    return clave, f"{etiqueta}:{hash_clave(clave)}"


def hash_clave(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()


class StaticKeyProvider(AuthProvider):
    kind = "api_key"

    def __init__(self, name: str, entradas: list[str], scopes: tuple[str, ...] = ("climanchu:read",)) -> None:
        self.name = name
        self._scopes = list(scopes)
        self._claves: list[tuple[str, str]] = []
        for e in entradas:
            etiqueta, _, h = e.strip().partition(":")
            if not _ETIQUETA.match(etiqueta) or not _HEX64.match(h.lower()):
                raise AuthConfigError("Cada clave debe tener la forma 'etiqueta:sha256hex' (64 caracteres hexadecimales)")
            self._claves.append((etiqueta, h.lower()))
        if not self._claves:
            raise AuthConfigError(f"El proveedor '{name}' (api_key) no tiene claves configuradas")

    async def verify(self, token: str) -> AccessToken | None:
        if not token.startswith(PREFIJO):
            return None
        h = hash_clave(token)
        encontrada = None
        for etiqueta, esperado in self._claves:          # se recorren todas: tiempo independiente de cuál coincide
            if hmac.compare_digest(h, esperado):
                encontrada = etiqueta
        if encontrada is None:
            return None
        return AccessToken(token="", client_id=encontrada, scopes=list(self._scopes), expires_at=None,
                           subject=encontrada, claims={"iss": f"climanchu:{self.name}"})
