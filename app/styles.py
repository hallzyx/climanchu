"""Estilo «Aguayo sobre plomo»: libreta de campo en gris plomo rata con naranja de identidad y motivos textiles
andinos (geometría abstracta). TODOS los valores salen de app/tokens.py: aquí solo hay var(--…).

La página /diseno (app/paginas/diseno.py) documenta tokens, iconos, componentes y motivos.
"""
from __future__ import annotations

import html as _h
import json

from . import motivos as mv
from .tokens import (FONTS_URL, ICONOS, MAPA, NIVEL_COLOR, NIVEL_RELLENO, NIVEL_TINTA, TOKENS,  # noqa: F401
                     css_vars, ic)

# Fuentes (Atkinson Hyperlegible Next para leer, Newsreader para titular); respaldo de sistema si no hay red.
FONT_BODY = "Atkinson Hyperlegible Next"
FONT_HEAD = "Newsreader"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         f'<link href="{FONTS_URL}" rel="stylesheet">')


def _shade(hex_color: str, f: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, int(c * f))) for c in (r, g, b)))


def _cube(x: float, y: float, s: float, top: str, side: str | None = None) -> str:
    """Cubo isométrico (solo para el esquema 27 km → 3 km, que imita los cubitos del mapa 3D)."""
    side = side or top
    h = s / 2
    t = f"{x},{y} {x + s},{y + h} {x},{y + s} {x - s},{y + h}"
    left = f"{x - s},{y + h} {x},{y + s} {x},{y + 2 * s} {x - s},{y + s + h}"
    right = f"{x},{y + s} {x + s},{y + h} {x + s},{y + s + h} {x},{y + 2 * s}"
    return (f'<polygon points="{t}" fill="{top}"/>'
            f'<polygon points="{left}" fill="{_shade(side, 0.72)}"/>'
            f'<polygon points="{right}" fill="{_shade(side, 0.5)}"/>')


def logo_svg(size: int = 46) -> str:
    """Logotipo: chakana (rombo escalonado) naranja con la celda de 3 km al centro."""
    return mv.chakana(size)


def logo_data_uri() -> str:
    return mv.chakana_data_uri(64)


def icono_html(clave: str, clase: str = "") -> str:
    """Icono del set único (Material Symbols Rounded) dentro de HTML propio. Decorativo: el texto lo acompaña."""
    return f'<span class="cm-ic{" " + clase if clase else ""}" aria-hidden="true">{ICONOS[clave]}</span>'


