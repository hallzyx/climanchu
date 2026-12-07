"""Sección "Recursos" (hito 4) con widgets nativos de Streamlit.

Se dibuja dentro de un fragmento (`st.fragment`): editar una ficha o el inventario vuelve a ejecutar SOLO
esta sección; el tablero 3D (iframe) y la predicción no se recalculan ni se recargan.
Toda la lógica de requerimiento y faltantes está en `climanchu.domain.recursos`; la conversión de entradas
y el formato, en `app.recursos_ui` (funciones puras con pruebas).
"""
from __future__ import annotations

import streamlit as st

from climanchu.domain import recursos as rc

from . import recursos_ui as ui


def _html(s: str) -> None:
    st.markdown(s, unsafe_allow_html=True)


def _sem(c: dict | None) -> str:
    if not c:
        return ""
    return (f'<span class="h4-sem n{c["nv"]}" title="{ui.esc(c["nivel"])}: {ui.esc(c["desc"])}">{ui.esc(c["sym"])}</span>'
            f'<span class="h4-semtxt">#{c["pos"]} · {ui.esc(c["nivel"])} · {ui.esc(c["desc"])}</span>')


def _ficha(i: int, nombre: str, ctx: dict, r: rc.Requerimiento, error: str | None) -> None:
    with st.container(border=True, key=ui.clave("card", i)):
        _html(f'<div class="h4-card-h"><span class="h4-name">{ui.esc(nombre)}</span>{_sem(ctx.get(nombre))}</div>')
        a, b = st.columns(2)
        a.number_input(ui.ETIQUETAS_CAMPO["afectadas"], key=ui.clave_ficha(i, "afectadas"), value=None, step=1,
                       placeholder=ui.NO_REGISTRADO)
        b.number_input(ui.ETIQUETAS_CAMPO["damnificadas"], key=ui.clave_ficha(i, "damnificadas"), value=None, step=1,
                       placeholder=ui.NO_REGISTRADO)
        st.selectbox(ui.ETIQUETAS_CAMPO["alojamiento"], rc.ALOJAMIENTOS, key=ui.clave_ficha(i, "alojamiento"),
                     format_func=lambda k: rc.ETIQUETAS_ALOJAMIENTO[k])
        _html('<div class="h4-sub">Necesidades particulares · cifras agregadas</div>')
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

        # resultado del dominio para esta comunidad
        partes = []
        if error:
            partes.append(f'<div class="h4-err"><b>DATO INVÁLIDO</b> {ui.esc(error)}. Corrija el valor; mientras tanto '
                          f'la comunidad queda {ui.PENDIENTE}.</div>')
        if r.estado == "completo":
            partes.append(f'<span class="h4-st ok">COMPLETO</span> <span class="h4-pers">{ui.fmt_cantidad(r.personas)} '
                          'personas (afectadas + damnificadas)</span>')
        else:
            pend = ", ".join(r.pendientes) if not error else "corregir el dato inválido"
            partes.append(f'<span class="h4-st pend">? {ui.PENDIENTE.upper()}</span> '
                          f'<span class="h4-pers">Falta registrar: {ui.esc(pend)}</span>')
        items = "".join(f'<li><span>{ui.esc(k)}</span><b class="{"na" if not v[0].isdigit() else ""}">{ui.esc(v)}</b></li>'
                        for k, v in ui.resumen_comunidad(r))
        partes.append(f'<div class="h4-sub">Requerimiento preliminar</div><ul class="h4-req">{items}</ul>')
        for av in r.avisos:
            partes.append(f'<div class="h4-av">{ui.esc(av)}</div>')
        _html('<div class="h4-res">' + "".join(partes) + "</div>")


