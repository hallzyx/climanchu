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


FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=Silkscreen:wght@400;700'
         '&family=Space+Grotesk:wght@400;500;700&display=swap" rel="stylesheet">')

SHELL_CSS = """
<style>
:root{--bg:#0b0f17;--panel:#182030;--hi:#3d4a63;--lo:#05070b;--gold:#ffcc33;--grass:#5fa83a;--grass2:#3f7a24;--ice:#8fd3ff;--snow:#eef4fa}
*{border-radius:0 !important}
html,body,.stApp,[data-testid="stAppViewContainer"]{background:var(--bg) !important}
.stApp{background-image:linear-gradient(rgba(255,255,255,.018) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.018) 1px,transparent 1px) !important;background-size:16px 16px !important}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer,[data-testid="stStatusWidget"]{display:none !important}
.block-container,[data-testid="stMainBlockContainer"]{padding:8px 14px 46px 14px !important;max-width:100% !important}
[data-testid="stVerticalBlock"]{gap:6px !important}
.cm-top{display:flex;align-items:center;gap:12px;min-height:54px}
.cm-word{font-family:"Press Start 2P",monospace;font-size:20px;color:var(--snow);letter-spacing:1px;text-shadow:3px 3px 0 #000,0 3px 0 #2a3447;line-height:1}
.cm-word span{color:var(--ice)}
.cm-tag{font-family:"Space Grotesk",sans-serif;font-size:12.5px;color:#aab5c8;margin-top:6px}
.cm-src{display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:flex-end;min-height:54px}
.cm-chip{font-family:"Silkscreen",monospace;font-size:12px;font-weight:700;color:#eef2f7;background:#202a3d;padding:6px 9px;
  border:3px solid;border-color:var(--hi) var(--lo) var(--lo) var(--hi);box-shadow:3px 3px 0 #000;white-space:nowrap}
.cm-chip.demo{background:#5a1f12;border-color:#ff9a6a #2a0d06 #2a0d06 #ff9a6a}
.cm-chip.live{background:#1f4d1a;border-color:#8fd86a #10260b #10260b #8fd86a}
.cm-chip small{font-family:"Space Grotesk",sans-serif;font-weight:400;font-size:11px;color:#c9d2e0}
.cm-footer{position:fixed;left:0;right:0;bottom:0;z-index:999;background:#141b28;border-top:3px solid #3d4a63;box-shadow:0 -3px 0 #000;
  padding:7px 14px;font-family:"Space Grotesk",sans-serif;font-size:12.5px;color:#eef2f7;text-align:center}
.cm-footer b{font-family:"Silkscreen",monospace;color:var(--gold);margin-right:6px}
/* selector de modo como bloques */
[data-testid="stRadio"] > label{display:none !important}
[data-testid="stRadio"] div[role="radiogroup"]{gap:8px !important;flex-wrap:nowrap}
[data-testid="stRadio"] div[role="radiogroup"] > label{margin:0 !important;padding:7px 12px !important;background:#2a3447;cursor:pointer;
  border:3px solid;border-color:#4c5a76 #070a10 #070a10 #4c5a76;box-shadow:3px 3px 0 #000}
[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked){background:var(--grass2);border-color:#8fd86a #1f3d10 #1f3d10 #8fd86a}
[data-testid="stRadio"] div[role="radiogroup"] > label > div:first-child{display:none !important}
[data-testid="stRadio"] div[role="radiogroup"] p{white-space:nowrap;font-family:"Silkscreen",monospace !important;font-size:13px !important;font-weight:700;color:#fff !important;text-transform:uppercase}
[data-testid="stAlert"]{border:3px solid #ff9a6a !important;box-shadow:4px 4px 0 #000;background:#2a1410 !important}
[data-testid="stAlert"] p{font-family:"Space Grotesk",sans-serif;color:#ffe3d6 !important}
/* el tablero 3D ocupa el alto disponible de la ventana */
iframe[title="st.iframe"],[data-testid="stIFrame"],.stIFrame iframe,[data-testid="stCustomComponentV1"]{height:max(600px, calc(100vh - 128px)) !important;border:0}
[data-testid="stSpinner"] p{font-family:"Silkscreen",monospace;color:#eef2f7}
</style>
"""

