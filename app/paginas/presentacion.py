"""Presentación (/ppt): visor a pantalla completa de las slides que abren el video del jurado. Solo dibuja; el
contenido (slides y notas del orador) vive en app/presentacion.py.

- `/ppt` abre el visor: la slide (lienzo 16:9) ocupa toda la ventana, con franjas del color de fondo si la pantalla
  no es 16:9. app/app.py no dibuja navegación, cabecera, fuente del pronóstico ni pie (`pantalla_completa()`).
- `/ppt?slide=2` abre la slide 2; al cambiar de slide la dirección se actualiza (sin recargar).
- Atajos (app/styles.py: PPT_VISOR_JS): ← → AvPág RePág espacio, Inicio/Fin, F pantalla completa real del
  navegador (Fullscreen API), N notas del orador, Esc sale. Clic en el tercio izquierdo/derecho retrocede/avanza.
  La barra de controles está oculta siempre: solo Ctrl + . (o Ctrl + ,) la muestra y la vuelve a ocultar; el ratón
  nunca la muestra. En táctil sin teclado: toque largo en la esquina inferior derecha.
- `/ppt?grabar=1`: modo limpio para grabar: sin controles visibles y sin notas (las teclas siguen funcionando).
- `/ppt?notas=1`: «Notas y guion»: las notas de todas las slides y la descarga (.md), con la app alrededor.
"""
from __future__ import annotations

from urllib.parse import urlparse

import streamlit as st
import streamlit.components.v1 as components

from .. import contexto as cx
from .. import ilustraciones as il
from .. import presentacion as pr
from .. import styles
from . import esc, md, titulo


def indice() -> int:
    """Slide actual (1…N) desde `?slide=`; un valor inválido vuelve a la primera."""
    try:
        n = int(st.query_params.get("slide", "1"))
    except (TypeError, ValueError):
        n = 1
    return min(max(n, 1), len(pr.SLIDES))


def grabando() -> bool:
    return st.query_params.get("grabar") == "1"


def ver_notas() -> bool:
    """`?notas=1`: vista «Notas y guion» (con la app alrededor) en lugar del visor a pantalla completa."""
    return st.query_params.get("notas") == "1" and not grabando()


def visor_en_url() -> bool:
    """¿La dirección del navegador es el visor (/ppt sin ?notas=1)? Se mira ANTES de st.navigation para no dibujar
    la navegación de arriba. Si la dirección no se conoce (p. ej., en pruebas), el visor la tapa igual (z-lienzo)."""
    try:
        ruta = urlparse(st.context.url or "").path
    except Exception:  # noqa: BLE001 - sin contexto de navegador
        ruta = ""
    return ruta.rstrip("/").endswith("/ppt") and not ver_notas()


def pantalla_completa(url_path: str) -> bool:
    """¿La página actual es el visor a pantalla completa? Entonces app/app.py no dibuja nada de la app."""
    return url_path == "ppt" and not ver_notas()


def _panel(p: pr.Panel) -> str:
    if p.cifra:
        dib = f'<div class="cm-sl-dib cifra" aria-hidden="true"><b>{esc(p.cifra)}</b></div>'
    else:
        dib = f'<div class="cm-sl-dib">{il.dibujo(p.dibujo)}</div>'
    det = f'<span>{esc(p.detalle)}</span>' if p.detalle else ""
    return f'<figure class="cm-sl-panel">{dib}<figcaption><b>{esc(p.texto)}</b>{det}</figcaption></figure>'


def _conector(txt: str) -> str:
    rotulo = f"<span>{esc(txt)}</span>" if txt else ""
    return (f'<div class="cm-sl-con" aria-hidden="true">{rotulo}'
            '<svg viewBox="0 0 60 24"><path d="M2 12H44" style="stroke:var(--naranja);stroke-width:4"/>'
            '<path d="M42 2L58 12L42 22Z" style="fill:var(--naranja)"/></svg></div>')


def slide_html(i: int, activa: bool = True) -> str:
    """Una slide (sección 16:9). En el visor solo la `activa` se ve; las demás esperan ocultas (cambio instantáneo)."""
    s, n = pr.SLIDES[i - 1], len(pr.SLIDES)
    cab = f'<span class="cm-sl-et">{esc(s.etiqueta)}</span><h2 class="cm-sl-tit">{esc(s.titulo)}</h2>'
    figura = _conector(s.conector).join(_panel(p) for p in s.paneles) if s.conector else \
        "".join(_panel(p) for p in s.paneles)
    cierre = f'<p class="cm-sl-cierre">{esc(s.cierre)}</p>' if s.cierre else ""
    return (f'<section class="cm-slide{" activa" if activa else ""}" data-slide="{i}" aria-roledescription="slide" '
            f'aria-label="Slide {i} de {n}: {esc(s.etiqueta)}"{"" if activa else " aria-hidden=true"}>'
            f'<div class="cm-sl-cab">{cab}</div>'
            f'<div class="cm-sl-fig n{len(s.paneles)}{" con" if s.conector else ""}{" grande" if s.grande else ""}">{figura}</div>{cierre}'
            f'<div class="cm-sl-pie"><span>{esc(s.pie)}</span><b aria-hidden="true">{i} / {n}</b></div>'
            "</section>")


def _nota_html(i: int, activa: bool) -> str:
    s, n = pr.SLIDES[i - 1], len(pr.SLIDES)
    return (f'<div class="cm-ppt-nota{" activa" if activa else ""}" data-slide="{i}">'
            f'<p class="cm-ppt-nota-cab">Notas · slide {i} de {n} · ≈ {s.segundos} s</p>'
            f'<p class="cm-notas">{esc(s.notas)}</p>'
            f'<p class="cm-ppt-pista">{esc(styles.PPT_ATAJO_TEXTO)}.</p></div>')


