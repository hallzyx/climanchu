"""Sistema de diseño (/diseno): tokens, tipografía, espacio, iconos, componentes y motivos andinos.

Todo se dibuja leyendo app/tokens.py y con los mismos componentes que usa la app, así que esta página no puede
quedar desfasada: si un token cambia, cambia aquí también.
"""
from __future__ import annotations

import streamlit as st

from .. import contexto as cx
from .. import motivos as mv
from .. import styles
from .. import tokens as tk
from . import esc, md, titulo
from .inicio import fila_html

ROLES = {
    "sunk": "Hundido: marco del mapa, código", "bg": "Fondo de página", "s1": "Superficie: avisos, diálogos",
    "s2": "Elevado: campos, botón al pasar", "line": "Renglón fino", "line2": "Borde de control (≥ 3:1)",
    "text": "Texto principal", "muted": "Texto secundario", "faint": "Rótulos y notas",
    "papel": "Foco con teclado, selección", "tinta": "Texto sobre naranja o papel",
    "naranja": "Identidad: botón principal, motivos, marca", "naranja_t": "Naranja como texto o línea",
    "naranja_h": "Botón principal al pasar", "naranja_o": "Segundo tono textil (solo decorativo)",
}
NIVELES = (("rojo", "!!", "ROJO", "revisar primero"), ("ambar", "!", "ÁMBAR", "vigilar"),
           ("verde", "o", "VERDE", "sin exposición destacada"), ("pend", "?", "PENDIENTE", "verificar; nunca «sin riesgo»"))


