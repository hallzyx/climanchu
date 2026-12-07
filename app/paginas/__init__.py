"""Páginas de la app (navegación nativa de Streamlit: `st.navigation` + `st.Page`, ver app/app.py).

Cada módulo expone `render(d: contexto.Datos)`. `PAGINAS` guarda los objetos `st.Page` (iguales en todas las
sesiones) para poder enlazar entre páginas con `st.page_link` / `st.switch_page`.
"""
from __future__ import annotations

import html

import streamlit as st

PAGINAS: dict = {}


def md(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def titulo(pregunta: str, lead: str = "", lectura: bool = True) -> None:
    """Título de página en forma de pregunta + una línea de contexto. `lectura`: ancho de lectura cómodo."""
    md(f'<h1 class="cm-h1">{esc(pregunta)}</h1>' + (f'<p class="cm-lead">{lead}</p>' if lead else "")
       + ('<span class="cm-lectura" hidden></span>' if lectura else ""))


def enlace(nombre: str, texto: str, icono: str | None = None, primario: bool = False) -> None:
    pg = PAGINAS.get(nombre)
    if pg is None:
        return
    if primario:
        if st.button(texto, type="primary", key=f"cta_{nombre}", icon=icono):
            st.switch_page(pg)
    else:
        st.page_link(pg, label=texto, icon=icono)
