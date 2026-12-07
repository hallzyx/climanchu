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
    peor = f'{esc(e["peor"])}{" (noche)" if e["noche"] else ""}' if e["peor"] else "sin dato"
    marcas = []
    if e["incierta"]:
        marcas.append(styles.tag_html("Cerca del umbral: confirmar en campo", "umbral", warn=True))
    if e["empate"]:
        marcas.append(styles.tag_html("Empate técnico con la siguiente", "empate"))
    return (f'<div class="cm-card {e["clase"]}"><div class="cm-rank">{e["pos"]}.º en revisar</div>'
            f'<div class="cm-name">{esc(e["nombre"])}</div>'
            f'<div>{styles.nivel_html(e["clase"], e["sym"], e["nivel"], e["desc"])}</div>'
            f'<div class="cm-why">{esc(e["motivo_corto"])}</div>'
            f'<div class="cm-meta">Peor hora: <b>{peor}</b></div>'
            + (f'<div>{" ".join(marcas)}</div>' if marcas else "") + "</div>")


def render(d: cx.Datos) -> None:
    h, largo, sim = cx.ventana(d)
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim))
    a = d.lima[h] if d.lima else ""
    titulo("¿Dónde revisar primero?",
           "Climanchu mira el pronóstico de frío y viento con más detalle (cada 3 km) en la Cordillera Blanca y sugiere "
           "qué comunidades revisar primero. " + (f"Ventana de <b>{largo} h</b> desde <b>{esc(a)}</b> (hora de Lima): "
                                  f"{esc(rt.frase_conteo(est))}." if est else ""), lectura=False)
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

    md('<h2 class="cm-h2">Mapa 3D · cada cubito es una celda de 3 km</h2>'
       '<p class="cm-maphint">Arrastra para girar, rueda para acercar. El mapa tiene su propio control de hora, '
       'su lista de prioridad y la ventana de 24/48 h. La franja de arriba usa la ventana elegida en '
       '<b>Ruta</b>.</p>')
    # Mapa 3D: el componente se incrusta exactamente como antes (mismo HTML y misma altura).
    components.html(render_html(d.payload), height=860, scrolling=False)
