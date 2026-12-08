"""Conectar un agente (/agentes): opcional y de solo lectura. Muestra la URL del conector MCP y los pasos.

No llama al servidor MCP ni muestra secretos.
"""
from __future__ import annotations

import os

import streamlit as st

from .. import agentes as ag
from .. import contexto as cx
from .. import styles
from . import esc, md, titulo


def _cabeceras():
    try:
        return dict(st.context.headers)
    except Exception:  # noqa: BLE001 - p. ej. en pruebas sin petición HTTP
        return {}


def render(d: cx.Datos) -> None:  # noqa: ARG001 - misma firma que las demás páginas
    titulo("¿Quieres preguntarle a un asistente de IA?",
           "<b>Opcional.</b> Conecta Claude u otro asistente compatible con MCP para consultar la prioridad "
           "conversando. Es de <b>solo lectura</b>: no cambia nada ni ve lo que escribes en Recursos.")

    url, origen = ag.url_mcp(_cabeceras(), os.environ)
    md('<p class="cm-aviso" style="margin-top:var(--e3)"><b>Antes de empezar:</b> el servidor de agentes debe estar '
       'desplegado junto a la app (<code>docker compose</code>, ver <code>docs/AGENTES.md</code>). Esta página no '
       'comprueba la conexión.</p>')
    md('<h2 class="cm-h2">1. Copia la dirección del conector</h2>')
    if url:
        st.code(url, language=None, wrap_lines=True)
        md('<p class="cm-small">Pulsa el icono de copiar a la derecha del recuadro (o selecciona el texto y usa '
           'Ctrl+C). '
           + ("La dirección se deduce de cómo abriste esta página." if origen == "peticion"
              else "La dirección viene de la configuración del despliegue (CLIMANCHU_PUBLIC_URL).") + "</p>")
        if ag.es_local(url):
            md('<div class="cm-callout warn"><b class="t">Esta dirección solo sirve en tu equipo</b>Para Claude en la web '
               'necesitas una dirección pública (https://…); localhost solo sirve para pruebas en tu equipo, por '
               'ejemplo con Claude Code.</div>')
    else:
        md('<div class="cm-callout warn"><b class="t">Dirección no disponible</b>La dirección pública del conector se '
           'configura en el despliegue (variable CLIMANCHU_PUBLIC_URL). Termina en <b>/mcp</b>, en el mismo dominio '
           'que esta app.</div>')
    ref = url or "https://<tu-dominio>/mcp"

    md('<h2 class="cm-h2">2. Agrégala a tu asistente</h2>')
    c1, c2 = st.columns(2, gap="large")
    with c1:
        md('<h3 class="cm-h3" style="margin-top:0">Claude (web o escritorio)</h3>'
           '<ol class="cm-p">'
           '<li>Abre <b>Ajustes → Conectores</b>.</li><li>Elige <b>Añadir conector personalizado</b>.</li>'
           '<li>Pega la dirección y confirma.</li>'
           '<li>Se abre un inicio de sesión <b>de este mismo sitio</b>: quien administra Climanchu aprueba el '
           'acceso de solo lectura.</li></ol>')
    with c2:
        md('<h3 class="cm-h3" style="margin-top:0">Claude Code (terminal)</h3>'
           '<p class="cm-p">Ejecuta este comando y luego autentícate con <b>/mcp</b>:</p>')
        st.code(ag.comando_claude_code(ref), language="bash", wrap_lines=True)

    md('<h2 class="cm-h2">3. Pregunta en lenguaje natural</h2><ul class="cm-p">'
       + "".join(f'<li>«{esc(q)}»</li>' for q in ag.EJEMPLOS) + "</ul>"
       '<p class="cm-small">Sus respuestas siguen las mismas reglas que la app: «pendiente» significa verificar, nunca '
       '«sin riesgo», y la decisión final es de la autoridad.</p>')
    with st.expander("Las cinco consultas que puede usar (todas de solo lectura)", icon=styles.ic("lista")):
        md('<ul class="cm-p">' + "".join(f"<li><b>{esc(t)}</b>: {esc(x)}.</li>" for _, t, x in ag.HERRAMIENTAS)
           + "</ul>")

    md('<h2 class="cm-h2">Aplicaciones conectadas</h2><p class="cm-p">En <a href="/oauth/apps" target="_blank" '
       'rel="noopener">/oauth/apps</a> quien administra Climanchu ve qué asistentes tienen acceso, puede revocar uno o '
       'todos y cerrar la sesión.</p>')
