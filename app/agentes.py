"""Página «Conectar un agente»: funciones puras (sin Streamlit) para armar la URL pública del conector MCP.

El origen sale de la variable de entorno CLIMANCHU_PUBLIC_URL si está configurada (así el MCP puede vivir en otro
subdominio que la app); si no, de la propia petición (cabeceras Host / X-Forwarded-*). Si tampoco existe, se devuelve None y la página explica que se configura en el despliegue.
Nunca se inventa un dominio. La UI no llama al servidor MCP.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

# host[:puerto] con letras, dígitos, puntos y guiones (o IPv6 entre corchetes); nada más
_HOST = re.compile(r"^(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"
                   r"|\[[0-9A-Fa-f:.]+\])(?::\d{1,5})?$")
_LOCALES = ("localhost", "127.0.0.1", "[::1]", "0.0.0.0")

HERRAMIENTAS = (
    ("listar_comunidades", "Listar comunidades", "qué comunidades cubre Climanchu y su celda de 3 km"),
    ("prioridad_de_revision", "Prioridad de revisión", "orden de revisión por frío y viento, con nivel, motivo y peor hora"),
    ("comparar_con_global", "Comparar con el pronóstico global", "qué cambia entre el pronóstico de 27 km y el de 3 km"),
    ("pronostico_comunidad", "Pronóstico por comunidad", "serie por hora (hora de Lima) de una comunidad"),
    ("calcular_requerimiento_abrigo", "Requerimiento de abrigo",
     "calculadora sin estado del requerimiento preliminar y los faltantes, con las cifras que le des"),
)

EJEMPLOS = (
    "¿Qué comunidades debo revisar primero en las próximas 24 horas y por qué?",
    "¿A qué hora será peor el frío en Recuay esta noche?",
    "Si en Caraz hay 50 personas afectadas y tengo 100 frazadas, ¿cuántas me faltan?",
)


def _primero(v) -> str:
    """Primer valor de una cabecera que puede venir repetida o separada por comas."""
    return str(v or "").split(",")[0].strip()


def _es_local(host: str) -> bool:
    nombre = host.rsplit(":", 1)[0] if not host.startswith("[") else host.split("]")[0] + "]"
    return nombre.lower() in _LOCALES


def origen_desde_cabeceras(headers) -> str | None:
    """'https://climanchu.ejemplo.org' a partir de X-Forwarded-Host/Host y X-Forwarded-Proto, o None."""
    if not headers:
        return None
    h = {str(k).lower(): v for k, v in dict(headers).items()}
    host = _primero(h.get("x-forwarded-host")) or _primero(h.get("host"))
    if not host or not _HOST.match(host):
        return None
    proto = _primero(h.get("x-forwarded-proto")).lower()
    if proto not in ("http", "https"):
        proto = "http" if _es_local(host) else "https"
    return f"{proto}://{host}"


def origen_desde_entorno(env) -> str | None:
    """CLIMANCHU_PUBLIC_URL si existe y es una URL http(s) válida (sin ruta)."""
    v = str((env or {}).get("CLIMANCHU_PUBLIC_URL", "") or "").strip().rstrip("/")
    if not v:
        return None
    u = urlsplit(v)
    if u.scheme not in ("http", "https") or not u.netloc or not _HOST.match(u.netloc):
        return None
    return f"{u.scheme}://{u.netloc}"


def url_mcp(headers=None, env=None) -> tuple[str | None, str]:
    """(URL del conector o None, de dónde salió: 'peticion' | 'entorno' | 'sin_configurar')."""
    o = origen_desde_entorno(env)           # lo configurado a propósito manda (p. ej. el MCP en otro subdominio)
    if o:
        return o + "/mcp", "entorno"
    o = origen_desde_cabeceras(headers)
    if o:
        return o + "/mcp", "peticion"
    return None, "sin_configurar"


def comando_claude_code(url: str) -> str:
    return f"claude mcp add --transport http climanchu {url}"


def es_local(url: str) -> bool:
    """True si la URL apunta a este equipo (localhost, 127.0.0.1, ::1): Claude en la web no puede llegar a ella."""
    host = urlsplit(url or "").netloc
    return bool(host) and _es_local(host)
