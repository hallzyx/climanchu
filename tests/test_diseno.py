"""Sistema de diseño: tokens únicos, sin colores sueltos, naranja de marca ≠ ámbar del semáforo (también con
daltonismo), un solo set de iconos, motivos andinos válidos y la página /diseno."""
import re
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import motivos as mv  # noqa: E402
from app import styles  # noqa: E402
from app import tokens as tk  # noqa: E402

COLOR_SUELTO = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(")


def _partes_css():
    css = styles.CSS
    ini = css.index(":root{")
    fin = css.index("\n}\n", ini)
    return css[ini:fin], css[fin:]


# ----------------------------------------------------------------------------- tokens únicos
def test_css_sin_colores_sueltos_fuera_de_los_tokens():
    _, resto = _partes_css()
    sueltos = COLOR_SUELTO.findall(resto)
    assert not sueltos, f"colores fuera de :root (usar var(--…) de app/tokens.py): {sueltos[:5]}"


def test_toda_variable_usada_esta_definida_en_root():
    raiz, resto = _partes_css()
    definidas = set(re.findall(r"--([a-z0-9-]+):", raiz))
    usadas = set(re.findall(r"var\(--([a-z0-9-]+)\)", resto))
    assert usadas - definidas == set()
    for k in tk.TOKENS:                                    # cada color de TOKENS llega al CSS
        assert f"--{k.replace('_', '-')}:{tk.TOKENS[k]};" in raiz


def test_paginas_no_usan_colores_sueltos_en_estilos_en_linea():
    for f in list((ROOT / "app" / "paginas").glob("*.py")) + [ROOT / "app" / "recursos_view.py"]:
        for m in re.finditer(r'style="([^"]*)"', f.read_text(encoding="utf-8")):
            assert not COLOR_SUELTO.search(m.group(1)), (f.name, m.group(1))


def test_config_streamlit_copia_los_tokens():
    tema = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    T = tk.TOKENS
    assert (tema["backgroundColor"], tema["secondaryBackgroundColor"], tema["textColor"], tema["primaryColor"],
            tema["linkColor"], tema["borderColor"]) == (T["bg"], T["s2"], T["text"], T["naranja"], T["naranja_t"],
                                                        T["line2"])


def test_gris_mas_oscuro_que_la_version_anterior():
    def lum(h):
        return sum(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    assert lum(tk.TOKENS["bg"]) < lum("#2a2927")


def test_movimiento_corto_y_respeta_reducir_movimiento():
    for v in tk.DURACION.values():
        assert int(v.removesuffix("ms")) <= 200
    assert "prefers-reduced-motion:reduce" in styles.CSS


# ----------------------------------------------------------------------------- naranja ≠ ámbar
_CVD = {
    "normal": None,
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def _lin(h):
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def _lab(rgb):
    r, g, b = rgb
    x, y, z = (.4124 * r + .3576 * g + .1805 * b) / .95047, .2126 * r + .7152 * g + .0722 * b, \
        (.0193 * r + .1192 * g + .9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


def _delta_e(a, b, vision):
    m = _CVD[vision]

    def sim(h):
        c = _lin(h)
        return c if m is None else [max(0.0, min(1.0, sum(m[i][j] * c[j] for j in range(3)))) for i in range(3)]
    la, lb = _lab(sim(a)), _lab(sim(b))
    return sum((p - q) ** 2 for p, q in zip(la, lb)) ** 0.5


@pytest.mark.parametrize("vision", list(_CVD))
@pytest.mark.parametrize("marca,ambar", [("naranja", "relleno"), ("naranja_t", "texto"), ("naranja_t", "relleno"),
                                         ("naranja", "texto")])
def test_naranja_de_marca_se_distingue_del_ambar_tambien_con_daltonismo(vision, marca, ambar):
    a = tk.NIVEL_RELLENO["ambar"] if ambar == "relleno" else tk.NIVEL_COLOR["ambar"]
    assert _delta_e(tk.TOKENS[marca], a, vision) >= 15


@pytest.mark.parametrize("vision", list(_CVD))
def test_naranja_de_marca_tampoco_se_confunde_con_el_rojo(vision):
    assert _delta_e(tk.TOKENS["naranja"], tk.NIVEL_RELLENO["rojo"], vision) >= 12
    assert _delta_e(tk.TOKENS["naranja_t"], tk.NIVEL_COLOR["rojo"], vision) >= 12


def test_naranja_no_codifica_riesgo_ni_el_ambar_decora():
    marca = {tk.TOKENS[k] for k in ("naranja", "naranja_t", "naranja_h", "naranja_o")}
    assert not marca & (set(tk.NIVEL_COLOR.values()) | set(tk.NIVEL_RELLENO.values()))
    _, resto = _partes_css()
    for regla in re.findall(r"\.cm-(?:niv|nodo)[^{]*\{[^}]*\}", resto):      # niveles y nodos de ruta: sin naranja…
        if ".term" not in regla:                                                # …salvo los extremos de la ruta
            assert "--naranja" not in regla, regla
    for sel in (".cm-sim", ".cm-pill.demo", ".cm-origen", ".st-key-cm_fuente::after"):   # rótulos y motivos: sin ámbar
        for regla in re.findall(re.escape(sel) + r"[^{]*\{[^}]*\}", resto):
            assert "--ambar" not in regla, regla


def test_naranja_texto_cumple_aa_en_todos_los_grises():
    def lum(h):
        c = _lin(h)
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    for f in ("bg", "s1", "s2", "sunk"):
        la, lb = sorted((lum(tk.TOKENS["naranja_t"]), lum(tk.TOKENS[f])), reverse=True)
        assert (la + .05) / (lb + .05) >= 4.5, f


# ----------------------------------------------------------------------------- iconos
APP_PY = [p for p in (ROOT / "app").rglob("*.py") if p.name != "tokens.py"]


def test_un_solo_set_de_iconos_desde_los_tokens():
    for f in APP_PY:
        t = f.read_text(encoding="utf-8")
        assert ":material/" not in t, f"{f.name}: usar styles.ic(clave) (app/tokens.py: ICONOS)"
        for clave in re.findall(r'\bic\("([a-z0-9_]+)"\)', t) + re.findall(r'icono_html\("([a-z0-9_]+)"', t):
            assert clave in tk.ICONOS, (f.name, clave)
    assert len(set(tk.ICONOS.values())) == len(tk.ICONOS)
    assert all(re.fullmatch(r"[a-z0-9_]+", v) for v in tk.ICONOS.values())


def test_sin_emojis_ni_simbolos_sueltos_como_iconos():
    sueltos = re.compile("[△✕✓⚠\U0001F300-\U0001FAFF]")      # △ ✕ ✓ ⚠ y emojis
    for f in APP_PY:
        assert not sueltos.search(f.read_text(encoding="utf-8")), f.name
    assert not sueltos.search(styles.CSS)


def test_simbolos_de_nivel_siguen_junto_al_color_y_el_texto():
    for sym, nivel in (("!!", "ROJO"), ("!", "ÁMBAR"), ("o", "VERDE")):
        h = styles.nivel_html("rojo", sym, nivel)
        assert f">{sym}</i>" in h and nivel in h


# ----------------------------------------------------------------------------- motivos andinos
@pytest.mark.parametrize("svg", [mv.chakana(40), mv.guarda(), mv.zigzag()])
def test_motivos_son_svg_validos_y_usan_colores_de_los_tokens(svg):
    ET.fromstring(svg)
    permitidos = {v.lower() for v in tk.TOKENS.values()}
    for c in re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]{6})"', svg):
        assert c.lower() in permitidos, c


def test_esquema_27_a_3_km_es_svg_valido():
    ET.fromstring(styles.explica_svg())


def test_motivos_no_van_detras_de_texto_corrido():
    _, resto = _partes_css()
    for sel in (".cm-p", ".cm-lead", ".cm-why", ".cm-callout", ".cm-small", ".cm-t"):
        for regla in re.findall(re.escape(sel) + r"\{[^}]*\}", resto):
            assert "--m-" not in regla, regla


# ----------------------------------------------------------------------------- página /diseno
def test_pagina_diseno_carga_sin_excepciones_y_muestra_tokens():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=180)
    at.run()
    hashes = [h for h, i in at._registered_pages.items() if i.get("url_pathname") == "diseno"]
    assert hashes
    at._page_hash = hashes[0]
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    h = "\n".join(m.value for m in at.markdown)
    assert "Sistema de diseño" in h and tk.TOKENS["naranja"] in h and tk.NIVEL_RELLENO["ambar"] in h
    for nombre, _, _ in mv.CATALOGO:
        assert nombre in h
    assert "PENDIENTE" in h and "sin riesgo" in h
    assert list(at._registered_pages.values())[-1]["url_pathname"] == "diseno"      # última en la navegación


# ----------------------------------------------------------------------------- respiración (CLAUDE.md, regla 1)
REM = 17                                                    # 1rem = 17 px (config.toml)


def _px(valor: str) -> float:
    v = valor.strip()
    return float(v[:-3]) * REM if v.endswith("rem") else float(v[:-2])


def test_respiracion_minimos_entre_bloques():
    r = tk.RESPIRACION
    assert _px(r["aire-cabecera"]) >= 40 and _px(r["aire-bloque"]) >= 40 and _px(r["aire-pie"]) >= 64
    assert 24 <= _px(r["aire-grupo"]) <= 40 and _px(r["aire-columna"]) >= 24
    assert 16 <= _px(r["aire-fila"]) <= 24 and 8 <= _px(r["aire-linea"]) <= 12
    raiz, _ = _partes_css()
    for k, v in r.items():
        assert f"--{k}:{v};" in raiz


# Bloques de página: sus márgenes verticales salen SIEMPRE de los tokens de respiración (o son 0).
BLOQUES = (".stApp .cm-h1", ".stApp .cm-h2", ".stApp .cm-sep", ".cm-top3", ".cm-top3.cm-franja3", ".cm-kpis",
           ".cm-tw", ".cm-footer", ".cm-ds-grid", ".st-key-cm_mapa", ".st-key-cm_siguiente", ".st-key-ini_cta",
           ".st-key-ruta_linea", ".st-key-rec_cab", ".st-key-rec_ficha", '.stApp [data-testid="stExpander"]')


TITULOS = {".stApp .cm-h1", ".stApp .cm-h2"}


def _reglas(sel: str, css: str) -> list[str]:
    return re.findall(r"(?:^|[}\n])" + re.escape(sel) + r"\{([^}]*)\}", css)


def test_bloques_de_pagina_usan_los_tokens_de_respiracion():
    _, resto = _partes_css()
    for sel in BLOQUES:
        reglas = _reglas(sel, resto)
        assert reglas, sel
        for cuerpo in reglas:
            for prop, val in re.findall(r"(margin(?:-top|-bottom)?):([^;}]*)", cuerpo):
                partes = val.replace("!important", "").split()
                vert = partes if prop != "margin" else [partes[0], partes[2 if len(partes) > 2 else 0]]
                if sel in TITULOS:                  # un título va pegado a SU contenido: solo cuenta el aire de arriba
                    vert = [] if prop == "margin-bottom" else vert[:1]
                for v in vert:
                    assert v == "0" or "var(--aire-" in v, (sel, prop, val)


def test_franja_de_inicio_respira_por_dentro():
    _, resto = _partes_css()
    fila = _reglas(".cm-franja3 .cm-fila", resto)[0]
    assert "gap:var(--aire-linea)" in fila and "padding:var(--aire-fila) var(--aire-columna)" in fila


def test_sin_compactacion_acotada_a_una_pagina():
    _, resto = _partes_css()
    assert ":has(.cm-" not in resto and "cm-inicio" not in resto
    assert not re.search(r"\.stApp:has\([^)]*\)\s*\.(?:st-key|cm-)", resto)


def test_altura_del_mapa_sale_de_token():
    _, resto = _partes_css()
    assert "height:var(--mapa-alto) !important" in resto and "100vh - 128px" not in resto
    assert _px(re.search(r"clamp\((\d+px)", tk.LIENZO["mapa-alto"]).group(1)) >= 520
