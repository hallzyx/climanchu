"""Estilo «libreta de campo» sobre gris plomo para el armazón de Streamlit, y logotipo de cubitos (SVG)."""
from __future__ import annotations

# Paleta de bloques (original): tierra, piedra, hielo, pasto, nieve
PALETTE = {"tierra": "#7a5230", "piedra": "#6b7280", "hielo": "#8fd3ff", "pasto": "#5fa83a", "nieve": "#eef4fa"}


def _shade(hex_color: str, f: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) for i in (0, 2, 4))
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, int(c * f))) for c in (r, g, b)))


def _cube(x: float, y: float, s: float, top: str, side: str | None = None) -> str:
    """Cubo isométrico con cara superior, izquierda y derecha (sombreado duro)."""
    side = side or top
    h = s / 2
    t = f"{x},{y} {x + s},{y + h} {x},{y + s} {x - s},{y + h}"
    left = f"{x - s},{y + h} {x},{y + s} {x},{y + 2 * s} {x - s},{y + s + h}"
    right = f"{x},{y + s} {x + s},{y + h} {x + s},{y + s + h} {x},{y + 2 * s}"
    return (f'<polygon points="{t}" fill="{top}"/>'
            f'<polygon points="{left}" fill="{_shade(side, 0.72)}"/>'
            f'<polygon points="{right}" fill="{_shade(side, 0.5)}"/>')


def logo_svg(size: int = 46) -> str:
    """Montaña de cubitos: base de pasto/tierra, ladera de piedra y cumbre de nieve y hielo."""
    s = 9
    cubes = [
        # (columna isométrica x, y, color superior, color lateral) dibujados de atrás hacia adelante
        (32, 4, PALETTE["nieve"], PALETTE["hielo"]),
        (23, 13, PALETTE["piedra"], PALETTE["piedra"]), (41, 13, PALETTE["hielo"], PALETTE["piedra"]),
        (14, 22, PALETTE["pasto"], PALETTE["tierra"]), (32, 22, PALETTE["piedra"], PALETTE["piedra"]),
        (50, 22, PALETTE["pasto"], PALETTE["tierra"]),
        (23, 31, PALETTE["pasto"], PALETTE["tierra"]), (41, 31, PALETTE["pasto"], PALETTE["tierra"]),
    ]
    body = "".join(_cube(x, y, s, a, b) for x, y, a, b in cubes)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 58" width="{size}" height="{size * 58 // 64}" '
            f'shape-rendering="crispEdges" role="img" aria-label="Logotipo de Climanchu">{body}</svg>')


# ----------------------------------------------------------------------------- tipografía
# Concepto «libreta de campo»: la app se lee como el parte que una evaluadora llena en la sierra. Renglones con
# líneas finas en vez de tarjetas, títulos con serif de libro (Newsreader) y texto en Atkinson Hyperlegible Next
# (diseñada para baja visión: 0/O, 1/l/I inconfundibles). Los cubitos quedan SOLO en el mapa 3D y el logotipo.
FONT_BODY = "Atkinson Hyperlegible Next"
FONT_HEAD = "Newsreader"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;500;700'
         '&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap" rel="stylesheet">')

# Gris «plomo rata»: un solo gris neutro-cálido (nada azulado) con sus pasos. Lo comprueban las pruebas de
# contraste (tests/test_paginas.py): todo texto ≥ 4,5:1 sobre bg, s1 y s2.
TOKENS = {
    "sunk": "#222120",   # hundido: marco del mapa, campos
    "bg": "#2a2927",     # fondo de página
    "s1": "#32312e",     # superficie (avisos, diálogos)
    "s2": "#3c3a37",     # elevado (campos, botones secundarios)
    "line": "#4a4844",   # renglón fino
    "line2": "#8a857c",  # borde de control (≥ 3:1 sobre bg)
    "text": "#f3efe8",
    "muted": "#d2ccc2",
    "faint": "#b3ada3",
    "papel": "#eee7da",  # único color de acción: botón principal y foco (como una etiqueta de papel)
    "tinta": "#1e1d1b",  # texto sobre papel
    "ocre": "#f0b27a",   # rótulo de «datos de demostración» (no es un nivel)
}

# Colores de nivel (texto sobre el gris, contraste AA ≥ 4,5:1; ver tests/test_paginas.py)
NIVEL_COLOR = {"rojo": "#ff9a8a", "ambar": "#ffcf5c", "verde": "#8fdc86", "pend": "#d6d0c6"}

