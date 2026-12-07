"""Genera el HTML del tablero 3D (Three.js) a partir de los datos de `services.build_payload`."""
from __future__ import annotations

import json
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "templates" / "map3d.html"
# Three.js r128 desde cdnjs (versión fija) con integridad SRI; copia local en app/static/ como respaldo.
THREE_SRI = "sha512-dLxUelApnYxpLt6K2iomGngnHO83iUvZytA3YjDUCjT0HDOHKXnVYdf3hU4JjM8uEhxf9nD1/ey98U3t2vZ0qQ=="


def payload_json(payload: dict) -> str:
    """JSON compacto y seguro para incrustar dentro de <script>."""
    s = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return s.replace("</", "<\\/").replace("<!--", "<\\!--")


def render_html(payload: dict) -> str:
    html = TEMPLATE.read_text(encoding="utf-8")
    return html.replace("__SRI__", THREE_SRI).replace("__PAYLOAD__", payload_json(payload))
