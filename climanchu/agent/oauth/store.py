"""Almacenamiento SQLite del servidor de autorización. SOLO se guardan hashes de secretos.

Un código de autorización, un token de acceso y uno de refresco son aleatorios de 256 bits; en disco queda su SHA-256.
Una filtración de la base no permite reutilizar ningún token. Cada concesión pertenece a una "familia": si se reusa un
código o un token de refresco ya consumido, se revoca la familia entera (detección de reuso).
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

CODE_TTL_S = 300
PENDIENTE_TTL_S = 600
MAX_CLIENTES = 500
MAX_PENDIENTES = 200


def sha(valor: str) -> str:
    return hashlib.sha256(valor.encode("utf-8")).hexdigest()


def secreto(prefijo: str) -> str:
    return prefijo + secrets.token_urlsafe(32)


@dataclass
class FilaToken:
    hash: str
    tipo: str
    client_id: str
    scopes: list[str]
    resource: str | None
    subject: str
    familia: str
    expira: float
    usado: bool


class Almacen:
    def __init__(self, ruta: str | Path, reloj: Callable[[], float] = time.time) -> None:
        self._reloj = reloj
        self._lock = threading.RLock()
        if str(ruta) != ":memory:":
            Path(ruta).parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(ruta, os.O_CREAT | os.O_RDWR, 0o600)           # solo el dueño del proceso puede leerla
            os.close(fd)
        self._db = sqlite3.connect(str(ruta), check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        with self._lock:
            self._db.executescript("""
                PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;
                CREATE TABLE IF NOT EXISTS clientes (client_id TEXT PRIMARY KEY, info TEXT NOT NULL, creado REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS pendientes (hash TEXT PRIMARY KEY, client_id TEXT NOT NULL, datos TEXT NOT NULL, expira REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS codigos (hash TEXT PRIMARY KEY, client_id TEXT NOT NULL, redirect_uri TEXT NOT NULL,
                    explicito INTEGER NOT NULL, challenge TEXT NOT NULL, scopes TEXT NOT NULL, resource TEXT, subject TEXT NOT NULL,
                    familia TEXT NOT NULL, expira REAL NOT NULL, usado INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS tokens (hash TEXT PRIMARY KEY, tipo TEXT NOT NULL, client_id TEXT NOT NULL, scopes TEXT NOT NULL,
                    resource TEXT, subject TEXT NOT NULL, familia TEXT NOT NULL, expira REAL NOT NULL, usado INTEGER NOT NULL DEFAULT 0,
                    creado REAL NOT NULL);
                CREATE INDEX IF NOT EXISTS ix_tokens_familia ON tokens(familia);
                CREATE INDEX IF NOT EXISTS ix_tokens_client ON tokens(client_id);
                CREATE INDEX IF NOT EXISTS ix_codigos_familia ON codigos(familia);
            """)

    def _x(self, sql: str, *p):
        with self._lock:
            return self._db.execute(sql, p)

    def limpiar(self) -> None:
        ahora = self._reloj()
        self._x("DELETE FROM pendientes WHERE expira < ?", ahora)
        self._x("DELETE FROM codigos WHERE expira < ?", ahora - 3600)
        self._x("DELETE FROM tokens WHERE expira < ?", ahora - 3600)

    # ------------------------------------------------------------------ clientes
    def guardar_cliente(self, client_id: str, info: dict) -> bool:
        with self._lock:
            n = self._x("SELECT COUNT(*) FROM clientes").fetchone()[0]
            if n >= MAX_CLIENTES:                                     # libera clientes viejos que nunca recibieron tokens
                self._x("""DELETE FROM clientes WHERE creado < ? AND client_id NOT IN (SELECT client_id FROM tokens)""", self._reloj() - 86400)
                n = self._x("SELECT COUNT(*) FROM clientes").fetchone()[0]
                if n >= MAX_CLIENTES:
                    return False
            self._x("INSERT INTO clientes (client_id, info, creado) VALUES (?,?,?)", client_id, json.dumps(info), self._reloj())
            return True

    def cliente(self, client_id: str) -> dict | None:
        r = self._x("SELECT info FROM clientes WHERE client_id=?", client_id).fetchone()
        return json.loads(r["info"]) if r else None

    def clientes_con_acceso(self) -> list[dict]:
        ahora = self._reloj()
        filas = self._x("""SELECT c.client_id, c.info, MAX(t.creado) AS ultimo, COUNT(t.hash) AS n FROM clientes c
                           JOIN tokens t ON t.client_id=c.client_id AND t.tipo='refresh' AND t.usado=0 AND t.expira>?
                           GROUP BY c.client_id ORDER BY ultimo DESC""", ahora).fetchall()
        return [{"client_id": f["client_id"], "nombre": json.loads(f["info"]).get("client_name") or "Aplicación", "ultimo": f["ultimo"]} for f in filas]

    # ------------------------------------------------------------------ solicitudes pendientes (entre /authorize y el consentimiento)
    def nueva_pendiente(self, client_id: str, datos: dict) -> str:
        self.limpiar()
        rid = secreto("")
        self._x("INSERT INTO pendientes (hash, client_id, datos, expira) VALUES (?,?,?,?)", sha(rid), client_id, json.dumps(datos),
                self._reloj() + PENDIENTE_TTL_S)
        return rid

    def pendiente(self, rid: str) -> dict | None:
        if not isinstance(rid, str) or not 20 <= len(rid) <= 100:
            return None
        r = self._x("SELECT client_id, datos, expira FROM pendientes WHERE hash=?", sha(rid)).fetchone()
        if not r or r["expira"] < self._reloj():
            return None
        return {"client_id": r["client_id"], **json.loads(r["datos"])}

    def contar_pendientes(self) -> int:
        return self._x("SELECT COUNT(*) FROM pendientes WHERE expira >= ?", self._reloj()).fetchone()[0]

    def consumir_pendiente(self, rid: str) -> None:
        self._x("DELETE FROM pendientes WHERE hash=?", sha(rid))

    # ------------------------------------------------------------------ códigos
    def nuevo_codigo(self, *, client_id: str, redirect_uri: str, explicito: bool, challenge: str, scopes: list[str],
                     resource: str | None, subject: str) -> str:
        codigo = secreto("cmc_")
        self._x("""INSERT INTO codigos (hash, client_id, redirect_uri, explicito, challenge, scopes, resource, subject, familia, expira)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""", sha(codigo), client_id, redirect_uri, int(explicito), challenge, json.dumps(scopes),
                resource, subject, secreto(""), self._reloj() + CODE_TTL_S)
        return codigo

    def codigo(self, codigo: str) -> dict | None:
        r = self._x("SELECT * FROM codigos WHERE hash=?", sha(codigo)).fetchone()
        return dict(r) if r else None

    def marcar_codigo_usado(self, codigo: str) -> bool:
        """Atómico: True solo para la PRIMERA vez (evita que dos canjes simultáneos funcionen ambos)."""
        return self._x("UPDATE codigos SET usado=1 WHERE hash=? AND usado=0", sha(codigo)).rowcount == 1

    # ------------------------------------------------------------------ tokens
    def emitir_tokens(self, *, client_id: str, scopes: list[str], resource: str | None, subject: str, familia: str,
                      acceso_ttl: float, refresco_ttl: float) -> tuple[str, str]:
        acceso, refresco = secreto("cmo_"), secreto("cmr_")
        ahora = self._reloj()
        with self._lock:
            for tok, tipo, ttl in ((acceso, "access", acceso_ttl), (refresco, "refresh", refresco_ttl)):
                self._x("INSERT INTO tokens (hash,tipo,client_id,scopes,resource,subject,familia,expira,creado) VALUES (?,?,?,?,?,?,?,?,?)",
                        sha(tok), tipo, client_id, json.dumps(scopes), resource, subject, familia, ahora + ttl, ahora)
        return acceso, refresco

    def token(self, valor: str, tipo: str) -> FilaToken | None:
        if not isinstance(valor, str) or len(valor) > 200:
            return None
        r = self._x("SELECT * FROM tokens WHERE hash=? AND tipo=?", sha(valor), tipo).fetchone()
        if not r:
            return None
        return FilaToken(r["hash"], r["tipo"], r["client_id"], json.loads(r["scopes"]), r["resource"], r["subject"], r["familia"],
                         r["expira"], bool(r["usado"]))

    def marcar_refresco_usado(self, valor: str) -> bool:
        """Atómico: True solo para la primera vez que se usa un token de refresco."""
        return self._x("UPDATE tokens SET usado=1 WHERE hash=? AND usado=0", sha(valor)).rowcount == 1

    def familia_de(self, valor: str) -> str | None:
        r = self._x("SELECT familia FROM tokens WHERE hash=?", sha(valor)).fetchone()
        return r["familia"] if r else None

    def revocar_familia(self, familia: str) -> None:
        with self._lock:
            self._x("DELETE FROM tokens WHERE familia=?", familia)
            self._x("DELETE FROM codigos WHERE familia=?", familia)

    def revocar_cliente(self, client_id: str) -> None:
        with self._lock:
            self._x("DELETE FROM tokens WHERE client_id=?", client_id)
            self._x("DELETE FROM codigos WHERE client_id=?", client_id)

    def revocar_todo(self) -> None:
        with self._lock:
            self._x("DELETE FROM tokens")
            self._x("DELETE FROM codigos")
            self._x("DELETE FROM pendientes")

    def contar_tokens(self) -> int:
        return self._x("SELECT COUNT(*) FROM tokens").fetchone()[0]

    def volcado_secretos_crudos(self) -> str:
        """Solo para pruebas: texto de toda la base, para comprobar que no hay secretos en claro."""
        with self._lock:
            return "\n".join(str(tuple(r)) for t in ("clientes", "pendientes", "codigos", "tokens")
                             for r in self._db.execute(f"SELECT * FROM {t}"))