_T = TOKENS
CSS = """
<style>
:root{
  --sunk:%(sunk)s; --bg:%(bg)s; --s1:%(s1)s; --s2:%(s2)s; --line:%(line)s; --line2:%(line2)s;
  --text:%(text)s; --muted:%(muted)s; --faint:%(faint)s; --papel:%(papel)s; --tinta:%(tinta)s; --ocre:%(ocre)s;
  --rojo:%(rojo)s; --ambar:%(ambar)s; --verde:%(verde)s; --pend:%(pend)s;
  --rojo-f:#d8352a; --ambar-f:#f0a818; --verde-f:#3f9a3a; --pend-f:#77726a;
  --body:"Atkinson Hyperlegible Next","Atkinson Hyperlegible",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --head:"Newsreader",Georgia,"Times New Roman",serif;
  /* escala de espacio: 8 / 16 / 24 / 40 / 64 */
  --e1:.5rem; --e2:1rem; --e3:1.5rem; --e4:2.5rem; --e5:4rem;
}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stHeader"]{background:var(--bg) !important}
.stApp{font-family:var(--body);color:var(--text)}
.stApp p,.stApp li,.stApp label,.stApp input,.stApp button,.stApp td,.stApp th{font-family:var(--body)}
.stApp h1,.stApp h2,.stApp h3{font-family:var(--head) !important;letter-spacing:-.005em}
.stApp p,.stApp li{line-height:1.6}
/* Streamlit resta 1rem bajo cada bloque de texto: aquí cada bloque decide su propio margen (escala 8/16/24/40/64) */
.stApp [data-testid="stMarkdownContainer"]{margin-bottom:0 !important}
.stApp [data-testid="stMarkdownContainer"]>*:last-child{margin-bottom:0}
[data-testid="stDecoration"],footer,[data-testid="stAppDeployButton"],#MainMenu,[data-testid="stMainMenu"]{display:none !important}
.block-container,[data-testid="stMainBlockContainer"]{padding:4.5rem 2.5rem 4rem 2.5rem !important;max-width:1200px !important;margin:0 auto}
@media (max-width:640px){.block-container,[data-testid="stMainBlockContainer"]{padding:4.25rem 1rem 2.5rem 1rem !important}}
.stApp a{color:var(--papel);text-underline-offset:3px}
/* foco visible con teclado en todo */
.stApp a:focus-visible,.stApp button:focus-visible,.stApp input:focus-visible,.stApp [role="radio"]:focus-visible,
.stApp [role="tab"]:focus-visible,.stApp [role="slider"]:focus-visible,.stApp label:focus-within,.stApp summary:focus-visible{
  outline:3px solid var(--papel) !important;outline-offset:2px !important}
/* objetivos táctiles ≥ 44 px */
.stApp .stButton button,.stApp .stDownloadButton button,.stApp [data-testid="stPageLink"] a,.stApp [data-testid="stPopover"] button,
.stApp [data-baseweb="tab"],.stApp [data-testid="stExpander"] summary{min-height:44px}
.stApp [data-testid="stRadioOption"]{min-height:44px;align-items:center}
.stApp [data-testid="stNumberInputContainer"],.stApp [data-baseweb="select"]>div{min-height:44px}
/* navegación superior */
.stApp header [data-testid="stNavLink"] span,.stApp [data-testid="stTopNavLink"] span{font-size:1rem}
[data-testid="stExpandSidebarButton"]{min-height:44px;padding:0 .8rem !important;border:1px solid var(--line2) !important;border-radius:6px !important;color:var(--text) !important}
[data-testid="stExpandSidebarButton"]::after{content:"Menú";font-family:var(--body);font-size:1rem;font-weight:600;margin-left:.35rem;color:var(--text)}
/* ---------- barra de la app: marca · fuente · modo, en un solo renglón ---------- */
.st-key-cm_barra{gap:var(--e1) var(--e3) !important}
.st-key-cm_fuente{border-bottom:1px solid var(--line);padding:0 0 var(--e2) 0;margin-top:-.25rem}
.cm-marca{display:flex;align-items:center;gap:.75rem}
.cm-marca b{font-family:var(--head);font-size:1.5rem;font-weight:600;color:var(--text);line-height:1}
.cm-marca small{display:block;font-size:.875rem;color:var(--faint);margin-top:.3rem}
.cm-fuente{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;align-items:baseline;font-size:.95rem;color:var(--muted)}
.cm-pill{display:inline;line-height:1.5;color:var(--muted)}
.cm-pill b{font-weight:700;color:var(--text)}
.cm-pill.demo b{color:var(--ocre)}
.cm-pill.demo::before,.cm-pill.live::before{content:"";display:inline-block;width:.6rem;height:.6rem;margin-right:.5rem;vertical-align:.05em;background:var(--ocre)}
.cm-pill.live::before{background:var(--verde);border-radius:50%%}
.cm-pill.live b{color:var(--verde)}
.st-key-cm_modo [data-testid^="stBaseButton-segmented_control"]{min-height:44px;padding:0 1rem;background:transparent !important;border-color:var(--line2) !important}
.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"]{background:var(--papel) !important;border-color:var(--papel) !important}
.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"] p{color:var(--tinta) !important;font-weight:700}
/* ---------- títulos: una pregunta y una línea ---------- */
.stApp .cm-h1{font-family:var(--head);font-size:clamp(2rem,1.4rem + 1.8vw,2.85rem);font-weight:600;color:var(--text);line-height:1.1;
  margin:var(--e3) 0 var(--e2) 0;padding:0 !important}
.cm-lead{font-size:1.125rem;line-height:1.6;color:var(--muted);max-width:68ch;margin:0 0 var(--e1) 0}
.cm-lead b{color:var(--text);font-weight:700}
.stApp .cm-h2{font-family:var(--head);font-size:1.6rem !important;padding:0 !important;font-weight:600;color:var(--text);
  margin:var(--e4) 0 var(--e1) 0;line-height:1.2}
.stApp .cm-h3{font-family:var(--body);font-size:1.05rem !important;font-weight:700;color:var(--text);margin:var(--e3) 0 .25rem 0;padding:0 !important}
.cm-kick{display:block;font-size:.875rem;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);margin:0 0 .35rem 0}
.cm-p{font-size:1.0625rem;line-height:1.65;color:var(--muted);max-width:66ch;margin:0 0 var(--e2) 0}
.cm-p b{color:var(--text)}
ol.cm-p,ul.cm-p{padding-left:1.25rem}ol.cm-p li,ul.cm-p li{margin:0 0 .5rem 0}
.cm-small{font-size:.95rem;line-height:1.55;color:var(--faint);max-width:66ch}
.cm-small b{color:var(--muted)}
.cm-meta{font-size:.98rem;line-height:1.5;color:var(--faint)}
.cm-meta b{color:var(--muted);font-weight:700}
.cm-sep{border:0;border-top:1px solid var(--line);margin:var(--e4) 0 0 0}
/* ---------- nivel: color + símbolo + texto (nunca solo color), sin caja ---------- */
.cm-niv{display:inline-flex;align-items:center;gap:.5rem;font-weight:700;font-size:1rem;line-height:1.25;white-space:nowrap}
.cm-niv i{font-style:normal;display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;width:1.6rem;height:1.6rem;border-radius:3px;
  font-family:var(--body);font-size:.95rem;font-weight:700}
.cm-niv.rojo{color:var(--rojo)}.cm-niv.rojo i{background:var(--rojo-f);color:#fff}
.cm-niv.ambar{color:var(--ambar)}.cm-niv.ambar i{background:var(--ambar-f);color:#1a1000}
.cm-niv.verde{color:var(--verde)}.cm-niv.verde i{background:var(--verde-f);color:#fff}
.cm-niv.pend{color:var(--pend)}
.cm-niv.pend i{background:repeating-linear-gradient(135deg,#77726a 0 4px,#5a5650 4px 8px);color:#fff}
@media (max-width:640px){.cm-niv{white-space:normal;max-width:100%%}}
/* notas cortas con explicación al pasar el ratón (antes: chips de color) */
.cm-tag{display:inline;font-size:.95rem;line-height:1.5;color:var(--muted);text-decoration:underline dotted var(--line2);text-underline-offset:4px}
.cm-tag.warn{color:var(--ambar)}
.cm-tag.warn::before{content:"△ ";text-decoration:none;display:inline-block;margin-right:.2rem}
.cm-tags{display:flex;flex-direction:column;gap:.25rem;margin-top:.25rem}
/* ---------- las tres primeras: tres columnas separadas por renglones, sin tarjetas ---------- */
.cm-top3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));margin:var(--e3) 0 var(--e3) 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.cm-fila{display:flex;flex-direction:column;gap:.6rem;padding:var(--e3) var(--e3) var(--e3) var(--e3);border-left:1px solid var(--line)}
.cm-top3>div:first-child .cm-fila{border-left:0;padding-left:0}
@media (max-width:900px){.cm-top3{grid-template-columns:1fr}.cm-fila{border-left:0;padding:var(--e3) 0;border-top:1px solid var(--line)}
  .cm-top3>div:first-child .cm-fila{border-top:0}}
.cm-rank{font-family:var(--head);font-size:1rem;font-weight:500;color:var(--faint)}
.cm-rank b{font-size:2.25rem;font-weight:600;color:var(--text);margin-right:.35rem;line-height:1}
.cm-name{font-family:var(--head);font-size:1.45rem;font-weight:600;color:var(--text);line-height:1.2}
.cm-why{font-size:1.0625rem;line-height:1.55;color:var(--text);max-width:60ch}
/* ---------- avisos: una línea + «más información». Sin borde lateral de color ---------- */
.cm-callout{background:var(--s1);border:1px solid var(--line);border-radius:6px;padding:var(--e2) var(--e3);
  font-size:1rem;line-height:1.6;color:var(--muted);max-width:72ch}
.cm-callout b.t{display:block;font-family:var(--body);font-size:1.02rem;font-weight:700;color:var(--text);margin-bottom:.25rem}
.cm-callout.warn b.t::before{content:"△ ";color:var(--ambar)}
.cm-callout.err b.t::before{content:"✕ ";color:var(--rojo)}
.cm-callout.err{border-color:#7a3a33}
.cm-callout ul{margin:.5rem 0 0 1.2rem;padding:0}.cm-callout li{margin:.15rem 0}
.cm-aviso{font-size:1rem;line-height:1.6;color:var(--muted);max-width:68ch;margin:0}
.cm-aviso b{color:var(--text)}
.cm-sim{display:inline-block;font-weight:700;font-size:.95rem;color:#1a1000;background:var(--ambar);border-radius:3px;padding:.3rem .6rem}
/* ---------- cifras: una fila de números grandes separados por líneas finas ---------- */
.cm-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:0;margin:var(--e3) 0;border-top:1px solid var(--line)}
.cm-kpi{padding:var(--e2) var(--e3) var(--e2) 0}
.cm-kpi+.cm-kpi{padding-left:var(--e3);border-left:1px solid var(--line)}
@media (max-width:640px){.cm-kpi+.cm-kpi{border-left:0;padding-left:0;border-top:1px solid var(--line)}}
.cm-kpi span{display:block;font-size:.95rem;color:var(--faint)}
.cm-kpi b{display:block;font-family:var(--head);font-size:2rem;font-weight:600;color:var(--text);line-height:1.15;margin-top:.25rem;font-variant-numeric:tabular-nums lining-nums}
.cm-kpi.dest b{font-size:2.6rem}
@media (max-width:640px){.cm-kpi.dest b{font-size:2.1rem}.cm-kpi b{font-size:1.75rem}}
.cm-kpi b.na{font-family:var(--body);font-size:1.1rem;font-style:italic;color:var(--ambar)}
.cm-kpi ol{margin:.4rem 0 0 1.2rem;padding:0;font-weight:700;color:var(--text);line-height:1.5}
.cm-kpi ol li{margin-bottom:.35rem}
.cm-kpi small{display:block;font-size:.95rem;line-height:1.5;color:var(--faint);margin-top:.35rem;max-width:40ch}
/* ---------- botones: el principal es el único llamado a la acción de cada página ---------- */
.stApp [data-testid="stBaseButton-primary"],.stApp .stDownloadButton button[kind="primary"]{
  background:var(--papel) !important;border-color:var(--papel) !important;color:var(--tinta) !important;border-radius:6px !important;padding:0 1.25rem !important}
.stApp [data-testid="stBaseButton-primary"] p,.stApp .stDownloadButton button[kind="primary"] p,
.stApp [data-testid="stBaseButton-primary"] span{color:var(--tinta) !important;font-weight:700;font-size:1.05rem}
.stApp [data-testid="stBaseButton-primary"]:hover{background:#fffaf0 !important}
.stApp [data-testid="stBaseButton-secondary"]{background:transparent !important;border-color:var(--line2) !important;border-radius:6px !important}
.stApp [data-testid="stBaseButton-secondary"]:hover{background:var(--s2) !important;border-color:var(--papel) !important}
.stApp [data-testid="stBaseButton-secondary"] p{font-weight:600}
.stApp [data-testid="stBaseButton-tertiary"] p{text-decoration:underline;text-underline-offset:4px;color:var(--papel)}
.st-key-cm_siguiente [data-testid="stPageLink"] a{background:var(--papel) !important;border-radius:6px;padding:.55rem 1.25rem;display:inline-flex}
.st-key-cm_siguiente [data-testid="stPageLink"] a p,.st-key-cm_siguiente [data-testid="stPageLink"] a span{color:var(--tinta) !important;font-weight:700;font-size:1.05rem}
.st-key-cm_siguiente{margin-top:var(--e3)}
/* desplegables: sobrios, una línea fina */
.stApp [data-testid="stExpander"] details{border:0 !important;border-top:1px solid var(--line) !important;border-bottom:1px solid var(--line) !important;border-radius:0 !important;background:transparent !important}
.stApp [data-testid="stExpander"] summary p{font-size:1rem;font-weight:600;color:var(--text)}
.stApp [data-testid="stPopover"] button{background:transparent !important;border-color:var(--line2) !important}
[data-testid="stPopoverBody"]{background:var(--s1) !important;border:1px solid var(--line2) !important;max-width:min(560px,92vw)}
[data-testid="stPopoverBody"] p,[data-testid="stPopoverBody"] li{font-size:1rem;line-height:1.6;color:var(--muted)}
/* pestañas: subrayado papel */
.stApp [data-baseweb="tab-list"]{gap:var(--e3);border-bottom:1px solid var(--line)}
.stApp [data-baseweb="tab"] p,.stApp [role="tab"] p{font-size:1.06rem !important;font-weight:700}
.stApp [role="tab"]{min-height:44px;padding:0 .25rem}
.stApp [data-baseweb="tab-highlight"]{background:var(--papel) !important;height:3px}
.stApp [data-baseweb="tab-border"]{display:none}
.stApp [data-baseweb="tab-panel"]{padding-top:var(--e3)}
/* botón de copiar de los recuadros de código: siempre visible */
[data-testid="stCode"] div:has([data-testid="stElementToolbarButton"]),[data-testid="stCode"] button{opacity:1 !important;visibility:visible !important}
.stApp [data-testid="stCode"] pre{background:var(--sunk) !important;border:1px solid var(--line)}
/* diálogos */
[role="dialog"]{background:var(--s1) !important}
/* ---------- mapa 3D: el componente NO cambia; se enmarca como una ventana propia ---------- */
.st-key-cm_mapa{background:var(--sunk);border:1px solid var(--line2);border-radius:8px;padding:var(--e2) var(--e2) var(--e1) var(--e2);
  gap:var(--e1) !important;margin-top:var(--e4)}
@media (max-width:640px){.st-key-cm_mapa{padding:var(--e1);margin-left:-.25rem;margin-right:-.25rem}}
.cm-ventana{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:.25rem var(--e3);padding:0 .25rem}
.cm-ventana h2{font-family:var(--head);font-size:1.35rem;font-weight:600;color:var(--text);margin:0;padding:0 !important}
.cm-ventana p{margin:0;font-size:.95rem;color:var(--faint)}
iframe[title="st.iframe"],[data-testid="stIFrame"],.stIFrame iframe,[data-testid="stCustomComponentV1"]{height:max(600px, calc(100vh - 128px)) !important;border:0;border-radius:4px}
.stElementContainer:has(> iframe.stIFrame){height:auto !important;flex:0 0 auto !important}
.stElementContainer:has(iframe[srcdoc*="cm-cierra-menu"]){display:none !important}
/* ---------- ruta tipo metro: una estación por comunidad; la línea solo indica ORDEN ---------- */
.st-key-ruta_linea{gap:0 !important;margin-top:var(--e3)}
[class*="st-key-ruta_est_"]{position:relative;padding:0 0 var(--e4) 0}
[class*="st-key-ruta_est_"]::before{content:"";position:absolute;left:24px;top:0;bottom:0;width:4px;background:var(--line2)}
.st-key-ruta_est_ini::before{top:24px}
.st-key-ruta_est_fin::before{bottom:auto;height:24px}
.st-key-ruta_est_fin{padding-bottom:0}
.cm-est{display:flex;gap:var(--e3);align-items:flex-start}
.cm-nodo{flex:0 0 52px;display:flex;justify-content:center;position:relative;z-index:1}
.cm-nodo span{display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:50%%;
  font-family:var(--head);font-weight:600;font-size:1.25rem;border:4px solid var(--bg)}
.cm-nodo.rojo span{background:var(--rojo-f);color:#fff}.cm-nodo.ambar span{background:var(--ambar-f);color:#1a1000}
.cm-nodo.verde span{background:var(--verde-f);color:#fff}
.cm-nodo.pend span{background:repeating-linear-gradient(135deg,#77726a 0 5px,#5a5650 5px 10px);color:#fff}
.cm-nodo.term span{width:26px;height:26px;background:var(--bg);box-shadow:0 0 0 4px var(--line2);margin:10px}
.cm-est-body{flex:1;min-width:0;padding-top:.5rem}
.cm-est-body.term{padding-top:.6rem}
.cm-est-h{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;margin-bottom:.5rem}
.cm-est-dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.75rem var(--e3);margin-top:var(--e2);max-width:760px}
.cm-est-dl div{font-size:1rem;line-height:1.5;color:var(--text)}
.cm-est-dl b{display:block;color:var(--faint);font-weight:400;font-size:.95rem;margin-bottom:.1rem}
.cm-est-dl .na{color:var(--ambar);font-style:italic}
.cm-est .cm-tags{margin-top:.5rem}
[class*="st-key-ruta_est_"] .stButton{padding-left:76px;margin-top:var(--e1)}
@media (max-width:640px){
  [class*="st-key-ruta_est_"]::before{left:19px}
  .cm-nodo{flex-basis:42px}.cm-nodo span{width:40px;height:40px;font-size:1.05rem}
  .cm-est{gap:.75rem}[class*="st-key-ruta_est_"] .stButton{padding-left:54px}
}
/* ---------- recursos ---------- */
.st-key-rec_cab{gap:var(--e2) !important;margin:var(--e1) 0 var(--e3) 0;padding-bottom:var(--e3);border-bottom:1px solid var(--line)}
.cm-origen{display:inline-flex;align-items:center;gap:.5rem;font-size:.95rem;font-weight:700;letter-spacing:.04em;color:var(--ocre)}
.cm-origen::before{content:"";width:.6rem;height:.6rem;background:var(--ocre)}
.cm-ficha-h{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1.25rem;margin-bottom:var(--e2)}
ul.cm-req{list-style:none !important;margin:.5rem 0 0 0 !important;padding:0 !important;max-width:640px;border-top:1px solid var(--line)}
ul.cm-req li{margin:0 !important;display:flex;justify-content:space-between;gap:1rem;padding:.55rem 0;border-bottom:1px solid var(--line);font-size:1rem;color:var(--muted)}
.cm-req b{color:var(--text);font-variant-numeric:tabular-nums}
.cm-req b.na,.cm-t td.na{color:var(--ambar);font-weight:400;font-style:italic}
.cm-st{display:inline-flex;align-items:center;gap:.4rem;font-weight:700;font-size:.98rem;white-space:nowrap}
.cm-st.ok{color:var(--verde)}.cm-st.ok::before{content:"✓"}
.cm-st.pend{color:var(--ambar)}.cm-st.pend::before{content:"△"}
.st-key-rec_ficha{border-top:1px solid var(--line);padding-top:var(--e3);margin-top:var(--e1);gap:var(--e2) !important}
.st-key-rec_pp,.st-key-rec_inv{gap:var(--e2) !important}
.stApp input:placeholder-shown{background:repeating-linear-gradient(135deg,#34301f 0 6px,#2a2719 6px 12px) !important}
.stApp input::placeholder{color:#ffd970 !important;opacity:1 !important;font-style:italic}
.st-key-rec_ficha [data-testid="stNumberInputStepDown"],.st-key-rec_ficha [data-testid="stNumberInputStepUp"],
.st-key-rec_pp [data-testid="stNumberInputStepDown"],.st-key-rec_pp [data-testid="stNumberInputStepUp"]{display:none !important}
.st-key-rec_com div[role="radiogroup"]{gap:.5rem !important;flex-wrap:wrap}
.st-key-rec_com [data-testid="stRadioOption"]{margin:0 !important;padding:.45rem .9rem !important;border-radius:6px;border:1px solid var(--line2);background:transparent}
.st-key-rec_com [data-testid="stRadioOption"]:has(input:checked){background:var(--papel);border-color:var(--papel)}
.st-key-rec_com [data-testid="stRadioOption"]:has(input:checked) p{color:var(--tinta) !important;font-weight:700}
/* tablas: renglones finos, sin caja */
.cm-tw{overflow-x:auto;margin:var(--e2) 0}
.cm-t{width:100%%;border-collapse:collapse;font-size:1rem;font-variant-numeric:tabular-nums}
.cm-t td.na{white-space:nowrap}
.stApp .cm-t,.stApp .cm-t th,.stApp .cm-t td,.stApp .cm-t tr{border:0 !important;background:transparent}
.stApp .cm-t th,.stApp .cm-t td{padding:.75rem 1rem .75rem 0;border-bottom:1px solid var(--line) !important;text-align:left;vertical-align:top;color:var(--text)}
.stApp .cm-t thead th{font-family:var(--body);font-size:.9rem;font-weight:700;color:var(--faint);border-bottom:1px solid var(--line2) !important;white-space:nowrap}
.cm-t tbody th{color:var(--text);white-space:nowrap;font-weight:700}
.stApp .cm-t tr.tot th,.stApp .cm-t tr.tot td{border-top:2px solid var(--line2) !important;font-weight:700}
.cm-t td.falt{font-weight:700;color:var(--rojo)}
.cm-t td.falt.na{color:var(--ambar)}
.cm-t .note{font-size:.95rem;color:var(--faint);min-width:160px;white-space:normal;max-width:36ch}
.cm-t td,.cm-t th{overflow-wrap:anywhere}
abbr[title],[title].cm-def{text-decoration:underline dotted;text-underline-offset:3px;cursor:help}
.h4-bar{display:inline-flex;gap:2px;vertical-align:middle;padding:2px;background:var(--sunk);border-radius:2px}
.h4-bar i{display:block;width:8px;height:14px;border-radius:1px}
.h4-bar i.off{background:#4a4844}
.h4-bar i.on.ok{background:#5fa83a}.h4-bar i.on.mid{background:#f0a818}.h4-bar i.on.low{background:#d8352a}
.h4-pct{margin-left:7px;color:var(--text)}
.h4-bar-na{color:var(--ambar);font-style:italic}
/* ---------- ayuda ---------- */
.cm-explica{display:flex;flex-wrap:wrap;gap:var(--e3);align-items:center;margin-top:var(--e2)}
.cm-explica svg{max-width:100%%;height:auto}
.cm-ley{display:flex;flex-direction:column;border-top:1px solid var(--line);max-width:760px}
.cm-ley>div{display:grid;grid-template-columns:minmax(180px,220px) 1fr;gap:.5rem var(--e3);padding:var(--e2) 0;border-bottom:1px solid var(--line);
  font-size:1.02rem;line-height:1.55;color:var(--muted)}
@media (max-width:640px){.cm-ley>div{grid-template-columns:1fr}}
.cm-ley>div b{color:var(--text)}
.cm-pasos{list-style:none;margin:var(--e2) 0 0 0;padding:0;max-width:760px;counter-reset:p;border-top:1px solid var(--line)}
.cm-pasos li{counter-increment:p;display:grid;grid-template-columns:3rem 1fr;padding:var(--e2) 0;border-bottom:1px solid var(--line);
  font-size:1.0625rem;line-height:1.55;color:var(--muted);margin:0}
.cm-pasos li::before{content:counter(p);font-family:var(--head);font-size:1.6rem;font-weight:600;color:var(--text);line-height:1.1}
.cm-pasos li b{color:var(--text)}
/* ---------- pie ---------- */
.cm-footer{margin-top:var(--e5);padding-top:var(--e2);border-top:1px solid var(--line);font-size:.95rem;line-height:1.55;color:var(--faint);max-width:80ch}
.cm-footer b{color:var(--muted);margin-right:.4rem}
[data-testid="stAlert"] p{font-size:1rem}
.stApp p code,.stApp li code{color:var(--text) !important;background:var(--s2) !important;font-size:.9em;padding:.1rem .35rem;border-radius:3px;white-space:nowrap}
</style>
""" % {**_T, **NIVEL_COLOR}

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
    """Logotipo de cubitos + nombre en letra legible (los cubos quedan solo en el logotipo)."""
    return (f'<div class="cm-marca">{logo_svg(44)}<div><b>Climanchu</b>'
            '<small>Frío y viento a 3 km · Cordillera Blanca, Áncash</small></div></div>')


