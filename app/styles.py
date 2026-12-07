"""Estilo "cubitos" para el armazón de Streamlit y logotipo propio hecho de cubos isométricos (SVG)."""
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
# Interfaz: Atkinson Hyperlegible Next (diseñada para baja visión; cifras y letras inconfundibles: 0/O, 1/l/I).
# Títulos: Space Grotesk. Los cubitos y la letra pixelada quedan SOLO dentro del mapa 3D y en el logotipo.
FONT_BODY = "Atkinson Hyperlegible Next"
FONT_HEAD = "Space Grotesk"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;500;700'
         '&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet">')

# Colores de nivel (texto sobre fondo oscuro, contraste AA ≥ 4,5:1; ver tests/test_paginas.py)
NIVEL_COLOR = {"rojo": "#ff8a7a", "ambar": "#ffc94d", "verde": "#7fd67a", "pend": "#c9d0dc"}

CSS = """
<style>
:root{
  --bg:#0b0f17; --s1:#121a27; --s2:#19222f; --s3:#202b3b; --line:#2e3a4d; --line2:#41506a;
  --text:#eef2f7; --muted:#b9c3d2; --faint:#8f9bb0; --ice:#8fd3ff; --gold:#ffcc33;
  --rojo:#ff8a7a; --rojo-bg:#3b1714; --ambar:#ffc94d; --ambar-bg:#352a0e; --verde:#7fd67a; --verde-bg:#13301a;
  --pend:#c9d0dc; --pend-bg:#262c3a;
  --body:"Atkinson Hyperlegible Next","Atkinson Hyperlegible",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --head:"Space Grotesk","Atkinson Hyperlegible Next",system-ui,sans-serif;
}
html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--bg) !important}
.stApp{font-family:var(--body)}
.stApp p,.stApp li,.stApp label,.stApp input,.stApp button,.stApp td,.stApp th{font-family:var(--body)}
.stApp h1,.stApp h2,.stApp h3{font-family:var(--head) !important;letter-spacing:-.01em}
[data-testid="stDecoration"],footer,[data-testid="stAppDeployButton"],#MainMenu,[data-testid="stMainMenu"]{display:none !important}
/* contenedor principal: aire a los lados, ancho de lectura en las páginas de texto */
.block-container,[data-testid="stMainBlockContainer"]{padding:4.75rem 1.5rem 2.5rem 1.5rem !important;max-width:1360px !important;margin:0 auto}
@media (max-width:640px){.block-container,[data-testid="stMainBlockContainer"]{padding:4.5rem 1rem 2rem 1rem !important}}
/* foco visible con teclado en todo */
.stApp a:focus-visible,.stApp button:focus-visible,.stApp input:focus-visible,.stApp [role="radio"]:focus-visible,
.stApp [role="tab"]:focus-visible,.stApp [role="slider"]:focus-visible,.stApp label:focus-within{
  outline:3px solid var(--gold) !important;outline-offset:2px !important}
/* objetivos táctiles ≥ 44 px */
.stApp .stButton button,.stApp .stDownloadButton button,.stApp [data-testid="stPageLink"] a,
.stApp [data-baseweb="tab"]{min-height:44px}
.stApp [data-testid="stRadioOption"]{min-height:44px;align-items:center}
.stApp [data-testid="stNumberInputContainer"],.stApp [data-baseweb="select"]>div{min-height:44px}
.stApp [data-baseweb="tab"] p,.stApp [role="tab"] p{font-size:1.05rem !important;font-weight:600}
.stApp [role="tab"]{min-height:44px;padding:0 .9rem}
/* en móvil la navegación se pliega en el menú lateral: el botón dice "Menú" (no solo una flecha) */
[data-testid="stExpandSidebarButton"]{min-height:44px;padding:0 .8rem !important;border:1px solid var(--line2) !important;border-radius:8px !important;color:var(--text) !important}
[data-testid="stExpandSidebarButton"]::after{content:"Menú";font-family:var(--body);font-size:1rem;font-weight:600;margin-left:.35rem;color:var(--text)}
/* ---------- barra de la app (logotipo, fuente del pronóstico y modo) ---------- */
.st-key-cm_barra{border-bottom:1px solid var(--line);padding-bottom:.6rem;margin-bottom:.4rem;gap:.75rem 1.25rem !important}
.cm-marca{display:flex;align-items:center;gap:.7rem}
.cm-marca b{font-family:var(--head);font-size:1.45rem;font-weight:700;color:var(--text);letter-spacing:-.01em;line-height:1}
.cm-marca small{display:block;font-size:.9rem;color:var(--muted);margin-top:.2rem}
.cm-fuente{display:flex;flex-wrap:wrap;gap:.4rem .6rem;align-items:center}
.cm-pill{display:inline-block;font-size:.92rem;line-height:1.3;padding:.35rem .7rem;border-radius:999px;
  background:var(--s2);border:1px solid var(--line2);color:var(--text)}
.cm-pill.demo{background:#3a2412;border-color:#d98a4a;color:#ffe2c9}
.cm-pill.live{background:#15301b;border-color:#5fa83a;color:#d8f5cf}
.cm-pill b{font-weight:700}
.st-key-cm_modo [data-testid="stBaseButton-segmented_control"],.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"]{min-height:44px;padding:0 1rem}
.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"]{background:#1d3a52 !important;border-color:var(--ice) !important;color:var(--text) !important}
.st-key-cm_modo [data-testid="stBaseButton-segmented_controlActive"] p{color:var(--text) !important;font-weight:700}
/* ---------- títulos de página: pregunta + una línea de contexto ---------- */
.cm-h1{font-family:var(--head);font-size:clamp(1.5rem,1.05rem + 1.6vw,2.2rem);font-weight:700;color:var(--text);line-height:1.15;margin:.6rem 0 .3rem 0}
.cm-lead{font-size:1.06rem;line-height:1.55;color:var(--muted);max-width:68ch;margin:0 0 .8rem 0}
.cm-lead b{color:var(--text)}
.stApp .cm-h2{font-family:var(--head);font-size:1.3rem !important;padding:0 !important;font-weight:600;color:var(--text);margin:1.6rem 0 .3rem 0;line-height:1.25}
.cm-p{font-size:1rem;line-height:1.6;color:var(--muted);max-width:70ch}
.cm-p b{color:var(--text)}
.cm-small{font-size:.9rem;line-height:1.5;color:var(--muted)}
/* ---------- nivel: color + símbolo + texto (nunca solo color) ---------- */
.cm-niv{display:inline-flex;align-items:center;gap:.45rem;font-weight:700;font-size:.92rem;line-height:1;padding:.32rem .6rem .32rem .35rem;
  border-radius:6px;border:1px solid;white-space:nowrap}
.cm-niv i{font-style:normal;display:inline-flex;align-items:center;justify-content:center;min-width:1.5rem;height:1.5rem;border-radius:4px;
  font-family:var(--head);font-size:.9rem;font-weight:700}
.cm-niv.rojo{color:var(--rojo);background:var(--rojo-bg);border-color:#a8443a}.cm-niv.rojo i{background:#d8352a;color:#fff}
.cm-niv.ambar{color:var(--ambar);background:var(--ambar-bg);border-color:#9a7418}.cm-niv.ambar i{background:#f0a818;color:#1a1000}
.cm-niv.verde{color:var(--verde);background:var(--verde-bg);border-color:#3f7a35}.cm-niv.verde i{background:#3f9a3a;color:#fff}
.cm-niv.pend{color:var(--pend);background:repeating-linear-gradient(135deg,#262c3a 0 6px,#1d2230 6px 12px);border-color:#6b7385}
.cm-niv.pend i{background:#6b7280;color:#fff}
@media (max-width:640px){.cm-niv{white-space:normal;line-height:1.25;max-width:100%}}
.cm-tag{display:inline-block;font-size:.85rem;line-height:1.2;padding:.25rem .55rem;border-radius:6px;background:var(--s3);color:var(--text);border:1px solid var(--line2)}
.cm-tag.warn{background:#352a0e;border-color:#9a7418;color:#ffe7a8}
/* ---------- tarjetas ---------- */
.cm-card{background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:1rem 1.1rem;height:100%}
.cm-top3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.9rem;margin:.4rem 0 .6rem 0}
@media (max-width:900px){.cm-top3{grid-template-columns:1fr}}
.cm-top3 .cm-card{display:flex;flex-direction:column;gap:.45rem;border-left:5px solid var(--line2)}
.cm-top3 .cm-card.rojo{border-left-color:#d8352a}.cm-top3 .cm-card.ambar{border-left-color:#f0a818}
.cm-top3 .cm-card.verde{border-left-color:#3f9a3a}.cm-top3 .cm-card.pend{border-left-color:#8f97a6}
.cm-rank{font-family:var(--head);font-size:.95rem;font-weight:600;color:var(--muted)}
.cm-name{font-family:var(--head);font-size:1.25rem;font-weight:700;color:var(--text);line-height:1.2}
.cm-why{font-size:1rem;line-height:1.5;color:var(--text)}
.cm-meta{font-size:.92rem;line-height:1.45;color:var(--muted)}
.cm-meta b{color:var(--text);font-weight:600}
.cm-callout{background:var(--s1);border:1px solid var(--line);border-left:5px solid var(--ice);border-radius:8px;padding:.8rem 1rem;
  font-size:.98rem;line-height:1.55;color:var(--text)}
.cm-callout.warn{border-left-color:var(--gold);background:#221d0c}
.cm-callout.err{border-left-color:#ff6b5e;background:#2b1210}
.cm-callout b.t{display:block;font-family:var(--head);font-size:1.02rem;margin-bottom:.2rem}
.cm-callout ul{margin:.3rem 0 0 1.1rem;padding:0}.cm-callout li{margin:.1rem 0}
.cm-sim{display:inline-block;font-weight:700;font-size:.9rem;color:#1a1000;background:var(--gold);border-radius:6px;padding:.3rem .6rem}
.cm-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:.8rem;margin:.6rem 0}
.cm-kpi{background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:.8rem 1rem}
.cm-kpi span{display:block;font-size:.9rem;color:var(--muted)}
.cm-kpi b{display:block;font-family:var(--head);font-size:1.6rem;font-weight:700;color:var(--text);line-height:1.2;margin-top:.15rem;font-variant-numeric:tabular-nums}
.cm-kpi b.na{font-family:var(--body);font-size:1.05rem;font-style:italic;color:var(--ambar)}
.cm-kpi ol{margin:.3rem 0 0 1.2rem;padding:0;font-weight:600;color:var(--text);line-height:1.5}
.cm-kpi small{display:block;font-size:.85rem;color:var(--muted);margin-top:.2rem}
/* botones: el principal es el único llamado a la acción de cada página */
.stApp [data-testid="stBaseButton-primary"],.stApp .stDownloadButton button[kind="primary"],
.stApp [data-testid="stPageLink"] a.cm-cta{background:var(--ice) !important;border-color:var(--ice) !important;color:#08121c !important}
.stApp [data-testid="stBaseButton-primary"] p,.stApp .stDownloadButton button[kind="primary"] p{color:#08121c !important;font-weight:700;font-size:1.02rem}
.stApp [data-testid="stBaseButton-primary"]:hover{background:#b5e3ff !important}
.stApp [data-testid="stBaseButton-secondary"]{background:var(--s2) !important;border-color:var(--line2) !important}
.stApp [data-testid="stBaseButton-secondary"] p{font-weight:600}
/* enlace de página con aspecto de botón principal (M4) */
.st-key-cm_siguiente [data-testid="stPageLink"] a{background:var(--ice) !important;border-radius:8px;padding:.55rem 1.1rem;display:inline-flex}
.st-key-cm_siguiente [data-testid="stPageLink"] a p,.st-key-cm_siguiente [data-testid="stPageLink"] a span{color:#08121c !important;font-weight:700;font-size:1.02rem}
.st-key-cm_siguiente [data-testid="stPageLink"] a:hover{background:#b5e3ff !important}
/* botón de copiar de los recuadros de código: siempre visible (no solo al pasar el ratón) */
[data-testid="stCode"] div:has([data-testid="stElementToolbarButton"]),[data-testid="stCode"] button{opacity:1 !important;visibility:visible !important}
/* ---------- mapa 3D: el componente NO cambia; solo se respeta su alto de siempre ---------- */
iframe[title="st.iframe"],[data-testid="stIFrame"],.stIFrame iframe,[data-testid="stCustomComponentV1"]{height:max(600px, calc(100vh - 128px)) !important;border:0}
.stElementContainer:has(> iframe.stIFrame){height:auto !important;flex:0 0 auto !important}
.stElementContainer:has(iframe[srcdoc*="cm-cierra-menu"]){display:none !important}
.cm-maphint{font-size:.9rem;color:var(--muted);margin:.2rem 0 .3rem 0}
/* ---------- ruta tipo metro: una estación por comunidad, la línea solo indica ORDEN ---------- */
.st-key-ruta_linea{gap:0 !important}
[class*="st-key-ruta_est_"]{position:relative;padding:0 0 1.1rem 0}
[class*="st-key-ruta_est_"]::before{content:"";position:absolute;left:25px;top:0;bottom:0;width:6px;background:var(--ice);border-radius:3px;opacity:.85}
.st-key-ruta_est_ini::before{top:30px}
.st-key-ruta_est_fin::before{bottom:auto;height:30px}
.cm-est{display:flex;gap:1rem;align-items:flex-start}
.cm-nodo{flex:0 0 56px;display:flex;justify-content:center;position:relative;z-index:1}
.cm-nodo span{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;
  font-family:var(--head);font-weight:700;font-size:1.15rem;border:4px solid var(--bg);box-shadow:0 0 0 3px var(--ice)}
.cm-nodo.rojo span{background:#d8352a;color:#fff}.cm-nodo.ambar span{background:#f0a818;color:#1a1000}
.cm-nodo.verde span{background:#3f9a3a;color:#fff}
.cm-nodo.pend span{background:repeating-linear-gradient(135deg,#6b7280 0 5px,#4b5260 5px 10px);color:#fff}
.cm-nodo.term span{width:30px;height:30px;background:var(--bg);box-shadow:0 0 0 5px var(--ice);margin:7px}
.cm-est-body{flex:1;min-width:0;background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:.8rem 1rem}
.cm-est-body.term{background:transparent;border:0;padding:.6rem 0}
.cm-est-h{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem .7rem;margin-bottom:.35rem}
.cm-est-dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:.3rem 1.2rem;margin-top:.45rem}
.cm-est-dl div{font-size:.95rem;line-height:1.45;color:var(--muted)}
.cm-est-dl b{display:block;color:var(--text);font-weight:600}
.cm-est-dl .na{color:var(--ambar);font-style:italic}
[class*="st-key-ruta_est_"] .stButton{padding-left:72px}
@media (max-width:640px){
  [class*="st-key-ruta_est_"]::before{left:19px}
  .cm-nodo{flex-basis:44px}.cm-nodo span{width:38px;height:38px;font-size:1rem}
  .cm-est{gap:.6rem}[class*="st-key-ruta_est_"] .stButton{padding-left:54px}
}
/* ---------- recursos ---------- */
.cm-ficha-h{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem .8rem;margin-bottom:.4rem}
ul.cm-req{list-style:none !important;margin:.3rem 0 0 0 !important;padding:0 !important;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.4rem}
ul.cm-req li{margin:0 !important;display:flex;flex-wrap:wrap;justify-content:space-between;gap:.25rem .75rem;background:var(--s2);padding:.45rem .7rem;border-radius:6px;font-size:.95rem}
.cm-req b{color:var(--text);font-variant-numeric:tabular-nums}
.cm-req b.na,.cm-t td.na{color:var(--ambar);font-weight:400;font-style:italic}
.cm-st{display:inline-block;font-weight:700;font-size:.85rem;padding:.2rem .5rem;border-radius:6px;white-space:nowrap}
.cm-st.ok{background:#15301b;color:#bff0b3;border:1px solid #3f7a35}
.cm-st.pend{background:#352a0e;color:#ffe7a8;border:1px solid #9a7418}
.st-key-rec_ficha,.st-key-rec_pp,.st-key-rec_inv{background:var(--s1) !important;border-radius:10px}
.stApp input:placeholder-shown{background:repeating-linear-gradient(135deg,#2a2410 0 6px,#1d190c 6px 12px) !important}
.stApp input::placeholder{color:#ffd970 !important;opacity:1 !important;font-style:italic}
.st-key-rec_ficha [data-testid="stNumberInputStepDown"],.st-key-rec_ficha [data-testid="stNumberInputStepUp"],
.st-key-rec_pp [data-testid="stNumberInputStepDown"],.st-key-rec_pp [data-testid="stNumberInputStepUp"]{display:none !important}
.st-key-rec_com div[role="radiogroup"]{gap:.5rem !important;flex-wrap:wrap}
.st-key-rec_com [data-testid="stRadioOption"]{margin:0 !important;padding:.45rem .8rem !important;border-radius:8px;
  border:1px solid var(--line2);background:var(--s1)}
.st-key-rec_com [data-testid="stRadioOption"]:has(input:checked){background:#1d3a52;border-color:var(--ice)}
/* tablas */
.cm-tw{overflow-x:auto;border:1px solid var(--line);border-radius:10px;background:var(--s1)}
.cm-t{width:100%;border-collapse:collapse;font-size:.95rem;font-variant-numeric:tabular-nums}
.cm-t td.na{white-space:nowrap}
.cm-t th,.cm-t td{padding:.6rem .8rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
.cm-t thead th{font-family:var(--head);font-size:.9rem;font-weight:600;color:var(--muted);background:var(--s2);white-space:nowrap}
.cm-t tbody th{color:var(--text);white-space:nowrap;font-weight:600}
.cm-t tr.pend{background:#1c1a12}
.cm-t tr.tot{background:var(--s2)}
.cm-t tr.tot th{font-family:var(--head)}
.cm-t td.falt{font-weight:700;color:#ffb3a6}
.cm-t td.falt.na{color:var(--ambar)}
.cm-t .note{font-size:.88rem;color:var(--muted);min-width:140px;white-space:normal}
.cm-t td,.cm-t th{overflow-wrap:anywhere}
abbr[title],[title].cm-def{text-decoration:underline dotted;text-underline-offset:3px;cursor:help}
.h4-bar{display:inline-flex;gap:2px;vertical-align:middle;padding:2px;background:#05070b;border-radius:4px}
.h4-bar i{display:block;width:8px;height:14px;border-radius:1px}
.h4-bar i.off{background:#2a3447}
.h4-bar i.on.ok{background:#5fa83a}.h4-bar i.on.mid{background:#f0a818}.h4-bar i.on.low{background:#d8352a}
.h4-pct{margin-left:7px;color:#fff}
.h4-bar-na{color:var(--ambar);font-style:italic}
/* ---------- ayuda: cubitos solo donde explican ---------- */
.cm-explica{display:flex;flex-wrap:wrap;gap:1.2rem;align-items:center;background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:1rem}
.cm-explica svg{max-width:100%;height:auto}
.cm-ley{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:.7rem}
.cm-ley div{background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:.8rem 1rem;font-size:.98rem;line-height:1.5;color:var(--muted)}
.cm-ley div .cm-niv{margin-bottom:.45rem}
/* ---------- pie ---------- */
.cm-footer{margin-top:2rem;padding-top:.9rem;border-top:1px solid var(--line);font-size:.9rem;line-height:1.5;color:var(--muted)}
.cm-footer b{color:var(--gold);margin-right:.4rem}
[data-testid="stAlert"] p{font-size:1rem}
</style>
"""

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
    izq = _cube(70, 40, 40, "#7fa9cf", "#5b7995")
    tonos = ["#eef4fa", "#8fd3ff", "#5b9bd5", "#b98be0", "#8fd3ff", "#5fa83a", "#5b9bd5", "#7fa9cf", "#eef4fa"]
    der = "".join(_cube(300 + (c - r) * s, 30 + (c + r) * s / 2 - (k % 3) * 5, s, tonos[k], tonos[k])
                  for k, (r, c) in enumerate((r, c) for r in range(3) for c in range(3)))
    txt = ('<text x="70" y="148" text-anchor="middle" fill="#eef2f7" font-size="14" font-weight="700">GFS global ≈27 km</text>'
           '<text x="70" y="166" text-anchor="middle" fill="#b9c3d2" font-size="13">un solo valor por bloque</text>'
           '<text x="300" y="148" text-anchor="middle" fill="#eef2f7" font-size="14" font-weight="700">Climanchu ≈3 km</text>'
           '<text x="300" y="166" text-anchor="middle" fill="#b9c3d2" font-size="13">un valor por celda (esquema)</text>'
           '<path d="M150 80 H220" stroke="#ffcc33" stroke-width="4"/><path d="M220 70 L236 80 L220 90 Z" fill="#ffcc33"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 176" width="380" height="176" role="img" '
            f'font-family="Atkinson Hyperlegible Next, system-ui, sans-serif" shape-rendering="crispEdges" '
            f'aria-label="Esquema: un bloque del pronóstico global de unos 27 km, con un solo valor, se abre en '
            f'celdas de 3 km con valores distintos">{izq}{der}{txt}</svg>')
