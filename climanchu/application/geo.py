"""Utilidades puras compartidas por la app y el servidor para agentes (sin Streamlit, sin MCP).

Convenciones (ver README):
  * GFS X (H,17,13,4): fila 0 = NORTE, columna 0 = OESTE.
  * Salida Y y dem (70,35): fila 0 = SUR, columna 0 = OESTE.
  * Canales: RH %, T K, U m/s (hacia el este), V m/s (hacia el norte). Horas UTC 'YYYYMMDDHH'.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np

LIMA_UTC_OFFSET_H = -5
_DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
_MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_RUMBOS = ("N", "NE", "E", "SE", "S", "SO", "O", "NO")


def k_to_c(t_k):
    """Kelvin -> grados Celsius."""
    return np.asarray(t_k, dtype=np.float64) - 273.15


def wind_speed_kmh(u, v):
    """Rapidez del viento en km/h a partir de U (este) y V (norte) en m/s."""
    return 3.6 * np.hypot(np.asarray(u, dtype=np.float64), np.asarray(v, dtype=np.float64))


def wind_dir_deg(u, v):
    """Dirección meteorológica (de DÓNDE viene el viento), 0 = norte, 90 = este."""
    u = np.asarray(u, dtype=np.float64)
    v = np.asarray(v, dtype=np.float64)
    return (270.0 - np.degrees(np.arctan2(v, u))) % 360.0


def rumbo(deg: float) -> str:
    """Rumbo de 8 puntos en español (O = oeste)."""
    return _RUMBOS[int(((float(deg) % 360.0) + 22.5) // 45.0) % 8]


def utc_to_lima(t: str) -> datetime:
    """'YYYYMMDDHH' (UTC) -> datetime en hora de Lima (UTC-5)."""
    dt = datetime.strptime(str(t), "%Y%m%d%H").replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone(timedelta(hours=LIMA_UTC_OFFSET_H)))


def lima_label(t: str) -> str:
    """Etiqueta corta en español, p. ej. 'mié 17 jul · 07:00'."""
    d = utc_to_lima(t)
    return f"{_DIAS[d.weekday()]} {d.day} {_MESES[d.month - 1]} · {d:%H:%M}"


def lima_range_label(times) -> str:
    a, b = utc_to_lima(times[0]), utc_to_lima(times[-1])
    return f"{a.day} {_MESES[a.month - 1]} {a:%H:%M} → {b.day} {_MESES[b.month - 1]} {b.year} {b:%H:%M} (hora de Lima)"


def nearest_index(coords, value: float) -> int:
    """Índice del valor más cercano en un vector de coordenadas (creciente o decreciente)."""
    return int(np.argmin(np.abs(np.asarray(coords, dtype=np.float64) - float(value))))


def community_cell(lat: float, lon: float, wlat, wlon) -> tuple[int, int]:
    """(fila, columna) de la celda de 3 km más cercana. Fila 0 = SUR porque wlat es creciente."""
    return nearest_index(wlat, lat), nearest_index(wlon, lon)


def assign_cells_to_gfs(wlat, wlon, glat, glon) -> tuple[np.ndarray, np.ndarray]:
    """Para cada celda de 3 km (70,35; fila 0 = sur) devuelve (fila_gfs, col_gfs) del punto GFS más cercano.

    glat es decreciente (fila 0 = norte); la búsqueda por valor no depende del orden.
    Como la grilla GFS es regular en lat/lon, el más cercano se obtiene eje por eje.
    """
    gr = np.array([nearest_index(glat, la) for la in wlat])  # (70,)
    gc = np.array([nearest_index(glon, lo) for lo in wlon])  # (35,)
    R, C = np.meshgrid(gr, gc, indexing="ij")
    return R, C


def align_gfs(X, X_times, times) -> np.ndarray:
    """Recorta el GFS X a las horas pronosticadas `times` (mismo orden)."""
    X_times = np.asarray(X_times).astype(str)
    idx = []
    for t in np.asarray(times).astype(str):
        hit = np.where(X_times == t)[0]
        if len(hit) == 0:
            raise ValueError(f"La hora {t} no está en el GFS")
        idx.append(int(hit[0]))
    return np.asarray(X)[idx]
