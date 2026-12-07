"""Lógica de la app (sin Streamlit): unidades, viento, horas de Lima, celdas y datos para el mapa 3D.

Convenciones (ver README):
  * GFS X (H,17,13,4): fila 0 = NORTE, columna 0 = OESTE.
  * Salida Y y dem (70,35): fila 0 = SUR, columna 0 = OESTE.
  * Canales: RH %, T K, U m/s (hacia el este), V m/s (hacia el norte). Horas UTC 'YYYYMMDDHH'.
"""
from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone

import numpy as np

from climanchu.application.geo import (  # noqa: F401  (reexportadas: la app y sus pruebas las importan desde aquí)
    LIMA_UTC_OFFSET_H, align_gfs, assign_cells_to_gfs, community_cell, k_to_c, lima_label, lima_range_label,
    nearest_index, rumbo, utc_to_lima, wind_dir_deg, wind_speed_kmh,
)

from .communities import COMUNIDADES, Comunidad

LIMA_UTC_OFFSET_H = -5
_DIAS = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
_MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
_RUMBOS = ("N", "NE", "E", "SE", "S", "SO", "O", "NO")


# ----------------------------------------------------------------------------- unidades y viento


def wind_chill_c(t_c, v_kmh):
    """Sensación térmica (fórmula de Environment Canada / NWS).

    Solo se aplica si T <= 10 °C y viento > 4.8 km/h; en otro caso devuelve T.
    """
    t = np.asarray(t_c, dtype=np.float64)
    v = np.asarray(v_kmh, dtype=np.float64)
    vp = np.power(np.maximum(v, 1e-9), 0.16)
    wc = 13.12 + 0.6215 * t - 11.37 * vp + 0.3965 * t * vp
    out = np.where((t <= 10.0) & (v > 4.8), wc, t)
    return out if out.ndim else float(out)


# ----------------------------------------------------------------------------- horas


# ----------------------------------------------------------------------------- grillas


# ----------------------------------------------------------------------------- datos para el mapa
def _b64(a: np.ndarray) -> str:
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode("ascii")


def _fields(rh, t_k, u, v):
    t = k_to_c(t_k)
    w = wind_speed_kmh(u, v)
    return {"T": t, "W": w, "D": wind_dir_deg(u, v), "RH": np.asarray(rh, dtype=np.float64),
            "WC": wind_chill_c(t, w)}


def build_payload(Y, times, X_gfs, dem, wlat, wlon, glat, glon, source: str,
                  comunidades: tuple[Comunidad, ...] = COMUNIDADES) -> dict:
    """Datos compactos para el mapa 3D.

    Y: (H,70,35,4) salida del modelo; X_gfs: (H,17,13,4) GFS alineado a `times`.
    Las celdas se aplanan como fila*35 + columna con fila 0 = SUR.
    Arreglos grandes van en base64 little-endian: T, WC int16 (°C x10), W uint16 (km/h x10),
    D uint16 (grados), RH uint8 (%).
    """
    Y = np.asarray(Y, dtype=np.float64)
    X_gfs = np.asarray(X_gfs, dtype=np.float64)
    H, nr, nc, _ = Y.shape
    times = [str(t) for t in times]

    m = _fields(Y[..., 0], Y[..., 1], Y[..., 2], Y[..., 3])
    g = _fields(X_gfs[..., 0], X_gfs[..., 1], X_gfs[..., 2], X_gfs[..., 3])

    # Bloques GFS que tocan el dominio de 3 km
    R, C = assign_cells_to_gfs(wlat, wlon, glat, glon)
    keys = sorted(set(zip(R.ravel().tolist(), C.ravel().tolist())))
    key_to_b = {k: i for i, k in enumerate(keys)}
    block = np.array([key_to_b[(r, c)] for r, c in zip(R.ravel(), C.ravel())], dtype=np.uint8)
    dem_f = np.asarray(dem, dtype=np.float64).ravel()
    blocks = []
    for i, (r, c) in enumerate(keys):
        sel = block == i
        blocks.append({"r": r, "c": c, "lat": round(float(glat[r]), 3), "lon": round(float(glon[c]), 3),
                       "z": int(round(dem_f[sel].mean())), "n": int(sel.sum())})
    gr = np.array([k[0] for k in keys])
    gc = np.array([k[1] for k in keys])

    def gser(name, nd=1):
        return np.round(g[name][:, gr, gc], nd).tolist()  # (H, nbloques)

    comms = []
    for cm in comunidades:
        r, c = community_cell(cm.lat, cm.lon, wlat, wlon)
        comms.append({"name": cm.nombre, "lat": cm.lat, "lon": cm.lon, "r": r, "c": c,
                      "cell": r * nc + c, "z": int(round(float(dem[r][c])))})

    flat = lambda a: a.reshape(H, nr * nc)  # noqa: E731
    return {
        "meta": {"source": source, "demo": source == "demo", "H": H, "rows": nr, "cols": nc,
                 "utc": times, "lima": [lima_label(t) for t in times],
                 "limaHour": [utc_to_lima(t).hour for t in times]},
        "lat": np.round(np.asarray(wlat, dtype=np.float64), 3).tolist(),
        "lon": np.round(np.asarray(wlon, dtype=np.float64), 3).tolist(),
        "dem": _b64(np.round(dem_f).astype("<i2")),
        "block": _b64(block),
        "blocks": blocks,
        "m": {
            "T": _b64(np.round(flat(m["T"]) * 10).astype("<i2")),
            "WC": _b64(np.round(flat(m["WC"]) * 10).astype("<i2")),
            "W": _b64(np.round(flat(m["W"]) * 10).clip(0, 65535).astype("<u2")),
            "D": _b64(np.round(flat(m["D"])).astype("<u2") % 360),
            "RH": _b64(np.round(flat(m["RH"])).clip(0, 100).astype("u1")),
        },
        "g": {"T": gser("T"), "WC": gser("WC"), "W": gser("W"), "D": gser("D", 0), "RH": gser("RH", 0)},
        "comms": comms,
    }