CSS = """
<style>
:root{
  %(vars)s
  %(motivos)s
}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:var(--bg) !important}
.stApp{font-family:var(--f-body);color:var(--text)}
.stApp p,.stApp li,.stApp label,.stApp input,.stApp button,.stApp td,.stApp th{font-family:var(--f-body)}
.stApp h1,.stApp h2,.stApp h3{font-family:var(--f-head) !important;letter-spacing:-.005em}
.stApp p,.stApp li{line-height:var(--lh-texto)}
.stApp [data-testid="stMarkdownContainer"]{margin-bottom:0 !important}
.stApp [data-testid="stMarkdownContainer"]>*:last-child{margin-bottom:0}
[data-testid="stDecoration"],footer,[data-testid="stAppDeployButton"],#MainMenu,[data-testid="stMainMenu"]{display:none !important}
.block-container,[data-testid="stMainBlockContainer"]{padding:var(--e6) var(--e5) var(--e6) var(--e5) !important;max-width:var(--contenido) !important;margin:0 auto}
@media (max-width:640px){.block-container,[data-testid="stMainBlockContainer"]{padding:var(--e6) var(--e3) var(--e5) var(--e3) !important}}
.stApp a{color:var(--naranja-t);text-underline-offset:3px}
/* movimiento: sutil y ≤ 200 ms; nada si la persona lo pidió */
.stApp a,.stApp button,.stApp [data-testid="stRadioOption"],.cm-ic{transition:background-color var(--d-rapida) ease,border-color var(--d-rapida) ease,color var(--d-rapida) ease,transform var(--d-media) ease}
@media (prefers-reduced-motion:reduce){.stApp *,.stApp *::before,.stApp *::after{transition:none !important;animation:none !important}}
/* foco visible con teclado: crema sobre todo (también sobre el botón naranja) */
.stApp a:focus-visible,.stApp button:focus-visible,.stApp input:focus-visible,.stApp [role="radio"]:focus-visible,
.stApp [role="tab"]:focus-visible,.stApp [role="slider"]:focus-visible,.stApp label:focus-within,.stApp summary:focus-visible{
  outline:var(--b3) solid var(--papel) !important;outline-offset:var(--b2) !important}
/* objetivos táctiles ≥ 44 px */
.stApp .stButton button,.stApp .stDownloadButton button,.stApp [data-testid="stPageLink"] a,.stApp [data-testid="stPopover"] button,
.stApp [data-baseweb="tab"],.stApp [data-testid="stExpander"] summary{min-height:var(--min-tactil)}
.stApp [data-testid="stRadioOption"]{min-height:var(--min-tactil);align-items:center}
.stApp [data-testid="stNumberInputContainer"],.stApp [data-baseweb="select"]>div{min-height:var(--min-tactil)}
/* iconos: un solo set (Material Symbols Rounded), mismo tamaño y separación en todo */
.cm-ic{font-family:var(--f-icon);font-weight:400;font-style:normal;font-size:var(--i-s);line-height:1;letter-spacing:normal;
  text-transform:none;white-space:nowrap;direction:ltr;display:inline-block;vertical-align:-.2em;-webkit-font-feature-settings:"liga";
  font-feature-settings:"liga";-webkit-font-smoothing:antialiased;user-select:none}
.stApp [data-testid="stIconMaterial"]{font-size:var(--i-s) !important}
.stApp button [data-testid="stIconMaterial"],.stApp [data-testid="stPageLink"] [data-testid="stIconMaterial"],
.stApp summary [data-testid="stIconMaterial"]{margin-right:var(--e0)}
/* navegación superior: el enlace activo lleva el subrayado naranja */
.stApp header [data-testid="stNavLink"] span,.stApp [data-testid="stTopNavLink"] span{font-size:var(--t-m)}
.stApp header a[data-testid="stTopNavLink"],.stApp header [data-testid="stTopNavLink"]{border-radius:var(--r1) !important;min-height:var(--min-tactil)}
.stApp header [aria-current="page"],.stApp header a[data-testid="stTopNavLink"][aria-current]{background:transparent !important;
  box-shadow:inset 0 calc(-1 * var(--b3)) 0 var(--naranja)}
.stApp header [aria-current="page"] span,.stApp header [aria-current="page"] p{color:var(--text) !important;font-weight:var(--w-fuerte)}
.stApp header [aria-current="page"] [data-testid="stIconMaterial"]{color:var(--naranja-t) !important}
.stApp header a:hover{background:var(--s1) !important}
[data-testid="stExpandSidebarButton"]{min-height:var(--min-tactil);padding:0 var(--e2) !important;border:var(--b1) solid var(--line2) !important;border-radius:var(--r2) !important;color:var(--text) !important}
[data-testid="stExpandSidebarButton"]::after{content:"Menú";font-family:var(--f-body);font-size:var(--t-m);font-weight:var(--w-medio);margin-left:var(--e0);color:var(--text)}
[data-testid="stSidebar"]{background:var(--s1) !important;border-right:var(--b1) solid var(--line)}
[data-testid="stSidebar"] [aria-current="page"]{box-shadow:inset var(--b3) 0 0 var(--naranja)}
/* ---------- cabecera: marca · modo, y bajo ella la fuente con la guarda de escalones ---------- */
.st-key-cm_barra{gap:var(--e1) var(--e4) !important}
.st-key-cm_fuente{position:relative;padding:0 0 calc(var(--e3) + var(--m-banda)) 0;margin-top:calc(-1 * var(--e0))}
.st-key-cm_fuente::after{content:"";position:absolute;left:0;right:0;bottom:0;height:var(--m-banda);background:var(--m-guarda) repeat-x left bottom;z-index:var(--z-banda)}
.cm-marca{display:flex;align-items:center;gap:var(--e2)}
.cm-marca svg{flex:0 0 auto}
.cm-marca b{font-family:var(--f-head);font-size:var(--t-h2);font-weight:var(--w-medio);color:var(--text);line-height:1;letter-spacing:-.01em}
.cm-marca small{display:block;font-size:var(--t-s);color:var(--faint);margin-top:var(--e0)}
.cm-fuente{display:flex;flex-wrap:wrap;gap:var(--e0) var(--e4);align-items:baseline;font-size:var(--t-s);color:var(--muted)}
.cm-pill{display:inline;line-height:1.5;color:var(--muted)}
.cm-pill b{font-weight:var(--w-fuerte);color:var(--text)}
.cm-pill.demo b{color:var(--naranja-t)}
.cm-pill.demo::before,.cm-pill.live::before{content:"";display:inline-block;width:var(--e2);height:var(--e2);margin-right:var(--e1);vertical-align:.02em;
  background:var(--naranja);clip-path:polygon(50%% 0,100%% 50%%,50%% 100%%,0 50%%)}
.cm-pill.live::before{background:var(--verde)}
.cm-pill.live b{color:var(--verde)}
.st-key-cm_modo [data-testid^="stBaseButton-segmented_control"]{min-height:var(--min-tactil);padding:0 var(--e3);background:transparent !important;border-color:var(--line2) !important}
.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"]{background:var(--papel) !important;border-color:var(--papel) !important}
.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"] p{color:var(--tinta) !important;font-weight:var(--w-fuerte)}
/* ---------- títulos: una pregunta y una línea ---------- */
.stApp .cm-h1{font-family:var(--f-head);font-size:var(--t-h1);font-weight:var(--w-medio);color:var(--text);line-height:var(--lh-apretada);
  margin:var(--aire-cabecera) 0 var(--e3) 0;padding:0 !important}
.cm-lead{font-size:var(--t-xl);line-height:var(--lh-texto);color:var(--muted);max-width:var(--lectura);margin:0 0 var(--e1) 0}
.cm-lead b{color:var(--text);font-weight:var(--w-fuerte)}
/* título de sección: chakana naranja + serif, y debajo nada: el aire separa */
.stApp .cm-h2{display:flex;align-items:center;gap:var(--e2);font-family:var(--f-head);font-size:var(--t-h2) !important;padding:0 !important;
  font-weight:var(--w-medio);color:var(--text);margin:var(--aire-bloque) 0 var(--e2) 0;line-height:var(--lh-titulo)}
.stApp .cm-h2::before{content:"";flex:0 0 auto;width:14px;height:14px;background:var(--m-chakana) no-repeat center/contain}
.stApp .cm-h3{font-family:var(--f-body);font-size:var(--t-h3) !important;font-weight:var(--w-fuerte);color:var(--text);margin:var(--e4) 0 var(--e0) 0;padding:0 !important}
.cm-kick{display:block;font-size:var(--t-s);font-weight:var(--w-fuerte);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);margin:0 0 var(--e0) 0}
.cm-p{font-size:var(--t-l);line-height:var(--lh-texto);color:var(--muted);max-width:var(--lectura);margin:0 0 var(--e3) 0}
.cm-p b{color:var(--text)}
ol.cm-p,ul.cm-p{padding-left:var(--e4)}ol.cm-p li,ul.cm-p li{margin:0 0 var(--e1) 0}
ul.cm-p li::marker{color:var(--naranja-t)}
.cm-small{font-size:var(--t-s);line-height:1.55;color:var(--faint);max-width:var(--lectura)}
.cm-small b{color:var(--muted)}
.cm-meta{font-size:var(--t-s);line-height:1.5;color:var(--faint)}
.cm-meta b{color:var(--muted);font-weight:var(--w-fuerte)}
/* separador: arranque de guarda naranja + zigzag gris (acento corto, nunca detrás de texto) */
.stApp .cm-sep{border:0 !important;height:var(--m-banda) !important;margin:var(--aire-bloque) 0 0 0;background:var(--m-guarda) no-repeat left center,var(--m-zigzag) repeat-x left center !important;
  background-size:48px var(--m-banda),16px var(--m-sep) !important;opacity:1}
/* ---------- nivel: color + símbolo + texto (nunca solo color) ---------- */
.cm-niv{display:inline-flex;align-items:center;gap:var(--i-gap);font-weight:var(--w-fuerte);font-size:var(--t-m);line-height:var(--lh-titulo);white-space:nowrap}
.cm-niv i{font-style:normal;display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;width:1.6rem;height:1.6rem;border-radius:var(--r1);
  font-family:var(--f-body);font-size:var(--t-s);font-weight:var(--w-fuerte)}
.cm-niv.rojo{color:var(--rojo)}.cm-niv.rojo i{background:var(--rojo-f);color:var(--rojo-i)}
.cm-niv.ambar{color:var(--ambar)}.cm-niv.ambar i{background:var(--ambar-f);color:var(--ambar-i)}
.cm-niv.verde{color:var(--verde)}.cm-niv.verde i{background:var(--verde-f);color:var(--verde-i)}
.cm-niv.pend{color:var(--pend)}
.cm-niv.pend i{background:repeating-linear-gradient(135deg,var(--pend-f) 0 4px,var(--pend-raya) 4px 8px);color:var(--pend-i)}
@media (max-width:640px){.cm-niv{white-space:normal;max-width:100%%}}
.cm-tag{display:inline-flex;align-items:center;gap:var(--e0);font-size:var(--t-s);line-height:1.5;color:var(--muted);text-decoration:underline dotted var(--line2);text-underline-offset:4px}
.cm-tag.warn{color:var(--ambar)}
.cm-tag.warn::before{content:"warning";font-family:var(--f-icon);font-size:var(--i-s);line-height:1;text-decoration:none;display:inline-block;font-feature-settings:"liga"}
.cm-tags{display:flex;flex-direction:column;align-items:flex-start;gap:var(--e0);margin-top:var(--e0)}
/* ---------- las tres primeras: tres columnas con renglones; el número en serif grande ---------- */
.cm-top3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin:var(--aire-grupo) 0;border-top:var(--b1) solid var(--line);border-bottom:var(--b1) solid var(--line)}
.cm-fila{display:flex;flex-direction:column;gap:var(--e2);padding:var(--e4);border-left:var(--b1) solid var(--line);height:100%%;box-sizing:border-box}
.cm-top3>div:first-child .cm-fila{border-left:0;padding-left:0}
@media (max-width:900px){.cm-top3{grid-template-columns:1fr}.cm-fila{border-left:0;padding:var(--e4) 0;border-top:var(--b1) solid var(--line)}
  .cm-top3>div:first-child .cm-fila{border-top:0}}
.cm-rank{display:flex;align-items:baseline;gap:var(--e1);font-family:var(--f-head);font-size:var(--t-m);font-weight:500;color:var(--faint)}
.cm-rank b{font-size:var(--t-num-xl);font-weight:var(--w-medio);color:var(--naranja-t);line-height:1}
.cm-name{font-family:var(--f-head);font-size:var(--t-name);font-weight:var(--w-medio);color:var(--text);line-height:var(--lh-titulo)}
.cm-why{font-size:var(--t-l);line-height:1.55;color:var(--text);max-width:60ch}
/* ---------- avisos: título con icono + una línea; sin borde lateral de color ---------- */
.cm-callout{background:var(--s1);border:var(--b1) solid var(--line);border-radius:var(--r2);padding:var(--e3) var(--e4);
  font-size:var(--t-m);line-height:var(--lh-texto);color:var(--muted);max-width:72ch}
.cm-callout b.t{display:flex;align-items:center;gap:var(--i-gap);font-family:var(--f-body);font-size:var(--t-m);font-weight:var(--w-fuerte);color:var(--text);margin-bottom:var(--e0)}
.cm-callout b.t::before{content:"info";font-family:var(--f-icon);font-weight:400;font-size:var(--i-m);line-height:1;color:var(--faint);font-feature-settings:"liga"}
.cm-callout.warn b.t::before{content:"warning";color:var(--ambar)}
.cm-callout.err b.t::before{content:"error";color:var(--rojo)}
.cm-callout.err{border-color:var(--err-borde)}
.cm-callout ul{margin:var(--e1) 0 0 var(--e4);padding:0}.cm-callout li{margin:var(--e0) 0}
.cm-aviso{font-size:var(--t-m);line-height:var(--lh-texto);color:var(--muted);max-width:var(--lectura);margin:0}
.cm-aviso b{color:var(--text)}
/* rótulo de simulación: crema con borde de zigzag naranja (no usa el ámbar del semáforo) */
.cm-sim{display:inline-flex;align-items:center;gap:var(--i-gap);font-weight:var(--w-fuerte);font-size:var(--t-s);letter-spacing:.04em;color:var(--tinta);
  background:var(--papel);border-radius:var(--r1);padding:var(--e1) var(--e2);box-shadow:inset 0 calc(-1 * var(--b3)) 0 var(--naranja)}
.cm-sim::before{content:"science";font-family:var(--f-icon);font-weight:400;font-size:var(--i-s);line-height:1;letter-spacing:normal;font-feature-settings:"liga"}
/* estado vacío: chakana grande en contorno + una frase */
.cm-vacio{display:flex;align-items:center;gap:var(--e4);padding:var(--e4) 0;color:var(--muted);font-size:var(--t-l)}
.cm-vacio::before{content:"";flex:0 0 auto;width:48px;height:48px;background:var(--m-chakana) no-repeat center/contain;opacity:.85}
/* ---------- cifras: números grandes separados por líneas finas ---------- */
.cm-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:0;margin:var(--aire-grupo) 0;border-top:var(--b1) solid var(--line)}
.cm-kpi{padding:var(--e3) var(--e4) var(--e3) 0}
.cm-kpi+.cm-kpi{padding-left:var(--e4);border-left:var(--b1) solid var(--line)}
@media (max-width:640px){.cm-kpi+.cm-kpi{border-left:0;padding-left:0;border-top:var(--b1) solid var(--line)}}
.cm-kpi span{display:block;font-size:var(--t-s);color:var(--faint)}
.cm-kpi b{display:block;font-family:var(--f-head);font-size:var(--t-num);font-weight:var(--w-medio);color:var(--text);line-height:var(--lh-apretada);margin-top:var(--e0);font-variant-numeric:tabular-nums lining-nums}
.cm-kpi.dest b{font-size:var(--t-num-xl)}
@media (max-width:640px){.cm-kpi.dest b{font-size:var(--t-num)}.cm-kpi b{font-size:var(--t-name)}}
.cm-kpi b.na{font-family:var(--f-body);font-size:var(--t-xl);font-style:italic;color:var(--ambar)}
.cm-kpi ol{margin:var(--e1) 0 0 var(--e4);padding:0;font-weight:var(--w-fuerte);color:var(--text);line-height:1.5}
.cm-kpi ol li{margin-bottom:var(--e0)}
.cm-kpi ol li::marker{color:var(--naranja-t)}
.cm-kpi small{display:block;font-size:var(--t-s);line-height:1.5;color:var(--faint);margin-top:var(--e0);max-width:40ch}
/* ---------- botones: el principal (naranja) es el único llamado a la acción de cada página ---------- */
.stApp [data-testid="stBaseButton-primary"],.stApp .stDownloadButton button[kind="primary"]{
  background:var(--naranja) !important;border-color:var(--naranja) !important;color:var(--tinta) !important;border-radius:var(--r2) !important;padding:0 var(--e4) !important}
.stApp [data-testid="stBaseButton-primary"] p,.stApp .stDownloadButton button[kind="primary"] p,
.stApp [data-testid="stBaseButton-primary"] span{color:var(--tinta) !important;font-weight:var(--w-fuerte);font-size:var(--t-l)}
.stApp [data-testid="stBaseButton-primary"]:hover,.stApp .stDownloadButton button[kind="primary"]:hover{background:var(--naranja-h) !important;border-color:var(--naranja-h) !important}
.stApp [data-testid="stBaseButton-secondary"]{background:transparent !important;border-color:var(--line2) !important;border-radius:var(--r2) !important}
.stApp [data-testid="stBaseButton-secondary"]:hover{background:var(--s2) !important;border-color:var(--naranja-t) !important;color:var(--text) !important}
.stApp [data-testid="stBaseButton-secondary"] p{font-weight:var(--w-medio)}
.stApp [data-testid="stBaseButton-tertiary"] p{text-decoration:underline;text-underline-offset:4px;color:var(--naranja-t)}
.stApp [data-testid="stPageLink"] a{border-radius:var(--r2)}
.st-key-cm_siguiente{margin-top:var(--aire-grupo)}
.st-key-cm_siguiente [data-testid="stPageLink"] a{background:var(--naranja) !important;padding:var(--e1) var(--e4);display:inline-flex}
.st-key-cm_siguiente [data-testid="stPageLink"] a:hover{background:var(--naranja-h) !important}
.st-key-cm_siguiente [data-testid="stPageLink"] a p,.st-key-cm_siguiente [data-testid="stPageLink"] a span{color:var(--tinta) !important;font-weight:var(--w-fuerte);font-size:var(--t-l)}
.stApp [data-testid="stPageLink"] a:hover{background:var(--s1)}
.stApp [data-testid="stPageLink"] [data-testid="stIconMaterial"]{color:var(--naranja-t)}
.st-key-cm_siguiente [data-testid="stPageLink"] [data-testid="stIconMaterial"]{color:var(--tinta) !important}
/* desplegables: sobrios, una línea fina */
.stApp [data-testid="stExpander"]{margin-top:var(--aire-grupo)}
.stApp [data-testid="stExpander"] details{border:0 !important;border-top:var(--b1) solid var(--line) !important;border-bottom:var(--b1) solid var(--line) !important;border-radius:0 !important;background:transparent !important}
.stApp [data-testid="stExpander"] summary p{font-size:var(--t-m);font-weight:var(--w-medio);color:var(--text)}
.stApp [data-testid="stExpander"] summary [data-testid="stIconMaterial"]{color:var(--naranja-t)}
.stApp [data-testid="stPopover"] button{background:transparent !important;border-color:var(--line2) !important}
[data-testid="stPopoverBody"]{background:var(--s1) !important;border:var(--b1) solid var(--line2) !important;max-width:min(560px,92vw);box-shadow:var(--s-pop)}
[data-testid="stPopoverBody"] p,[data-testid="stPopoverBody"] li{font-size:var(--t-m);line-height:var(--lh-texto);color:var(--muted)}
/* pestañas: subrayado naranja */
.stApp [data-baseweb="tab-list"]{gap:var(--e4);border-bottom:var(--b1) solid var(--line)}
.stApp [data-baseweb="tab"] p,.stApp [role="tab"] p{font-size:var(--t-l) !important;font-weight:var(--w-fuerte)}
.stApp [role="tab"]{min-height:var(--min-tactil);padding:0 var(--e0)}
.stApp [data-baseweb="tab-highlight"]{background:var(--naranja) !important;height:var(--b3)}
.stApp [data-baseweb="tab-border"]{display:none}
.stApp [data-baseweb="tab-panel"]{padding-top:var(--aire-grupo)}
/* código */
[data-testid="stCode"] div:has([data-testid="stElementToolbarButton"]),[data-testid="stCode"] button{opacity:1 !important;visibility:visible !important}
.stApp [data-testid="stCode"] pre{background:var(--sunk) !important;border:var(--b1) solid var(--line)}
/* diálogos: superficie elevada con la guarda arriba */
[role="dialog"]{background:var(--m-guarda) repeat-x left top,var(--s1) !important;box-shadow:var(--s-pop)}
/* ---------- mapa 3D: el componente NO cambia; se enmarca como una ventana con franjas de aguayo ---------- */
.st-key-cm_mapa{position:relative;background:var(--sunk);border:var(--b1) solid var(--line2);border-radius:var(--r3);padding:calc(var(--e3) + var(--m-franja)) var(--e3) var(--e1) var(--e3);
  gap:var(--aire-linea) !important;margin-top:var(--aire-grupo);overflow:hidden}
.st-key-cm_mapa::before,.cm-franja{content:"";position:absolute;left:0;right:0;top:0;height:var(--m-franja);
  background:linear-gradient(180deg,var(--naranja) 0 3px,var(--sunk) 3px 4px,var(--papel) 4px 5px,var(--sunk) 5px 6px,var(--naranja-o) 6px 8px)}
.cm-franja{position:static;display:block;width:100%%}
@media (max-width:640px){.st-key-cm_mapa{padding:calc(var(--e1) + var(--m-franja)) var(--e1) var(--e1) var(--e1);margin-left:calc(-1 * var(--e0));margin-right:calc(-1 * var(--e0))}}
.cm-ventana{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:var(--e0) var(--e4);padding:0 var(--e0)}
.cm-ventana h2{font-family:var(--f-head);font-size:var(--t-name);font-weight:var(--w-medio);color:var(--text);margin:0;padding:0 !important}
.cm-ventana p{margin:0;font-size:var(--t-s);color:var(--faint)}
iframe[title="st.iframe"],[data-testid="stIFrame"],.stIFrame iframe,[data-testid="stCustomComponentV1"]{height:var(--mapa-alto) !important;border:0;border-radius:var(--r1)}
@media (max-width:640px){iframe[title="st.iframe"],[data-testid="stIFrame"],.stIFrame iframe,[data-testid="stCustomComponentV1"]{height:var(--mapa-alto-movil) !important}}
/* ---------- Inicio: pregunta → mapa → franja con las 3 primeras → botón. Mismos espacios que el resto: se acepta scroll ---------- */
.cm-top3.cm-franja3{margin:var(--aire-bloque) 0 0 0}
.st-key-ini_cta{margin-top:var(--aire-grupo)}
.cm-franja3 .cm-fila{gap:var(--aire-linea);padding:var(--aire-fila) var(--aire-columna)}
.cm-franja3>div:first-child .cm-fila{padding-left:0}
.cm-franja3 .cm-cab{display:flex;flex-wrap:wrap;align-items:baseline;gap:var(--e1) var(--e2)}
.cm-franja3 .cm-rank b{font-size:var(--t-num)}
.cm-franja3 .cm-mk{display:flex;gap:var(--e2);margin-left:auto}
.cm-franja3 .cm-why{font-size:var(--t-m);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
@media (max-width:900px){.cm-franja3 .cm-fila{padding:var(--aire-fila) 0}}
.stElementContainer:has(> iframe.stIFrame){height:auto !important;flex:0 0 auto !important}
.stElementContainer:has(iframe[srcdoc*="cm-cierra-menu"]){display:none !important}
/* ---------- ruta: rombos (estaciones) unidos por una línea que solo indica ORDEN ---------- */
.st-key-ruta_linea{gap:0 !important;margin-top:var(--aire-grupo)}
/* «¿Por qué este orden?» (Ruta): bloque propio con aire de bloque; la razón de cada estación, en su propia línea */
.st-key-ruta_porque{margin:var(--aire-bloque) 0 var(--aire-grupo) 0}
.cm-porque .cm-pasos{margin-top:var(--aire-linea)}
.cm-razon{font-size:var(--t-m);line-height:1.55;color:var(--muted);max-width:60ch;margin:var(--aire-linea) 0}
.cm-razon b{color:var(--text);font-weight:var(--w-fuerte)}
[class*="st-key-ruta_est_"]{position:relative;padding:0 0 var(--e5) 0}
[class*="st-key-ruta_est_"]::before{content:"";position:absolute;left:24px;top:0;bottom:0;width:var(--b4);background:var(--line2)}
.st-key-ruta_est_ini::before{top:24px}
.st-key-ruta_est_fin::before{bottom:auto;height:24px}
.st-key-ruta_est_fin{padding-bottom:0}
.cm-est{display:flex;gap:var(--e4);align-items:flex-start}
.cm-nodo{flex:0 0 52px;display:flex;justify-content:center;position:relative;z-index:var(--z-nodo)}
.cm-nodo span{display:inline-flex;align-items:center;justify-content:center;width:52px;height:52px;
  clip-path:polygon(50%% 0,100%% 50%%,50%% 100%%,0 50%%);font-family:var(--f-head);font-weight:var(--w-medio);font-size:var(--t-xl)}
.cm-nodo.rojo span{background:var(--rojo-f);color:var(--rojo-i)}.cm-nodo.ambar span{background:var(--ambar-f);color:var(--ambar-i)}
.cm-nodo.verde span{background:var(--verde-f);color:var(--verde-i)}
.cm-nodo.pend span{background:repeating-linear-gradient(135deg,var(--pend-f) 0 5px,var(--pend-raya) 5px 10px);color:var(--pend-i)}
.cm-nodo.term span{width:30px;height:30px;margin:11px;background:var(--naranja)}
.cm-est-body{flex:1;min-width:0;padding-top:var(--e1)}
.cm-est-body.term{padding-top:var(--e2)}
.cm-est-h{display:flex;flex-wrap:wrap;align-items:center;gap:var(--e1) var(--e3);margin-bottom:var(--e1)}
.cm-est-dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:var(--e2) var(--e4);margin-top:var(--e3);max-width:760px}
.cm-est-dl div{font-size:var(--t-m);line-height:1.5;color:var(--text)}
.cm-est-dl b{display:block;color:var(--faint);font-weight:var(--w-normal);font-size:var(--t-s);margin-bottom:2px}
.cm-est-dl .na{color:var(--ambar);font-style:italic}
.cm-est .cm-tags{margin-top:var(--e1)}
[class*="st-key-ruta_est_"] .stButton{padding-left:76px;margin-top:var(--e1)}
@media (max-width:640px){
  [class*="st-key-ruta_est_"]::before{left:19px}
  .cm-nodo{flex-basis:42px}.cm-nodo span{width:42px;height:42px;font-size:var(--t-m)}
  .cm-nodo.term span{width:24px;height:24px;margin:9px}
  .cm-est{gap:var(--e2)}[class*="st-key-ruta_est_"] .stButton{padding-left:54px}
}
/* ---------- recursos ---------- */
.st-key-rec_cab{gap:var(--e3) !important;margin:var(--aire-grupo) 0;padding-bottom:var(--aire-grupo);border-bottom:var(--b1) solid var(--line)}
.cm-origen{display:inline-flex;align-items:center;gap:var(--e1);font-size:var(--t-s);font-weight:var(--w-fuerte);letter-spacing:.04em;color:var(--naranja-t)}
.cm-origen::before{content:"";width:var(--e2);height:var(--e2);background:var(--naranja);clip-path:polygon(50%% 0,100%% 50%%,50%% 100%%,0 50%%)}
.cm-ficha-h{display:flex;flex-wrap:wrap;align-items:center;gap:var(--e1) var(--e4);margin-bottom:var(--e3)}
ul.cm-req{list-style:none !important;margin:var(--e1) 0 0 0 !important;padding:0 !important;max-width:640px;border-top:var(--b1) solid var(--line)}
ul.cm-req li{margin:0 !important;display:flex;justify-content:space-between;gap:var(--e3);padding:var(--e1) 0;border-bottom:var(--b1) solid var(--line);font-size:var(--t-m);color:var(--muted)}
.cm-req b{color:var(--text);font-variant-numeric:tabular-nums}
.cm-req b.na,.cm-t td.na{color:var(--ambar);font-weight:var(--w-normal);font-style:italic}
.cm-st{display:inline-flex;align-items:center;gap:var(--i-gap);font-weight:var(--w-fuerte);font-size:var(--t-m);white-space:nowrap}
.cm-st::before{font-family:var(--f-icon);font-weight:400;font-size:var(--i-s);line-height:1;font-feature-settings:"liga"}
.cm-st.ok{color:var(--verde)}.cm-st.ok::before{content:"check_circle"}
.cm-st.pend{color:var(--ambar)}.cm-st.pend::before{content:"warning"}
.cm-nota-ic{display:flex;gap:var(--i-gap);align-items:flex-start}
.cm-nota-ic .cm-ic{color:var(--ambar);margin-top:.1em}
.st-key-rec_ficha{border-top:var(--b1) solid var(--line);padding-top:var(--aire-grupo);margin-top:var(--aire-grupo);gap:var(--e3) !important}
.st-key-rec_pp,.st-key-rec_inv{gap:var(--e3) !important}
.stApp input:placeholder-shown{background:repeating-linear-gradient(135deg,var(--na-trama1) 0 6px,var(--na-trama2) 6px 12px) !important}
.stApp input::placeholder{color:var(--na-texto) !important;opacity:1 !important;font-style:italic}
.st-key-rec_ficha [data-testid="stNumberInputStepDown"],.st-key-rec_ficha [data-testid="stNumberInputStepUp"],
.st-key-rec_pp [data-testid="stNumberInputStepDown"],.st-key-rec_pp [data-testid="stNumberInputStepUp"]{display:none !important}
.st-key-rec_com div[role="radiogroup"]{gap:var(--e1) !important;flex-wrap:wrap}
.st-key-rec_com [data-testid="stRadioOption"]{margin:0 !important;padding:var(--e1) var(--e3) !important;border-radius:var(--r2);border:var(--b1) solid var(--line2);background:transparent}
.st-key-rec_com [data-testid="stRadioOption"]:hover{border-color:var(--naranja-t)}
.st-key-rec_com [data-testid="stRadioOption"]:has(input:checked){background:var(--papel);border-color:var(--papel);box-shadow:inset 0 calc(-1 * var(--b3)) 0 var(--naranja)}
.st-key-rec_com [data-testid="stRadioOption"]:has(input:checked) p{color:var(--tinta) !important;font-weight:var(--w-fuerte)}
/* tablas: renglones finos, sin caja */
.cm-tw{overflow-x:auto;margin:var(--aire-grupo) 0}
.cm-t{width:100%%;border-collapse:collapse;font-size:var(--t-m);font-variant-numeric:tabular-nums}
.cm-t td.na{white-space:nowrap}
.stApp .cm-t,.stApp .cm-t th,.stApp .cm-t td,.stApp .cm-t tr{border:0 !important;background:transparent}
.stApp .cm-t th,.stApp .cm-t td{padding:var(--e2) var(--e3) var(--e2) 0;border-bottom:var(--b1) solid var(--line) !important;text-align:left;vertical-align:top;color:var(--text)}
.stApp .cm-t thead th{font-family:var(--f-body);font-size:var(--t-s);font-weight:var(--w-fuerte);color:var(--faint);border-bottom:var(--b2) solid var(--line2) !important;white-space:nowrap}
.cm-t tbody th{color:var(--text);white-space:nowrap;font-weight:var(--w-fuerte)}
.stApp .cm-t tr.tot th,.stApp .cm-t tr.tot td{border-top:var(--b2) solid var(--line2) !important;font-weight:var(--w-fuerte)}
.cm-t td.falt{font-weight:var(--w-fuerte);color:var(--rojo)}
.cm-t td.falt.na{color:var(--ambar)}
.cm-t .note{font-size:var(--t-s);color:var(--faint);min-width:160px;white-space:normal;max-width:36ch}
.cm-t td,.cm-t th{overflow-wrap:anywhere}
abbr[title],[title].cm-def{text-decoration:underline dotted;text-underline-offset:3px;cursor:help}
.h4-bar{display:inline-flex;gap:var(--b2);vertical-align:middle;padding:var(--b2);background:var(--sunk);border-radius:var(--r0)}
.h4-bar i{display:block;width:8px;height:14px;border-radius:1px}
.h4-bar i.off{background:var(--barra-off)}
.h4-bar i.on.ok{background:var(--barra-ok)}.h4-bar i.on.mid{background:var(--barra-mid)}.h4-bar i.on.low{background:var(--barra-low)}
.h4-pct{margin-left:var(--e1);color:var(--text)}
.h4-bar-na{color:var(--ambar);font-style:italic}
/* ---------- ayuda ---------- */
.cm-explica{display:flex;flex-wrap:wrap;gap:var(--e4);align-items:center;margin-top:var(--e3)}
.cm-explica svg{max-width:100%%;height:auto}
.cm-ley{display:flex;flex-direction:column;border-top:var(--b1) solid var(--line);max-width:760px}
.cm-ley>div{display:grid;grid-template-columns:minmax(180px,220px) 1fr;gap:var(--e1) var(--e4);padding:var(--e3) 0;border-bottom:var(--b1) solid var(--line);
  font-size:var(--t-m);line-height:1.55;color:var(--muted)}
@media (max-width:640px){.cm-ley>div{grid-template-columns:1fr}}
.cm-ley>div b{color:var(--text)}
.cm-pasos{list-style:none;margin:var(--e3) 0 0 0;padding:0;max-width:760px;counter-reset:p;border-top:var(--b1) solid var(--line)}
.cm-pasos li{counter-increment:p;display:grid;grid-template-columns:3rem 1fr;padding:var(--e3) 0;border-bottom:var(--b1) solid var(--line);
  font-size:var(--t-l);line-height:1.55;color:var(--muted);margin:0}
.cm-pasos li::before{content:counter(p);font-family:var(--f-head);font-size:var(--t-h2);font-weight:var(--w-medio);color:var(--naranja-t);line-height:1.1}
.cm-pasos li b{color:var(--text)}
/* ---------- sistema de diseño (/diseno) ---------- */
.cm-ds-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:var(--e3);margin:var(--aire-grupo) 0}
.cm-ds-sw{display:flex;flex-direction:column;gap:var(--e0);font-size:var(--t-s);color:var(--muted)}
.cm-ds-sw i{display:block;height:56px;border-radius:var(--r2);border:var(--b1) solid var(--line)}
.cm-ds-sw b{color:var(--text);font-weight:var(--w-fuerte)}
.cm-ds-sw code,.cm-ds-row code{font-size:var(--t-s)}
.cm-ds-row{display:grid;grid-template-columns:minmax(120px,180px) 1fr;gap:var(--e1) var(--e4);align-items:center;padding:var(--e2) 0;border-bottom:var(--b1) solid var(--line);color:var(--muted);font-size:var(--t-m)}
.cm-ds-row:first-child{border-top:var(--b1) solid var(--line)}
@media (max-width:640px){.cm-ds-row{grid-template-columns:1fr}}
.cm-ds-bar{display:block;height:var(--e3);background:var(--naranja);border-radius:var(--r0)}
.cm-ds-ic{display:flex;flex-direction:column;align-items:flex-start;gap:var(--e1);padding:var(--e2) 0;border-top:var(--b1) solid var(--line);font-size:var(--t-s);color:var(--muted)}
.cm-ds-ic .cm-ic{font-size:var(--i-l);color:var(--text)}
.cm-ds-mot{display:block;height:48px;border-radius:var(--r1);background-color:var(--sunk)}
.cm-ds-mot.guarda{background:var(--sunk) var(--m-guarda) repeat-x left center}
.cm-ds-mot.zigzag{background:var(--sunk) var(--m-zigzag) repeat-x left center}
.cm-ds-mot.franja{position:relative;overflow:hidden}.cm-ds-mot.franja .cm-franja{height:var(--m-franja)}
.cm-ds-mot.chakana{background:var(--sunk) var(--m-chakana) no-repeat center/36px}
.cm-ds-mot.rombo{display:flex;align-items:center;justify-content:center}
.cm-ds-mot.rombo span{display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;clip-path:polygon(50%% 0,100%% 50%%,50%% 100%%,0 50%%);
  background:var(--rojo-f);color:var(--rojo-i);font-family:var(--f-head);font-weight:var(--w-medio)}
/* ---------- pie: zigzag fino arriba ---------- */
.cm-footer{margin-top:var(--aire-pie);padding-top:calc(var(--e3) + var(--m-sep));font-size:var(--t-s);line-height:1.55;color:var(--faint);max-width:80ch;
  background:var(--m-zigzag) repeat-x left top}
.cm-footer b{color:var(--muted);margin-right:var(--e1)}
[data-testid="stAlert"] p{font-size:var(--t-m)}
.stApp :not(pre)>code{color:var(--text) !important;background:var(--s2) !important;font-size:.9em;padding:2px var(--e0);border-radius:var(--r0);white-space:nowrap}
.cm-ds-row code{white-space:normal !important}
/* ---------- presentación (/ppt): visor a pantalla completa. El lienzo 16:9 llena la ventana (franjas del color de
   fondo si no es 16:9) y todo lo de dentro escala con su ancho (cqw). Va por encima de todo (cabecera de
   Streamlit incluida); app/app.py ya no dibuja barra, fuente ni pie, y oculta la navegación. ---------- */
.cm-ppt{position:fixed;inset:0;z-index:var(--z-lienzo);background:var(--bg);overflow:auto;display:grid;place-items:center;
  cursor:none}
.cm-ppt.con-controles,.cm-ppt.con-notas{cursor:auto}
.cm-ppt-lienzo{container-type:inline-size;width:min(100vw,calc(100vh * 16 / 9));width:min(100vw,calc(100dvh * 16 / 9))}
.cm-ppt .cm-slide{display:none;width:100%%;border:0;border-radius:0;background:var(--bg)}
.cm-ppt .cm-slide.activa{display:flex}
.cm-slide{position:relative;box-sizing:border-box;aspect-ratio:var(--sl-proporcion);display:flex;flex-direction:column;gap:max(var(--aire-grupo),var(--sl-hueco));
  background:var(--s1);border:var(--b1) solid var(--line);border-radius:var(--r3);
  padding:calc(max(var(--e4),var(--sl-margen)) + var(--m-banda) + var(--e3)) max(var(--e4),var(--sl-margen)) max(var(--e4),calc(var(--sl-margen) * .7))}
.cm-slide::before{content:"";position:absolute;left:max(var(--e4),var(--sl-margen));right:max(var(--e4),var(--sl-margen));top:max(var(--e3),calc(var(--sl-margen) / 2));
  height:var(--m-banda);background:var(--m-guarda) repeat-x left center}
.cm-sl-cab{display:flex;flex-direction:column;gap:max(var(--e2),calc(var(--sl-hueco) / 2))}
.cm-sl-et{display:flex;align-items:center;gap:var(--e2);font-size:max(var(--t-s),var(--sl-etiqueta));font-weight:var(--w-fuerte);letter-spacing:.06em;
  text-transform:uppercase;color:var(--naranja-t);line-height:var(--lh-titulo)}
.cm-sl-et::before{content:"";flex:0 0 auto;width:.8em;height:.8em;background:var(--m-chakana) no-repeat center/contain}
.stApp .cm-sl-tit{font-family:var(--f-head);font-size:max(var(--t-h2),var(--sl-titulo)) !important;font-weight:var(--w-medio);line-height:var(--lh-apretada);
  color:var(--text);margin:0;padding:0 !important;letter-spacing:-.01em}
/* ilustración: 1 a 3 dibujos de cuadritos con su leyenda; en un teléfono se apilan y cada uno toma el ancho */
.cm-sl-fig{flex:1;display:flex;align-items:center;justify-content:center;gap:max(var(--aire-columna),calc(var(--sl-hueco) * 1.4))}
.cm-sl-panel{flex:1 1 0;min-width:0;margin:0;display:flex;flex-direction:column;align-items:center;gap:max(var(--e3),calc(var(--sl-hueco) / 2))}
.cm-sl-dib{width:100%%;display:flex;justify-content:center;align-items:center}
.cm-sl-dib svg{display:block;width:100%%;height:auto;max-height:max(var(--e6),var(--sl-dibujo))}
.cm-sl-fig.grande .cm-sl-dib svg{max-height:max(var(--e6),var(--sl-dibujo-g))}
.cm-sl-dib.cifra b{font-family:var(--f-head);font-size:max(var(--t-num-xl),var(--sl-cifra));font-weight:var(--w-medio);line-height:var(--lh-apretada);
  color:var(--naranja-t);font-variant-numeric:lining-nums;white-space:nowrap}
.cm-sl-panel figcaption{display:flex;flex-direction:column;gap:var(--e1);text-align:center;max-width:100%%}
.cm-sl-panel figcaption b{font-size:max(var(--t-l),var(--sl-leyenda));font-weight:var(--w-fuerte);line-height:var(--lh-titulo);color:var(--text)}
.cm-sl-panel figcaption span{font-size:max(var(--t-m),var(--sl-etiqueta));line-height:var(--lh-titulo);color:var(--muted)}
.cm-sl-fig.n2 .cm-sl-panel figcaption{max-width:max(42ch,var(--sl-leyenda-ancho))}
.cm-sl-con{flex:0 0 auto;display:flex;flex-direction:column;align-items:center;gap:var(--e1);color:var(--naranja-t);
  font-size:max(var(--t-m),var(--sl-etiqueta));font-weight:var(--w-fuerte);white-space:nowrap}
.cm-sl-con svg{width:max(var(--e6),calc(var(--sl-hueco) * 2.6));height:auto}
@media (max-width:640px){.cm-sl-fig{flex-direction:column;align-items:stretch}.cm-sl-con svg{transform:rotate(90deg)}
  .cm-sl-dib svg{max-height:none;max-width:calc(var(--e6) * 4)}}
.stApp p.cm-sl-cierre{font-size:max(var(--t-m),var(--sl-etiqueta)) !important;line-height:var(--lh-titulo);color:var(--muted);margin:0;text-align:center;
  max-width:62ch;align-self:center}
@keyframes cm-sl-entra{from{opacity:0;transform:translateY(var(--e1))}to{opacity:1;transform:none}}
.cm-slide>*{animation:cm-sl-entra var(--d-media) ease-out both}
@media (prefers-reduced-motion:reduce){.cm-slide>*{animation:none}}
.cm-sl-pie{display:flex;justify-content:space-between;align-items:flex-end;gap:var(--e4);padding-top:calc(var(--e3) + var(--m-sep));
  background:var(--m-zigzag) repeat-x left top;font-size:max(var(--t-s),var(--sl-pie));line-height:var(--lh-titulo);color:var(--faint)}
.cm-sl-pie b{font-family:var(--f-head);font-weight:var(--w-medio);color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}
/* zonas de clic: tercio izquierdo retrocede, tercio derecho avanza (invisibles) */
.cm-ppt-zona{position:fixed;top:0;bottom:0;width:30vw;z-index:var(--z-nodo);background:transparent;border:0;padding:0;
  margin:0;cursor:inherit;-webkit-tap-highlight-color:transparent}
.cm-ppt-zona.ant{left:0}.cm-ppt-zona.sig{right:0}
.cm-ppt-zona:focus{outline:none}
/* controles: ocultos SIEMPRE; solo Ctrl + . (o Ctrl + ,) los muestra y los vuelve a ocultar (PPT_VISOR_JS). El ratón
   nunca los muestra. Ocultos no dejan nada: ni sombra, ni foco, ni clics. Nunca en modo grabación. */
.cm-ppt-ctl{position:fixed;left:50%%;bottom:var(--e4);transform:translate(-50%%,var(--e1));z-index:var(--z-banda);
  display:flex;align-items:center;gap:var(--e1);padding:var(--e1) var(--e2);max-width:calc(100vw - 2 * var(--e3));
  background:color-mix(in srgb,var(--s1) 94%%,transparent);border:var(--b1) solid var(--line);border-radius:var(--full);
  box-shadow:var(--s-pop);opacity:0;visibility:hidden;pointer-events:none;
  transition:opacity var(--d-media) ease,transform var(--d-media) ease,visibility 0s linear var(--d-media)}
.cm-ppt.con-controles .cm-ppt-ctl{opacity:1;visibility:visible;pointer-events:auto;transform:translate(-50%%,0);transition-delay:0s}
.cm-ppt.grabando .cm-ppt-ctl{display:none}
.stApp .cm-ppt-btn{display:inline-flex;align-items:center;gap:var(--i-gap);min-height:var(--min-tactil);min-width:var(--min-tactil);
  justify-content:center;padding:0 var(--e2);border:0;border-radius:var(--full);background:transparent;color:var(--text) !important;
  font:inherit;font-size:var(--t-m);font-weight:var(--w-medio);text-decoration:none !important;white-space:nowrap;cursor:pointer}
.stApp .cm-ppt-btn:hover{background:var(--s2)}
.stApp .cm-ppt-btn:focus-visible{outline:var(--b2) solid var(--naranja-t);outline-offset:var(--b2)}
.stApp .cm-ppt-btn[disabled]{opacity:.4;cursor:default;background:transparent}
.cm-ppt-btn[aria-pressed="true"],.cm-ppt-btn[aria-expanded="true"]{color:var(--naranja-t) !important}
.cm-ppt-btn .cm-ic{font-size:var(--i-m)}
.cm-ppt-sep{width:var(--b1);align-self:stretch;margin:var(--e1) var(--e0);background:var(--line)}
.cm-ppt-pos{display:inline-flex;flex-direction:column;align-items:center;gap:var(--e0);padding:0 var(--e2)}
.cm-ppt-cont{font-family:var(--f-head);font-size:var(--t-l);font-weight:var(--w-medio);color:var(--text);font-variant-numeric:tabular-nums;white-space:nowrap}
.cm-ppt-puntos{display:flex;gap:var(--e0)}
.cm-ppt-punto{width:var(--e1);height:var(--b3);border-radius:var(--full);background:var(--line)}
.cm-ppt-punto.activa{background:var(--naranja)}
/* cajón de notas del orador (N): opaco (que no se transparente la slide al leer), abajo, con el texto íntegro de la slide actual */
.cm-ppt-notas{position:fixed;left:0;right:0;bottom:0;z-index:var(--z-banda);max-height:42vh;overflow:auto;box-sizing:border-box;
  padding:var(--aire-grupo) var(--e5) calc(var(--min-tactil) + var(--e4) + var(--aire-grupo) + var(--e3));
  background:var(--s1);border-top:var(--b1) solid var(--line);
  transform:translateY(100%%);visibility:hidden;
  transition:transform var(--d-media) ease,visibility 0s linear var(--d-media)}
.cm-ppt.con-notas .cm-ppt-notas{transform:none;visibility:visible;transition-delay:0s}
.cm-ppt-nota{display:none;max-width:var(--lectura);margin:0 auto}
.cm-ppt-nota.activa{display:block}
.stApp p.cm-ppt-nota-cab{font-size:var(--t-s) !important;font-weight:var(--w-fuerte);letter-spacing:.06em;text-transform:uppercase;
  color:var(--naranja-t);margin:0 0 var(--e2) 0}
.cm-ppt-nota .cm-notas{margin:0}
.stApp p.cm-ppt-pista{font-size:var(--t-s) !important;color:var(--faint);margin:var(--e3) 0 0 0}
.stApp p.cm-notas{font-size:var(--sl-notas) !important;line-height:var(--lh-texto);color:var(--text);max-width:var(--lectura);margin:0 0 var(--e3) 0}
.st-key-ppt_descargar{margin-top:var(--aire-grupo)}
[class*="st-key-ppt_notas_"]{margin-top:var(--aire-bloque);padding-top:var(--aire-grupo);border-top:var(--b1) solid var(--line);gap:var(--aire-grupo) !important}
/* teléfono en vertical: la slide crece en alto (scroll) y los controles quedan siempre a mano */
@media (max-aspect-ratio:1/1) and (max-width:640px){
  .cm-ppt{display:block;cursor:auto}
  .cm-ppt-lienzo{width:100vw}
  .cm-ppt .cm-slide{aspect-ratio:auto;min-height:100dvh;padding-bottom:calc(var(--min-tactil) + var(--e6))}
  .cm-ppt-zona{display:none}
  .cm-ppt-ctl{gap:0;padding:var(--e0)}
  .cm-ppt-ctl .cm-ppt-btn span:not(.cm-ic),.cm-ppt-ctl a.cm-ppt-btn:first-child~.cm-ppt-sep{display:none}
  .cm-ppt-notas{padding-left:var(--e3);padding-right:var(--e3)}}
@media (pointer:coarse){.cm-ppt-zona{display:none}}   /* táctil: el dedo desplaza; toque largo abajo a la derecha = controles */
.cm-ppt.grabando,.cm-ppt.grabando.con-notas{cursor:none}
@media (prefers-reduced-motion:reduce){.cm-ppt-ctl,.cm-ppt-notas{transition:none}}
.stElementContainer:has(iframe[srcdoc*="cm-ppt-visor"]){display:none !important}
</style>
""" % {"vars": css_vars(), "motivos": mv.css_motivos()}

