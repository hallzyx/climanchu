"""Límite de solicitudes por identidad (ventana deslizante de 60 s, en memoria)."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class RateLimitExceeded(ValueError):
    pass


class RateLimiter:
    def __init__(self, max_per_min: int, ventana_s: float = 60.0, reloj=time.monotonic) -> None:
        self.max, self.ventana, self._reloj = int(max_per_min), float(ventana_s), reloj
        self._eventos: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, clave: str) -> None:
        ahora = self._reloj()
        with self._lock:
            q = self._eventos[clave]
            while q and ahora - q[0] >= self.ventana:
                q.popleft()
            if len(q) >= self.max:
                espera = int(self.ventana - (ahora - q[0])) + 1
                raise RateLimitExceeded(f"Límite de {self.max} solicitudes por minuto superado. Reintenta en ~{espera} s.")
            q.append(ahora)
            if len(self._eventos) > 5000:                       # evita crecimiento sin límite
                for k in [k for k, v in self._eventos.items() if not v]:
                    del self._eventos[k]
