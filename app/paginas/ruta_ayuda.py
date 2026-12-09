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
from .. import styles, tiempo
from . import PAGINAS, esc, md, titulo


def _dato(lbl: str, val: str | None, na: str = "sin dato", tip: str = "") -> str:
    v = f'<span class="na">{esc(na)}</span>' if val in (None, "") else esc(val)
    etq = (f'<span class="cm-def" title="{esc(tip)}">{esc(lbl)}</span>' if tip else esc(lbl))
    return f"<div><b>{etq}</b>{v}</div>"


def _momento(e: dict) -> str:
    return _dato(f"{rt.ROTULO_MOMENTO} (Lima)", f'{e["peor"]}{" (noche)" if e["noche"] else ""}' if e["peor"] else None,
                 tip=rt.TIP_MOMENTO)


def _razon_html(e: dict) -> str:
    return f'<p class="cm-razon"><b>Por qué en este puesto:</b> {esc(e.get("razon", ""))}</p>' if e.get("razon") else ""


def por_que_html() -> str:
    """«¿Por qué este orden?»: las tres reglas del dominio en lenguaje de calle, con los umbrales importados."""
    u = rt.UMBRALES
    n = rt.num
    return ('<section class="cm-porque" aria-labelledby="cm-porque-h">'
            '<h2 class="cm-h2" id="cm-porque-h">¿Por qué este orden?</h2>'
            '<p class="cm-p">El orden sale de <b>tres reglas simples</b> aplicadas al pronóstico, <b>no de la IA</b>: '
            'la IA solo afina el pronóstico a 3 km. Son criterios del equipo, no oficiales.</p>'
            '<ol class="cm-pasos">'
            f'<li><span><b>Primero, el nivel.</b> Rojo si se prevé helada ({n(u["helada"], None)} °C o menos) o '
            f'sensación térmica de {n(u["sens"], None)} °C o menos con viento de {n(u["viento"], None)} km/h o más; '
            f'ámbar si la temperatura baja a {n(u["frio"], None)} °C o menos o el viento llega a '
            f'{n(u["viento"], None)} km/h; verde si no. Van primero las rojas, luego las ámbar, al final las verdes.'
            '</span></li>'
            '<li><span><b>Mismo nivel: va antes la que tiene más frío y viento a la vez.</b> Lo medimos con un índice '
            'de exposición que sube cuanto más frío hace y más fuerte sopla el viento.</span></li>'
            '<li><span><b>Si la diferencia es menor que el error del modelo</b> '
            f'(±{n(u["sigma_t"], None)} °C y ±{n(u["sigma_v"], None)} km/h), lo marcamos como <b>empate técnico</b>: '
            'el orden entre esas dos no es concluyente.</span></li></ol></section>')


def umbrales_html() -> str:
    """Tabla corta de umbrales exactos (constantes del dominio) y la aclaración del momento de mayor exposición."""
    u = rt.UMBRALES
    n = rt.num
    filas = [
        ("rojo", 0, f"Helada: temperatura ≤ {n(u['helada'], None)} °C. O sensación térmica ≤ {n(u['sens'], None)} °C "
                    f"con viento ≥ {n(u['viento'], None)} km/h.", "Revisar primero."),
        ("ambar", 1, f"Temperatura ≤ {n(u['frio'], None)} °C o viento ≥ {n(u['viento'], None)} km/h.",
         "Revisar después de las rojas."),
        ("pend", 3, "Faltan horas de pronóstico para evaluar.",
         "Verificar antes que las verdes. Nunca significa «sin riesgo»."),
        ("verde", 2, "Ninguna de las anteriores.", "Revisar al final. No es una garantía."),
    ]
    cuerpo = "".join(
        f'<tr><th>{styles.nivel_html(c, rt.NIVEL_TXT[k][1], rt.NIVEL_TXT[k][0])}</th><td>{esc(cond)}</td>'
        f'<td>{esc(hacer)}</td></tr>' for c, k, cond, hacer in filas)
    return ('<p class="cm-p">Se mira el peor momento de cada comunidad dentro del tramo evaluado.</p>'
            '<div class="cm-tw"><table class="cm-t"><thead><tr><th>Nivel</th><th>Condición</th><th>Qué hacer</th>'
            f'</tr></thead><tbody>{cuerpo}</tbody></table></div>'
            f'<p class="cm-p"><b>{esc(rt.ROTULO_MOMENTO)}:</b> te dice cuándo llegar; no cambia el orden. Por eso una '
            'comunidad en rojo con su momento a las 06:00 va antes que una en ámbar con el suyo a las 05:00.</p>'
            f'<p class="cm-small">Helada a {n(u["helada"], None)} °C o menos es la definición meteorológica habitual; '
            'los demás umbrales son criterios del equipo, no oficiales. Climanchu apoya la decisión: no reemplaza '
            'a SENAMHI ni a la evaluación en campo (EDAN).</p>')