# Cierra el menú lateral (navegación plegada en móvil) al elegir una página. Va en un iframe de alto 0 oculto por CSS.
CIERRA_MENU_JS = """<script>/* cm-cierra-menu */
(function () {
  var d = window.parent && window.parent.document;
  if (!d || d.getElementById('cm-cierra-menu')) return;
  // El código se instala en la página principal: este iframe se recrea al cambiar de página.
  var s = d.createElement('script');
  s.id = 'cm-cierra-menu';
  s.textContent = "(" + function () {
    function cerrar() {
      var b = document.querySelector('[data-testid=\\"stSidebarCollapseButton\\"] button');
      if (b) b.click();
    }
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('[data-testid=\\"stSidebar\\"] a');
      if (a && window.innerWidth < 768) setTimeout(cerrar, 150);
    }, true);
  }.toString() + ")();";
  d.head.appendChild(s);
})();
</script>"""


DISCLAIMER = ("Estimación meteorológica de ~3 km. No sustituye a SENAMHI, a la evaluación EDAN "
              "ni a las decisiones de las autoridades.")


def footer_html() -> str:
    return f'<div class="cm-footer" role="contentinfo"><b>Aviso</b>{DISCLAIMER}</div>'


def marca_html() -> str:
    """Chakana + nombre en serif + territorio."""
    return (f'<div class="cm-marca">{logo_svg(40)}<div><b>Climanchu</b>'
            '<small>Frío y viento a 3 km · Cordillera Blanca, Áncash</small></div></div>')


