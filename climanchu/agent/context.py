"""Identidad de quien llama, disponible para las herramientas (límite de uso, auditoría)."""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    client_id: str
    subject: str | None
    issuer: str | None
    scopes: tuple[str, ...]

    @property
    def clave(self) -> str:
        """Clave estable para el límite de uso: emisor + sujeto (o cliente)."""
        return f"{self.issuer or '-'}|{self.subject or self.client_id}"


current_principal: ContextVar[Principal | None] = ContextVar("climanchu_principal", default=None)