RECURSOS_CSS = """
<style>
/* ---------- Hito 4 · Recursos (bloques con bisel, sombras duras, esquinas rectas) ---------- */
.cm-jump{font-family:"Silkscreen",monospace;font-size:12px;font-weight:700;color:#1a1000 !important;background:var(--gold);padding:6px 9px;
  border:3px solid;border-color:#ffe9a0 #6a4a00 #6a4a00 #ffe9a0;box-shadow:3px 3px 0 #000;white-space:nowrap;text-decoration:none !important}
/* el contenedor del tablero se ajusta al alto real del iframe (sin hueco antes de Recursos) */
.stElementContainer:has(> iframe.stIFrame){height:auto !important;flex:0 0 auto !important}
.st-key-h4{margin-top:18px;padding-top:12px;border-top:4px solid #3d4a63;font-family:"Space Grotesk",sans-serif;color:#eef2f7}
.h4-anchor{position:relative;top:-10px}
.h4-px{font-family:"Press Start 2P",monospace;font-size:14px;color:var(--snow);text-shadow:2px 2px 0 #000}
.h4-title{font-size:15px;color:#c9d2e0;display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.h4-title .h4-px{font-size:17px}
.h4-demo{font-family:"Silkscreen",monospace;font-size:12px;font-weight:700;color:#fff;background:#5a1f12;padding:5px 9px;
  border:3px solid;border-color:#ff9a6a #2a0d06 #2a0d06 #ff9a6a;box-shadow:3px 3px 0 #000}
.h4-warn{background:#2a2410;border:3px solid;border-color:#ffd970 #4a3a08 #4a3a08 #ffd970;box-shadow:4px 4px 0 #000;padding:9px 12px;
  font-size:13.5px;line-height:1.45;color:#fff3cc}
.h4-warn b{font-family:"Silkscreen",monospace;color:var(--gold);margin-right:8px}
.h4-warn span{color:#e6dcb8;font-size:12.5px}
.h4-h2{display:flex;align-items:center;gap:10px;font-family:"Silkscreen",monospace;font-weight:700;font-size:15px;color:#eef2f7;
  text-transform:uppercase;margin:10px 0 2px 0}
.h4-h2 .h4-px{font-size:11px;background:var(--grass2);padding:5px 6px;border:3px solid;border-color:#8fd86a #1f3d10 #1f3d10 #8fd86a}
.h4-help{font-size:12.5px;color:#aab5c8;line-height:1.4;padding-bottom:10px}
.h4-help b{color:#eef2f7}
.h4-sub{font-family:"Silkscreen",monospace;font-size:11.5px;color:#aab5c8;text-transform:uppercase;margin-top:4px;line-height:1.35;margin-bottom:4px}
.h4-bien{font-size:13.5px;font-weight:700;color:#eef2f7}
/* tarjetas */
.st-key-h4 [data-testid="stVerticalBlockBorderWrapper"],.st-key-h4 [class*="st-key-h4_card_"],.st-key-h4_pp,.st-key-h4_inv,.st-key-h5{
  background:#182030 !important;border:3px solid !important;border-color:#4c5a76 #05070b #05070b #4c5a76 !important;box-shadow:4px 4px 0 #000 !important;padding:10px 12px !important}
.h4-card-h{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding-bottom:6px;border-bottom:3px solid #0b0f17}
.h4-name{font-family:"Press Start 2P",monospace;font-size:12px;color:var(--snow);text-shadow:2px 2px 0 #000;margin-right:4px;line-height:1.5}
.h4-sem{display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;font-family:"Press Start 2P",monospace;font-size:8px;color:#fff;
  border:3px solid;box-shadow:2px 2px 0 #000;text-shadow:1px 1px 0 #000}
.h4-sem.n0{background:#d8352a;border-color:#ff9a8a #5a0f0a #5a0f0a #ff9a8a}
.h4-sem.n1{background:#f0a818;border-color:#ffe08a #6a4500 #6a4500 #ffe08a;color:#1a1000;text-shadow:none}
.h4-sem.n2{background:#3f9a3a;border-color:#a5e894 #1a4a16 #1a4a16 #a5e894}
.h4-sem.n3{background:#6b7280;border-color:#c3c8d1 #2a2e36 #2a2e36 #c3c8d1}
.h4-semtxt{font-size:12px;color:#c9d2e0}
.h4-res{margin-top:4px;padding-top:6px;border-top:3px solid #0b0f17;font-size:13px}
.h4-pers{color:#c9d2e0;font-size:12.5px}
.h4-st{display:inline-block;font-family:"Silkscreen",monospace;font-size:11px;font-weight:700;padding:3px 6px;border:2px solid;box-shadow:2px 2px 0 #000;white-space:nowrap}
.h4-st.ok{background:#1f4d1a;border-color:#8fd86a #10260b #10260b #8fd86a;color:#fff}
.h4-st.pend{background:#4a3a08;border-color:#ffd970 #2a2004 #2a2004 #ffd970;color:#fff3cc}
.h4-req{list-style:none;margin:2px 0 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;gap:3px 10px}
.h4-req li{display:flex;justify-content:space-between;gap:6px;background:#0f1522;padding:3px 6px;border-left:3px solid #3d4a63;font-size:12.5px}
.h4-req b{color:#fff;font-variant-numeric:tabular-nums}
.h4-req b.na,.h4-t td.na{color:#ffd970;font-weight:400;font-style:italic}
.h4-av{margin-top:5px;font-size:12.5px;color:#cfe9ff;background:#10243a;border-left:4px solid var(--ice);padding:4px 7px}
.h4-err{margin-top:5px;font-size:12.5px;color:#ffe3d6;background:#3a1410;border:3px solid;border-color:#ff9a6a #2a0d06 #2a0d06 #ff9a6a;padding:5px 8px}
.h4-err b{font-family:"Silkscreen",monospace;color:#ffb38f;margin-right:6px}
/* widgets dentro de la sección */
.st-key-h4 [data-testid="stWidgetLabel"] p{font-size:12.5px !important;color:#c9d2e0 !important}
.st-key-h4 [data-testid="stNumberInputContainer"],.st-key-h4 [data-baseweb="select"]>div{border:3px solid !important;border-color:#05070b #4c5a76 #4c5a76 #05070b !important;background:#0b0f17 !important}
.st-key-h4 input{font-family:"Space Grotesk",sans-serif !important;font-variant-numeric:tabular-nums;color:#fff !important}
.st-key-h4 input:placeholder-shown{background:repeating-linear-gradient(135deg,#2a2410 0 6px,#1d190c 6px 12px) !important}
.st-key-h4 input::placeholder{color:#ffd970 !important;opacity:1 !important;font-style:italic;font-size:13px}
/* en fichas y cantidad por persona se escribe directo: sin botones +/− para que quepa "no registrado" */
.st-key-h4 [class*="st-key-h4_card_"] [data-testid="stNumberInputStepDown"],.st-key-h4 [class*="st-key-h4_card_"] [data-testid="stNumberInputStepUp"],
.st-key-h4_pp [data-testid="stNumberInputStepDown"],.st-key-h4_pp [data-testid="stNumberInputStepUp"]{display:none !important}
.st-key-h4 input{padding-left:8px !important;padding-right:4px !important}
.h4-invh{padding:2px 0 8px 0}
.st-key-h4 [data-testid="stNumberInputStepDown"],.st-key-h4 [data-testid="stNumberInputStepUp"]{background:#2a3447 !important}
.st-key-h4 [data-testid="stCheckbox"] p{font-size:13px !important;color:#eef2f7 !important}
.st-key-h4 .stButton button{font-family:"Silkscreen",monospace !important;font-weight:700;color:#1a1000 !important;background:var(--gold) !important;
  border:3px solid !important;border-color:#ffe9a0 #6a4a00 #6a4a00 #ffe9a0 !important;box-shadow:3px 3px 0 #000 !important}
.st-key-h4 .stButton button p{font-family:"Silkscreen",monospace !important;font-size:12px !important;font-weight:700;white-space:normal;line-height:1.25}
.st-key-h4 .stButton button:active{box-shadow:1px 1px 0 #000 !important;transform:translate(2px,2px)}
/* tablas */
.h4-tw{overflow-x:auto;border:3px solid;border-color:#4c5a76 #05070b #05070b #4c5a76;box-shadow:4px 4px 0 #000;background:#141b28}
.h4-t{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
.h4-t th,.h4-t td{padding:6px 9px;border-bottom:2px solid #0b0f17;text-align:left;vertical-align:middle}
.h4-t thead th{font-family:"Silkscreen",monospace;font-size:11.5px;font-weight:700;color:#0b0f17;background:#8fd3ff;text-transform:uppercase;white-space:nowrap}
.h4-t tbody th{color:#fff;white-space:nowrap}
.h4-t tr.pend{background:#211d10}
.h4-t tr.tot{background:#202a3d;border-top:3px solid #8fd3ff}
.h4-t tr.tot th{font-family:"Silkscreen",monospace}
.h4-t td.h4-falt{font-weight:700;color:#ffb38f}
.h4-t td.h4-falt.na{color:#ffd970}
.h4-t .h4-note{font-size:12px;color:#aab5c8;min-width:200px}
.h4-cob{white-space:nowrap}
.h4-bar{display:inline-flex;gap:2px;vertical-align:middle;padding:2px;background:#05070b;border:2px solid #3d4a63}
.h4-bar i{display:block;width:9px;height:14px}
.h4-bar i.off{background:#2a3447}
.h4-bar i.on.ok{background:#5fa83a;box-shadow:inset -2px -2px 0 #3f7a24}
.h4-bar i.on.mid{background:#f0a818;box-shadow:inset -2px -2px 0 #9a6a00}
.h4-bar i.on.low{background:#d8352a;box-shadow:inset -2px -2px 0 #7a1a12}
.h4-pct{margin-left:7px;color:#fff}
.h4-bar-na{color:#ffd970;font-style:italic}
/* hito 5 · ventana evaluada e informe PDF */
.st-key-h5{margin-top:14px !important;border-color:#8fd3ff #05070b #05070b #8fd3ff !important}
.st-key-h5_largo [data-testid="stRadio"] > label{display:flex !important}
.st-key-h5_largo [data-testid="stRadio"] div[role="radiogroup"] > label{padding:5px 10px !important}
.h5-inc{font-size:12.5px;color:#c9d2e0;line-height:1.45;background:#0f1522;border-left:4px solid #8fd3ff;padding:6px 9px}
.h5-inc b{font-family:"Silkscreen",monospace;color:#8fd3ff;margin-right:6px}
.h5-sim{display:inline-block;font-family:"Silkscreen",monospace;font-size:11px;font-weight:700;color:#1a1000;background:#ffcc33;
  border:2px solid #000;box-shadow:inset 4px 0 0 #b3261e,2px 2px 0 #000;padding:3px 8px}
.st-key-h4 .stDownloadButton button{font-family:"Silkscreen",monospace !important;font-weight:700;color:#06210a !important;
  background:#5fa83a !important;border:3px solid !important;border-color:#a5e894 #1f3d10 #1f3d10 #a5e894 !important;
  border-radius:0 !important;box-shadow:4px 4px 0 #000 !important;min-height:46px}
.st-key-h4 .stDownloadButton button p{font-family:"Silkscreen",monospace !important;font-size:13px !important;font-weight:700}
.st-key-h4 .stDownloadButton button:hover{background:#74c24a !important}
.st-key-h4 .stDownloadButton button:active{box-shadow:1px 1px 0 #000 !important;transform:translate(2px,2px)}
</style>
"""