def sim_html() -> str:
    return '<span class="cm-sim">SIMULACIÓN · NO ES EL PRONÓSTICO</span>'


def vacio_html(texto: str) -> str:
    """Estado vacío: chakana + una frase (sin caja de alarma)."""
    return f'<div class="cm-vacio" role="status">{_h.escape(texto)}</div>'


def source_html(source: str, rango: str, seconds: float | None, corto: str = "") -> str:
    """Rótulo de la fuente del pronóstico, en palabras de la usuaria. Lo técnico va en el tooltip (title)."""
    extra = f" El modelo tardó {seconds:.0f} s." if seconds else ""
    if source == "demo":
        tec = ("Pronóstico global GFS real, del reto de la Hackathon IA PUCP 2026 (julio 2024), afinado a 3 km por "
               "el modelo Climanchu." + extra)
        asi = f"así fue el pronóstico real {corto}" if corto else "así fue un pronóstico real guardado"
        det = f" Cubre {rango}." if rango else ""
        chip = (f'<span class="cm-pill demo" title="{tec}{det}"><b>Datos de demostración:</b> {asi}. '
                'No es el de hoy.</span>')
        return f'<div class="cm-fuente">{chip}</div>'
    else:
        nombre = {"open-meteo": "Open-Meteo", "cache": "Open-Meteo, copia guardada"}.get(source, source)
        tec = f"Pronóstico global GFS de hoy ({nombre}), afinado a 3 km por el modelo Climanchu.{extra}"
        chip = f'<span class="cm-pill live" title="{tec}"><b>Pronóstico de hoy</b> · en vivo</span>'
    return f'<div class="cm-fuente">{chip}<span class="cm-pill" title="{tec}">{rango}</span></div>'


