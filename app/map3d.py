"""Genera el HTML del tablero 3D (Three.js) a partir de los datos de `services.build_payload`."""
from __future__ import annotations

import json
from pathlib import Path

from .noche import config_js as noche_js
from .tokens import FONTS_URL, css_vars

TEMPLATE = Path(__file__).resolve().parent / "templates" / "map3d.html"
# Three.js r128 desde cdnjs (versión fija) con integridad SRI; copia local en app/static/ como respaldo.
THREE_SRI = "sha512-dLxUelApnYxpLt6K2iomGngnHO83iUvZytA3YjDUCjT0HDOHKXnVYdf3hU4JjM8uEhxf9nD1/ey98U3t2vZ0qQ=="

# Lo que el mapa usa de cada comunidad en una ventana (el resto del precálculo sirve a Ruta/Informe).
_CLAVES_M = ("nv", "pos", "ph", "tm", "tmh", "sm", "vm", "vmh", "no", "inc", "pc", "mc", "mo")
_CLAVES_PASO = ("a", "b", "n", "o", "e")


def payload_json(payload: dict) -> str:
    """JSON compacto y seguro para incrustar dentro de <script>."""
    s = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return s.replace("</", "<\\/").replace("<!--", "<\\!--")


def _serie(prio: dict, serie: str, largo: int):
    d = prio.get(serie) or {}
    return d.get(str(largo), d.get(largo))


def para_mapa(payload: dict, h: int = 0, largo: int | None = None, sim: bool = False) -> dict:
    """Payload del mapa: el mismo pronóstico, pero con la priorización SOLO de la ventana que la app tiene elegida
    (largo y real/simulación) y sin los campos que el mapa ya no muestra («qué cambia» vive en Ruta e Informe).

    No recalcula nada: solo selecciona. `ini` dice al mapa en qué hora arrancar (la misma que la lista de Inicio).
    """
    prio = payload.get("prio")
    if not prio:
        return payload
    largos = [int(x) for x in (prio.get("largos") or [24])]
    largo = int(largo) if largo in largos else largos[0]
    serie = "sim" if sim and prio.get("sim") else "real"
    pasos = _serie(prio, serie, largo) or []
    pasos = [{**{k: p[k] for k in _CLAVES_PASO if k in p},
              "m": [{k: x.get(k) for k in _CLAVES_M} for x in p.get("m", [])]} for p in pasos]
    h = int(h) if isinstance(h, int) and 0 <= h < len(pasos) else 0
    out = {k: v for k, v in payload.items() if k != "prio"}
    out["prio"] = {"pasos": pasos, "win": largo, "sim": serie == "sim", "simC": prio.get("simC"),
                   "sigma": prio.get("sigma"), "umbral": prio.get("umbral")}
    out["ini"] = {"h": h}
    return out


def render_html(payload: dict, h: int = 0, largo: int | None = None, sim: bool = False) -> str:
    html = TEMPLATE.read_text(encoding="utf-8")
    return (html.replace("__SRI__", THREE_SRI).replace("__FONTS__", FONTS_URL).replace("__CSS_VARS__", css_vars())
            .replace("__NOCHE__", payload_json(noche_js()))
            .replace("__PAYLOAD__", payload_json(para_mapa(payload, h, largo, sim))))
