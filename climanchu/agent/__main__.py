"""Línea de comandos del servidor para agentes.

    python -m climanchu.agent stdio                 # agente local (p. ej. Claude Desktop/Code); sin red, sin autenticación
    python -m climanchu.agent http                  # servidor HTTP con autenticación (ver README / docs)
    python -m climanchu.agent keys new --label x    # genera una clave de API (se muestra UNA sola vez)
    python -m climanchu.agent owner hash-password   # hash de la contraseña del dueño (para el servidor de autorización embebido)
    python -m climanchu.agent owner revoke-all --db RUTA   # revoca todas las conexiones OAuth
"""
from __future__ import annotations

import argparse
import logging
import os
import sys

from .auth import AuthConfigError, CompositeVerifier, build_providers, nueva_clave
from .config import Settings


def _tools(settings: Settings):
    from climanchu.application.forecast_service import ForecastService

    from .ratelimit import RateLimiter
    from .tools import AgentTools
    return AgentTools(ForecastService(settings.fuente, ttl_s=settings.ttl_s), RateLimiter(settings.rate_limit_per_min))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m climanchu.agent", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("stdio", help="transporte stdio (proceso local)")
    h = sub.add_parser("http", help="transporte HTTP (streamable) con autenticación")
    h.add_argument("--host", default=None)
    h.add_argument("--port", type=int, default=None)
    h.add_argument("--insecure-no-auth", action="store_true", help="SIN autenticación; solo en localhost, para pruebas")
    k = sub.add_parser("keys", help="gestión de claves de API")
    ks = k.add_subparsers(dest="kcmd", required=True)
    kn = ks.add_parser("new", help="genera una clave nueva")
    kn.add_argument("--label", required=True)
    o = sub.add_parser("owner", help="servidor de autorización de un solo dueño")
    os_ = o.add_subparsers(dest="ocmd", required=True)
    hp = os_.add_parser("hash-password", help="genera el hash de la contraseña (no la guarda en ningún lado)")
    hp.add_argument("--password-stdin", action="store_true", help="lee la contraseña de la entrada estándar en lugar de pedirla")
    rv = os_.add_parser("revoke-all", help="revoca todos los tokens y códigos emitidos")
    rv.add_argument("--db", required=True)
    a = ap.parse_args(argv)
    logging.basicConfig(level=os.environ.get("CLIMANCHU_LOG", "INFO"), stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    try:
        if a.cmd == "keys":
            clave, entrada = nueva_clave(a.label)
            print(f"Clave (guárdala ahora; no se vuelve a mostrar):\n  {clave}\n\n"
                  f"Entrada para el servidor (solo el hash):\n  CLIMANCHU_AUTH_<NOMBRE>_KEYS={entrada}")
            return 0
        if a.cmd == "owner":
            if a.ocmd == "hash-password":
                import getpass

                from .oauth.passwords import hash_password
                if a.password_stdin:
                    pw = sys.stdin.readline().rstrip("\n")
                else:
                    pw = getpass.getpass("Contraseña (12-128 caracteres): ")
                    if pw != getpass.getpass("Repite la contraseña: "):
                        raise AuthConfigError("Las contraseñas no coinciden")
                print(f"CLIMANCHU_AUTH_<NOMBRE>_PASSWORD_HASH={hash_password(pw)}")
                return 0
            from .oauth.store import Almacen
            Almacen(a.db).revocar_todo()
            print("Todas las conexiones fueron revocadas.")
            return 0
        settings = Settings.from_env()
        if a.cmd == "stdio":
            from .server import build_server
            build_server(_tools(settings)).run("stdio")
            return 0
        if a.host or a.port:
            from dataclasses import replace
            settings = replace(settings, host=a.host or settings.host, port=a.port or settings.port)
            settings.validar()
        providers = build_providers(os.environ, settings.resource_url)
        from .http import build_http_app
        app = build_http_app(settings, _tools(settings), CompositeVerifier(providers), permitir_sin_autenticacion=a.insecure_no_auth)
        import uvicorn
        uvicorn.run(app, host=settings.host, port=settings.port, log_level="info", proxy_headers=True)
        return 0
    except AuthConfigError as e:
        print(f"ERROR de configuración: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