AYUDA_NIVEL = {
    "rojo": "Rojo: revisar primero (helada o frío y viento fuertes previstos).",
    "ambar": "Ámbar (amarillo): vigilar; frío o viento cerca de los umbrales.",
    "verde": "Verde: sin exposición destacada, es decir, sin helada, frío ni viento fuerte previstos. No es una garantía.",
    "pend": "Pendiente: faltan horas de pronóstico para evaluar; hay que verificar. Nunca significa «sin riesgo».",
}


def nivel_html(clase: str, sym: str, nivel: str, desc: str | None = None) -> str:
    """Etiqueta de nivel: color + símbolo + texto. `clase`: rojo | ambar | verde | pend. Tooltip de una línea."""
    txt = _h.escape(nivel + (f" · {desc}" if desc else ""))
    tip = _h.escape(AYUDA_NIVEL.get(clase, ""), quote=True)
    return f'<span class="cm-niv {clase}" title="{tip}"><i aria-hidden="true">{_h.escape(sym)}</i>{txt}</span>'


# Glosario de una línea (tooltips y «Cómo se lee»)
GLOSARIO = {
    "empate": "Empate técnico: el riesgo es casi igual al de la siguiente comunidad; el orden entre ambas puede invertirse.",
    "umbral": "Cerca del umbral: con el margen de error del modelo, el nivel podría cambiar. Confirmar en campo.",
    "exposicion": "Exposición destacada: helada, frío (≤ 4 °C) o viento fuerte (≥ 25 km/h) previstos en la ventana.",
    "ventana": "Es el tramo de tiempo que se evalúa: 24 horas por defecto o 48 si lo cambias, contado desde la hora elegida.",
    "comprometido": "Comprometido: ya reservado para otro uso; no está libre.",
    "neto": "Neto: lo que queda libre en almacén (disponible − comprometido).",
}


