"""Comunidades de referencia de la Cordillera Blanca (coordenadas aproximadas de la plaza principal)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Comunidad:
    nombre: str
    lat: float
    lon: float


COMUNIDADES: tuple[Comunidad, ...] = (
    Comunidad("Huaraz", -9.53, -77.53),
    Comunidad("Caraz", -9.05, -77.81),
    Comunidad("Carhuaz", -9.28, -77.64),
    Comunidad("Yungay", -9.14, -77.74),
    Comunidad("Chavín de Huántar", -9.59, -77.18),
    Comunidad("Recuay", -9.72, -77.45),
)
