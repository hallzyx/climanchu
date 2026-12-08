"""Presentación (/ppt): visor de las slides que abren el video del jurado. Solo dibuja; el contenido (slides y
notas del orador) vive en app/presentacion.py.

- `/ppt?slide=2` abre directamente la slide 2; Anterior / Siguiente actualizan la dirección.
- Flechas ← → (o AvPág / RePág) cambian de slide (app/styles.py: PPT_TECLAS_JS).
- Modo grabación (`/ppt?grabar=1`): app/app.py oculta la navegación, la cabecera y el pie; aquí se ocultan el título
  y las notas, y la slide se ajusta al alto de la ventana (16:9). La slide conserva todo su aire interior.
"""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from .. import contexto as cx
from .. import ilustraciones as il
from .. import presentacion as pr
from .. import styles
from . import esc, md, titulo

K_GRABAR = "ppt_grabar"


def indice() -> int:
    """Slide actual (1…N) desde `?slide=`; un valor inválido vuelve a la primera."""
    try:
        n = int(st.query_params.get("slide", "1"))
    except (TypeError, ValueError):
        n = 1
    return min(max(n, 1), len(pr.SLIDES))


def grabando() -> bool:
    return st.query_params.get("grabar") == "1"


def _ir(n: int) -> None:
    st.query_params["slide"] = str(n)


def _cambiar_grabacion() -> None:
    if st.session_state.get(K_GRABAR):
        st.query_params["grabar"] = "1"
    else:
        st.query_params.pop("grabar", None)


def _panel(p: pr.Panel) -> str:
    if p.cifra:
        dib = f'<div class="cm-sl-dib cifra" aria-hidden="true"><b>{esc(p.cifra)}</b></div>'
    else:
        dib = f'<div class="cm-sl-dib">{il.dibujo(p.dibujo)}</div>'
    det = f'<span>{esc(p.detalle)}</span>' if p.detalle else ""
    return f'<figure class="cm-sl-panel">{dib}<figcaption><b>{esc(p.texto)}</b>{det}</figcaption></figure>'


def _conector(txt: str) -> str:
    rotulo = f"<span>{esc(txt)}</span>" if txt else ""
    return (f'<div class="cm-sl-con" aria-hidden="true">{rotulo}'
            '<svg viewBox="0 0 60 24"><path d="M2 12H44" style="stroke:var(--naranja);stroke-width:4"/>'
            '<path d="M42 2L58 12L42 22Z" style="fill:var(--naranja)"/></svg></div>')


def slide_html(i: int, grabar: bool = False) -> str:
    s, n = pr.SLIDES[i - 1], len(pr.SLIDES)
    cab = f'<span class="cm-sl-et">{esc(s.etiqueta)}</span><h2 class="cm-sl-tit">{esc(s.titulo)}</h2>'
    figura = _conector(s.conector).join(_panel(p) for p in s.paneles) if s.conector else \
        "".join(_panel(p) for p in s.paneles)
    cierre = f'<p class="cm-sl-cierre">{esc(s.cierre)}</p>' if s.cierre else ""
    return (f'<div class="cm-slide-marco{" grabando" if grabar else ""}">'
            f'<section class="cm-slide" aria-roledescription="slide" aria-label="Slide {i} de {n}: {esc(s.etiqueta)}">'
            f'<div class="cm-sl-cab">{cab}</div>'
            f'<div class="cm-sl-fig n{len(s.paneles)}{" con" if s.conector else ""}">{figura}</div>{cierre}'
            f'<div class="cm-sl-pie"><span>{esc(s.pie)}</span><b aria-hidden="true">{i} / {n}</b></div>'
            "</section></div>")


def render(d: cx.Datos) -> None:  # noqa: ARG001 - misma firma que las demás páginas
    i, n, grabar = indice(), len(pr.SLIDES), grabando()
    st.session_state[K_GRABAR] = grabar
    if not grabar:
        titulo("Presentación",
               f"{n} slides para abrir el video (≈ {pr.total_segundos()} s). Flechas ← → del teclado para avanzar; "
               "el modo grabación deja solo la slide.")
    md(slide_html(i, grabar))

    with st.container(key="ppt_controles", horizontal=True, vertical_alignment="center"):
        with st.container(key="ppt_ant", width="content"):
            st.button("Anterior", icon=styles.ic("anterior"), disabled=i <= 1, on_click=_ir, args=(i - 1,))
        md(f'<span class="cm-ppt-pos" aria-live="polite">{i} / {n}</span>')
        with st.container(key="ppt_sig", width="content"):
            st.button("Siguiente", icon=styles.ic("siguiente"), type="primary", disabled=i >= n, on_click=_ir,
                      args=(i + 1,))
        st.toggle("Modo grabación", key=K_GRABAR, on_change=_cambiar_grabacion,
                  help="Oculta la navegación, el título y las notas: queda solo la slide, ajustada a la ventana.")
    components.html(styles.PPT_TECLAS_JS, height=0)

    if grabar:
        return
    s = pr.SLIDES[i - 1]
    with st.container(key="ppt_notas"):
        md(f'<h2 class="cm-h2" style="margin-top:0">Notas del orador · slide {i}</h2>'
           f'<p class="cm-meta">Duración estimada: ≈ {s.segundos} s ({s.palabras} palabras a '
           f'{pr.PALABRAS_POR_MINUTO} por minuto). Se leen tal cual.</p>'
           f'<p class="cm-notas">{esc(s.notas)}</p>'
           + (f'<p class="cm-small">Fuente: <a href="{esc(s.url)}" target="_blank" rel="noopener">{esc(s.url)}</a></p>'
              if s.url else "")
           + "".join(f'<p class="cm-small">Contexto de la alerta ({esc(pr.AVISO_CONTEXTO)}): '
                     f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(u)}</a></p>' for u in s.contexto))
        st.download_button("Descargar todas las notas (.md)", pr.notas_texto(), file_name="climanchu-notas-orador.md",
                           mime="text/markdown", icon=styles.ic("descargar"), key="ppt_descargar")