def logo_data_uri() -> str:
    import base64
    return "data:image/svg+xml;base64," + base64.b64encode(logo_svg(64).encode("utf-8")).decode("ascii")


def source_html(source: str, rango: str, seconds: float | None) -> str:
    """Rótulo de la fuente del pronóstico, en palabras de la usuaria. Lo técnico va en el tooltip (title)."""
    extra = f" El modelo tardó {seconds:.0f} s." if seconds else ""
    if source == "demo":
        tec = ("Pronóstico global GFS real, del reto de la Hackathon IA PUCP 2026 (julio 2024), afinado a 3 km por "
               "el modelo Climanchu." + extra)
        chip = (f'<span class="cm-pill demo" title="{tec}"><b>Datos de demostración</b> · ejemplo real de julio 2024, '
                'no es el pronóstico de hoy</span>')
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
    import html as _h
    txt = _h.escape(nivel + (f" · {desc}" if desc else ""))
    tip = _h.escape(AYUDA_NIVEL.get(clase, ""), quote=True)
    return f'<span class="cm-niv {clase}" title="{tip}"><i aria-hidden="true">{_h.escape(sym)}</i>{txt}</span>'


# Glosario de una línea (tooltips y «Cómo se lee»)
GLOSARIO = {
    "empate": "Empate técnico: el riesgo es casi igual al de la siguiente comunidad; el orden entre ambas puede invertirse.",
    "umbral": "Cerca del umbral: con el margen de error del modelo, el nivel podría cambiar. Confirmar en campo.",
    "exposicion": "Exposición destacada: helada, frío (≤ 4 °C) o viento fuerte (≥ 25 km/h) previstos en la ventana.",
    "ventana": "Ventana evaluada: el periodo de horas (24 o 48) que se revisa, desde la hora elegida.",
    "comprometido": "Comprometido: ya reservado para otro uso; no está libre.",
    "neto": "Neto: lo que queda libre en almacén (disponible − comprometido).",
}