def _boton(accion: str, icono: str, etiqueta: str, texto: str = "", extra: str = "") -> str:
    vis = f"<span>{esc(texto)}</span>" if texto else ""
    return (f'<button type="button" class="cm-ppt-btn" data-ppt="{accion}" aria-label="{esc(etiqueta)}" '
            f'title="{esc(etiqueta)}"{extra}>{styles.icono_html(icono)}{vis}</button>')


def visor_html(i: int, grabar: bool = False) -> str:
    """El visor completo: lienzo con las N slides, zonas de clic, controles, progreso y cajón de notas."""
    n = len(pr.SLIDES)
    slides = "".join(slide_html(k, k == i) for k in range(1, n + 1))
    zonas = ('<button type="button" class="cm-ppt-zona ant" data-ppt="ant" tabindex="-1" aria-label="Slide anterior">'
             '</button><button type="button" class="cm-ppt-zona sig" data-ppt="sig" tabindex="-1" '
             'aria-label="Slide siguiente"></button>')
    if grabar:                                        # modo grabación: solo la slide; las teclas siguen funcionando
        return (f'<div class="cm-ppt grabando" id="cm-ppt" data-i="{i}" data-n="{n}">'
                f'<div class="cm-ppt-lienzo">{slides}</div>{zonas}</div>')
    puntos = "".join(f'<span class="cm-ppt-punto{" activa" if k == i else ""}" data-slide="{k}"></span>'
                     for k in range(1, n + 1))
    controles = (
        '<nav class="cm-ppt-ctl" aria-label="Controles de la presentación">'
        f'<a class="cm-ppt-btn" href="./" target="_self" title="Salir a Inicio">{styles.icono_html("salir")}'
        '<span>Salir</span></a>'
        '<span class="cm-ppt-sep" aria-hidden="true"></span>'
        + _boton("ant", "anterior", "Anterior (←)", extra=" disabled" if i <= 1 else "")
        + f'<span class="cm-ppt-pos" aria-live="polite"><b class="cm-ppt-cont">{i} / {n}</b>'
          f'<span class="cm-ppt-puntos" aria-hidden="true">{puntos}</span></span>'
        + _boton("sig", "siguiente", "Siguiente (→)", extra=" disabled" if i >= n else "")
        + '<span class="cm-ppt-sep" aria-hidden="true"></span>'
        + _boton("notas", "notas", "Notas del orador (N)", "Notas", ' aria-expanded="false" aria-controls="cm-ppt-notas"')
        + _boton("full", "pantalla", "Pantalla completa (F)", "Pantalla completa", ' aria-pressed="false"')
        + f'<a class="cm-ppt-btn" href="?notas=1" target="_self" title="Ver todas las notas y descargarlas">'
          f'{styles.icono_html("descargar")}<span>Notas y descarga</span></a>'
        '</nav>')
    notas = "".join(_nota_html(k, k == i) for k in range(1, n + 1))
    return (f'<div class="cm-ppt" id="cm-ppt" data-i="{i}" data-n="{n}">'
            f'<div class="cm-ppt-lienzo">{slides}</div>{zonas}'
            f'<aside class="cm-ppt-notas" id="cm-ppt-notas" aria-label="Notas del orador">{notas}'
            f'</aside>'
            f'{controles}</div>')


def _render_notas() -> None:
    """Vista «Notas y guion» (`?notas=1`): lo que antes iba debajo de la slide, para todas, con la descarga."""
    n = len(pr.SLIDES)
    titulo("Notas y guion",
           f"{n} slides para abrir el video (≈ {pr.total_segundos()} s). Las notas se leen tal cual. "
           f'<a href="?slide=1" target="_self">Presentar a pantalla completa</a> (F: pantalla completa, '
           f"N: notas, flechas: cambiar de slide; {esc(styles.PPT_ATAJO_TEXTO)}).")
    st.download_button("Descargar todas las notas (.md)", pr.notas_texto(), file_name="climanchu-notas-orador.md",
                       mime="text/markdown", icon=styles.ic("descargar"), key="ppt_descargar")
    for i, s in enumerate(pr.SLIDES, 1):
        with st.container(key=f"ppt_notas_{i}"):
            md(f'<h2 class="cm-h2" style="margin-top:0">Notas del orador · slide {i} · {esc(s.etiqueta)}</h2>'
               f'<p class="cm-meta">Duración estimada: ≈ {s.segundos} s ({s.palabras} palabras a '
               f'{pr.PALABRAS_POR_MINUTO} por minuto). Se leen tal cual. '
               f'<a href="?slide={i}" target="_self">Presentar desde esta slide</a></p>'
               f'<p class="cm-notas">{esc(s.notas)}</p>'
               + (f'<p class="cm-small">Fuente: <a href="{esc(s.url)}" target="_blank" rel="noopener">'
                  f'{esc(s.url)}</a></p>' if s.url else "")
               + "".join(f'<p class="cm-small">Contexto de la alerta ({esc(pr.AVISO_CONTEXTO)}): '
                         f'<a href="{esc(u)}" target="_blank" rel="noopener">{esc(u)}</a></p>' for u in s.contexto))


def render(d: cx.Datos) -> None:  # noqa: ARG001 - misma firma que las demás páginas
    if ver_notas():
        _render_notas()
        return
    md(visor_html(indice(), grabando()))
    components.html(styles.PPT_VISOR_JS, height=0)
