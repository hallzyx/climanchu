"""Página Recursos (/recursos): ¿Alcanza el abrigo?  Widgets nativos de Streamlit.

Toda la lógica de requerimiento y faltantes está en `climanchu.domain.recursos`; la conversión de entradas
y el formato, en `app.recursos_ui` (funciones puras con pruebas). Aquí solo se dibuja.

Para bajar la carga: tres pestañas (cuánto falta · una ficha a la vez · inventario). Lo editado vive en
`st.session_state` y se conserva al cambiar de pestaña o de página (`contexto.persistir_estado`).
"""
from __future__ import annotations

import streamlit as st

from climanchu.domain import recursos as rc

from . import contexto as cx
from . import recursos_ui as ui
from . import ruta as rt
from . import styles
from .paginas import esc, md, titulo


# ----------------------------------------------------------------------------- HTML de tablas
def tabla_requerimiento(filas: list[dict]) -> str:
    cab = "".join(f"<th scope='col'>{esc(ui.ETIQUETAS_CORTAS[b])}</th>" for b in rc.BIENES)
    cuerpo = []
    for f in filas:
        tot = f["nombre"] == "TOTAL"
        cls = "tot" if tot else ("pend" if f["pendiente"] else "")
        celdas = "".join(f'<td class="{"na" if not f[b][0].isdigit() else ""}">{esc(f[b])}</td>' for b in rc.BIENES)
        estado = f'<span class="cm-st {"pend" if f["pendiente"] else "ok"}">{esc(f["estado"])}</span>'
        cuerpo.append(f'<tr class="{cls}"><th scope="row">{esc(f["nombre"])}</th><td>{estado}</td>'
                      f'<td class="{"na" if not f["personas"][0].isdigit() else ""}">{esc(f["personas"])}</td>{celdas}'
                      f'<td class="note">{esc(f["pendientes"])}</td></tr>')
    return (f'<div class="cm-tw" tabindex="0" role="region" aria-label="Requerimiento por comunidad"><table class="cm-t">'
            f'<thead><tr><th scope="col">Comunidad</th><th scope="col">Estado</th><th scope="col">Personas</th>{cab}'
            f'<th scope="col">Datos que faltan</th></tr></thead><tbody>{"".join(cuerpo)}</tbody></table></div>')


def tabla_faltantes(filas: list[dict]) -> str:
    cuerpo = []
    for f in filas:
        nota = "Sin cantidad por persona: ingrésela en la pestaña «Inventario»." if f["sin_calcular"] \
            else f["nota"]
        na = lambda s: "na" if not s[0].isdigit() else ""  # noqa: E731
        cuerpo.append(
            f'<tr class="{"pend" if f["incompleto"] else ""}"><th scope="row">{esc(f["etiqueta"])}</th>'
            f'<td class="{na(f["requerido"])}">{esc(f["requerido"])}</td><td>{esc(f["disponible"])}</td>'
            f'<td>{esc(f["comprometido"])}</td><td>{esc(f["neto"])}</td>'
            f'<td class="falt {na(f["faltante"])}">{esc(f["faltante"])}</td>'
            f'<td style="white-space:nowrap">{ui.barra_html(f["cobertura"])}</td><td class="note">{esc(nota)}</td></tr>')
    return ('<div class="cm-tw" tabindex="0" role="region" aria-label="Faltantes frente al inventario"><table class="cm-t">'
            '<thead><tr><th scope="col">Bien</th><th scope="col">Requerido</th><th scope="col">Disponible</th>'
            f'<th scope="col"><abbr title="{esc(styles.GLOSARIO["comprometido"])}">Comprometido</abbr></th>'
            f'<th scope="col"><abbr title="{esc(styles.GLOSARIO["neto"])}">Neto</abbr></th><th scope="col">Faltante</th>'
            '<th scope="col">Cobertura</th><th scope="col">Observación</th></tr></thead>'
            f'<tbody>{"".join(cuerpo)}</tbody></table></div>')


