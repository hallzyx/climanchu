"""Ruta de ayuda (/ruta): ¿En qué orden llevo el abrigo?

Línea tipo metro con una estación por comunidad, en el orden de revisión del dominio. Las aristas solo
expresan ORDEN de visita: no hay datos de vías, así que no se muestran distancias ni tiempos.
Cada estación abre un diálogo (`st.dialog`) con el detalle.
"""
from __future__ import annotations

import streamlit as st

from .. import contexto as cx
from .. import recursos_ui as ui
from .. import ruta as rt
from .. import styles
from . import PAGINAS, esc, md, titulo


def _dato(lbl: str, val: str | None, na: str = "sin dato") -> str:
    v = f'<span class="na">{esc(na)}</span>' if val in (None, "") else esc(val)
    return f"<div><b>{esc(lbl)}</b>{v}</div>"


def estacion_html(e: dict) -> str:
    peor = f'{e["peor"]}{" (noche)" if e["noche"] else ""}' if e["peor"] else None
    marcas = []
    if e["incierta"]:
        marcas.append(styles.tag_html("Cerca del umbral", "umbral", warn=True))
    if e["empate"]:
        marcas.append(styles.tag_html("Empate técnico con la siguiente", "empate"))
    abrigo = (f'<span class="na">{esc(e["abrigo"])}</span>' if e["abrigo_pend"] else esc(e["abrigo"]))
    return (f'<div class="cm-est"><div class="cm-nodo {e["clase"]}" aria-hidden="true"><span>{e["pos"]}</span></div>'
            f'<div class="cm-est-body"><div class="cm-est-h"><span class="cm-name">{e["pos"]}. {esc(e["nombre"])}</span>'
            f'{styles.nivel_html(e["clase"], e["sym"], e["nivel"], e["desc"])}{"".join(marcas)}</div>'
            f'<div class="cm-why">{esc(e["motivo_corto"])}</div><div class="cm-est-dl">'
            f'{_dato("Peor hora (Lima)", peor)}'
            f'<div><b>Abrigo requerido (preliminar)</b>{abrigo}</div></div></div></div>')


def _terminal(texto: str, detalle: str = "") -> str:
    return (f'<div class="cm-est"><div class="cm-nodo term" aria-hidden="true"><span></span></div>'
            f'<div class="cm-est-body term"><div class="cm-name">{esc(texto)}</div>'
            + (f'<div class="cm-meta">{detalle}</div>' if detalle else "") + "</div></div>")


def _fmt(x, u: str) -> str | None:
    return None if x is None else rt.es_num(f"{x:.1f} {u}")


@st.dialog("Detalle de la comunidad", width="large")
def detalle(e: dict, sigma: dict) -> None:
    md(f'<div class="cm-est-h"><span class="cm-name">{e["pos"]}. {esc(e["nombre"])}</span>'
       f'{styles.nivel_html(e["clase"], e["sym"], e["nivel"], e["desc"])}</div>'
       f'<p class="cm-why">{esc(e["motivo"])}</p>')
    peor = f'{e["peor"]}{" (noche)" if e["noche"] else ""}' if e["peor"] else None
    tmin = _fmt(e["tmin"], "°C")
    vmax = _fmt(e["vmax"], "km/h")
    md('<div class="cm-est-dl">'
       + _dato("Peor hora (Lima)", peor)
       + _dato("Temperatura mínima", f'{tmin} · {e["tmin_h"]}' if tmin and e["tmin_h"] else tmin)
       + _dato("Sensación térmica mínima", _fmt(e["sens"], "°C"))
       + _dato("Viento máximo", f'{vmax} · {e["vmax_h"]}' if vmax and e["vmax_h"] else vmax)
       + "</div>")
    if sigma:
        t = f'{sigma.get("t", 0.8):g}'.replace(".", ",")
        w = f'{sigma.get("wkmh", 5):g}'.replace(".", ",")
        extra = " El nivel puede cambiar dentro de ese margen: confirmar en campo." if e["incierta"] else ""
        md(f'<p class="cm-small">Margen de error del modelo: ±{t} °C y ±{w} km/h.{extra}</p>')
    if e["cambio"]:
        md(f'<div class="cm-callout"><b class="t">Qué cambia con el modelo de 3 km</b>{esc(e["cambio"])}</div>')
    for av in e["avisos"]:
        md(f'<div class="cm-callout warn">{esc(av)}</div>')

    md('<h3 class="cm-h2" style="margin-top:1rem">Abrigo y ficha</h3>')
    r = e["req"]
    if e["error"]:
        md(f'<div class="cm-callout err"><b class="t">Dato inválido</b>{esc(e["error"])}. Mientras tanto no se calcula '
           'su abrigo (faltan datos).</div>')
    if r is not None:
        estado = ('<span class="cm-st ok">Ficha completa</span>' if r.estado == "completo" else
                  '<span class="cm-st pend">Faltan datos de la comunidad</span> <span class="cm-small">Falta registrar: '
                  f'{esc(", ".join(r.pendientes) or "corregir el dato inválido")}</span>')
        abrigo = (f'<p class="cm-why" style="margin:.5rem 0 .2rem 0">Abrigo: <b>{esc(e["abrigo"])}</b></p>'
                  if e["abrigo"] else "")
        items = "".join(f'<li><span>{esc(k)}</span> <b class="{"na" if not v[0].isdigit() else ""}">{esc(v)}</b></li>'
                        for k, v in ui.resumen_comunidad(r))
        md(f"<div>{estado}</div>{abrigo}<ul class='cm-req'>{items}</ul>"
           '<p class="cm-small">Requerimiento preliminar de esta comunidad: personas × cantidad por persona, redondeado '
           'hacia arriba. El faltante se calcula solo en total, frente al inventario: Climanchu no reparte bienes '
           'entre comunidades.</p>')
    nombres = ui.nombres_demo()
    if e["nombre"] in nombres and "recursos" in PAGINAS:
        if st.button(f"Editar la ficha de {e['nombre']} en Recursos", icon=":material/edit:", key="dlg_editar"):
            st.session_state[cx.K_COM] = e["nombre"]
            st.session_state[cx.K_TAB] = cx.TAB_FICHAS
            st.switch_page(PAGINAS["recursos"])



