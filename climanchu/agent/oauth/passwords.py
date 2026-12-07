"""Contraseña del dueño: scrypt de la biblioteca estándar, con parámetros acotados al verificar."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from ..auth.base import AuthConfigError

N, R, P = 2**15, 8, 1
MAX_N = 2**17                       # tope al VERIFICAR: un hash manipulado no puede forzar un costo enorme
MIN_LEN, MAX_LEN = 12, 128


def _b64(b: bytes) -> str:
    """Base64 URL-safe sin relleno: sin '$', '+', '/' ni '=', para que sobreviva a archivos .env y a Compose
    (que interpretan '$nombre' como variable y corromperían el hash en silencio)."""
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _unb64(t: str) -> bytes:
    if not t or not all(c.isalnum() or c in "-_" for c in t):
        raise ValueError("base64 inválido")
    return base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))


def hash_password(password: str, *, n: int = N, r: int = R, p: int = P) -> str:
    """'scrypt:n:r:p:sal:hash' (sin '$'). Exige 12-128 caracteres."""
    if not isinstance(password, str) or not MIN_LEN <= len(password) <= MAX_LEN:
        raise AuthConfigError(f"La contraseña debe tener entre {MIN_LEN} y {MAX_LEN} caracteres")
    sal = secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode("utf-8"), salt=sal, n=n, r=r, p=p, dklen=32, maxmem=128 * 1024 * 1024)
    return f"scrypt:{n}:{r}:{p}:{_b64(sal)}:{_b64(h)}"


def parse_hash(valor: str) -> tuple[int, int, int, bytes, bytes]:
    """Valida el formato del hash configurado. Lanza AuthConfigError si es inválido."""
    try:
        alg, n, r, p, sal, h = valor.split(":")
        n, r, p = int(n), int(r), int(p)
        sal, h = _unb64(sal), _unb64(h)
    except Exception:
        raise AuthConfigError("El hash de la contraseña del dueño no tiene el formato 'scrypt:n:r:p:sal:hash'") from None
    if alg != "scrypt" or not (2**10 <= n <= MAX_N) or n & (n - 1) or not 1 <= r <= 16 or not 1 <= p <= 4 or len(sal) < 8 or len(h) < 16:
        raise AuthConfigError("El hash de la contraseña del dueño tiene parámetros inválidos")
    return n, r, p, sal, h


def verify_password(password: str, valor: str) -> bool:
    """Verificación de tiempo constante. Nunca lanza por una contraseña incorrecta."""
    try:
        n, r, p, sal, esperado = parse_hash(valor)
    except AuthConfigError:
        return False
    if not isinstance(password, str) or len(password) > MAX_LEN:
        return False
    h = hashlib.scrypt(password.encode("utf-8"), salt=sal, n=n, r=r, p=p, dklen=len(esperado), maxmem=128 * 1024 * 1024)
    return hmac.compare_digest(h, esperado)
