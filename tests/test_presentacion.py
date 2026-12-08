"""Presentación de apertura del video (/ppt): contenido honesto, notas completas, CSS con tokens y modo grabación."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import ilustraciones as il  # noqa: E402
from app import presentacion as pr  # noqa: E402
from app import styles  # noqa: E402

# Idea de negocio en lenguaje de calle: estas palabras y cifras técnicas no van ni en las slides ni en las notas
# (están en el repositorio y la documentación).
PROHIBIDAS = ("gfs", "convolucional", "parámetro", "validación", "tablero", "mcp", "cpu", "0,48", "0,515",
              "12 modelos", "doce modelos", "6 s", "seis segundos", "reducción de escala", "downscaling", "puntaje",
              "27 km", "veintisiete", "3 km", "red neuronal", "cero coma")
# Única lista de cifras permitidas en lo visible: el D. S. (1 088 y su pie), hasta 22 °C, la fecha de los datos de
# demostración (julio de 2024) y los ordinales 1·2·3 de los pasos.
CIFRAS_VERIFICADAS = {"1 088", "009", "2025", "2027", "22", "2024", "1", "2", "3"}
NUMERO = re.compile(r"\d{1,3}(?:[ \u00a0]\d{3})+|\d+(?:,\d+)?")
NIVELES = {"rojo": ("!!", "revisar primero"), "ambar": ("!", "vigilar"), "verde": ("o", "sin alerta")}


def _svg_texto(svg: str) -> str:
    return " ".join(re.findall(r"<text[^>]*>([^<]*)</text>", svg))


def _svgs(s: pr.Slide) -> list[str]:
    return [il.dibujo(p.dibujo) for p in s.paneles if p.dibujo]


def _visible(s: pr.Slide) -> str:
    partes = [s.etiqueta, s.titulo, s.conector, s.cierre, s.pie]
    for p in s.paneles:
        partes += [p.cifra, p.texto, p.detalle]
    return " ".join(partes + [_svg_texto(x) for x in _svgs(s)])


def test_tres_o_cuatro_slides_con_notas_titulo_corto_e_ilustracion():
    assert 3 <= len(pr.SLIDES) <= 4
    for s in pr.SLIDES:
        assert s.titulo.strip() and s.notas.strip(), s.clave
        assert len(s.titulo.split()) <= 10, s.titulo                   # un mensaje, en lenguaje llano
        assert 1 <= len(s.paneles) <= 3 and _svgs(s), s.clave          # cada slide tiene su ilustración


def test_notas_son_una_historia_de_un_minuto_y_medio_como_maximo():
    assert 140 <= pr.total_palabras() <= 210
    assert pr.total_segundos() <= 90
    assert all(s.segundos > 0 for s in pr.SLIDES)
    for s in pr.SLIDES[:-1]:                                            # cada slide cierra con un gancho
        assert s.notas.rstrip().endswith("?"), s.clave
    assert not re.search(r"\d", " ".join(s.notas for s in pr.SLIDES))   # números en palabras


def test_sin_tecnicismos_en_slides_ni_en_notas():
    for s in pr.SLIDES:
        todo = (_visible(s) + " " + s.notas).lower().replace("\u00a0", " ")
        for palabra in PROHIBIDAS:
            assert palabra not in todo, (s.clave, palabra)


def test_solo_cifras_verificadas_y_el_dato_del_estado_con_fuente():
    for s in pr.SLIDES:
        for n in NUMERO.findall(_visible(s)):
            assert n.replace("\u00a0", " ") in CIFRAS_VERIFICADAS, (s.clave, n)
    s = pr.SLIDES[0]
    assert any(p.cifra.replace("\u00a0", " ") == "1 088" for p in s.paneles)
    assert s.url.startswith("https://") and s.pie.startswith("Fuente:") and "009-2025-PCM" in s.pie


def test_cifra_de_contexto_lleva_fuente_y_url_tambien_en_las_notas():
    con_url = [s for s in pr.SLIDES if s.url]
    assert con_url, "la cifra de contexto debe citar su fuente"
    texto = pr.notas_texto()
    for s in con_url:
        assert s.url in texto and s.pie in texto


def test_archivo_de_notas_contiene_todas_las_notas_y_duraciones():
    texto = pr.notas_texto()
    for i, s in enumerate(pr.SLIDES, 1):
        assert s.notas in texto
        assert f"Slide {i} de {len(pr.SLIDES)}" in texto and f"≈ {s.segundos} s" in texto


def test_honestidad_sin_triunfalismo_y_con_limites():
    todo = " ".join(_visible(s) + " " + s.notas for s in pr.SLIDES).lower()
    for palabra in ("revolucion", "revolución", "garantiza", "perfecto pronóstico", "el mejor", "único en"):
        assert palabra not in todo
    ultima = pr.SLIDES[-1]
    for t in (_visible(ultima), ultima.notas):
        assert "SENAMHI" in t and "EDAN" in t and "no reemplaza" in t
    assert "no oficiales" in _visible(ultima) and "demostración" in _visible(ultima)


def test_la_historia_nombra_lo_que_obtiene_la_persona():
    notas = " ".join(s.notas for s in pr.SLIDES).lower()
    for idea in ("primero", "frazadas faltan", "informe", "asistente de inteligencia artificial"):
        assert idea in notas, idea


# ----------------------------------------------------------------------------- ilustraciones
def test_ilustraciones_solo_con_tokens_y_svg_valido():
    import xml.etree.ElementTree as ET
    for clave in il.DIBUJOS:
        svg = il.dibujo(clave)
        ET.fromstring(svg)
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(", svg), clave     # sin colores sueltos
        assert not re.search(r'(?:fill|stroke)="(?!none)[^"]+"', svg), clave        # el color va en var(--…)
        assert 'role="img"' in svg and 'aria-label="' in svg
        for var in re.findall(r"var\(--([a-z0-9-]+)\)", svg):
            assert f"--{var}:" in styles.CSS, var                                     # existe como token


def test_niveles_de_las_ilustraciones_con_color_simbolo_y_texto():
    vistos = set()
    for clave in il.DIBUJOS:
        svg = il.dibujo(clave)
        textos = re.findall(r"<text[^>]*>([^<]*)</text>", svg)
        for nivel, (sym, txt) in NIVELES.items():
            if f"var(--{nivel}-f)" in svg:
                vistos.add(nivel)
                assert sym in textos and txt in textos, (clave, nivel)
                assert f"var(--{nivel})" in svg, (clave, nivel)                       # el texto, en su color
    assert vistos == set(NIVELES)
    assert "naranja" not in "".join(il.NIVELES[n][0] for n in il.NIVELES)              # el naranja no es un nivel


def _partes_css():
    css = styles.CSS
    ini = css.index(":root{")
    fin = css.index("\n}\n", ini)
    return css[ini:fin], css[fin:]


def test_css_de_la_slide_usa_tokens():
    raiz, resto = _partes_css()
    reglas = re.findall(r"[^}\n]*(?:\.cm-sl|\.cm-slide|\.cm-notas|\.cm-ppt|ppt_)[^{]*\{([^}]*)\}", resto)
    assert len(reglas) >= 10
    for cuerpo in reglas:
        assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", cuerpo), cuerpo
        for prop, val in re.findall(r"(margin[a-z-]*|padding[a-z-]*|gap|font-size):([^;}]*)", cuerpo):
            sin_vars = re.sub(r"var\(--[a-z0-9-]+\)", "", val)
            assert not re.search(r"\d(?:px|rem|cqw|em)\b", sin_vars), (prop, val)      # espacios y tamaños: tokens
    for k in ("sl-titulo", "sl-cuerpo", "sl-notas", "sl-proporcion", "sl-dibujo", "sl-leyenda"):
        assert f"--{k}:" in raiz
    notas = re.search(r"\.st-key-ppt_notas\{([^}]*)\}", resto).group(1)
    assert "margin-top:var(--aire-bloque)" in notas                     # las notas respiran


# ----------------------------------------------------------------------------- página con AppTest
def _app(**qp):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=180)
    at.run()
    h = [h for h, i in at._registered_pages.items() if i.get("url_pathname") == "ppt"]
    assert h
    at._page_hash = h[0]
    for k, v in qp.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _html(at) -> str:
    return "\n".join(m.value for m in at.markdown)


@pytest.fixture(scope="module")
def ppt():
    return _app(slide="2")


def test_pagina_ppt_carga_y_abre_la_slide_del_enlace(ppt):
    h = _html(ppt)
    assert pr.SLIDES[1].titulo.replace(" ", " ") in h.replace(" ", " ")
    assert f"2 / {len(pr.SLIDES)}" in h
    assert 'class="cm-sl-fig' in h and "<svg" in h and 'aria-label="El mismo territorio' in h   # la ilustración
    assert "Notas del orador" in h and pr.SLIDES[1].notas in h
    assert len(ppt.get("download_button")) == 1
    assert styles.DISCLAIMER in h


def test_siguiente_avanza_y_anterior_vuelve(ppt):
    sig = [b for b in ppt.button if b.label == "Siguiente"][0]
    sig.click().run()
    assert f"3 / {len(pr.SLIDES)}" in _html(ppt)
    ant = [b for b in ppt.button if b.label == "Anterior"][0]
    ant.click().run()
    assert f"2 / {len(pr.SLIDES)}" in _html(ppt)


def test_modo_grabacion_deja_solo_la_slide():
    at = _app(slide="1", grabar="1")
    h = _html(at)
    assert "cm-slide-marco grabando" in h
    assert "Notas del orador" not in h and pr.SLIDES[0].notas not in h
    assert not at.get("download_button")
    assert styles.DISCLAIMER not in h and "Datos de demostración" not in h   # sin cabecera ni pie: solo la slide
    assert at.toggle(key="ppt_grabar").value is True


# ----------------------------------------------------------------------------- vínculo con El Niño costero (sin causalidad)
def test_slide_1_suma_el_nino_costero_y_huaicos():
    s = pr.SLIDES[0]
    for t in (_visible(s), s.notas):
        assert "El Niño costero" in t and "huaicos" in t
    assert s.pie.startswith("Fuente:") and "009-2025-PCM" in s.pie            # el pie sigue siendo el D. S.
    assert all(u not in _visible(s) for u in s.contexto)                       # las URLs de contexto, solo en notas


def test_urls_de_contexto_van_en_el_archivo_con_aviso_de_verificar():
    texto = pr.notas_texto()
    urls = [u for s in pr.SLIDES for u in s.contexto]
    assert len(urls) == 2
    for u in urls:
        assert f"({pr.AVISO_CONTEXTO}): {u}" in texto
    assert "verificar antes de citar" in pr.AVISO_CONTEXTO


def test_ninguna_slide_afirma_que_el_nino_cause_heladas():
    causal = re.compile(r"el niño[^.]{0,60}\b(caus|provoc|origin|gener|produc|trae)\w*[^.]{0,60}(helada|friaje|frío)", re.I)
    for s in pr.SLIDES:
        assert not causal.search(_visible(s) + " " + s.notas), s.clave


def test_slide_final_aclara_que_no_predice_huaicos_ni_lluvias():
    s = pr.SLIDES[-1]
    for t in (_visible(s), s.notas):
        assert re.search(r"no predice (lluvias ni huaicos|huaicos ni lluvias)", t)