DISCLAIMER = ("Estimación meteorológica de ~3 km. No sustituye a SENAMHI, a la evaluación EDAN "
              "ni a las decisiones de las autoridades.")


def footer_html() -> str:
    return f'<div class="cm-footer"><b>AVISO</b>{DISCLAIMER}</div>'


def topbar_html() -> str:
    return (f'<div class="cm-top">{logo_svg(48)}<div><div class="cm-word">CLIMAN<span>CHU</span></div>'
            '<div class="cm-tag">Frío y viento a 3 km · Cordillera Blanca, Áncash</div>'
            '</div></div>')


def source_html(source: str, rango: str, seconds: float | None) -> str:
    if source == "demo":
        chip = ('<span class="cm-chip demo">DATOS DE DEMOSTRACIÓN <small>· GFS real del reto, julio 2024 '
                '(no es el clima de hoy)</small></span>')
    else:
        nombre = {"open-meteo": "GFS en vivo (Open-Meteo)", "cache": "GFS en vivo (caché local)"}.get(source, source)
        chip = f'<span class="cm-chip live">FUENTE <small>· {nombre}</small></span>'
    extra = f' · modelo {seconds:.0f} s' if seconds else ""
    return (f'<div class="cm-src">{chip}<span class="cm-chip"><small>{rango}{extra}</small></span>'
            '<a class="cm-jump" href="#recursos" title="Ir a la sección Recursos (hito 4)">RECURSOS ↓</a></div>')