def kpis_frazadas(calc: dict, est: list[dict] | None = None) -> str:
    """Tres cifras grandes de frazadas (el bien con referencia cargada). Texto, nunca 0 si falta el dato."""
    c = rt.cierre_abrigo(calc)
    if c is None:
        return ('<div class="cm-callout err"><b class="t">Dato inválido en el inventario</b>'
                f'{esc(calc.get("error_inventario") or "")}. Corrija el inventario para calcular los faltantes.</div>')

    def k(lbl, v, sub=""):
        na = "" if v[0].isdigit() else "na"
        return f'<div class="cm-kpi"><span>{esc(lbl)}</span><b class="{na}">{esc(v)}</b>' + \
            (f"<small>{esc(sub)}</small>" if sub else "") + "</div>"
    detalle = rt.frase_requerido(calc, est or []) or ""
    detalle = detalle[len(c["requerido"]):].strip() if detalle.startswith(c["requerido"]) else ""
    falta = k("Frazadas que faltan", c["faltante"], "mínimo conocido" if c["incompleto"] else "")
    return ('<div class="cm-kpis">' + falta.replace('class="cm-kpi"', 'class="cm-kpi dest"', 1)
            + k("Frazadas requeridas", c["requerido"], detalle)
            + k("Netas en almacén", c["neto"], "disponible − comprometido") + "</div>")


# ----------------------------------------------------------------------------- una ficha
def _ficha(i: int, nombre: str, ctx: dict, r: rc.Requerimiento, error: str | None) -> None:
    c = ctx.get(nombre)
    with st.container(key="rec_ficha"):
        cab = f'<h2 class="cm-h2" style="margin:0">{esc(nombre)}</h2>'
        if c:
            clase = rt.CLASE_NIVEL[c["nv"]]
            cab += f'<span class="cm-tag">{c["pos"]}.º en revisar</span>' + styles.nivel_html(clase, c["sym"], c["nivel"], c["desc"])
        md(f'<div class="cm-ficha-h">{cab}</div><span class="cm-kick">Personas y alojamiento</span>')
        a, b, s = st.columns(3)
        a.number_input(ui.ETIQUETAS_CAMPO["afectadas"], key=ui.clave_ficha(i, "afectadas"), value=None, step=1,
                       placeholder=ui.NO_REGISTRADO)
        b.number_input(ui.ETIQUETAS_CAMPO["damnificadas"], key=ui.clave_ficha(i, "damnificadas"), value=None, step=1,
                       placeholder=ui.NO_REGISTRADO)
        s.selectbox(ui.ETIQUETAS_CAMPO["alojamiento"], rc.ALOJAMIENTOS, key=ui.clave_ficha(i, "alojamiento"),
                    format_func=lambda k: rc.ETIQUETAS_ALOJAMIENTO[k])
        md('<span class="cm-kick" style="margin-top:var(--e2)">Necesidades particulares · solo cifras agregadas</span>')
        c1, c2, c3 = st.columns(3)
        for col, campo in zip((c1, c2, c3), ("ninos_pequenos", "adultos_mayores", "movilidad_reducida")):
            col.number_input(ui.ETIQUETAS_CAMPO[campo], key=ui.clave_ficha(i, campo), value=None, step=1,
                             placeholder=ui.NO_REGISTRADO)
        st.checkbox(ui.ETIQUETAS_CAMPO["zona_fria"], key=ui.clave_ficha(i, "zona_fria"),
                    help="Lo marca el evaluador según altitud y clima del lugar; no se deduce del pronóstico.")
        if st.session_state.get(ui.clave_ficha(i, "zona_fria")):
            st.number_input("Frazadas por persona en esta comunidad (opcional)", key=ui.clave_frazada_local(i),
                            value=None, step=0.5, format="%g", placeholder="vacío = usar el valor general",
                            help="La referencia admite hasta 3 por persona en zona fría; el evaluador decide.")

        partes = []
        if error:
            partes.append(f'<div class="cm-callout err"><b class="t">Dato inválido</b>{esc(error)}. Corrija el valor; '
                          'mientras tanto no se calcula su abrigo (faltan datos).</div>')
        if r.estado == "completo":
            partes.append(f'<span class="cm-st ok">Completo</span> <span class="cm-small">{ui.fmt_cantidad(r.personas)} '
                          'personas (afectadas + damnificadas)</span>')
        else:
            pend = ", ".join(r.pendientes) if not error else "corregir el dato inválido"
            partes.append('<span class="cm-st pend">Faltan datos de la comunidad</span> '
                          f'<span class="cm-small">Falta registrar: {esc(pend)}</span>')
        items = "".join(f'<li><span>{esc(k)}</span><b class="{"na" if not v[0].isdigit() else ""}">{esc(v)}</b></li>'
                        for k, v in ui.resumen_comunidad(r))
        partes.append(f'<span class="cm-kick" style="margin-top:var(--e4)">Requerimiento preliminar</span>'
                      f'<ul class="cm-req">{items}</ul>')
        for av in r.avisos:
            partes.append(f'<p class="cm-small cm-nota-ic" style="margin-top:var(--e2)">{styles.icono_html("aviso")}'
                          f'<span>{esc(av)}</span></p>')
        md('<div style="margin-top:var(--e3)">' + "".join(partes) + "</div>")