def tag_html(texto: str, clave: str, warn: bool = False) -> str:
    """Marca pequeña con tooltip de una línea (`clave` en GLOSARIO)."""
    import html as _h
    return (f'<span class="cm-tag{" warn" if warn else ""} cm-def" title="{_h.escape(GLOSARIO[clave], quote=True)}">'
            f'{_h.escape(texto)}</span>')


def explica_svg() -> str:
    """Esquema 27 km → 3 km con cubitos: un bloque global de un solo valor se abre en celdas de 3 km."""
    s = 17
    izq = _cube(70, 40, 40, "#a39d93", "#8a857c")
    tonos = ["#eef4fa", "#8fd3ff", "#5b9bd5", "#b98be0", "#8fd3ff", "#5fa83a", "#5b9bd5", "#7fa9cf", "#eef4fa"]
    der = "".join(_cube(300 + (c - r) * s, 30 + (c + r) * s / 2 - (k % 3) * 5, s, tonos[k], tonos[k])
                  for k, (r, c) in enumerate((r, c) for r in range(3) for c in range(3)))
    txt = ('<text x="70" y="148" text-anchor="middle" fill="#f3efe8" font-size="14" font-weight="700">GFS global ≈27 km</text>'
           '<text x="70" y="166" text-anchor="middle" fill="#d2ccc2" font-size="13">un solo valor por bloque</text>'
           '<text x="300" y="148" text-anchor="middle" fill="#f3efe8" font-size="14" font-weight="700">Climanchu ≈3 km</text>'
           '<text x="300" y="166" text-anchor="middle" fill="#d2ccc2" font-size="13">un valor por celda (esquema)</text>'
           '<path d="M150 80 H220" stroke="#eee7da" stroke-width="3"/><path d="M220 70 L236 80 L220 90 Z" fill="#eee7da"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-24 0 428 176" width="428" height="176" role="img" '
            f'font-family="Atkinson Hyperlegible Next, system-ui, sans-serif" shape-rendering="crispEdges" '
            f'aria-label="Esquema: un bloque del pronóstico global de unos 27 km, con un solo valor, se abre en '
            f'celdas de 3 km con valores distintos">{izq}{der}{txt}</svg>')
