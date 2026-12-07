"""Sesión del dueño (cookie firmada, sin estado en el servidor), tokens CSRF y bloqueo por intentos fallidos."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
from collections.abc import Callable

COOKIE = "climanchu_owner"
SESION_TTL_S = 12 * 3600


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


class Sesiones:
    """Firma con HMAC-SHA256. La clave deriva del secreto del servidor Y del hash de la contraseña:
    cambiar la contraseña invalida todas las sesiones y todos los tokens CSRF."""

    def __init__(self, secreto: bytes, hash_password: str, reloj: Callable[[], float] = time.time) -> None:
        self._clave = hmac.new(secreto, b"sesion|" + hash_password.encode(), hashlib.sha256).digest()
        self._reloj = reloj

    def _firma(self, *partes: str) -> str:
        return _b64(hmac.new(self._clave, "|".join(partes).encode(), hashlib.sha256).digest())

    # ---- sesión
    def nueva(self) -> tuple[str, str]:
        """(valor_de_cookie, id_de_sesion)."""
        sid = _b64(secrets.token_bytes(16))
        exp = str(int(self._reloj()) + SESION_TTL_S)
        return f"{sid}.{exp}.{self._firma('c', sid, exp)}", sid

    def leer(self, valor: str | None) -> str | None:
        """Devuelve el id de sesión si la cookie es auténtica y no venció; si no, None."""
        if not valor or len(valor) > 200:
            return None
        try:
            sid, exp, firma = valor.split(".")
            if not hmac.compare_digest(firma, self._firma("c", sid, exp)):
                return None
            return sid if int(exp) > self._reloj() else None
        except ValueError:
            return None

    # ---- CSRF: ligado a la sesión (o al paso de login) y a un propósito
    def csrf(self, ancla: str, proposito: str) -> str:
        return self._firma("csrf", ancla, proposito)

    def csrf_valido(self, token: str | None, ancla: str, proposito: str) -> bool:
        return bool(token) and hmac.compare_digest(token, self.csrf(ancla, proposito))


class BloqueoLogin:
    """Tras `max_fallos` fallos seguidos, bloquea los intentos durante `bloqueo_s`. Un solo dueño: contador global."""

    def __init__(self, max_fallos: int = 5, bloqueo_s: float = 900.0, reloj: Callable[[], float] = time.time) -> None:
        self.max, self.bloqueo, self._reloj = max_fallos, bloqueo_s, reloj
        self._fallos, self._hasta = 0, 0.0
        self._lock = threading.Lock()

    def bloqueado(self) -> int:
        """Segundos que faltan para desbloquear (0 = libre)."""
        with self._lock:
            return max(0, int(self._hasta - self._reloj()) + (1 if self._hasta > self._reloj() else 0))

    def fallo(self) -> None:
        with self._lock:
            self._fallos += 1
            if self._fallos >= self.max:
                self._hasta, self._fallos = self._reloj() + self.bloqueo, 0

    def exito(self) -> None:
        with self._lock:
            self._fallos = 0