# ----------------------------------------------------------------------------- página
def _cabecera(estado) -> None:
    """Origen de los datos, «Restablecer» y el aviso obligatorio en una línea; el detalle, en «Más información»."""
    with st.container(key="rec_cab"):
        c1, c2 = st.columns([3, 1.4], vertical_alignment="center", gap="medium")
        with c1:
            md(f'<span class="cm-origen">{esc(ui.etiqueta_origen(estado))}</span>')
        with c2:
            st.button("Restablecer datos de demostración", key=ui.clave("reset"), on_click=ui.restablecer,
                      args=(estado,), use_container_width=True, icon=styles.ic("reiniciar"))
        c3, c4 = st.columns([3, 1.4], vertical_alignment="center", gap="medium")
        with c3:
            md('<p class="cm-aviso"><b>Preliminar y editable.</b> Las necesidades reales las determina el evaluador '
               '(EDAN); las cifras de referencia (INDECI) están pendientes de confirmar. Climanchu no reparte bienes.</p>')
        with c4:
            with st.popover("Más información", icon=styles.ic("info"), use_container_width=True):
                md(f'<p>{esc(ui.AVISO_H4)}</p><p>{esc(ui.AVISO_PRIVACIDAD)}</p>'
                   '<p>Climanchu solo documenta necesidad y faltante: no reparte bienes entre comunidades.</p>'
                   '<p>Un campo vacío es <b>no registrado</b> (faltan datos), nunca cero.</p>')