def tarjeta_abrigo_html(calc: dict, est: list[dict], ventana_txt: str) -> str:
    """Tarjeta grande arriba de la ruta: cuántas frazadas faltan y para qué ventana (M3)."""
    cierre = rt.cierre_abrigo(calc)
    if cierre is None:
        return ('<div class="cm-callout err"><b class="t">No se puede calcular el faltante</b>Hay un dato inválido en el '
                'inventario: corrígelo en Recursos → Inventario.</div>')
    falt = cierre["faltante"]
    na = not falt[0].isdigit()
    num, _, resto = falt.partition(" ")
    grande = f"Faltan {num} frazadas" + (f" {resto}" if resto else "") if not na else f"Frazadas que faltan: {falt}"
    if not na and falt.split(" ")[0] == "0":
        grande = "No faltan frazadas" + (" (con los datos conocidos)" if cierre["incompleto"] else "")
    req = rt.frase_requerido(calc, est) or ""
    return (f'<div class="cm-kpis" style="grid-template-columns:repeat(auto-fit,minmax(260px,1fr))">'
            f'<div class="cm-kpi"><span>Abrigo</span><b class="{"na" if na else ""}">{esc(grande)}</b>'
            f'<small>Requeridas: {esc(req)} · netas en almacén: {esc(cierre["neto"])}</small></div>'
            f'<div class="cm-kpi"><span class="cm-def" title="{esc(styles.GLOSARIO["ventana"])}">Ventana evaluada</span>'
            f'<b style="font-size:1.1rem">{ventana_txt}</b></div></div>')


def render(d: cx.Datos) -> None:
    titulo("¿En qué orden llevo el abrigo?",
           "Recorrido sugerido según la prioridad de revisión, de la primera a la última comunidad. "
           "La línea solo indica <b>orden de visita</b>: no hay datos de vías, así que no muestra distancias "
           "ni tiempos de viaje.")
    h, largo, sim = cx.ventana(d)
    calc = cx.calculo_recursos()
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim), calc, rt.frazadas_por_persona(st.session_state))
    if est:
        md(tarjeta_abrigo_html(calc, est, f"{largo} h desde {esc(d.lima[h])} (hora de Lima)<br>"
                                          f"<span style='font-weight:400;font-size:.95rem'>{esc(rt.frase_conteo(est))}"
                                          "</span>"))
    with st.expander("Cambiar la ventana evaluada (cambia el orden)", expanded=False, icon=":material/schedule:"):
        md(f'<p class="cm-small">{esc(styles.GLOSARIO["ventana"])}</p>')
        cx.controles_ventana(d)
    if sim:
        md('<span class="cm-sim">SIMULACIÓN · NO ES EL PRONÓSTICO</span>')
    if not est:
        md('<div class="cm-callout warn"><b class="t">Sin ruta</b>No hay datos de prioridad para esta ventana.</div>')
        return
    cambios = rt.frase_cambios(d.prio, h, largo, cx.serie(sim))
    md('<p class="cm-p">Abre una estación para ver el detalle.'
       + (f' Frente al pronóstico global de 27 km: {esc(cambios)}.' if cambios else "") + "</p>")

    sigma = d.prio.get("sigma") or {}
    with st.container(key="ruta_linea"):
        with st.container(key="ruta_est_ini"):
            md(_terminal("Salida", "Punto de partida del equipo (no se registra en Climanchu)."))
        for k, e in enumerate(est):
            with st.container(key=f"ruta_est_{k}"):
                md(estacion_html(e))
                if st.button(f"Ver detalle de {e['nombre']}", key=f"ruta_ver_{k}", icon=":material/open_in_full:"):
                    detalle(e, sigma)
        with st.container(key="ruta_est_fin"):
            cierre = rt.cierre_abrigo(calc)
            if cierre is None:
                txt = "Corrija el inventario en Recursos para calcular el faltante."
            else:
                na = not cierre["faltante"][0].isdigit()
                txt = (f'Frazadas requeridas: <b>{esc(cierre["requerido"])}</b> · netas en almacén: '
                       f'<b>{esc(cierre["neto"])}</b> · faltan: <b class="{"na" if na else ""}">'
                       f'{esc(cierre["faltante"])}</b>'
                       + (f'<br>{esc(cierre["nota"])}' if cierre["nota"] else ""))
            md(_terminal("Fin de la ruta · total de abrigo", txt))
    if "informe" in PAGINAS:
        with st.container(key="cm_siguiente"):
            st.page_link(PAGINAS["informe"], label="Siguiente: descargar el informe", icon=":material/description:")
