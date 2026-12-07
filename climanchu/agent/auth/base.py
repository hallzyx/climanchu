"""Contrato de un método de inicio de sesión / verificación de credenciales.

Añadir otro método (p. ej. un segundo emisor OAuth como el de OpenAI, o introspección de tokens opacos) es:
  1. crear una subclase de `AuthProvider`;
  2. registrarla con `@register_kind("nombre")` en `registry.py`;
  3. activarla por configuración. No se toca el servidor ni las herramientas.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from mcp.server.auth.provider import AccessToken


class AuthConfigError(ValueError):
    """La configuración de autenticación es inválida o insegura."""


class AuthProvider(ABC):
    """Verifica un token portador (`Authorization: Bearer ...`) y devuelve quién es, o None si no es válido.

    Reglas para las implementaciones:
      - nunca lanzar por un token inválido: devolver None;
      - nunca registrar el token (ni en logs ni en excepciones);
      - ser deterministas y rápidas en el camino de rechazo.
    """

    #: nombre de la instancia (p. ej. "claude", "openai", "apikey")
    name: str = ""
    #: tipo registrado (p. ej. "jwt", "api_key")
    kind: str = ""

    @property
    def issuer(self) -> str | None:
        """Emisor OAuth que se publica en los metadatos de recurso protegido (None si el método no es OAuth)."""
        return None

    @abstractmethod
    async def verify(self, token: str) -> AccessToken | None:
        ...