def render(d: cx.Datos) -> None:
    estado = st.session_state
    nombres = ui.nombres_demo()
    titulo("¿Alcanza el abrigo?",
           "Registra cuántas personas necesitan abrigo y qué hay en el almacén. Un campo vacío es "
           "<b>no registrado</b>, nunca cero.")
    _cabecera(estado)

    calc = cx.calculo_recursos()
    reqs = {r.nombre: r for r in calc["reqs"]}
    h, largo, sim = cx.ventana(d)
    ctx = ui.contexto_h3(d.prio, h, largo, cx.serie(sim))
    orden = ui.orden_fichas(nombres, ctx)

    if estado.get(cx.K_TAB) not in cx.TABS_RECURSOS:
        estado[cx.K_TAB] = cx.TAB_RESUMEN
    t_res, t_fic, t_inv = st.tabs(list(cx.TABS_RECURSOS), key=cx.K_TAB, on_change="rerun")

    if t_res.open:
        with t_res:
            est = rt.estaciones(d.prio, d.lima, h, largo, cx.serie(sim), calc)
            md(kpis_frazadas(calc, est))
            md('<h2 class="cm-h2">Faltantes frente al inventario</h2>')
            if calc["error_inventario"]:
                md(f'<div class="cm-callout err"><b class="t">Dato inválido</b>{esc(calc["error_inventario"])}. '
                   'Corrija el inventario para calcular los faltantes.</div>')
            else:
                md(tabla_faltantes(ui.filas_faltantes(calc["faltantes"])))
            with st.expander("¿Cómo se calcula el faltante?", icon=styles.ic("calcular")):
                md('<p class="cm-small">Faltante = requerido − neto (nunca negativo), redondeado hacia arriba. '
                   '«Mínimo conocido»: a algunas comunidades les faltan datos; no se cuentan como cero y el requerido '
                   'real puede ser mayor.</p>')
            md('<h2 class="cm-h2">Requerimiento preliminar por comunidad</h2>')
            md(tabla_requerimiento(ui.filas_requerimiento(calc["reqs"], calc["faltantes"], calc["errores"])))

    if t_fic.open:
        with t_fic:
            opciones = [nombres[i] for i in orden]
            if estado.get(cx.K_COM) not in opciones:
                estado[cx.K_COM] = opciones[0]

            def etiqueta(nm: str) -> str:
                c = ctx.get(nm)
                return f"{c['pos']}. {c['sym']} {nm}" if c else nm
            st.radio("Comunidad (en orden de revisión; el símbolo es el nivel)", opciones, key=cx.K_COM,
                     horizontal=True, format_func=etiqueta)
            nm = estado[cx.K_COM]
            i = nombres.index(nm)
            _ficha(i, nm, ctx, reqs[nm], calc["errores"].get(nm))

    if t_inv.open:
        with t_inv:
            p, inv = st.columns([1, 1.2], gap="large")
            with p:
                with st.container(key="rec_pp"):
                    md('<h2 class="cm-h2" style="margin-top:0">Cantidad por persona</h2>'
                       '<p class="cm-small">La confirma el evaluador. Solo las frazadas tienen referencia cargada '
                       '(1 por persona; hasta 3 en zona fría). Sin cantidad no se calcula: no se inventan '
                       'cifras.</p>')
                    for b in rc.BIENES:
                        st.number_input(rc.ETIQUETAS[b], key=ui.clave_pp(b), value=None, step=0.5, format="%g",
                                        placeholder=ui.PLACEHOLDER_PP, help=rc.REFERENCIAS[b]["fuente"])
                    if calc["error_pp"]:
                        md(f'<div class="cm-callout err"><b class="t">Dato inválido</b>{esc(calc["error_pp"])}.</div>')
            with inv:
                with st.container(key="rec_inv"):
                    md('<h2 class="cm-h2" style="margin-top:0">Inventario municipal</h2>'
                       '<p class="cm-small"><b>Neto</b> = disponible − comprometido (ya reservado para otro uso): '
                       'lo que queda libre.</p>')
                    for b in rc.BIENES:
                        md(f'<span class="cm-kick" style="margin:var(--e2) 0 0 0">{esc(rc.ETIQUETAS[b])}</span>')
                        c1, c2 = st.columns(2)
                        c1.number_input(f"Disponible · {rc.ETIQUETAS[b]}", key=ui.clave_inv("disponible", b),
                                        value=None, step=1, placeholder=ui.NO_REGISTRADO)
                        c2.number_input(f"Comprometido · {rc.ETIQUETAS[b]}", key=ui.clave_inv("comprometido", b),
                                        value=None, step=1, placeholder=ui.NO_REGISTRADO,
                                        help=styles.GLOSARIO["comprometido"])
                    md('<p class="cm-small" style="margin-top:var(--e3)">Una casilla vacía del inventario se cuenta como 0 '
                       '(lo no registrado no se da por disponible).</p>')
