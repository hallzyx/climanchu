"""Presentación de apertura del video (/ppt): contenido honesto, notas completas, CSS con tokens y modo grabación."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import presentacion as pr  # noqa: E402
from app import styles  # noqa: E402

# Cifras del modelo y del reto que salen del repositorio (REPORTE_PRODUCTO.md, mapa 3D, pruebas) y fechas del reto.
CIFRAS_VERIFICADAS = {"27", "3", "22,5", "2,5", "48", "6", "0,48", "0,515", "30", "12", "0", "1", "2024", "2026"}
NUMERO = re.compile(r"\d{1,3}(?:[  ]\d{3})+|\d+(?:,\d+)?")


def _visible(s: pr.Slide) -> str:
    return " ".join([s.etiqueta, s.titulo, s.cuerpo, s.cifra, s.cifra_txt, *s.puntos, s.cierre, s.pie])


def test_tres_o_cuatro_slides_con_notas_y_un_titulo():
    assert 3 <= len(pr.SLIDES) <= 4
    for s in pr.SLIDES:
        assert s.titulo.strip() and s.notas.strip(), s.clave
        assert len(s.puntos) <= 3


def test_notas_suman_un_minuto_largo_hablado():
    assert 130 <= pr.total_palabras() <= 230
    assert 55 <= pr.total_segundos() <= 90
    assert all(s.segundos > 0 for s in pr.SLIDES)


def test_ninguna_cifra_sin_fuente():
    for s in pr.SLIDES:
        for n in NUMERO.findall(_visible(s)):
            if n.replace(" ", " ") in CIFRAS_VERIFICADAS:
                continue
            assert s.url.startswith("https://") and s.pie.startswith("Fuente:"), (s.clave, n)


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
    ultima = _visible(pr.SLIDES[-1])
    assert "no oficiales" in ultima and "SENAMHI" in ultima and "EDAN" in ultima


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
    for k in ("sl-titulo", "sl-cuerpo", "sl-notas", "sl-proporcion"):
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
    causal = re.compile(r"el niño[^.]{0,40}\b(caus|provoc|origin|gener|produc)\w*[^.]{0,40}(helada|friaje)", re.I)
    for s in pr.SLIDES:
        assert not causal.search(_visible(s) + " " + s.notas), s.clave


def test_slide_4_aclara_que_no_predice_huaicos_ni_lluvias():
    s = pr.SLIDES[-1]
    for t in (_visible(s), s.notas):
        assert re.search(r"no predice (lluvias ni huaicos|huaicos ni lluvias)", t)
    assert 40 <= s.palabras <= 50


def test_slide_1_sin_numeros_nuevos():
    s = pr.SLIDES[0]
    nums = {n.replace("\u00a0", " ") for n in NUMERO.findall(_visible(s))}
    assert nums - CIFRAS_VERIFICADAS <= {"1 088", "2025", "2027", "009"}       # solo la cifra del D. S. y su pie
    assert s.palabras <= 60