def tag_html(texto: str, clave: str, warn: bool = False) -> str:
    """Marca pequeña con tooltip de una línea (`clave` en GLOSARIO)."""
    return (f'<span class="cm-tag{" warn" if warn else ""} cm-def" title="{_h.escape(GLOSARIO[clave], quote=True)}">'
            f'{_h.escape(texto)}</span>')


def explica_svg() -> str:
    """Esquema 27 km → 3 km con cubitos: un bloque global de un solo valor se abre en celdas de 3 km."""
    s = 17
    m, t = MAPA, TOKENS
    izq = _cube(70, 40, 40, m["piedra"], m["piedra_l"])
    tonos = [m["nieve"], m["hielo"], m["azul"], m["lila"], m["hielo"], m["pasto"], m["azul"], m["azul_g"], m["nieve"]]
    der = "".join(_cube(300 + (c - r) * s, 30 + (c + r) * s / 2 - (k % 3) * 5, s, tonos[k], tonos[k])
                  for k, (r, c) in enumerate((r, c) for r in range(3) for c in range(3)))
    txt = (f'<text x="70" y="148" text-anchor="middle" fill="{t["text"]}" font-size="14" font-weight="700">GFS global ≈27 km</text>'
           f'<text x="70" y="166" text-anchor="middle" fill="{t["muted"]}" font-size="13">un solo valor por bloque</text>'
           f'<text x="300" y="148" text-anchor="middle" fill="{t["text"]}" font-size="14" font-weight="700">Climanchu ≈3 km</text>'
           f'<text x="300" y="166" text-anchor="middle" fill="{t["muted"]}" font-size="13">un valor por celda (esquema)</text>'
           f'<path d="M150 80 H220" stroke="{t["naranja"]}" stroke-width="3"/><path d="M220 70 L236 80 L220 90 Z" fill="{t["naranja"]}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-24 0 428 176" width="428" height="176" role="img" '
            f'font-family="Atkinson Hyperlegible Next, system-ui, sans-serif" shape-rendering="crispEdges" '
            f'aria-label="Esquema: un bloque del pronóstico global de unos 27 km, con un solo valor, se abre en '
            f'celdas de 3 km con valores distintos">{izq}{der}{txt}</svg>')


