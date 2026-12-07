"""Configuración del servidor para agentes (desde variables de entorno)."""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import urlparse

from .auth.base import AuthConfigError


@dataclass(frozen=True)
class Settings:
    fuente: str = "demo"                 # 'demo' (GFS real del reto, sin internet) | 'live' (Open-Meteo)
    public_url: str | None = None        # URL pública, p. ej. https://mcp.midominio.com (obligatoria en modo http)
    host: str = "127.0.0.1"
    port: int = 8765
    required_scope: str = "climanchu:read"   # '' = no exigir scope (algunos servidores de autorización no emiten scopes propios)
    rate_limit_per_min: int = 60
    ttl_s: float = 1800.0

    @property
    def resource_url(self) -> str | None:
        return None if not self.public_url else self.public_url.rstrip("/") + "/mcp"

    @property
    def public_host(self) -> str | None:
        return urlparse(self.public_url).netloc if self.public_url else None

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        e = os.environ if env is None else env
        try:
            s = cls(fuente=(e.get("CLIMANCHU_SOURCE", "demo") or "demo").lower(), public_url=(e.get("CLIMANCHU_PUBLIC_URL") or None),
                    host=e.get("CLIMANCHU_HOST", "127.0.0.1"), port=int(e.get("CLIMANCHU_PORT", "8765")),
                    required_scope=e.get("CLIMANCHU_REQUIRED_SCOPE", "climanchu:read"),
                    rate_limit_per_min=int(e.get("CLIMANCHU_RATE_LIMIT_PER_MIN", "60")),
                    ttl_s=float(e.get("CLIMANCHU_TTL_S", "1800")))
        except ValueError as err:
            raise AuthConfigError(f"Variable de entorno numérica inválida: {err}") from None
        s.validar()
        return s

    def validar(self) -> None:
        if self.fuente not in ("demo", "live"):
            raise AuthConfigError("CLIMANCHU_SOURCE debe ser 'demo' o 'live'")
        if not 1 <= self.port <= 65535:
            raise AuthConfigError("CLIMANCHU_PORT fuera de rango")
        if self.rate_limit_per_min < 1:
            raise AuthConfigError("CLIMANCHU_RATE_LIMIT_PER_MIN debe ser >= 1")
        if self.public_url:
            u = urlparse(self.public_url)
            if u.scheme not in ("http", "https") or not u.netloc or u.path not in ("", "/"):
                raise AuthConfigError("CLIMANCHU_PUBLIC_URL debe ser un origen, p. ej. https://mcp.midominio.com (sin ruta)")
            if u.scheme == "http" and (u.hostname or "") not in ("localhost", "127.0.0.1", "::1"):
                raise AuthConfigError("CLIMANCHU_PUBLIC_URL debe usar https (http solo en localhost)")
