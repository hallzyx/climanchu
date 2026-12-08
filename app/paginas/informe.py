"""Informe (/informe): ¿Qué reporto?  Resumen antes de descargar el PDF y aviso de cifras editadas."""
from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from .. import contexto as cx
from .. import informe_ui as inf
from .. import recursos_ui as ui
from .. import ruta as rt
from .. import styles
from . import PAGINAS, esc, md, titulo


@st.cache_data(show_spinner=False, max_entries=24)
def _pdf_cacheado(_ctx: dict, ctx_id: str, inicio: int, largo: int, huella: tuple, sim: bool, minuto: str):
    """El PDF se regenera solo si cambian el pronóstico, la ventana, los datos de Recursos, la simulación o el minuto."""
    ahora = datetime.strptime(minuto, "%Y%m%d%H%M").replace(tzinfo=timezone.utc)
    return inf.preparar_informe(_ctx, inicio, largo, dict(huella), sim, ahora)


def render(d: cx.Datos) -> None:
    estado = st.session_state
    titulo("¿Qué reporto?",
           "Un PDF con la prioridad de revisión y lo que falta de abrigo, listo para compartir.")
    h, largo, sim = cx.ventana(d)
    calc = cx.calculo_recursos()
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim), calc, rt.frazadas_por_persona(estado))
    cierre = rt.cierre_abrigo(calc)
    cambios = rt.ediciones(estado)

    # --- el botón primero: visible sin desplazarse (M5)
    minuto = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
    try:
        res = _pdf_cacheado(d.ctx_informe, d.ctx_id, int(h), int(largo), inf.huella_estado(estado), bool(sim), minuto)
    except Exception as e:  # noqa: BLE001 - p. ej. un valor no serializable para la caché
        res = inf.ResultadoInforme(None, "", "", f"No se pudo preparar el informe PDF. Detalle técnico: {e}")
    c1, c2 = st.columns([1.3, 2], vertical_alignment="center", gap="medium")
    with c1:
        if res.pdf:
            st.download_button("Descargar informe (PDF)", data=res.pdf, file_name=res.nombre, mime=inf.MIME,
                               key="h5_descargar", on_click="ignore", use_container_width=True, type="primary",
                               icon=":material/download:", help=f"Archivo: {res.nombre}")
        else:
            st.button("Descargar informe (PDF)", key="h5_descargar_off", disabled=True, use_container_width=True)
    with c2:
        if res.pdf:
            aviso = (f' · <b>incluye {len(cambios)} cifra{"s" if len(cambios) != 1 else ""} editada'
                     f'{"s" if len(cambios) != 1 else ""} sin confirmar</b>' if cambios else "")
            md(f'<p class="cm-small" style="margin:0">Archivo: <b>{esc(res.nombre)}</b> (hora de Lima){aviso}</p>')
    if res.error:
        md(f'<div class="cm-callout err"><b class="t">Informe</b>{esc(res.error)}</div>')
    if sim:
        md('<span class="cm-sim">SIMULACIÓN · NO ES EL PRONÓSTICO</span>')

    # --- cifras editadas: avisar antes de compartir
    if cambios:
        lista = "".join(f"<li>{esc(c)}</li>" for c in cambios[:12])
        mas = f"<li>… y {len(cambios) - 12} más</li>" if len(cambios) > 12 else ""
        md(f'<div class="cm-callout warn" style="margin-top:1.5rem"><b class="t">Hay {len(cambios)} '
           f'cifra{"s" if len(cambios) != 1 else ""} editada{"s" if len(cambios) != 1 else ""} a mano, sin confirmar'
           f'</b>El informe las rotulará como <b>DATOS EDITADOS POR EL USUARIO</b>. Revísalas en Recursos antes de '
           f'compartirlo.<ul>{lista}{mas}</ul></div>')

    # --- resumen
    primeras = "".join(f'<li>{esc(e["nombre"])} · {esc(e["sym"])} {esc(e["nivel"])}'
                       f'<br><span style="font-weight:400">{esc(e["abrigo"])}</span></li>' for e in est[:3])
    falt = "inventario con dato inválido" if cierre is None else cierre["faltante"]
    req = rt.frase_requerido(calc, est)
    md('<h2 class="cm-h2">Qué dice el informe</h2><div class="cm-kpis">'
       f'<div class="cm-kpi dest"><span>Frazadas que faltan</span><b class="{"" if falt[0].isdigit() else "na"}">'
       f'{esc(falt)}</b>' + (f"<small>Requeridas: {esc(req)}</small>" if req else "") + '</div>'
       f'<div class="cm-kpi"><span>Primeras en revisar</span><ol>{primeras or "<li>sin datos</li>"}</ol></div>'
       f'<div class="cm-kpi"><span>Comunidades por nivel</span><b style="font-family:var(--body);font-size:1.1rem">'
       f'{esc(rt.frase_conteo(est))}</b></div></div>')
    frase = rt.frase_cambios(d.prio, h, largo, cx.serie(sim))
    if frase:
        md(f'<p class="cm-p">Frente al pronóstico global de 27 km: <b>{esc(frase)}</b>.</p>')
    if not cambios:
        md(f'<p class="cm-small">Datos de recursos: {esc(ui.ETIQUETA_DEMO)}; no hay cifras editadas.</p>')
    with st.expander("Todo lo que incluye el PDF", expanded=False, icon=":material/list:"):
        md(f'<p class="cm-small">{esc(inf.resumen_contenido(d.ctx_informe, h, largo, sim, estado))}</p>')
    with st.expander("Cambiar la ventana evaluada", expanded=False, icon=":material/schedule:"):
        md(f'<p class="cm-small">{esc(styles.GLOSARIO["ventana"])}</p>')
        cx.controles_ventana(d)
    if "recursos" in PAGINAS:
        st.page_link(PAGINAS["recursos"], label="Revisar las cifras en Recursos", icon=":material/inventory_2:")
