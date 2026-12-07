"""Servicio que calcula el pronóstico UNA vez y lo reutiliza (el modelo tarda segundos; no se repite por petición).

Seguro entre hilos: el cálculo se serializa con un candado y el resultado se conserva `ttl_s` segundos.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from climanchu.data.gfs import GFSError
from climanchu.forecast import Forecast, run_forecast
from climanchu.model.predictor import Climanchu

from .comunidades import COMUNIDADES, Comunidad
from .geo import align_gfs
from .series import series_comunidades


@dataclass
class Snapshot:
    forecast: Forecast
    X_alineado: np.ndarray            # GFS recortado a las horas pronosticadas
    series: dict                      # salida de `series_comunidades`
    celdas: dict[str, tuple[int, int]]
    creado: float                     # time.time() del cálculo
    comunidades: tuple[Comunidad, ...]


class ForecastService:
    """`fuente`: 'demo' (GFS real del reto, julio 2024, sin internet) o 'live' (Open-Meteo)."""

    def __init__(self, fuente: str = "demo", horas: int = 48, ttl_s: float = 1800.0,
                 comunidades: tuple[Comunidad, ...] = COMUNIDADES, model: Climanchu | None = None,
                 cache_path: str | Path | None = None) -> None:
        if fuente not in ("demo", "live"):
            raise ValueError("fuente debe ser 'demo' o 'live'")
        self.fuente, self.horas, self.ttl_s, self.comunidades = fuente, int(horas), float(ttl_s), comunidades
        self._model, self._cache_path = model, cache_path
        self._lock = threading.Lock()
        self._snap: Snapshot | None = None

    def _modelo(self) -> Climanchu:
        if self._model is None:
            self._model = Climanchu()
        return self._model

    def snapshot(self) -> Snapshot:
        """Pronóstico vigente; lo recalcula si no existe o venció. Lanza GFSError si el modo en vivo falla."""
        with self._lock:
            if self._snap is not None and (time.time() - self._snap.creado) < self.ttl_s:
                return self._snap
            m = self._modelo()
            kw = {"cache_path": self._cache_path} if self._cache_path else {}
            f = run_forecast(m, hours=self.horas, demo=(self.fuente == "demo"), **kw)
            Xg = align_gfs(f.X, f.X_times, f.times)
            st = m.statics
            s = series_comunidades(f.Y, Xg, st.wlat, st.wlon, st.glat, st.glon, self.comunidades)
            self._snap = Snapshot(f, Xg, s, {n: tuple(c) for n, c in zip(s["nombres"], s["celdas"])},
                                  time.time(), self.comunidades)
            return self._snap

    def invalidar(self) -> None:
        with self._lock:
            self._snap = None


__all__ = ["ForecastService", "Snapshot", "GFSError"]
