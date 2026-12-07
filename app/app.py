"""Climanchu · interfaz multipágina (hitos 2 a 5).  Ejecutar desde la raíz del proyecto:  streamlit run app/app.py

Este archivo es el punto de entrada (lo ejecuta el Dockerfile). Dibuja lo común a todas las páginas (barra con
la fuente del pronóstico y el selector Demostración/En vivo, y el aviso legal) y delega en `st.navigation`:

    /           Inicio        ¿Dónde revisar primero?  (mapa 3D intacto + 3 primeras comunidades)
    /ruta       Ruta          ¿En qué orden llevo el abrigo?
    /recursos   Recursos      ¿Alcanza el abrigo?
    /informe    Informe       ¿Qué reporto?  (PDF)
    /ayuda      Cómo se lee
    /agentes    Conectar un agente (opcional, MCP de solo lectura)

El pronóstico se guarda en caché (`contexto.pronostico`): cambiar de página no lo recalcula.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import contexto as cx  # noqa: E402
from app import recursos_view, styles  # noqa: E402
from app.paginas import PAGINAS, agentes, ayuda, informe, inicio, ruta_ayuda  # noqa: E402

st.set_page_config(page_title="Climanchu · Cordillera Blanca 3 km", page_icon="🧊", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(styles.FONTS + styles.CSS, unsafe_allow_html=True)
cx.persistir_estado()

# ----------------------------------------------------------------------------- barra común
with st.container(key="cm_barra", horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
    st.markdown(styles.marca_html(), unsafe_allow_html=True)
    zona_fuente = st.container(width="content")
    with st.container(key="cm_modo", width="content"):
        modo_txt = st.segmented_control(
            "Pronóstico", cx.MODOS, key=cx.K_MODO, default=cx.MODOS[0], required=True, label_visibility="collapsed",
            help="Demostración: datos GFS reales del reto (julio 2024), sin internet. "
                 "En vivo: descarga el GFS actual de Open-Meteo.") or cx.MODOS[0]

with st.spinner("Calculando el pronóstico de 3 km con el modelo… (solo la primera vez, ≈7 s)"):
    datos = cx.obtener_datos(modo_txt)
zona_fuente.markdown(styles.source_html(datos.fuente, datos.rango, datos.segundos), unsafe_allow_html=True)
if datos.aviso:
    st.warning(datos.aviso)


# ----------------------------------------------------------------------------- páginas
def _pagina(render, nombre: str):
    def pagina():
        render(datos)
    pagina.__name__ = f"pagina_{nombre}"
    return pagina


PAGINAS.update({
    "inicio": st.Page(_pagina(inicio.render, "inicio"), title="Inicio", icon=":material/home:", url_path="inicio",
                      default=True),
    "ruta": st.Page(_pagina(ruta_ayuda.render, "ruta"), title="Ruta de ayuda", icon=":material/route:", url_path="ruta"),
    "recursos": st.Page(_pagina(recursos_view.render, "recursos"), title="Recursos", icon=":material/inventory_2:",
                        url_path="recursos"),
    "informe": st.Page(_pagina(informe.render, "informe"), title="Informe", icon=":material/description:",
                       url_path="informe"),
    "ayuda": st.Page(_pagina(ayuda.render, "ayuda"), title="Cómo se lee", icon=":material/help:", url_path="ayuda"),
    "agentes": st.Page(_pagina(agentes.render, "agentes"), title="Conectar un agente", icon=":material/smart_toy:",
                       url_path="agentes"),
})
st.navigation(list(PAGINAS.values()), position="top").run()

st.markdown(styles.footer_html(), unsafe_allow_html=True)
