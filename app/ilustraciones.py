"""Ilustraciones de las slides de /ppt: funciones puras que devuelven un SVG hecho de cuadritos.

Reglas (ver tests/test_presentacion.py):
- Cada color es una variable CSS de los tokens (`var(--…)`, app/tokens.py); aquí no hay ningún color suelto.
- Un nivel de exposición se dibuja SIEMPRE con `_nivel()`: color + símbolo + texto (rojo !!, ámbar !, verde o).
- El naranja de marca no codifica riesgo: en el mosaico solo dice «más templado» (valle) frente al azul de la puna.
- El texto que explica cada dibujo va fuera del SVG (leyenda HTML de la slide), para que en un teléfono no encoja.
"""
from __future__ import annotations


def _v(token: str) -> str:
    return f"var(--{token})"


def _rect(x, y, w, h, color, extra: str = "") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" style="fill:{_v(color)}" {extra}/>'


def _texto(x, y, txt: str, color: str = "text", tam: int = 22, peso: str = "700", ancla: str = "start") -> str:
    return (f'<text x="{x}" y="{y}" text-anchor="{ancla}" font-size="{tam}" font-weight="{peso}" '
            f'style="fill:{_v(color)}">{txt}</text>')


# Nivel: (relleno del símbolo, tinta del símbolo, color del texto, símbolo, texto). Igual que en la app.
NIVELES = {
    "rojo": ("rojo-f", "rojo-i", "rojo", "!!", "revisar primero"),
    "ambar": ("ambar-f", "ambar-i", "ambar", "!", "vigilar"),
    "verde": ("verde-f", "verde-i", "verde", "o", "sin alerta"),
}


def _nivel(x, y, clase: str, tam: int = 22, con_texto: bool = True) -> str:
    """Cuadrito de nivel con su símbolo y, a la derecha, su texto. Color + símbolo + texto, siempre."""
    f, i, c, sym, txt = NIVELES[clase]
    lado = tam * 1.6
    out = (_rect(x, y, lado, lado, f, 'rx="4"')
           + _texto(x + lado / 2, y + lado * .72, sym, i, tam, "700", "middle"))
    if con_texto:
        out += _texto(x + lado + tam * .5, y + lado * .72, txt, c, tam)
    return out


def _svg(ancho: int, alto: int, etiqueta: str, cuerpo: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} {alto}" role="img" '
            f'aria-label="{etiqueta}" font-family="Atkinson Hyperlegible Next, system-ui, sans-serif" '
            f'preserveAspectRatio="xMidYMid meet">{cuerpo}</svg>')


def _frazada(x, y, w, h) -> str:
    """Frazada doblada con franjas de aguayo (naranja y naranja quemado)."""
    out = _rect(x, y, w, h, "naranja", 'rx="3"')
    for k in range(1, 4):
        out += _rect(x, y + k * h / 4 - h / 16, w, h / 8, "naranja-o")
    return out


def _casa(x, y, lado, techo: str = "piedra") -> str:
    """Comunidad: casita cuadrada con techo escalonado (motivo andino)."""
    paso = lado / 6
    out = _rect(x, y + lado * .45, lado, lado * .55, "mapa-" + techo)
    out += _rect(x + paso, y + lado * .3, lado - 2 * paso, lado * .16, "mapa-tierra")
    out += _rect(x + 2 * paso, y + lado * .15, lado - 4 * paso, lado * .16, "mapa-tierra")
    out += _rect(x + lado / 2 - paso / 2, y + lado * .7, paso, lado * .3, "sunk")
    return out