def _tabla_requerimiento(filas: list[dict]) -> str:
    cab = "".join(f"<th>{ui.esc(ui.ETIQUETAS_CORTAS[b])}</th>" for b in rc.BIENES)
    cuerpo = []
    for f in filas:
        tot = f["nombre"] == "TOTAL"
        cls = "tot" if tot else ("pend" if f["pendiente"] else "")
        celdas = "".join(f'<td class="{"na" if not f[b][0].isdigit() else ""}">{ui.esc(f[b])}</td>' for b in rc.BIENES)
        estado = f'<span class="h4-st {"pend" if f["pendiente"] else "ok"}">{ui.esc(f["estado"])}</span>'
        cuerpo.append(f'<tr class="{cls}"><th>{ui.esc(f["nombre"])}</th><td>{estado}</td>'
                      f'<td class="{"na" if not f["personas"][0].isdigit() else ""}">{ui.esc(f["personas"])}</td>{celdas}'
                      f'<td class="h4-note">{ui.esc(f["pendientes"])}</td></tr>')
    return (f'<div class="h4-tw"><table class="h4-t"><thead><tr><th>Comunidad</th><th>Estado</th><th>Personas</th>{cab}'
            f'<th>Pendiente de verificación</th></tr></thead><tbody>{"".join(cuerpo)}</tbody></table></div>')


def _tabla_faltantes(filas: list[dict]) -> str:
    cuerpo = []
    for f in filas:
        nota = f["nota"]
        if f["sin_calcular"]:
            nota = "Sin cantidad por persona: ingrésela arriba para calcular."
        na = lambda s: "na" if not s[0].isdigit() else ""  # noqa: E731
        cuerpo.append(
            f'<tr class="{"pend" if f["incompleto"] else ""}"><th>{ui.esc(f["etiqueta"])}</th>'
            f'<td class="{na(f["requerido"])}">{ui.esc(f["requerido"])}</td><td>{ui.esc(f["disponible"])}</td>'
            f'<td>{ui.esc(f["comprometido"])}</td><td>{ui.esc(f["neto"])}</td>'
            f'<td class="h4-falt {na(f["faltante"])}">{ui.esc(f["faltante"])}</td>'
            f'<td class="h4-cob">{ui.barra_html(f["cobertura"])}</td><td class="h4-note">{ui.esc(nota)}</td></tr>')
    return ('<div class="h4-tw"><table class="h4-t"><thead><tr><th>Bien</th><th>Requerido</th><th>Disponible</th>'
            '<th>Comprometido</th><th>Neto</th><th>Faltante</th><th>Cobertura</th><th>Observación</th></tr></thead>'
            f'<tbody>{"".join(cuerpo)}</tbody></table></div>')


