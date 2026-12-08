"""Inicio (/): ¿Dónde revisar primero?  Franja con las 3 primeras comunidades + el mapa 3D de siempre."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from .. import contexto as cx
from .. import ruta as rt
from .. import styles
from ..map3d import render_html
from . import enlace, esc, md, titulo


def tarjeta_html(e: dict) -> str:
    """Una de las tres primeras: un renglón de la libreta (sin tarjeta). Nivel = color + símbolo + texto."""
    peor = f'{esc(e["peor"])}{" (noche)" if e["noche"] else ""}' if e["peor"] else "sin dato"
    marcas = []
    if e["incierta"]:
        marcas.append(styles.tag_html("Cerca del umbral: confirmar en campo", "umbral", warn=True))
    if e["empate"]:
        marcas.append(styles.tag_html("Empate técnico con la siguiente", "empate"))
    return (f'<div class="cm-fila {e["clase"]}"><div class="cm-rank"><b>{e["pos"]}</b>en revisar</div>'
            f'<div class="cm-name">{esc(e["nombre"])}</div>'
            f'<div>{styles.nivel_html(e["clase"], e["sym"], e["nivel"], e["desc"])}</div>'
            f'<div class="cm-why">{esc(e["motivo_corto"])}</div>'
            f'<div class="cm-meta">Peor hora: <b>{peor}</b></div>'
            + (f'<div class="cm-tags">{"".join(marcas)}</div>' if marcas else "") + "</div>")


def render(d: cx.Datos) -> None:
    h, largo, sim = cx.ventana(d)
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim))
    a = d.lima[h] if d.lima else ""
    titulo("¿Dónde revisar primero?",
           "Dónde hay más frío y viento previstos en la Cordillera Blanca, mirado cada 3 km.",
           lectura=False)
    if est:
        md(f'<p class="cm-meta">Próximas <b>{largo} h</b> desde <b>{esc(a)}</b> (hora de Lima) · '
           f'{esc(rt.frase_conteo(est))}</p>')
    if sim:
        md('<span class="cm-sim">SIMULACIÓN · NO ES EL PRONÓSTICO</span>')
    if est:
        md('<div class="cm-top3" role="list" aria-label="Tres primeras comunidades a revisar">'
           + "".join(f'<div role="listitem" style="display:contents">{tarjeta_html(e)}</div>' for e in est[:3])
           + "</div>")
    else:
        md('<div class="cm-callout warn"><b class="t">Sin prioridad calculada</b>No hay datos de prioridad para '
           'esta ventana.</div>')
    enlace("ruta", "Ver la ruta de ayuda completa", icono=":material/route:", primario=True)

    # Mapa 3D: el componente se incrusta exactamente como antes (mismo HTML y misma altura), dentro de un marco
    # propio: una «ventana» con sus colores, deliberadamente distinta del gris de la libreta.
    with st.container(key="cm_mapa"):
        md('<div class="cm-ventana"><h2>Mapa 3D · cada cubito es una celda de 3 km</h2>'
           '<p class="cm-maphint">Arrastra para girar · rueda para acercar · tiene su propio control de hora</p></div>')
        components.html(render_html(d.payload), height=860, scrolling=False)