def _lum(h: str) -> float:
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contraste(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _fmt(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


@st.dialog("Diálogo de ejemplo")
def _dialogo() -> None:
    md('<p class="cm-p">Los diálogos usan la superficie <code>s1</code>, sombra <code>s-pop</code> y la guarda de '
       'escalones en el borde superior. Una idea por diálogo; cierra con Esc o con la ×.</p>')


def render(d: cx.Datos) -> None:  # noqa: ARG001 - misma firma que las demás páginas
    titulo("Sistema de diseño",
           "<b>Aguayo sobre plomo.</b> Una libreta de campo en gris plomo rata, con el naranja y la geometría de los "
           "textiles andinos como identidad. Todo sale de <code>app/tokens.py</code>.")

    # --- color
    md('<h2 class="cm-h2">Color</h2><p class="cm-p">Un solo gris neutro-cálido (nunca azulado) y un naranja '
       'terracota de identidad. El naranja <b>nunca</b> codifica riesgo. Contraste medido sobre el fondo.</p>')
    md('<div class="cm-ds-grid">' + "".join(
        f'<div class="cm-ds-sw"><i style="background:var(--{k.replace("_", "-")})"></i><b>{esc(k)}</b>'
        f'<code>{esc(v)}</code><span>{esc(ROLES.get(k, ""))}</span>'
        f'<span>{_fmt(contraste(v, tk.TOKENS["bg"]))}:1 sobre bg</span></div>' for k, v in tk.TOKENS.items()) + "</div>")

    # --- niveles
    md('<h2 class="cm-h2">Niveles de exposición</h2><p class="cm-p">Siempre <b>color + símbolo + texto</b>. El ámbar '
       'del semáforo es amarillo y claro; el naranja de la marca es terracota y más oscuro: se distinguen también '
       'con daltonismo (ΔE ≥ 15 simulado en protanopía, deuteranopía y tritanopía; ver pruebas).</p>')
    md('<div class="cm-ley">' + "".join(
        f'<div><span>{styles.nivel_html(c, s, n)}</span><span>{esc(x.capitalize())}. Texto <code>{tk.NIVEL_COLOR[c]}</code> '
        f'({_fmt(contraste(tk.NIVEL_COLOR[c], tk.TOKENS["bg"]))}:1) · relleno <code>{tk.NIVEL_RELLENO[c]}</code> · '
        f'símbolo {_fmt(contraste(tk.NIVEL_TINTA[c], tk.NIVEL_RELLENO[c]))}:1</span></div>'
        for c, s, n, x in NIVELES) + "</div>")

    # --- tipografía
    md('<h2 class="cm-h2">Tipografía</h2><p class="cm-p"><b>Newsreader</b> (serif de libro) para títulos y cifras; '
       '<b>Atkinson Hyperlegible Next</b> (pensada para baja visión: 0/O y 1/l/I inconfundibles) para leer. '
       'Base 17 px; nada de texto corrido bajo 16 px.</p>')
    muestras = {"t-h1": ("head", "¿Dónde revisar primero?"), "t-h2": ("head", "Título de sección"),
                "t-num-xl": ("head", "98 frazadas"), "t-name": ("head", "Chavín de Huántar"),
                "t-xl": ("body", "Entradilla de una línea"), "t-l": ("body", "Párrafo de lectura, 0 O 1 l I"),
                "t-m": ("body", "Texto base de la interfaz"), "t-s": ("body", "Nota o rótulo pequeño")}
    md('<div>' + "".join(
        f'<div class="cm-ds-row"><code>{k} · {esc(tk.TAMANO[k])}</code><span style="font-family:var(--f-{f});'
        f'font-size:var(--{k});color:var(--text);line-height:var(--lh-titulo)">{esc(t)}</span></div>'
        for k, (f, t) in muestras.items()) + "</div>")

    # --- espacio y forma
    md('<h2 class="cm-h2">Espacio</h2><p class="cm-p">Escala 4 · 8 · 12 · 16 · 24 · 40 · 64 px. Más aire entre '
       'bloques que dentro de ellos: una idea por bloque.</p>')
    md('<div>' + "".join(f'<div class="cm-ds-row"><code>--{k} · {v}</code><span class="cm-ds-bar" '
                         f'style="width:var(--{k})"></span></div>' for k, v in tk.ESPACIO.items()) + "</div>")
    md('<h3 class="cm-h3">Regla: los elementos respiran</h3><p class="cm-p">Entre bloques hermanos nunca menos de '
       f'<code>--aire-grupo</code> ({esc(tk.RESPIRACION["aire-grupo"])}, que con el hueco de Streamlit da unos 42 px); '
       'entre bloques grandes <code>--aire-bloque</code>; antes del pie <code>--aire-pie</code>. <b>El scroll es '
       'preferible a la compresión:</b> ninguna página recorta estos espacios para que algo quepa en la primera '
       'pantalla; si no cabe, se acorta el contenido o se pasa a un desplegable.</p>')
    md('<div>' + "".join(f'<div class="cm-ds-row"><code>--{k} · {v}</code><span class="cm-ds-bar" '
                         f'style="width:var(--{k})"></span></div>' for k, v in tk.RESPIRACION.items()) + "</div>")
    filas = []
    for nombre, g in (("Radio", tk.RADIO), ("Borde", tk.BORDE), ("Sombra", tk.SOMBRA), ("Duración", tk.DURACION),
                      ("Icono", tk.ICONO), ("Capa (z-index)", tk.Z), ("Medidas", tk.TACTIL), ("Motivo", tk.MOTIVO),
                      ("Lienzo del mapa", tk.LIENZO), ("Slide (/ppt)", tk.SLIDE)):
        filas.append(f"<tr><th>{nombre}</th><td>" + " · ".join(f"<code>{esc(k)}</code> {esc(v)}" for k, v in g.items())
                     + "</td></tr>")
    md('<h2 class="cm-h2">Forma, movimiento y capas</h2><p class="cm-p">Transiciones de 120–180 ms solo en color y '
       'borde; se anulan con «reducir movimiento». Objetivos táctiles de 44 px como mínimo.</p>'
       '<div class="cm-tw"><table class="cm-t"><thead><tr><th>Grupo</th><th>Tokens</th></tr></thead>'
       f'<tbody>{"".join(filas)}</tbody></table></div>')

    # --- iconos
    md('<h2 class="cm-h2">Iconos</h2><p class="cm-p">Un solo set: <b>Material Symbols Rounded</b>, el que Streamlit '
       'ya trae (sin CDN: funciona sin red). Mismo trazo y tamaño en navegación, botones, desplegables y avisos; '
       '8 px entre icono y texto. Los símbolos de nivel (!!, !, o, ?) no son iconos: van con su color y su texto.</p>')
    md('<div class="cm-ds-grid">' + "".join(
        f'<div class="cm-ds-ic">{styles.icono_html(k)}<span><b>{esc(k)}</b> · <code>{esc(v)}</code></span></div>'
        for k, v in tk.ICONOS.items()) + "</div>")

    # --- motivos
    md('<h2 class="cm-h2">Motivos andinos</h2><p class="cm-p">Geometría abstracta de los textiles de la sierra '
       '(escalón, rombo escalonado, zigzag, franjas), dibujada en retícula de píxeles. No copia el diseño de '
       'ninguna comunidad. Son <b>acento</b>: bordes, marcadores y separadores; nunca detrás de texto corrido.</p>')
    md('<div class="cm-ds-grid">' + "".join(
        f'<div class="cm-ds-sw"><span class="cm-ds-mot {k}">'
        + ('<span class="cm-franja"></span>' if k == "franja" else '<span>1</span>' if k == "rombo" else '')
        + f'</span><b>{esc(n)}</b><span>{esc(u)}</span></div>' for n, k, u in mv.CATALOGO) + "</div>")
    md(f'<div class="cm-marca" style="margin-top:var(--e4)">{styles.logo_svg(64)}<div><b>Climanchu</b>'
       '<small>Logotipo: chakana naranja con la celda de 3 km al centro</small></div></div>')
    md('<hr class="cm-sep">')

    # --- componentes
    md('<h2 class="cm-h2">Componentes</h2><h3 class="cm-h3">Botones</h3><p class="cm-small">Uno principal (naranja) '
       'por página; el resto, secundarios con borde.</p>')
    c1, c2, c3 = st.columns(3, gap="small")
    with c1:
        st.button("Acción principal", type="primary", key="ds_b1", icon=styles.ic("descargar"), use_container_width=True)
    with c2:
        st.button("Acción secundaria", key="ds_b2", icon=styles.ic("editar"), use_container_width=True)
    with c3:
        if st.button("Abrir un diálogo", key="ds_b3", icon=styles.ic("abrir"), use_container_width=True):
            _dialogo()

    md('<h3 class="cm-h3">Fila de comunidad</h3>')
    ej = [dict(pos=1, nombre="Comunidad de ejemplo", clase="rojo", sym="!!", nivel="ROJO", desc="revisar primero",
               motivo_corto="Helada prevista: −1,2 °C a las 05:00 (noche).", peor="mié 17 jul · 05:00", noche=True,
               incierta=True, empate=False),
          dict(pos=2, nombre="Otra comunidad", clase="ambar", sym="!", nivel="ÁMBAR", desc="vigilar",
               motivo_corto="Vigilar: viento de hasta 28 km/h a las 16:00.", peor="mié 17 jul · 16:00", noche=False,
               incierta=False, empate=True),
          dict(pos=3, nombre="Comunidad sin datos", clase="pend", sym="?", nivel="PENDIENTE", desc="verificar",
               motivo_corto="Faltan horas de pronóstico: verificar. No significa «sin riesgo».", peor="", noche=False,
               incierta=False, empate=False)]
    md('<div class="cm-top3 cm-franja3">' + "".join(f"<div>{fila_html(e)}</div>" for e in ej) + "</div>")

    md('<h3 class="cm-h3">Avisos</h3>')
    md('<div style="display:flex;flex-direction:column;gap:var(--e3)">'
       '<div class="cm-callout"><b class="t">Información</b>Una idea por aviso, con su título.</div>'
       '<div class="cm-callout warn"><b class="t">Requerimiento preliminar</b>Editable; el evaluador EDAN decide.</div>'
       '<div class="cm-callout err"><b class="t">Dato inválido</b>Corrija el valor; mientras tanto no se calcula.</div>'
       f'<div>{styles.sim_html()}</div>'
       f'{styles.vacio_html("Estado vacío: sin datos de prioridad para esta ventana.")}</div>')

    md('<h3 class="cm-h3">Slide</h3><p class="cm-p">Lienzo 16:9 de <code>/ppt</code> (contenido en '
       '<code>app/presentacion.py</code>): guarda arriba, un mensaje corto, una ilustración y fuente en el pie. La '
       'letra escala con el ancho (tokens <code>sl-*</code>) y nunca baja de la escala base: en un teléfono la slide '
       'crece en alto.</p>')
    md('<h3 class="cm-h3">Ilustración de slide</h3><p class="cm-p">De uno a tres dibujos de cuadritos con su leyenda '
       '(<code>app/ilustraciones.py</code>, funciones puras que devuelven SVG). Colores solo con '
       '<code>var(--…)</code>; un nivel siempre con color + símbolo + texto; el naranja de marca no es un nivel. '
       'Debe entenderse sin leer; en un teléfono los dibujos se apilan.</p>')

    md('<h3 class="cm-h3">Tabla</h3><div class="cm-tw"><table class="cm-t"><thead><tr><th>Bien</th><th>Requerido</th>'
       '<th>Neto</th><th>Faltante</th></tr></thead><tbody>'
       '<tr><th>Frazadas</th><td>258 (mín.)</td><td>160</td><td class="falt">98 (al menos)</td></tr>'
       '<tr><th>Colchones</th><td class="na">sin cantidad por persona</td><td>40</td>'
       '<td class="falt na">sin dato (no es cero)</td></tr></tbody></table></div>')
