"""Flujo de punta a punta: GFS (27 km) -> modelo -> mapas de 3 km.

    python -m climanchu.forecast            # GFS en vivo (Open-Meteo)
    python -m climanchu.forecast --demo     # datos GFS reales del reto (sin internet)
"""
from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .data.gfs import GFSError, get_gfs_forecast
from .model.predictor import Climanchu

ROOT = Path(__file__).resolve().parents[1]
DEMO_PATH = ROOT / "models" / "demo_gfs.npz"


@dataclass
class Forecast:
    Y: np.ndarray          # (H, 70, 35, 4): RH %, T K, U m/s, V m/s
    times: np.ndarray      # 'YYYYMMDDHH' (UTC)
    X: np.ndarray          # (H, 17, 13, 4) GFS usado
    source: str            # 'open-meteo' | 'cache' | 'demo'
    seconds: float
    X_times: np.ndarray | None = None   # horas UTC de cada paso de X (para alinear GFS y salida)


def run_forecast(model: Climanchu, hours: int = 48, demo: bool = False,
                 cache_path: str | Path = ROOT / "gfs_cache.npz") -> Forecast:
    """Pronóstico de `hours` horas hacia adelante desde la hora actual (o la demo)."""
    t0 = time.time()
    if demo:
        d = np.load(DEMO_PATH)
        X, times, source = d["X"], d["times"].astype(str), "demo"
        target = times[-hours:] if len(times) > hours else times
    else:
        X, times, info = get_gfs_forecast(model.statics.glat, model.statics.glon, past_hours=72,
                                          forecast_hours=hours, cache_path=cache_path)
        source = info["source"]
        now = time.strftime("%Y%m%d%H", time.gmtime())
        target = times[times >= now][:hours]
        if len(target) == 0:
            raise GFSError("El GFS descargado no contiene horas futuras.")
    Y = model.predict(X, times, target_times=target)
    return Forecast(Y=Y, times=np.asarray(target), X=X, source=source, seconds=time.time() - t0,
                    X_times=np.asarray(times).astype(str))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--demo", action="store_true", help="usa datos GFS reales del reto, sin internet")
    ap.add_argument("--hours", type=int, default=48)
    a = ap.parse_args()
    m = Climanchu()
    f = run_forecast(m, hours=a.hours, demo=a.demo)
    T = f.Y[..., 1] - 273.15
    print(f"fuente={f.source} horas={len(f.times)} ({f.times[0]}..{f.times[-1]} UTC) en {f.seconds:.1f}s")
    print(f"T 3 km: min {T.min():.1f} °C, max {T.max():.1f} °C | RH {f.Y[...,0].min():.0f}-{f.Y[...,0].max():.0f} %")


if __name__ == "__main__":
    main()