def estacion_html(e: dict) -> str:
    marcas = []
    if e["incierta"]:
        marcas.append(styles.tag_html("Cerca del umbral", "umbral", warn=True))
    if e["empate"]:
        marcas.append(styles.tag_html("Empate técnico con la siguiente", "empate"))
    abrigo = (f'<span class="na">{esc(e["abrigo"])}</span>' if e["abrigo_pend"] else esc(e["abrigo"]))
    return (f'<div class="cm-est"><div class="cm-nodo {e["clase"]}" aria-hidden="true"><span>{e["pos"]}</span></div>'
            f'<div class="cm-est-body"><div class="cm-est-h"><span class="cm-name">{e["pos"]}. {esc(e["nombre"])}</span>'
            f'{styles.nivel_html(e["clase"], e["sym"], e["nivel"], e["desc"])}</div>'
            f'<div class="cm-why">{esc(e["motivo_corto"])}</div>'
            + _razon_html(e)
            + (f'<div class="cm-tags">{"".join(marcas)}</div>' if marcas else "")
            + f'<div class="cm-est-dl">{_momento(e)}'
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
       + _razon_html(e)
       + f'<p class="cm-why">{esc(e["motivo"])}</p>')
    tmin = _fmt(e["tmin"], "°C")
    vmax = _fmt(e["vmax"], "km/h")
    md('<div class="cm-est-dl">'
       + _momento(e)
       + _dato("Temperatura mínima", f'{tmin} · {e["tmin_h"]}' if tmin and e["tmin_h"] else tmin)
       + _dato("Sensación térmica mínima", _fmt(e["sens"], "°C"))
       + _dato("Viento máximo", f'{vmax} · {e["vmax_h"]}' if vmax and e["vmax_h"] else vmax)
       + "</div>")
    if sigma:
        t = f'{sigma.get("t", 0.8):g}'.replace(".", ",")
        w = f'{sigma.get("wkmh", 5):g}'.replace(".", ",")
        extra = " El nivel puede cambiar dentro de ese margen: confirmar en campo." if e["incierta"] else ""
        md(f'<p class="cm-small" style="margin-top:var(--e3)">Margen de error del modelo: ±{t} °C y ±{w} km/h.{extra}</p>')
    if e["cambio"]:
        md(f'<div class="cm-callout"><b class="t">Qué cambia con el modelo de 3 km</b>{esc(e["cambio"])}</div>')
    for av in e["avisos"]:
        md(f'<div class="cm-callout warn">{esc(av)}</div>')

    md('<h3 class="cm-h3">Abrigo y ficha</h3>')
    r = e["req"]
    if e["error"]:
        md(f'<div class="cm-callout err"><b class="t">Dato inválido</b>{esc(e["error"])}. Mientras tanto no se calcula '
           'su abrigo (faltan datos).</div>')
    if r is not None:
        estado = ('<span class="cm-st ok">Ficha completa</span>' if r.estado == "completo" else
                  '<span class="cm-st pend">Faltan datos de la comunidad</span> <span class="cm-small">Falta registrar: '
                  f'{esc(", ".join(r.pendientes) or "corregir el dato inválido")}</span>')
        abrigo = (f'<p class="cm-why" style="margin:var(--e1) 0 var(--e0) 0">Abrigo: <b>{esc(e["abrigo"])}</b></p>'
                  if e["abrigo"] else "")
        items = "".join(f'<li><span>{esc(k)}</span> <b class="{"na" if not v[0].isdigit() else ""}">{esc(v)}</b></li>'
                        for k, v in ui.resumen_comunidad(r))
        md(f"<div>{estado}</div>{abrigo}<ul class='cm-req'>{items}</ul>"
           '<p class="cm-small" style="margin-top:var(--e3)">Requerimiento preliminar de esta comunidad: personas × '
           'cantidad por persona, redondeado hacia arriba. El faltante se calcula solo en total, frente al '
           'inventario: Climanchu no reparte bienes entre comunidades.</p>')
    nombres = ui.nombres_demo()
    if e["nombre"] in nombres and "recursos" in PAGINAS:
        if st.button(f"Editar la ficha de {e['nombre']} en Recursos", icon=styles.ic("editar"), key="dlg_editar"):
            st.session_state[cx.K_COM] = e["nombre"]
            st.session_state[cx.K_TAB] = cx.TAB_FICHAS
            st.switch_page(PAGINAS["recursos"])



