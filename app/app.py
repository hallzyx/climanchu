"""Climanchu · interfaz (hitos 2, 3, 4 y 5).  Ejecutar desde la raíz del proyecto:  streamlit run app/app.py"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import styles  # noqa: E402
from app.informe_ui import contexto_pronostico  # noqa: E402
from app.map3d import render_html  # noqa: E402
from app.priorizacion import build_priorizacion  # noqa: E402
from app.recursos_view import seccion_recursos  # noqa: E402
from app.services import align_gfs, build_payload, lima_range_label  # noqa: E402
from climanchu.forecast import run_forecast  # noqa: E402
from climanchu.model.predictor import Climanchu  # noqa: E402

st.set_page_config(page_title="Climanchu · Cordillera Blanca 3 km", page_icon="🧊", layout="wide",
                   initial_sidebar_state="collapsed")


@st.cache_resource(show_spinner=False)
def cargar_modelo() -> Climanchu:
    return Climanchu()


@st.cache_resource(show_spinner=False)
def pronostico(modo: str, hora_utc: str):
    """Predicción de 48 h (≈6 s en CPU). Se guarda en caché por modo y hora UTC de consulta."""
    m = cargar_modelo()
    f = run_forecast(m, hours=48, demo=(modo == "demo"))
    X = align_gfs(f.X, f.X_times, f.times)
    payload = build_payload(f.Y, f.times, X, m.dem, m.wrf_lats, m.wrf_lons, m.statics.glat, m.statics.glon, f.source)
    # Hito 3: priorización precalculada para cada hora de inicio (24 h y 48 h; real y simulación didáctica)
    payload["prio"] = build_priorizacion(f.Y, f.times, X, m.wrf_lats, m.wrf_lons, m.statics.glat, m.statics.glon)
    # Hito 5: series de las comunidades para el informe PDF (mismas funciones que la priorización)
    ctx = contexto_pronostico(f.Y, f.times, X, m.wrf_lats, m.wrf_lons, m.statics.glat, m.statics.glon, f.source)
    ctx_id = f"{modo}|{hora_utc}|{f.source}|{f.times[0]}-{f.times[-1]}"
    return payload, f.source, lima_range_label(f.times), f.seconds, ctx, ctx_id


st.markdown(styles.FONTS + styles.SHELL_CSS + styles.RECURSOS_CSS, unsafe_allow_html=True)

c1, c2, c3 = st.columns([4.4, 3.2, 5.4], vertical_alignment="center")
with c1:
    st.markdown(styles.topbar_html(), unsafe_allow_html=True)
with c2:
    modo_txt = st.radio("Modo", ["Demostración", "En vivo"], horizontal=True, key="modo",
                        help="Demostración: datos GFS reales del reto (julio 2024), sin internet. "
                             "En vivo: descarga el GFS actual de Open-Meteo.")

aviso = None
with st.spinner("Calculando el pronóstico de 3 km con el modelo…"):
    if modo_txt == "En vivo":
        try:
            payload, fuente, rango, seg, ctx_inf, ctx_id = pronostico("vivo", time.strftime("%Y%m%d%H", time.gmtime()))
        except Exception as e:  # sin red, cuota agotada (429), datos incompletos…
            aviso = ("No se pudo obtener el pronóstico en vivo (sin conexión o cuota diaria de Open-Meteo agotada). "
                     "Se muestran los DATOS DE DEMOSTRACIÓN. Vuelve a intentarlo más tarde. "
                     f"Detalle técnico: {e}")
            payload, fuente, rango, seg, ctx_inf, ctx_id = pronostico("demo", "-")
    else:
        payload, fuente, rango, seg, ctx_inf, ctx_id = pronostico("demo", "-")

with c3:
    st.markdown(styles.source_html(fuente, rango, seg), unsafe_allow_html=True)
if aviso:
    st.warning(aviso)

components.html(render_html(payload), height=860, scrolling=False)

# Hitos 4 y 5 · Recursos e informe PDF: widgets nativos dentro de un fragmento (editar no recalcula ni recarga
# el tablero)
prio = payload.get("prio") or {}
seccion_recursos({k: prio.get(k) for k in ("nombres", "largos", "simC", "real", "sim")}, payload["meta"]["lima"],
                 ctx_inf, ctx_id)
st.markdown(styles.footer_html(), unsafe_allow_html=True)
