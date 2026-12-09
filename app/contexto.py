"""Estado compartido entre páginas: pronóstico en caché, modo, ventana evaluada y datos de Recursos.

* El modelo y el pronóstico se guardan con `st.cache_resource`: cambiar de página NO recalcula nada.
* Lo editado en Recursos y la ventana elegida viven en `st.session_state`. Streamlit borra el estado de un
  widget que no se dibuja en una ejecución (p. ej. al ir a otra página); `persistir_estado` lo evita
  reasignando esas claves al principio de CADA ejecución (patrón documentado de Streamlit).
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import streamlit as st

from climanchu.forecast import run_forecast
from climanchu.model.predictor import Climanchu

from . import recursos_ui as ui
from . import styles
from .informe_ui import contexto_pronostico
from .priorizacion import build_priorizacion
from .services import align_gfs, build_payload
from .tiempo import rango_corto, rango_natural

# Claves compartidas de la ventana evaluada (las mismas que usaba la sección Recursos/Informe)
K_HORA = ui.clave("h3hora")         # índice de la hora de inicio (hora de Lima)
K_LARGO = "h5_largo"                # 24 o 48 h
K_SIM = "h5_sim"                    # simulación didáctica (−8 °C), apagada por defecto
K_MODO = "modo"                     # "Demostración" | "En vivo"
K_COM = "rec_com"                   # comunidad abierta en Recursos
K_TAB = "rec_tab"                   # pestaña abierta en Recursos
MODOS = ("Demostración", "En vivo")
TAB_RESUMEN, TAB_FICHAS, TAB_INV = "¿Cuánto falta?", "Fichas", "Inventario"
TABS_RECURSOS = (TAB_RESUMEN, TAB_FICHAS, TAB_INV)
CLAVES_EXTRA = (K_HORA, K_LARGO, K_SIM, K_COM, K_TAB)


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
    return payload, f.source, rango_natural(f.times), f.seconds, ctx, ctx_id, rango_corto(f.times)


@dataclass
class Datos:
    payload: dict
    fuente: str
    rango: str
    segundos: float | None
    ctx_informe: dict
    ctx_id: str
    rango_corto: str = ""
    aviso: str | None = None

    @property
    def prio(self) -> dict:
        return self.payload.get("prio") or {}

    @property
    def lima(self) -> list[str]:
        return self.payload["meta"]["lima"]


def obtener_datos(modo_txt: str) -> Datos:
    """Pronóstico del modo elegido (de la caché si ya existe).

    En vivo sin red o sin cuota: devuelve la demostración y deja en `aviso` el detalle técnico del fallo (la página
    lo muestra en un desplegable y devuelve el conmutador a «Demostración»).
    """
    aviso = None
    if modo_txt == "En vivo":
        try:
            r = pronostico("vivo", time.strftime("%Y%m%d%H", time.gmtime()))
        except Exception as e:  # sin red, cuota agotada (429), datos incompletos…
            aviso = f"{type(e).__name__}: {e}"
            r = pronostico("demo", "-")
    else:
        r = pronostico("demo", "-")
    return Datos(*r, aviso=aviso)


AVISO_VIVO = ("No se pudo traer el pronóstico de hoy (el servicio está saturado o no hay conexión). "
              "Te mostramos el pronóstico real guardado del 17 al 19 de julio de 2024.")
K_FALLO_VIVO = "cm_fallo_vivo"      # detalle técnico del último fallo de «En vivo» (se muestra en un desplegable)
K_VOLVER_DEMO = "cm_volver_demo"    # pide devolver el conmutador a «Demostración» antes de dibujarlo


def preparar_modo() -> None:
    """Antes de dibujar el conmutador: si «En vivo» falló en la ejecución anterior, vuelve a «Demostración»."""
    ss = st.session_state
    if ss.pop(K_VOLVER_DEMO, False):
        ss[K_MODO] = MODOS[0]


def persistir_estado() -> None:
    """Rellena los datos de demostración que falten y conserva el estado de los widgets entre páginas."""
    ss = st.session_state
    ui.completar_estado(ss)
    for k in (*ui.estado_inicial().keys(), *CLAVES_EXTRA):
        if k in ss:
            ss[k] = ss[k]


def ventana(d: Datos) -> tuple[int, int, bool]:
    """(hora de inicio, largo, simulación) elegidos; por defecto la primera hora, 24 h y sin simulación."""
    ss = st.session_state
    n = len(d.lima)
    largos = [int(x) for x in (d.prio.get("largos") or [24])]
    h = ss.get(K_HORA, 0)
    h = int(h) if isinstance(h, int) and 0 <= h < n else 0
    largo = ss.get(K_LARGO, largos[0])
    largo = int(largo) if largo in largos else largos[0]
    return h, largo, bool(ss.get(K_SIM, False))


def serie(sim: bool) -> str:
    return "sim" if sim else "real"


def controles_ventana(d: Datos, *, compacto: bool = False) -> tuple[int, int, bool]:
    """Hora de inicio, largo de la ventana y simulación. Se comparten entre Ruta, Recursos e Informe."""
    ss = st.session_state
    h, largo, sim = ventana(d)
    ss[K_HORA], ss[K_LARGO] = h, largo          # acota valores fuera de rango (p. ej. tras cambiar de modo)
    largos = [int(x) for x in (d.prio.get("largos") or [24])]
    c1, c2, c3 = st.columns([3.4, 1.4, 2.2], vertical_alignment="bottom", gap="medium")
    with c1:
        st.select_slider("Desde qué hora evaluar (hora de Lima)", options=list(range(len(d.lima))),
                         format_func=lambda k: d.lima[k], key=K_HORA,
                         help="La ventana empieza en esta hora. Ordena la ruta y las fichas y fija la ventana del informe.")
    with c2:
        st.radio("Largo de la ventana", largos, horizontal=True, key=K_LARGO, format_func=lambda x: f"{x} h")
    with c3:
        st.checkbox(f"Simulación didáctica: enfriar {d.prio.get('simC', 8):g} °C", key=K_SIM,
                    help="Resta 8 °C solo al nivel de exposición y al informe, que lleva el rótulo SIMULACIÓN. "
                         "No es el pronóstico ni cambia el mapa.")
    h, largo, sim = ventana(d)
    if sim:
        st.markdown(styles.sim_html(), unsafe_allow_html=True)
    return h, largo, sim


def calculo_recursos() -> dict:
    """Cálculo del dominio con lo que hay en Recursos (fichas, cantidad por persona e inventario)."""
    return ui.calcular_todo(st.session_state, ui.nombres_demo())