# Visor de /ppt (app/paginas/presentacion.py): se instala UNA vez en el documento principal (no en el iframe), así las
# teclas y el clic son gestos del documento principal y la Fullscreen API real funciona (F / botón; Esc sale).
# Teclas: → AvPág espacio = siguiente; ← RePág Mayús+espacio = anterior; Inicio/Fin; F pantalla completa; N notas;
# Esc: 1) cierra el cajón de notas, 2) si no, oculta la barra (la pantalla completa la cierra antes el navegador).
# La slide se cambia sin recargar y la dirección refleja ?slide=N. Ignora las teclas al escribir en un campo.
# Barra de controles: oculta siempre; solo la muestra y la oculta el atajo PPT_ATAJO_CONTROLES (Ctrl + . o Ctrl + ,; sin
# Alt, que en teclados en español es AltGr). El ratón NUNCA la muestra (para grabar). En táctil sin teclado: un toque
# largo (≥ PPT_TOQUE_LARGO_MS) en la esquina inferior derecha. Con ?grabar=1 no se muestra jamás.
PPT_ATAJO_CONTROLES = "Ctrl + ."
PPT_ATAJO_TEXTO = f"{PPT_ATAJO_CONTROLES} muestra u oculta los controles"
PPT_TOQUE_LARGO_MS = 600
PPT_VISOR_NUCLEO = """(function () {
  if (window.__cmPpt) return;
  var TOQUE_LARGO_MS = %d, toque = null;
  /* Ctrl + . (o Ctrl + ,): muestra/oculta la barra. Sin Alt (AltGr) ni Mayús; vale por tecla o por posición. */
  function atajoControles(e) {
    if (!e.ctrlKey || e.altKey || e.shiftKey || e.metaKey) return false;
    return e.key === '.' || e.key === ',' || e.code === 'Period' || e.code === 'Comma';
  }
  function tecla(e) {
    if (atajoControles(e)) return 'controles';
    if (e.altKey || e.ctrlKey || e.metaKey) return null;
    var k = e.key;
    if (k === 'ArrowRight' || k === 'PageDown' || (k === ' ' && !e.shiftKey)) return 'sig';
    if (k === 'ArrowLeft' || k === 'PageUp' || (k === ' ' && e.shiftKey)) return 'ant';
    if (k === 'Home') return 'ini';
    if (k === 'End') return 'fin';
    if (k === 'f' || k === 'F') return 'full';
    if (k === 'n' || k === 'N') return 'notas';
    if (k === 'Escape') return 'esc';
    return null;
  }
  function visor() { return document.getElementById('cm-ppt'); }
  function ir(v, i) {
    var n = +v.dataset.n; i = Math.min(Math.max(i, 1), n);
    v.dataset.i = i;
    v.querySelectorAll('[data-slide]').forEach(function (el) {
      var si = +el.dataset.slide === i;
      el.classList.toggle('activa', si);
      if (el.tagName === 'SECTION') { if (si) el.removeAttribute('aria-hidden'); else el.setAttribute('aria-hidden', 'true'); }
    });
    var c = v.querySelector('.cm-ppt-cont'); if (c) c.textContent = i + ' / ' + n;
    var a = v.querySelector('.cm-ppt-btn[data-ppt="ant"]'); if (a) a.disabled = i <= 1;
    var b = v.querySelector('.cm-ppt-btn[data-ppt="sig"]'); if (b) b.disabled = i >= n;
    try { var u = new URL(location.href); u.searchParams.set('slide', i); history.replaceState(history.state, '', u); } catch (err) {}
  }
  function notas(v, abrir) {
    var panel = v.querySelector('.cm-ppt-notas'); if (!panel) return;
    if (abrir === undefined) abrir = !v.classList.contains('con-notas');
    v.classList.toggle('con-notas', abrir);
    var b = v.querySelector('[data-ppt="notas"]'); if (b) b.setAttribute('aria-expanded', abrir ? 'true' : 'false');
    try { localStorage.setItem('cm-ppt-notas', abrir ? '1' : '0'); } catch (err) {}
  }
  function full() {
    var de = document.documentElement;
    if (document.fullscreenElement) { if (document.exitFullscreen) document.exitFullscreen(); }
    else if (de.requestFullscreen) { var p = de.requestFullscreen({navigationUI: 'hide'}); if (p && p.catch) p.catch(function () {}); }
  }
  function controles(v, ver) {
    if (v.classList.contains('grabando') || !v.querySelector('.cm-ppt-ctl')) return false;   /* modo limpio */
    if (ver === undefined) ver = !v.classList.contains('con-controles');
    v.classList.toggle('con-controles', ver);
    var c = v.querySelector('.cm-ppt-ctl');
    if (!ver && c.contains(document.activeElement)) document.activeElement.blur();          /* sin foco oculto */
    return true;
  }
  function accion(v, a) {
    var i = +v.dataset.i;
    if (a === 'sig') ir(v, i + 1); else if (a === 'ant') ir(v, i - 1);
    else if (a === 'ini') ir(v, 1); else if (a === 'fin') ir(v, +v.dataset.n);
    else if (a === 'full') full(); else if (a === 'notas') notas(v);
    else if (a === 'controles') { controles(v); return true; }
    else if (a === 'esc') {
      if (v.classList.contains('con-notas')) notas(v, false);
      else if (v.classList.contains('con-controles')) controles(v, false);
      else return false;
    }
    else return false;
    return true;
  }
  document.addEventListener('keydown', function (e) {
    var v = visor(); if (!v) return;
    var t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    var a = tecla(e); if (!a) return;
    if (e.key === ' ' && tag === 'BUTTON' && !t.classList.contains('cm-ppt-zona')) return;   /* espacio pulsa el botón */
    if (accion(v, a)) e.preventDefault();
  });
  document.addEventListener('click', function (e) {
    var v = visor(), b = e.target.closest && e.target.closest('[data-ppt]');
    if (!v || !b || !v.contains(b) || b.disabled) return;
    e.preventDefault(); accion(v, b.dataset.ppt);
    if (b.classList.contains('cm-ppt-zona')) b.blur();
  });
  /* Táctil sin teclado: toque largo en la esquina inferior derecha (solo eventos touch; el ratón nunca la muestra). */
  function soltar() { clearTimeout(toque); toque = null; }
  document.addEventListener('touchstart', function (e) {
    var v = visor(), t = e.touches && e.touches[0]; soltar();
    if (!v || !t || e.touches.length !== 1) return;
    var lado = Math.min(innerWidth, innerHeight) * 0.25;
    if (t.clientX < innerWidth - lado || t.clientY < innerHeight - lado) return;
    toque = setTimeout(function () { toque = null; controles(v); }, TOQUE_LARGO_MS);
  }, {passive: true});
  ['touchend', 'touchmove', 'touchcancel'].forEach(function (ev) { document.addEventListener(ev, soltar, {passive: true}); });
  document.addEventListener('fullscreenchange', function () {
    var v = visor(); if (!v) return;
    var b = v.querySelector('[data-ppt="full"]'); if (!b) return;
    var on = !!document.fullscreenElement;
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    var t = b.querySelector('span:not(.cm-ic)'); if (t) t.textContent = on ? 'Salir de pantalla completa' : 'Pantalla completa';
    var ic = b.querySelector('.cm-ic'); if (ic) ic.textContent = on ? 'fullscreen_exit' : 'fullscreen';
  });
  function preparar() {
    var v = visor(); if (!v || v.dataset.listo) return;
    v.dataset.listo = '1';
    var abrir = false; try { abrir = localStorage.getItem('cm-ppt-notas') === '1'; } catch (err) {}
    if (abrir) notas(v, true);
  }
  new MutationObserver(preparar).observe(document.body, {childList: true, subtree: true});
  preparar();
  window.__cmPpt = {tecla: tecla, accion: accion, visor: visor, toqueLargoMs: TOQUE_LARGO_MS};
})();""" % PPT_TOQUE_LARGO_MS
PPT_VISOR_JS = """<script>/* cm-ppt-visor */
(function () {
  var d = window.parent && window.parent.document;
  if (!d || d.getElementById('cm-ppt-visor')) return;
  var s = d.createElement('script');
  s.id = 'cm-ppt-visor';
  s.textContent = %s;
  d.head.appendChild(s);
})();
</script>""" % json.dumps(PPT_VISOR_NUCLEO)