# ----------------------------------------------------------------------------- slide 1: la noche de helada
def noche() -> str:
    """Seis comunidades de noche, una sola pila de frazadas y una pregunta: ¿a cuál primero?"""
    out = _rect(0, 0, 420, 270, "noche-cielo", 'rx="10"')
    for x, y in ((40, 30), (120, 18), (205, 40), (260, 16), (95, 52)):
        out += _rect(x, y, 4, 4, "noche-estrella")
    out += (f'<circle cx="370" cy="44" r="22" style="fill:{_v("noche-luna")}"/>'
            f'<circle cx="381" cy="36" r="20" style="fill:{_v("noche-cielo")}"/>')
    for k in range(6):
        cx, cy = 150 + (k % 3) * 88, 82 + (k // 3) * 92
        out += _casa(cx, cy, 56)
        out += _rect(cx + 2, cy + 18, 52, 6, "mapa-nieve")                     # escarcha en el techo
        out += _texto(cx + 64, cy + 30, "?", "papel", 30, "700", "middle")
    out += _frazada(26, 150, 84, 30) + _frazada(26, 184, 84, 30)
    out += _texto(68, 242, "abrigo", "papel", 20, "700", "middle")
    return _svg(420, 270, "Seis comunidades de noche, con escarcha, y una sola pila de frazadas: "
                          "¿a cuál llevamos primero?", out)


# ----------------------------------------------------------------------------- slide 2: borroso frente a detallado
# Del frío de la puna (azules, nieve) al valle más templado (tierra, naranja). Índices en TONOS.
TONOS = ("mapa-nieve", "mapa-hielo", "mapa-azul", "mapa-azul-g", "mapa-lila", "mapa-piedra", "mapa-tierra",
         "naranja-o", "naranja")
MOSAICO = ((0, 0, 1, 2, 3, 5), (0, 1, 2, 3, 5, 6), (1, 2, 4, 5, 6, 7), (2, 3, 5, 6, 7, 8), (3, 5, 6, 7, 8, 8),
           (4, 5, 7, 8, 8, 7))


def borroso() -> str:
    """El pronóstico de hoy: un solo cuadro grande, borroso y de un solo color."""
    out = ('<defs><filter id="cm-borroso" x="-20%" y="-20%" width="140%" height="140%">'
           '<feGaussianBlur stdDeviation="9"/></filter></defs>')
    out += f'<g filter="url(#cm-borroso)">{_rect(40, 40, 240, 240, "mapa-piedra-l")}</g>'
    return _svg(320, 320, "Un solo cuadro grande, borroso y de un solo color: el pronóstico de hoy", out)


def mosaico() -> str:
    """El mismo territorio en cuadritos: azul y nieve en la puna, tierra y naranja en el valle."""
    out, lado, hueco = "", 38, 2.4
    for r, fila in enumerate(MOSAICO):
        for c, t in enumerate(fila):
            out += _rect(40 + c * (lado + hueco), 40 + r * (lado + hueco), lado, lado, TONOS[t])
    out += _rect(46, 48, 86, 32, "sunk", 'rx="4" opacity=".82"') + _texto(89, 71, "puna", "text", 22, "700", "middle")
    out += _rect(190, 238, 86, 32, "sunk", 'rx="4" opacity=".82"') + _texto(233, 261, "valle", "text", 22, "700", "middle")
    return _svg(320, 320, "El mismo territorio hecho de cuadritos: azul y nieve en la puna, "
                          "tierra y naranja en el valle", out)


# ----------------------------------------------------------------------------- slide 3: los tres pasos
def _cubo(x, y, s, color: str) -> str:
    """Cubito isométrico como los del mapa 3D: caras laterales sombreadas con el gris hundido."""
    h = s / 2
    top = f"{x},{y} {x + s},{y + h} {x},{y + s} {x - s},{y + h}"
    izq = f"{x - s},{y + h} {x},{y + s} {x},{y + 2 * s} {x - s},{y + s + h}"
    der = f"{x},{y + s} {x + s},{y + h} {x + s},{y + s + h} {x},{y + 2 * s}"
    c, sombra = _v(color), _v("sunk")
    return (f'<polygon points="{top}" style="fill:{c}"/>'
            f'<polygon points="{izq}" style="fill:{c}"/><polygon points="{izq}" style="fill:{sombra}" opacity=".3"/>'
            f'<polygon points="{der}" style="fill:{c}"/><polygon points="{der}" style="fill:{sombra}" opacity=".55"/>')


def cubitos() -> str:
    """Paso 1: el pronóstico fino, en cubitos como el mapa 3D de la app."""
    out, s = "", 26
    for r in range(4):
        for c in range(4):
            t = MOSAICO[r][c + 1]
            alto = (8 - t) * 4
            out += _cubo(160 + (c - r) * s, 70 + (c + r) * s / 2 - alto, s, TONOS[t])
    return _svg(320, 240, "Cubitos de colores: el pronóstico fino, lugar por lugar, como en el mapa 3D", out)


def orden() -> str:
    """Paso 2: las comunidades en fila, 1·2·3, cada una con su nivel (color + símbolo + texto)."""
    out = ""
    for k, clase in enumerate(("rojo", "ambar", "verde")):
        y = 26 + k * 66
        out += _rect(10, y - 8, 300, 54, "s2", 'rx="6"')
        out += _texto(36, y + 28, str(k + 1), "naranja-t", 30, "700", "middle")
        out += _nivel(62, y + 1, clase, 20)
    return _svg(320, 230, "Comunidades en orden: 1 rojo, revisar primero; 2 ámbar, vigilar; 3 verde, sin alerta", out)


def abrigo() -> str:
    """Paso 3: la pila de frazadas que hay, los huecos de las que faltan y el informe listo."""
    out = ""
    for k in range(3):
        out += _frazada(20, 160 - k * 36, 120, 30)
    for k in range(3, 5):
        out += (f'<rect x="20" y="{160 - k * 36}" width="120" height="30" rx="3" '
                f'style="fill:none;stroke:{_v("papel")};stroke-width:2.5;stroke-dasharray:7 5"/>')
    out += _texto(80, 222, "faltan", "papel", 22, "700", "middle")
    out += _rect(190, 40, 110, 150, "papel", 'rx="4"')
    for k in range(5):
        out += _rect(206, 66 + k * 22, 78 - (k % 2) * 22, 8, "line2")
    out += _texto(245, 222, "informe", "papel", 22, "700", "middle")
    return _svg(320, 240, "Tres frazadas y dos huecos punteados: las que faltan; al lado, la hoja del informe", out)


# ----------------------------------------------------------------------------- slide 4: maquetas de las pantallas
def _pantalla(cuerpo: str, etiqueta: str) -> str:
    out = _rect(6, 6, 308, 208, "s2", 'rx="10"') + _rect(6, 6, 308, 28, "line", 'rx="10"')
    for k in range(3):
        out += _rect(22 + k * 16, 16, 8, 8, "line2", 'rx="2"')
    return _svg(320, 220, etiqueta, out + cuerpo)


def pantalla_donde() -> str:
    out, lado = "", 26
    for r in range(4):
        for c in range(8):
            out += _rect(24 + c * (lado + 3), 48 + r * (lado + 3), lado, lado, TONOS[MOSAICO[r][min(c, 5)]])
    out += (f'<rect x="{24 + 1 * 29 - 3}" y="{48 + 1 * 29 - 3}" width="{2 * 29 + 3}" height="{2 * 29 + 3}" '
            f'style="fill:none;stroke:{_v("text")};stroke-width:3"/>')
    out += _nivel(24, 170, "rojo", 17)
    return _pantalla(out, "Pantalla del mapa: un recuadro marca la zona a revisar primero (rojo, !!)")


def pantalla_orden() -> str:
    out = ""
    for k, clase in enumerate(("rojo", "ambar", "verde")):
        y = 50 + k * 54
        out += _rect(20, y, 280, 44, "s1", 'rx="5"')
        out += _texto(40, y + 30, str(k + 1), "naranja-t", 24, "700", "middle")
        out += _nivel(60, y + 7, clase, 18)
    return _pantalla(out, "Pantalla de la lista: comunidades en orden, cada una con su nivel")


def pantalla_abrigo() -> str:
    out = _texto(24, 70, "frazadas", "text", 18)
    out += _rect(24, 84, 170, 40, "naranja") + _rect(24, 84 + 15, 170, 10, "naranja-o")
    out += (f'<rect x="194" y="84" width="100" height="40" style="fill:none;stroke:{_v("papel")};'
            f'stroke-width:2.5;stroke-dasharray:7 5"/>')
    out += _texto(244, 152, "faltan", "papel", 18, "700", "middle")
    out += _rect(24, 172, 120, 8, "line2") + _rect(24, 188, 90, 8, "line2")
    return _pantalla(out, "Pantalla del abrigo: la barra de frazadas que hay y el tramo punteado de las que faltan")


DIBUJOS = {"noche": noche, "borroso": borroso, "mosaico": mosaico, "cubitos": cubitos, "orden": orden,
           "abrigo": abrigo, "pantalla_donde": pantalla_donde, "pantalla_orden": pantalla_orden,
           "pantalla_abrigo": pantalla_abrigo}


def dibujo(clave: str) -> str:
    return DIBUJOS[clave]()
