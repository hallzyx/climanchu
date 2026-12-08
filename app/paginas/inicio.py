"""Inicio (/): ¿Dónde revisar primero?  Pregunta → mapa 3D → franja fina con las 3 primeras → botón a la ruta."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from .. import contexto as cx
from .. import ruta as rt
from .. import styles
from ..map3d import render_html
from . import enlace, esc, md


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


def fila_html(e: dict) -> str:
    """Una de las tres primeras en la franja fina de Inicio: puesto + nombre (con las marcas discretas «umbral» /
    «empate» y su explicación en el tooltip), nivel (color + símbolo + texto), motivo en una línea y peor hora.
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
            f'<div class="cm-meta">Peor hora: <b>{peor}</b></div></div>')


def render(d: cx.Datos) -> None:
    h, largo, sim = cx.ventana(d)
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim))
    a = d.lima[h] if d.lima else ""
    # 1) La pregunta y UNA línea de apoyo (ventana + conteo), en un solo bloque. A su derecha (debajo en móvil), el pie
    # del mapa, para no gastar un renglón entre el mapa y la franja. `cm-inicio` activa el CSS compacto de esta página.
    md('<div class="cm-inicio"><div class="cm-ini-cab"><h1 class="cm-h1">¿Dónde revisar primero?</h1>'
       '<div class="cm-ventana"><h2>Mapa 3D · cada cubito es una celda de 3 km</h2>'
       '<p class="cm-maphint">Arrastra para girar · toca una comunidad para ver su ficha</p></div></div>'
       + (styles.sim_html() if sim else "")
       + (f'<p class="cm-meta">Próximas <b>{largo} h</b> desde <b>{esc(a)}</b> (hora de Lima) · '
          f'{esc(rt.frase_conteo(est))}</p>' if est else "") + "</div>")

    # 2) Mapa 3D justo debajo: es lo primero que se ve (capas y comparador 27 km → 3 km sin hacer scroll). Arranca en
    # la MISMA ventana que la lista (hora, largo y simulación). El alto viene de tokens (--mapa-alto), sin scroll interno.
    with st.container(key="cm_mapa"):
        components.html(render_html(d.payload, h, largo, sim), height=560, scrolling=False)

    # 3) Franja fina con las 3 primeras (el detalle completo vive en Ruta) y 4) el botón a la ruta.
    if est:
        md('<div class="cm-top3 fina" role="list" aria-label="Tres primeras comunidades a revisar">'
           + "".join(f'<div role="listitem" style="display:contents">{fila_html(e)}</div>' for e in est[:3])
           + "</div>")
    else:
        md(styles.vacio_html("Sin prioridad calculada: no hay datos de prioridad para esta ventana."))
    enlace("ruta", "Ver la ruta de ayuda completa", icono=styles.ic("ruta"), primario=True)
