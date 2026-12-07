"""Informe (/informe): ¿Qué reporto?  Resumen antes de descargar el PDF y aviso de cifras editadas."""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from .. import contexto as cx
from .. import informe_ui as inf
from .. import recursos_ui as ui
from .. import ruta as rt
from . import PAGINAS, esc, md, titulo


@st.cache_data(show_spinner=False, max_entries=24)
def _pdf_cacheado(_ctx: dict, ctx_id: str, inicio: int, largo: int, huella: tuple, sim: bool, minuto: str):
    """El PDF se regenera solo si cambian el pronóstico, la ventana, los datos de Recursos, la simulación o el minuto."""
    ahora = datetime.strptime(minuto, "%Y%m%d%H%M").replace(tzinfo=timezone.utc)
    return inf.preparar_informe(_ctx, inicio, largo, dict(huella), sim, ahora)


def render(d: cx.Datos) -> None:
    estado = st.session_state
    titulo("¿Qué reporto?",
           "Revisa el resumen y descarga el informe en PDF. Incluye la prioridad de revisión, la comparación con el "
           "pronóstico global y el requerimiento y los faltantes de abrigo.")
    with st.expander("Ventana evaluada", expanded=False, icon=":material/schedule:"):
        cx.controles_ventana(d)
    h, largo, sim = cx.ventana(d)
    calc = cx.calculo_recursos()
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim), calc)
    cierre = rt.cierre_abrigo(calc)

    # --- resumen
    primeras = "".join(f'<li>{esc(e["nombre"])} · {esc(e["sym"])} {esc(e["nivel"])}</li>' for e in est[:3])
    falt = "inventario con dato inválido" if cierre is None else cierre["faltante"]
    md('<div class="cm-kpis">'
       f'<div class="cm-kpi"><span>Comunidades por nivel</span><b style="font-size:1.1rem">{esc(rt.frase_conteo(est))}'
       '</b></div>'
       f'<div class="cm-kpi"><span>Primeras en revisar</span><ol>{primeras or "<li>sin datos</li>"}</ol></div>'
       f'<div class="cm-kpi"><span>Frazadas que faltan</span><b class="{"" if falt[0].isdigit() else "na"}">'
       f'{esc(falt)}</b></div></div>')
    if sim:
        md('<span class="cm-sim">SIMULACIÓN · NO ES EL PRONÓSTICO</span>')

    # --- cifras editadas: avisar antes de descargar
    cambios = rt.ediciones(estado)
    if cambios:
        lista = "".join(f"<li>{esc(c)}</li>" for c in cambios[:12])
        mas = f"<li>… y {len(cambios) - 12} más</li>" if len(cambios) > 12 else ""
        md(f'<div class="cm-callout warn"><b class="t">Hay {len(cambios)} cifra{"s" if len(cambios) != 1 else ""} '
           f'editada{"s" if len(cambios) != 1 else ""} a mano, sin confirmar</b>El informe las rotulará como '
           f'<b>DATOS EDITADOS POR EL USUARIO</b>. Revísalas en Recursos antes de compartirlo.<ul>{lista}{mas}</ul></div>')
    else:
        md(f'<div class="cm-callout"><b class="t">Datos de recursos</b>{esc(ui.ETIQUETA_DEMO)}: no hay cifras editadas.'
           '</div>')

    md(f'<p class="cm-small" style="margin-top:.8rem"><b>El informe incluirá:</b> '
       f'{esc(inf.resumen_contenido(d.ctx_informe, h, largo, sim, estado))}</p>')

    minuto = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
    try:
        res = _pdf_cacheado(d.ctx_informe, d.ctx_id, int(h), int(largo), inf.huella_estado(estado), bool(sim), minuto)
    except Exception as e:  # noqa: BLE001 - p. ej. un valor no serializable para la caché
        res = inf.ResultadoInforme(None, "", "", f"No se pudo preparar el informe PDF. Detalle técnico: {e}")
    c1, c2 = st.columns([1.3, 2], vertical_alignment="center")
    with c1:
        if res.pdf:
            st.download_button("Descargar informe (PDF)", data=res.pdf, file_name=res.nombre, mime=inf.MIME,
                               key="h5_descargar", on_click="ignore", use_container_width=True, type="primary",
                               icon=":material/download:", help=f"Archivo: {res.nombre}")
        else:
            st.button("Descargar informe (PDF)", key="h5_descargar_off", disabled=True, use_container_width=True)
    with c2:
        if res.pdf:
            md(f'<p class="cm-small" style="margin:0">Archivo: <b>{esc(res.nombre)}</b> (hora de Lima)</p>')
    if res.error:
        md(f'<div class="cm-callout err"><b class="t">Informe</b>{esc(res.error)}</div>')
    if "recursos" in PAGINAS:
        st.page_link(PAGINAS["recursos"], label="Revisar las cifras en Recursos", icon=":material/inventory_2:")