@st.fragment
def seccion_recursos(prio: dict | None, horas_lima: list[str] | None) -> None:
    """Dibuja la sección completa. `prio` es el bloque del hito 3 (solo se lee para mostrar contexto)."""
    estado = st.session_state
    ui.completar_estado(estado)
    nombres = ui.nombres_demo()

    with st.container(key="h4"):
        _html('<div id="recursos" class="h4-anchor"></div>')
        h1, h2 = st.columns([6, 2.6], vertical_alignment="center")
        with h1:
            _html('<div class="h4-title"><span class="h4-px">RECURSOS</span> · abrigo, inventario y faltantes '
                  f'<span class="h4-demo">{ui.esc(ui.etiqueta_origen(estado))}</span></div>')
        with h2:
            st.button("Restablecer datos de demostración", key=ui.clave("reset"), on_click=ui.restablecer,
                      args=(estado,), use_container_width=True)
        _html(f'<div class="h4-warn"><b>AVISO</b>{ui.esc(ui.AVISO_H4)}<br><span>{ui.esc(ui.AVISO_PRIVACIDAD)} '
              'Climanchu solo documenta necesidad y faltante: no reparte bienes entre comunidades.</span></div>')

        calc = ui.calcular_todo(estado, nombres)
        reqs = {r.nombre: r for r in calc["reqs"]}

        # --- 1. Fichas (en el orden de revisión del hito 3 para la hora elegida aquí)
        ctx, orden = {}, list(range(len(nombres)))
        t1, t2 = st.columns([3.2, 4], vertical_alignment="bottom")
        with t1:
            _html('<div class="h4-h2"><span class="h4-px">1</span> Fichas por comunidad</div>'
                  '<div class="h4-help">Campo vacío = <b>no registrado</b> (pendiente de verificación, nunca 0). '
                  'Los campos vacíos aparecen rayados.</div>')
        if prio and horas_lima:
            with t2:
                h = st.select_slider("Orden de revisión del hito 3 · ventana de 24 h que empieza en (hora de Lima)",
                                     options=list(range(len(horas_lima))), format_func=lambda k: horas_lima[k],
                                     key=ui.clave("h3hora"),
                                     help="Control propio de esta sección (el tablero tiene el suyo). Solo ordena "
                                          "las fichas y muestra el semáforo de exposición; no asigna bienes.")
            ctx = ui.contexto_h3(prio, h)
            orden = ui.orden_fichas(nombres, ctx)
        for fila in range(0, len(orden), 3):
            cols = st.columns(3)
            for col, i in zip(cols, orden[fila:fila + 3]):
                with col:
                    _ficha(i, nombres[i], ctx, reqs[nombres[i]], calc["errores"].get(nombres[i]))

        # --- 2 y 3. Cantidad por persona e inventario
        p, inv = st.columns([1, 1.25])
        with p:
            with st.container(border=True, key=ui.clave("pp")):
                _html('<div class="h4-h2"><span class="h4-px">2</span> Cantidad por persona</div>'
                      '<div class="h4-help">La confirma el evaluador. Solo las frazadas tienen referencia cargada '
                      '(1 por persona; hasta 3 en zona fría, a decidir). Sin cantidad no se calcula: no se inventan '
                      'cifras.</div>')
                cols = st.columns(2)
                for k, b in enumerate(rc.BIENES):
                    cols[k % 2].number_input(rc.ETIQUETAS[b], key=ui.clave_pp(b), value=None, step=0.5, format="%g",
                                             placeholder=ui.PLACEHOLDER_PP, help=rc.REFERENCIAS[b]["fuente"])
                if calc["error_pp"]:
                    _html(f'<div class="h4-err"><b>DATO INVÁLIDO</b> {ui.esc(calc["error_pp"])}.</div>')
        with inv:
            with st.container(border=True, key=ui.clave("inv")):
                _html('<div class="h4-h2"><span class="h4-px">3</span> Inventario municipal</div>'
                      '<div class="h4-help">Disponible en almacén y ya comprometido (reservado). Neto = disponible − '
                      'comprometido.</div>')
                cab = st.columns([1.3, 1, 1])
                cab[1].markdown('<div class="h4-sub h4-invh">Disponible</div>', unsafe_allow_html=True)
                cab[2].markdown('<div class="h4-sub h4-invh">Comprometido</div>', unsafe_allow_html=True)
                for b in rc.BIENES:
                    c0, c1, c2 = st.columns([1.3, 1, 1], vertical_alignment="center")
                    c0.markdown(f'<div class="h4-bien">{ui.esc(rc.ETIQUETAS[b])}</div>', unsafe_allow_html=True)
                    c1.number_input(f"Disponible · {rc.ETIQUETAS[b]}", key=ui.clave_inv("disponible", b), value=None, step=1,
                                    placeholder=ui.NO_REGISTRADO, label_visibility="collapsed")
                    c2.number_input(f"Comprometido · {rc.ETIQUETAS[b]}", key=ui.clave_inv("comprometido", b), value=None, step=1,
                                    placeholder=ui.NO_REGISTRADO, label_visibility="collapsed")
                _html('<div class="h4-help">Una casilla vacía del inventario se cuenta como 0 (criterio del '
                      'dominio: lo no registrado no se da por disponible).</div>')

        # --- 4. Requerimiento
        _html('<div class="h4-h2"><span class="h4-px">4</span> Requerimiento preliminar de abrigo</div>')
        _html(_tabla_requerimiento(ui.filas_requerimiento(calc["reqs"], calc["faltantes"], calc["errores"])))

        # --- 5. Faltantes
        _html('<div class="h4-h2"><span class="h4-px">5</span> Faltantes frente al inventario</div>')
        if calc["error_inventario"]:
            _html(f'<div class="h4-err"><b>DATO INVÁLIDO</b> {ui.esc(calc["error_inventario"])}. '
                  'Corrija el inventario para calcular los faltantes.</div>')
        else:
            _html(_tabla_faltantes(ui.filas_faltantes(calc["faltantes"])))
        _html('<div class="h4-help">Faltante = requerido − neto (nunca negativo). "Mínimo conocido": hay comunidades '
              'pendientes de verificación; no se cuentan como cero y el requerido real puede ser mayor. Este cuadro documenta la '
              'necesidad para revisarla y confirmarla; no reparte bienes.</div>')
