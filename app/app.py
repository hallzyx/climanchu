"""Climanchu · interfaz multipágina (hitos 2 a 5).  Ejecutar desde la raíz del proyecto:  streamlit run app/app.py

Este archivo es el punto de entrada (lo ejecuta el Dockerfile). Dibuja lo común a todas las páginas (barra con
la fuente del pronóstico y el selector Demostración/En vivo, y el aviso legal) y delega en `st.navigation`:

    /           Inicio        ¿Dónde revisar primero?  (mapa 3D intacto + 3 primeras comunidades)
    /ruta       Ruta          ¿En qué orden llevo el abrigo?
    /recursos   Recursos      ¿Alcanza el abrigo?
    /informe    Informe       ¿Qué reporto?  (PDF)
    /ayuda      Cómo se lee
    /agentes    Conectar un agente (opcional, MCP de solo lectura)
    /ppt        Presentación a pantalla completa (slides para abrir el video; ?slide=2, ?grabar=1, ?notas=1)
    /diseno     Sistema de diseño (tokens, iconos, componentes y motivos andinos)

El pronóstico se guarda en caché (`contexto.pronostico`): cambiar de página no lo recalcula.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]


def _preparar_ruta_de_imports() -> None:
    """La raíz del repo debe ir PRIMERA en sys.path y la carpeta app/ no debe estar.

    Streamlit antepone la carpeta del script (app/). Con `python -m streamlit` la raíz ya está en sys.path, así que
    no se volvía a anteponer y `import app` encontraba este archivo (app/app.py) en lugar del paquete: import circular.
    """
    aqui = ROOT / "app"

    def _misma(p: str, q: Path) -> bool:
        try:
            return Path(p or ".").resolve() == q
        except OSError:
            return False
    sys.path[:] = [p for p in sys.path if not _misma(p, aqui) and not _misma(p, ROOT)]
    sys.path.insert(0, str(ROOT))
    m = sys.modules.get("app")
    if m is not None and not hasattr(m, "__path__"):      # se cargó app/app.py como módulo "app": descartarlo
        del sys.modules["app"]


_preparar_ruta_de_imports()

from app import contexto as cx  # noqa: E402
from app import recursos_view, styles  # noqa: E402
from app.paginas import PAGINAS, agentes, ayuda, diseno, informe, inicio, presentacion, ruta_ayuda  # noqa: E402

st.set_page_config(page_title="Climanchu · Cordillera Blanca 3 km", page_icon=styles.ic("marca"), layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(styles.FONTS + styles.CSS, unsafe_allow_html=True)
cx.persistir_estado()
# Modo grabación de /ppt: solo la slide (sin navegación, cabecera ni pie). Se lee de la dirección (?grabar=1).
GRABANDO = presentacion.grabando()


# ----------------------------------------------------------------------------- páginas
def _pagina(render, nombre: str):
    def pagina():
        render(datos)
    pagina.__name__ = f"pagina_{nombre}"
    return pagina


PAGINAS.update({
    "inicio": st.Page(_pagina(inicio.render, "inicio"), title="Inicio", icon=styles.ic("inicio"), url_path="inicio",
                      default=True),
    "ruta": st.Page(_pagina(ruta_ayuda.render, "ruta"), title="Ruta de ayuda", icon=styles.ic("ruta"), url_path="ruta"),
    "recursos": st.Page(_pagina(recursos_view.render, "recursos"), title="Recursos", icon=styles.ic("recursos"),
                        url_path="recursos"),
    "informe": st.Page(_pagina(informe.render, "informe"), title="Informe", icon=styles.ic("informe"),
                       url_path="informe"),
    "ayuda": st.Page(_pagina(ayuda.render, "ayuda"), title="Cómo se lee", icon=styles.ic("ayuda"), url_path="ayuda"),
    "agentes": st.Page(_pagina(agentes.render, "agentes"), title="Conectar un agente", icon=styles.ic("agente"),
                       url_path="agentes"),
    # Slides y notas del orador para el video del jurado. OCULTA del menú: solo se entra escribiendo /ppt en la URL.
    "ppt": st.Page(_pagina(presentacion.render, "ppt"), title="Presentación", icon=styles.ic("presentacion"),
                   url_path="ppt", visibility="hidden"),
    # Documenta tokens, iconos, componentes y motivos andinos (para quien mantiene la app). OCULTA del menú: solo /diseno.
    "diseno": st.Page(_pagina(diseno.render, "diseno"), title="Sistema de diseño", icon=styles.ic("diseno"),
                      url_path="diseno", visibility="hidden"),
})
pagina = st.navigation(list(PAGINAS.values()),
                       position="hidden" if GRABANDO or presentacion.visor_en_url() else "top")
if GRABANDO and pagina.url_path != "ppt":           # el modo grabación solo existe en /ppt
    st.query_params.pop("grabar", None)
    st.rerun()
# Visor de /ppt a pantalla completa (y modo grabación): solo la slide; sin barra, fuente del pronóstico ni pie.
SOLO_SLIDE = GRABANDO or presentacion.pantalla_completa(pagina.url_path)

# ----------------------------------------------------------------------------- barra común (igual en todas las páginas)
cx.preparar_modo()
if SOLO_SLIDE:                                     # sin barra: se conserva el modo elegido
    modo_txt = st.session_state.get(cx.K_MODO) or cx.MODOS[0]
    st.session_state[cx.K_MODO] = modo_txt             # el selector no se dibuja: que no se pierda su valor
else:
    with st.container(key="cm_barra", horizontal=True, vertical_alignment="center",
                      horizontal_alignment="distribute"):
        st.markdown(styles.marca_html(), unsafe_allow_html=True)
        with st.container(key="cm_modo", width="content"):
            modo_txt = st.segmented_control(
                "Pronóstico", cx.MODOS, key=cx.K_MODO, default=cx.MODOS[0], required=True,
                label_visibility="collapsed",
                help="Demostración: un pronóstico real guardado de julio de 2024, funciona sin internet. "
                     "En vivo: trae el pronóstico de hoy (necesita internet).") or cx.MODOS[0]

zona_fuente = st.empty() if SOLO_SLIDE else st.container(key="cm_fuente")   # renglón propio: de dónde sale el pronóstico
with st.spinner("Preparando el pronóstico detallado… (solo la primera vez, unos segundos)"):
    datos = cx.obtener_datos(modo_txt)
if datos.aviso:                                   # «En vivo» falló: volver a «Demostración» y explicarlo
    st.session_state[cx.K_FALLO_VIVO] = datos.aviso
    st.session_state[cx.K_VOLVER_DEMO] = True
    st.rerun()
if not SOLO_SLIDE:
    zona_fuente.markdown(styles.source_html(datos.fuente, datos.rango, datos.segundos, datos.rango_corto), unsafe_allow_html=True)
if st.session_state.get(cx.K_FALLO_VIVO):
    with st.container(key="cm_aviso_vivo"):
        st.warning(cx.AVISO_VIVO, icon=styles.ic("sin_red"))
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        with c1:
            with st.expander("Detalle técnico"):
                st.code(st.session_state[cx.K_FALLO_VIVO], language=None, wrap_lines=True)
        with c2:
            st.button("Entendido", key="cm_aviso_vivo_ok", use_container_width=True,
                      on_click=lambda: st.session_state.pop(cx.K_FALLO_VIVO, None))

pagina.run()

if not SOLO_SLIDE:
    st.markdown(styles.footer_html(), unsafe_allow_html=True)
# En móvil la navegación vive en el menú lateral: se cierra solo al elegir una página (Streamlit no lo hace).
components.html(styles.CIERRA_MENU_JS, height=0)