def tarjeta_abrigo_html(calc: dict, est: list[dict], ventana_txt: str) -> str:
    """La cifra destacada de la página: cuántas frazadas faltan, y para qué ventana (M3)."""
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
    return (f'<div class="cm-kpis">'
            f'<div class="cm-kpi dest"><span>Abrigo</span><b class="{"na" if na else ""}">{esc(grande)}</b>'
            f'<small>Requeridas: {esc(req)} · netas en almacén: {esc(cierre["neto"])}</small></div>'
            f'<div class="cm-kpi"><span class="cm-def" title="{esc(styles.GLOSARIO["ventana"])}">Tramo evaluado</span>'
            f'<b style="font-family:var(--f-body);font-size:var(--t-xl)">{ventana_txt}</b></div></div>')


def render(d: cx.Datos) -> None:
    titulo("¿En qué orden llevo el abrigo?",
           "De la primera a la última comunidad. La línea indica solo el <b>orden de visita</b>: "
           "no hay datos de vías, distancias ni tiempos.")
    h, largo, sim = cx.ventana(d)
    calc = cx.calculo_recursos()
    est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim), calc, rt.frazadas_por_persona(st.session_state))
    if est:
        md(tarjeta_abrigo_html(calc, est, f"Próximas {largo} horas, desde {esc(tiempo.desde_texto(d.ctx_informe['times'][h], d.fuente == 'demo'))} (hora de Lima)<br>"
                                          f"<span style='font-weight:var(--w-normal);font-size:.98rem;color:var(--faint)'>"
                                          f"{esc(rt.frase_conteo_natural(est))}</span>"))
        with st.container(key="ruta_porque"):
            md(por_que_html())
            with st.expander("Ver los umbrales exactos", expanded=False, icon=styles.ic("umbral")):
                md(umbrales_html())
    with st.expander("Cambiar la ventana evaluada (cambia el orden)", expanded=False, icon=styles.ic("hora")):
        md(f'<p class="cm-small">{esc(styles.GLOSARIO["ventana"])}</p>')
        cx.controles_ventana(d)
    if sim:
        md(styles.sim_html())
    if not est:
        md(styles.vacio_html("Sin ruta: no hay datos de prioridad para esta ventana."))
        return
    cambios = rt.frase_cambios(d.prio, h, largo, cx.serie(sim))
    if cambios:
        md(f'<p class="cm-small" style="margin-top:var(--e4)">Frente al pronóstico global de 27 km: {esc(cambios)}.</p>')

    sigma = d.prio.get("sigma") or {}
    with st.container(key="ruta_linea"):
        with st.container(key="ruta_est_ini"):
            md(_terminal("Salida", "Punto de partida del equipo (no se registra en Climanchu)."))
        for k, e in enumerate(est):
            with st.container(key=f"ruta_est_{k}"):
                md(estacion_html(e))
                if st.button(f"Ver detalle de {e['nombre']}", key=f"ruta_ver_{k}", icon=styles.ic("abrir")):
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
            st.page_link(PAGINAS["informe"], label="Siguiente: descargar el informe", icon=styles.ic("informe"))
