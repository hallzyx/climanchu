"""Filtro de noche del mapa 3D: SOLO apariencia (sigue al sol), nunca datos ni niveles.

Ojo: la regla del dominio «noche» para el análisis de riesgo (18:00–08:59, en climanchu/) es otra cosa y no se
toca aquí. Este factor solo oscurece y enfría la escena 3D del mapa (cielo, luz del relieve, niebla, estrellas).

La misma función vive en JavaScript dentro de app/templates/map3d.html (`nightFactor`), y lee estas MISMAS
constantes (se inyectan en la plantilla con `config_js()`); tests/test_noche.py comprueba la paridad.
"""
from __future__ import annotations

from climanchu.application.geo import LIMA_UTC_OFFSET_H

# Referencia: julio en la Cordillera Blanca (Áncash, ~9° S). Salida del sol ≈ 06:00–06:15, puesta ≈ 17:30–17:45,
# hora de Lima. Se usa el centro de cada franja y un crepúsculo de 60 min (30 min a cada lado del centro), con una
# curva suave (smoothstep) para que el paso día ↔ noche no tenga escalones.
AMANECER_H = 6.125       # 06:07:30, centro del amanecer
ATARDECER_H = 17.625     # 17:37:30, centro del atardecer
CREPUSCULO_H = 1.0       # duración total de cada crepúsculo (h): de noche plena a día pleno


def _suave(a: float, b: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def factor_noche(hora_lima: float) -> float:
    """0 = día pleno, 1 = noche plena. `hora_lima` en horas decimales (p. ej. 17.75 = 17:45); se reduce a [0, 24)."""
    t = hora_lima % 24.0
    m = CREPUSCULO_H / 2.0
    dia = _suave(AMANECER_H - m, AMANECER_H + m, t) * (1.0 - _suave(ATARDECER_H - m, ATARDECER_H + m, t))
    return 1.0 - dia


def hora_lima(utc: str, minutos: float = 0.0) -> float:
    """'YYYYMMDDHH' (UTC) + minutos -> hora de Lima en horas decimales [0, 24)."""
    return (int(str(utc)[8:10]) + minutos / 60.0 + LIMA_UTC_OFFSET_H) % 24.0


def config_js() -> dict:
    """Constantes que la plantilla del mapa lee (una sola fuente)."""
    return {"amanecer": AMANECER_H, "atardecer": ATARDECER_H, "crepusculo": CREPUSCULO_H,
            "utcOffset": LIMA_UTC_OFFSET_H}
