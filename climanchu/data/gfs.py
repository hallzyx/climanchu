"""Cliente del pronóstico GFS de Open-Meteo para la grilla 17x13 del reto.

Uso exclusivo del PRODUCTO (el entrenamiento solo usa la data oficial de Kaggle).

Convenciones del modelo:
  X[h, i, j, :] con i = latitud (fila 0 = NORTE), j = longitud (col 0 = OESTE)
  canales: RH (%), T (K), U (m/s, hacia el este), V (m/s, hacia el norte)
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import requests

API_URL = "https://api.open-meteo.com/v1/gfs"
HOURLY = "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m"
CHUNK = 50  # puntos por petición (limita el largo de la URL)


class GFSError(RuntimeError):
    """Fallo al obtener el pronóstico (red, cuota o datos incompletos)."""


def wind_to_uv(speed, direction_deg):
    """Rapidez y dirección meteorológica (de dónde SOPLA, en grados) -> (U este, V norte)."""
    rad = np.deg2rad(direction_deg)
    return -speed * np.sin(rad), -speed * np.cos(rad)


def _request(lats, lons, past_hours: int, forecast_hours: int, retries: int = 3):
    params = {
        "latitude": ",".join(f"{v:.4f}" for v in lats),
        "longitude": ",".join(f"{v:.4f}" for v in lons),
        "hourly": HOURLY,
        "wind_speed_unit": "ms",
        "timezone": "GMT",
        "past_days": max(0, int(np.ceil(past_hours / 24))),
        "forecast_days": max(1, int(np.ceil(forecast_hours / 24))),
    }
    last = None
    for attempt in range(retries):
        try:
            r = requests.get(API_URL, params=params, timeout=30)
            if r.status_code == 429:
                raise GFSError(f"Open-Meteo rechazó la petición (429): {r.json().get('reason', '')}")
            r.raise_for_status()
            data = r.json()
            return data if isinstance(data, list) else [data]
        except GFSError:
            raise
        except (requests.RequestException, ValueError) as e:
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise GFSError(f"No se pudo consultar Open-Meteo: {last}")


def fetch_gfs(glat, glon, past_hours: int = 72, forecast_hours: int = 48):
    """Descarga el GFS horario para la grilla (len(glat) x len(glon)).

    Devuelve (X, times): X (H, nlat, nlon, 4) float32 y times como 'YYYYMMDDHH' (UTC).
    """
    glat, glon = np.asarray(glat, float), np.asarray(glon, float)
    pts = [(la, lo) for la in glat for lo in glon]
    results = []
    for s in range(0, len(pts), CHUNK):
        chunk = pts[s : s + CHUNK]
        results.extend(_request([p[0] for p in chunk], [p[1] for p in chunk], past_hours, forecast_hours))
    if len(results) != len(pts):
        raise GFSError(f"Respuesta incompleta: {len(results)} puntos de {len(pts)}")

    time_iso = results[0]["hourly"]["time"]
    H = len(time_iso)
    arr = {k: np.array([[np.nan if v is None else v for v in r["hourly"][k]] for r in results], dtype=np.float64)
           for k in ("temperature_2m", "relative_humidity_2m", "wind_speed_10m", "wind_direction_10m")}
    U, V = wind_to_uv(arr["wind_speed_10m"], arr["wind_direction_10m"])
    stack = np.stack([arr["relative_humidity_2m"], arr["temperature_2m"] + 273.15, U, V], axis=-1)  # (P, H, 4)
    X = stack.reshape(len(glat), len(glon), H, 4).transpose(2, 0, 1, 3).astype(np.float32)
    times = np.array([datetime.fromisoformat(t).strftime("%Y%m%d%H") for t in time_iso])

    # recorte: desde past_hours antes de "ahora" hasta forecast_hours después
    now = datetime.now(timezone.utc).strftime("%Y%m%d%H")
    now_i = int(np.searchsorted(times, now))
    lo, hi = max(0, now_i - past_hours), min(H, now_i + forecast_hours + 1)
    X, times = X[lo:hi], times[lo:hi]
    if np.isnan(X).any():
        bad = int(np.isnan(X).any(axis=(1, 2, 3)).sum())
        raise GFSError(f"El GFS trae datos faltantes en {bad} horas; no se puede predecir con seguridad.")
    return X, times


def get_gfs_forecast(glat, glon, past_hours: int = 72, forecast_hours: int = 48,
                     cache_path: str | Path = "gfs_cache.npz", cache_max_age_h: float = 3.0):
    """Como fetch_gfs, con caché en disco para respetar el límite de Open-Meteo.

    El límite es de 5 000 llamadas/hora y cada descarga completa cuenta 221.
    """
    cache_path = Path(cache_path)
    if cache_path.exists():
        try:
            c = np.load(cache_path, allow_pickle=False)
            age_h = (time.time() - float(c["fetched_at"])) / 3600.0
            if age_h <= cache_max_age_h:
                return c["X"], c["times"].astype(str), {"source": "cache", "age_h": round(age_h, 2)}
        except Exception:
            pass  # caché corrupta: se vuelve a descargar
    X, times = fetch_gfs(glat, glon, past_hours, forecast_hours)
    np.savez(cache_path, X=X, times=times, fetched_at=time.time())
    return X, times, {"source": "open-meteo", "age_h": 0.0}
