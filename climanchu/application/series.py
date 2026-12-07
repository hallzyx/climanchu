"""Series horarias por comunidad y ventanas de evaluación (sin Streamlit, sin MCP).

Toma el pronóstico ya calculado (Climanchu 3 km y GFS global alineado a las mismas horas) y extrae, para cada
comunidad, las series de temperatura (°C) y viento (km/h) de la celda de 3 km y del punto GFS asignado.

Convenciones: salida Y (H,70,35,4) fila 0 = SUR; GFS X (H,17,13,4) fila 0 = NORTE; horas UTC 'YYYYMMDDHH'.
"""
from __future__ import annotations

import numpy as np

from .comunidades import COMUNIDADES, Comunidad
from .geo import assign_cells_to_gfs, community_cell, k_to_c, utc_to_lima, wind_speed_kmh


def series_modelo(Y, r: int, c: int) -> tuple[np.ndarray, np.ndarray]:
    """(T °C, viento km/h) de la celda de 3 km (r, c) de la salida Y. Fila 0 = SUR."""
    Y = np.asarray(Y, dtype=np.float64)
    return k_to_c(Y[:, r, c, 1]), wind_speed_kmh(Y[:, r, c, 2], Y[:, r, c, 3])


def series_global(X_gfs, gr: int, gc: int) -> tuple[np.ndarray, np.ndarray]:
    """(T °C, viento km/h) del punto GFS (gr, gc) del GFS alineado. Fila 0 = NORTE."""
    X = np.asarray(X_gfs, dtype=np.float64)
    return k_to_c(X[:, gr, gc, 1]), wind_speed_kmh(X[:, gr, gc, 2], X[:, gr, gc, 3])


def series_comunidades(Y, X_gfs, wlat, wlon, glat, glon,
                       comunidades: tuple[Comunidad, ...] = COMUNIDADES) -> dict:
    """Series de cada comunidad: celda de 3 km más cercana y el punto GFS asignado a esa celda.

    Devuelve {'nombres', 'celdas' [(r,c)], 'gfs' [(gr,gc)], 'm_t', 'm_v', 'g_t', 'g_v'} con arreglos (ncom, H).
    """
    R, C = assign_cells_to_gfs(wlat, wlon, glat, glon)
    out = {"nombres": [], "celdas": [], "gfs": [], "m_t": [], "m_v": [], "g_t": [], "g_v": []}
    for cm in comunidades:
        r, c = community_cell(cm.lat, cm.lon, wlat, wlon)
        gr, gc = int(R[r, c]), int(C[r, c])
        mt, mv = series_modelo(Y, r, c)
        gt, gv = series_global(X_gfs, gr, gc)
        out["nombres"].append(cm.nombre)
        out["celdas"].append((r, c))
        out["gfs"].append((gr, gc))
        for k, v in (("m_t", mt), ("m_v", mv), ("g_t", gt), ("g_v", gv)):
            out[k].append(v)
    for k in ("m_t", "m_v", "g_t", "g_v"):
        out[k] = np.stack(out[k]) if out[k] else np.zeros((0, 0))
    return out


def horas_lima(times) -> list[int]:
    """Hora local de Lima (0-23) de cada hora UTC 'YYYYMMDDHH'."""
    return [utc_to_lima(str(t)).hour for t in times]


def ventana(n_horas: int, inicio: int, largo: int) -> tuple[int, int]:
    """Índices [a, b) de la ventana que empieza en `inicio`; se recorta al final del pronóstico."""
    if not 0 <= inicio < n_horas:
        raise ValueError(f"inicio {inicio} fuera de 0..{n_horas - 1}")
    return inicio, min(n_horas, inicio + int(largo))


def enfriar(t_c, grados: float):
    """Copia de la serie de temperatura con `grados` °C menos (simulación didáctica). No muta la entrada."""
    return np.asarray(t_c, dtype=np.float64) - float(grados)
