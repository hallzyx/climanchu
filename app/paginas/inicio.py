"""Inicio (/): ¿Dónde revisar primero?  Pregunta → mapa 3D → franja con las 3 primeras → botón a la ruta."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from .. import contexto as cx
from .. import ruta as rt
from .. import styles
from ..map3d import render_html
from .. import tiempo
from . import enlace, esc, md, titulo


def fila_html(e: dict) -> str:
    """Una de las tres primeras en la franja de Inicio: puesto + nombre (con las marcas discretas «umbral» /
    «empate» y su explicación en el tooltip), nivel (color + símbolo + texto), motivo (hasta 2 líneas) y momento de mayor frío y viento
    (cuándo llegar; no decide el orden).
    El detalle completo («cerca del umbral: confirmar en campo», «empate técnico») vive en Ruta."""
    peor = f'{esc(e["peor"])}{" (noche)" if e["noche"] else ""}' if e["peor"] else "sin dato"
    marcas = ""
    if e["incierta"]:
        marcas += styles.tag_html("umbral", "umbral", warn=True)
    if e["empate"]:
        marcas += styles.tag_html("empate", "empate")
    return (f'<div class="cm-fila {e["clase"]}">'
            f'<div class="cm-cab"><div class="cm-rank"><b>{e["pos"]}</b></div>'
            f'<div class="cm-name" title="{esc(e["nombre"])}">{esc(e["nombre"])}</div>'
            + (f'<div class="cm-mk">{marcas}</div>' if marcas else "") + '</div>'
            f'<div class="cm-nv">{styles.nivel_html(e["clase"], e["sym"], e["nivel"], e["desc"])}</div>'
            f'<div class="cm-why" title="{esc(e["motivo_corto"])}">{esc(e["motivo_corto"])}</div>'
            f'<div class="cm-meta"><span class="cm-def" title="{esc(rt.TIP_MOMENTO)}">{esc(rt.ROTULO_MOMENTO)}</span>: '
            f'<b>{peor}</b></div></div>')


def render(d: cx.Datos) -> None:
    h, largo, sim = cx.ventana(d)
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim))
    # 1) La pregunta y UNA frase de apoyo que se entiende sola (tramo evaluado + conteo). Mismas cabecera y espacios.
    demo = d.fuente == "demo"
    desde = tiempo.desde_texto(d.ctx_informe["times"][h], demo) if d.ctx_informe.get("times") else ""
    titulo("¿Dónde revisar primero?",
           (f'Vemos <span class="cm-def" title="{esc(tiempo.TIP_VENTANA)}">las próximas <b>{largo} horas</b></span>, '
            f'desde <b>{esc(desde)}</b> (hora de Lima). En ese tiempo: {esc(rt.frase_conteo_natural(est))}.'
            if est and desde else ""), lectura=False)
    if sim:
        md(styles.sim_html())

    # 2) Mapa 3D justo después de la pregunta: se ven sus capas y el comparador 27 km → 3 km sin hacer scroll; el resto
    # llega con un scroll natural. Arranca en la MISMA ventana que la lista (hora, largo y simulación). El alto sale de
    # los tokens (--mapa-alto) y el iframe no tiene scroll interno.
    with st.container(key="cm_mapa"):
        md('<div class="cm-ventana"><h2>Mapa 3D · cada cubito es una celda de 3 km</h2>'
           '<p class="cm-maphint">Arrastra para girar · toca una comunidad para ver su ficha</p></div>')
        components.html(render_html(d.payload, h, largo, sim), height=600, scrolling=False)

    # 3) Franja con las 3 primeras (el detalle completo vive en Ruta) y 4) el botón a la ruta.
    if est:
        md('<div class="cm-top3 cm-franja3" role="list" aria-label="Tres primeras comunidades a revisar">'
           + "".join(f'<div role="listitem" style="display:contents">{fila_html(e)}</div>' for e in est[:3])
           + "</div>")
    else:
        md(styles.vacio_html("Sin prioridad calculada: no hay datos de prioridad para esta ventana."))
    with st.container(key="ini_cta"):                                   # aire entre la franja y el botón
        enlace("ruta", "Ver la ruta de ayuda completa", icono=styles.ic("ruta"), primario=True)
