"""Motivos geométricos de inspiración textil andina, abstractos y propios (SVG generado desde app/tokens.py).

No copian el diseño de ninguna comunidad concreta: son formas básicas de la geometría de los tejidos de la sierra
(escalón, rombo escalonado, zigzag, franjas) dibujadas en una retícula de píxeles. Son ACENTO, nunca fondo de texto
corrido. Dónde se usa cada uno:

- chakana(): rombo escalonado con una celda al centro (la celda de 3 km). Logotipo, marcador de títulos de sección,
  estado vacío.
- guarda(): guarda de escalones (pirámides escalonadas alternas). Banda bajo la cabecera y separadores de sección.
- zigzag(): línea quebrada fina. Separador secundario y pie.
- franja (CSS, ver styles.py): franjas de colores tipo aguayo en el borde superior del marco del mapa y del pie.
- rombo (CSS clip-path): marcadores de la ruta (cada estación es un rombo).
"""
from __future__ import annotations

import base64
from urllib.parse import quote

from .tokens import TOKENS

T = TOKENS

# Chakana / rombo escalonado en retícula 7×7 (filas de ancho 3, 5, 7, 7, 7, 5, 3): 12 esquinas, como la cruz
# escalonada andina, sin adornos figurativos.
_CHAKANA = ((2, 4), (1, 5), (0, 6), (0, 6), (0, 6), (1, 5), (2, 4))


def _rects(filas, color: str, u: float = 1, dx: float = 0, dy: float = 0) -> str:
    return "".join(f'<rect x="{dx + a * u:g}" y="{dy + r * u:g}" width="{(b - a + 1) * u:g}" height="{u:g}" fill="{color}"/>'
                   for r, (a, b) in enumerate(filas))


def chakana(size: int = 44, fondo: str | None = None, titulo: str | None = "Logotipo de Climanchu") -> str:
    """Rombo escalonado naranja con un hueco de 3×3 y una celda crema al centro («la celda de 3 km»)."""
    fondo = fondo or T["bg"]
    cuerpo = (_rects(_CHAKANA, T["naranja"])
              + f'<rect x="2" y="2" width="3" height="3" fill="{fondo}"/>'
              + f'<rect x="3" y="3" width="1" height="1" fill="{T["papel"]}"/>')
    rol = f'role="img" aria-label="{titulo}"' if titulo else 'aria-hidden="true"'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 7 7" width="{size}" height="{size}" '
            f'shape-rendering="crispEdges" {rol}>{cuerpo}</svg>')


def _guarda_svg() -> str:
    """Baldosa 48×12: pirámide escalonada naranja con ojo, y otra en naranja quemado (se repite en horizontal)."""
    def pir(x0: int, color: str) -> str:
        p = f"M{x0} 12V9h3V6h3V3h3V0h6v3h3v3h3v3h3v3Z"
        return f'<path d="{p}" fill="{color}"/><rect x="{x0 + 10.5:g}" y="6" width="3" height="3" fill="{T["bg"]}"/>'
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 12" width="48" height="12" '
            f'shape-rendering="crispEdges">{pir(0, T["naranja"])}{pir(24, T["naranja_o"])}</svg>')


def _zigzag_svg(color: str) -> str:
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 10" width="16" height="10">'
            f'<path d="M0 8 L8 2 L16 8" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="miter"/></svg>')


def _uri(svg: str) -> str:
    return 'url("data:image/svg+xml,' + quote(svg, safe="") + '")'


def guarda() -> str:
    return _guarda_svg()


def zigzag() -> str:
    return _zigzag_svg(T["line2"])


def css_motivos() -> str:
    """Variables CSS con los motivos como imágenes (data URI); viven en :root junto a los tokens."""
    return "\n  ".join([
        f"--m-guarda:{_uri(_guarda_svg())};",
        f"--m-zigzag:{_uri(_zigzag_svg(T['line2']))};",
        f"--m-zigzag-n:{_uri(_zigzag_svg(T['naranja']))};",
        f"--m-chakana:{_uri(chakana(14, titulo=None))};",
    ])


def chakana_data_uri(size: int = 64) -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(chakana(size).encode("utf-8")).decode("ascii")


CATALOGO = (
    ("Chakana (rombo escalonado)", "chakana",
     "Logotipo, marcador de cada título de sección y estado vacío. La celda crema del centro es la celda de 3 km."),
    ("Guarda de escalones", "guarda",
     "Banda bajo la cabecera de todas las páginas y arranque de los separadores de sección."),
    ("Zigzag", "zigzag", "Separador secundario y borde del pie. Siempre en gris de línea: no compite con el texto."),
    ("Franjas de aguayo", "franja", "Borde superior del marco del mapa 3D y del pie: franjas de naranja, crema y gris."),
    ("Rombo de ruta", "rombo", "Cada estación de la ruta es un rombo con su número; el relleno es el color del nivel."),
)
