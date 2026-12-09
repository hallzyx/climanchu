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
from app import tokens as tk  # noqa: E402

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
    assert 140 <= pr.total_palabras() <= 215        # antes 210: las slides 1 y 2 ahora presentan al personaje y el problema
    assert pr.total_segundos() <= 92                # antes 90: mismo motivo (215 palabras a 140 por minuto)
    assert all(s.segundos > 0 for s in pr.SLIDES)
    for s in pr.SLIDES[:-1]:                                            # cada slide cierra con un gancho
        assert s.notas.rstrip().endswith("?"), s.clave
    assert 60 <= pr.SLIDES[0].palabras <= 80 and 45 <= pr.SLIDES[1].palabras <= 65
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
    notas = re.search(r'\[class\*="st-key-ppt_notas_"\]\{([^}]*)\}', resto).group(1)
    assert "margin-top:var(--aire-bloque)" in notas                     # las notas respiran (vista ?notas=1)
    cajon = re.search(r"\.cm-ppt-notas\{([^}]*)\}", resto).group(1)
    assert "padding:var(--aire-grupo) var(--e5)" in cajon                # el cajón de notas también respira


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
    assert pr.SLIDES[1].titulo.replace(" ", " ") in h.replace(" ", " ")
    assert f"2 / {len(pr.SLIDES)}" in h
    assert 'class="cm-sl-fig' in h and "<svg" in h and 'aria-label="Una zona entera' in h   # la ilustración
    activas = re.findall(r'<section class="cm-slide activa" data-slide="(\d)"', h)
    assert activas == ["2"]                                             # solo la del enlace se ve
    assert h.count('<section class="cm-slide') == len(pr.SLIDES)       # las demás esperan (cambio sin recargar)


def test_visor_a_pantalla_completa_sin_nada_de_la_app(ppt):
    """/ppt: solo el visor. Sin barra (marca y selector Demostración/En vivo), fuente del pronóstico ni pie."""
    h = _html(ppt)
    assert 'id="cm-ppt"' in h and "cm-ppt grabando" not in h
    assert styles.DISCLAIMER not in h and "Datos de demostración" not in h
    assert not ppt.get("segmented_control") and not ppt.get("download_button") and not ppt.button
    css = styles.CSS
    regla = re.search(r"\.cm-ppt\{([^}]*)\}", css).group(1)
    assert "position:fixed" in regla and "inset:0" in regla             # ocupa toda la ventana
    assert "z-index:var(--z-lienzo)" in regla and int(tk.Z["z-lienzo"]) > 999990   # tapa la cabecera de Streamlit
    app_py = (ROOT / "app" / "app.py").read_text(encoding="utf-8")
    assert 'position="hidden" if GRABANDO or presentacion.visor_en_url() else "top"' in app_py   # sin menú arriba
    lienzo = re.search(r"\.cm-ppt-lienzo\{([^}]*)\}", css).group(1)
    assert "calc(100vh * 16 / 9)" in lienzo and "100vw" in lienzo       # 16:9 que llena la ventana (franjas)
    assert "container-type:inline-size" in lienzo                       # todo escala con el lienzo (cqw)


def test_panel_de_notas_con_el_texto_integro_y_controles(ppt):
    h = _html(ppt)
    for i, s in enumerate(pr.SLIDES, 1):
        assert f'data-slide="{i}"><p class="cm-ppt-nota-cab">Notas · slide {i} de {len(pr.SLIDES)}' in h
        assert f'<p class="cm-notas">{s.notas}</p>' in h               # íntegro, sin recortar
    assert 'class="cm-ppt-nota activa" data-slide="2"' in h
    for accion in ("ant", "sig", "notas", "full"):
        assert f'data-ppt="{accion}"' in h
    assert "Pantalla completa (F)" in h and "Notas del orador (N)" in h
    assert 'href="?notas=1"' in h and 'href="./"' in h                 # notas y descarga; salir a Inicio
    assert len(re.findall(r'class="cm-ppt-punto[ "]', h)) == len(pr.SLIDES)  # progreso


@pytest.mark.parametrize("n,esperado", [("1", 1), ("4", 4), ("9", 4), ("x", 1)])
def test_slide_de_la_direccion(n, esperado):
    h = _html(_app(slide=n))
    assert re.findall(r'<section class="cm-slide activa" data-slide="(\d)"', h) == [str(esperado)]
    ant, sig = (re.search(rf'class="cm-ppt-btn" data-ppt="{a}"[^>]*>', h).group(0) for a in ("ant", "sig"))
    assert ("disabled" in ant) == (esperado == 1) and ("disabled" in sig) == (esperado == len(pr.SLIDES))


def test_vista_de_notas_conserva_notas_fuentes_y_descarga():
    at = _app(notas="1", slide="2")
    h = _html(at)
    assert 'id="cm-ppt"' not in h
    for i, s in enumerate(pr.SLIDES, 1):
        assert f"Notas del orador · slide {i}" in h and s.notas in h and f"≈ {s.segundos} s" in h
        assert f'href="?slide={i}"' in h                                  # presentar desde esa slide
    assert pr.SLIDES[0].url in h and all(u in h for u in pr.SLIDES[0].contexto)
    assert len(at.get("download_button")) == 1
    assert styles.DISCLAIMER in h                                       # aquí sí está la app con su pie


def test_modo_grabacion_deja_solo_la_slide():
    at = _app(slide="1", grabar="1")
    h = _html(at)
    assert 'class="cm-ppt grabando"' in h
    assert "Notas del orador" not in h and pr.SLIDES[0].notas not in h and 'id="cm-ppt-notas"' not in h
    assert '<nav class="cm-ppt-ctl"' not in h                                       # sin controles visibles
    assert not at.get("download_button")
    assert styles.DISCLAIMER not in h and "Datos de demostración" not in h   # sin cabecera ni pie: solo la slide
    assert re.findall(r'<section class="cm-slide activa" data-slide="(\d)"', h) == ["1"]


def test_grabar_tiene_prioridad_sobre_notas():
    h = _html(_app(slide="3", grabar="1", notas="1"))
    assert 'class="cm-ppt grabando"' in h and "Notas del orador" not in h


# ----------------------------------------------------------------------------- visor (JS)
def test_visor_js_atajos_y_movimiento_reducido():
    js = styles.PPT_VISOR_NUCLEO
    for k in ("ArrowRight", "ArrowLeft", "PageDown", "PageUp", "Home", "End", "'f'", "'n'", "Escape", "' '"):
        assert k in js, k
    assert "requestFullscreen" in js and "exitFullscreen" in js and "fullscreenchange" in js
    assert "history.replaceState" in js and "searchParams.set('slide'" in js
    assert "mousemove" not in js and "pointerdown" not in js and "OCULTAR" not in js   # el ratón no muestra la barra
    atajo = re.search(r"function atajoControles\(e\) \{(.*?)\n  \}", js, re.S).group(1)
    assert "e.altKey" in atajo and "!e.ctrlKey" in atajo                 # Ctrl obligatorio; con Alt (AltGr) no
    assert "e.key === '.'" in atajo and "e.key === ','" in atajo
    assert styles.PPT_ATAJO_CONTROLES == "Ctrl + ." and styles.PPT_TOQUE_LARGO_MS >= 600
    oculta = re.search(r"\.cm-ppt-ctl\{([^}]*)\}", styles.CSS).group(1)
    assert "visibility:hidden" in oculta and "pointer-events:none" in oculta and "opacity:0" in oculta
    assert ":focus-within" not in re.sub(r"\.stApp label:focus-within", "", styles.CSS.split(".cm-ppt{", 1)[1])
    assert "cm-ppt-visor" in styles.PPT_VISOR_JS and "window.parent" in styles.PPT_VISOR_JS
    reducido = re.findall(r"@media \(prefers-reduced-motion:reduce\)\{([^\n]*)", styles.CSS)
    assert any(".cm-ppt-ctl" in r and ".cm-ppt-notas" in r and "transition:none" in r for r in reducido)
    assert any(".cm-slide>*" in r and "animation:none" in r for r in reducido)
    grab = re.findall(r"\.cm-ppt\.grabando[^{]*\{([^}]*)\}", styles.CSS)
    assert "cursor:none" in grab                                        # ni el puntero sale en la grabación
    assert "display:none" in grab                                       # ni la barra, ni con el atajo


def _chromium():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        pytest.skip("Playwright no está instalado")
    import os
    ruta = os.environ.get("CM_CHROMIUM", "/opt/pw-browsers/chromium")
    if not Path(ruta).exists():
        pytest.skip("no hay Chromium para probar el JS del visor")
    return sync_playwright, ruta


def test_visor_js_en_un_navegador_real():
    """Ejecuta el JS del visor sobre el HTML real (sin Streamlit): teclas, clic, dirección, notas y controles."""
    from app.paginas import presentacion as vista
    sync_playwright, ruta = _chromium()
    pagina = ("<!doctype html><html><head><meta charset='utf-8'>" + styles.CSS.replace("%%", "%") +
              "</head><body><div class='stApp'>" + vista.visor_html(1) + "</div></body></html>")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=ruta, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.route("http://cm.test/ppt*", lambda r: r.fulfill(body=pagina, content_type="text/html"))
        pg.goto("http://cm.test/ppt?slide=1")
        pg.add_script_tag(content=styles.PPT_VISOR_NUCLEO)
        i = "() => [document.getElementById('cm-ppt').dataset.i, location.search]"
        pg.keyboard.press("ArrowRight")
        assert pg.evaluate(i) == ["2", "?slide=2"]
        assert pg.locator(".cm-slide.activa").get_attribute("data-slide") == "2"
        assert pg.locator(".cm-ppt-cont").text_content() == f"2 / {len(pr.SLIDES)}"
        pg.keyboard.press("End")
        assert pg.evaluate(i)[0] == str(len(pr.SLIDES))
        assert pg.locator('.cm-ppt-btn[data-ppt="sig"]').is_disabled()
        pg.keyboard.press("ArrowRight")                                 # no pasa de la última
        assert pg.evaluate(i)[0] == str(len(pr.SLIDES))
        pg.keyboard.press("Home"); pg.keyboard.press("PageDown"); pg.keyboard.press(" ")
        assert pg.evaluate(i)[0] == "3"
        pg.keyboard.press("ArrowLeft")
        assert pg.evaluate(i)[0] == "2"
        pg.mouse.click(1250, 360)                                       # tercio derecho: avanza
        assert pg.evaluate(i)[0] == "3"
        pg.mouse.click(30, 360)                                         # tercio izquierdo: retrocede
        assert pg.evaluate(i)[0] == "2"
        assert not pg.locator("#cm-ppt").evaluate("v => v.classList.contains('con-notas')")
        pg.keyboard.press("n")
        assert pg.locator("#cm-ppt").evaluate("v => v.classList.contains('con-notas')")
        assert pr.SLIDES[1].notas in pg.locator(".cm-ppt-nota.activa").text_content()
        pg.keyboard.press("Escape")
        assert not pg.locator("#cm-ppt").evaluate("v => v.classList.contains('con-notas')")
        ctl = ("() => { const c = getComputedStyle(document.querySelector('.cm-ppt-ctl'));"
               " return [c.visibility, c.pointerEvents]; }")
        assert pg.evaluate(ctl) == ["hidden", "none"]                   # oculta y sin capturar clics
        for x in range(0, 1280, 160):                                   # (a) el ratón no la muestra
            pg.mouse.move(x, 600)
        pg.mouse.click(640, 680)
        pg.wait_for_timeout(400)
        assert pg.evaluate(ctl) == ["hidden", "none"]
        assert pg.evaluate(i)[0] == "2"                                 # el clic oculto no pulsó nada
        pg.keyboard.press("Alt+Control+Period")                         # (f) AltGr+. no es el atajo
        assert pg.evaluate(ctl)[0] == "hidden"
        pg.keyboard.press("Control+Period")                             # (b) Ctrl + . la muestra…
        pg.wait_for_timeout(300)
        assert pg.evaluate(ctl) == ["visible", "auto"]
        pg.mouse.move(10, 10); pg.wait_for_timeout(300)
        assert pg.evaluate(ctl)[0] == "visible"                         # …y se queda
        pg.keyboard.press("Control+Period")                             # …y otra vez la oculta
        pg.wait_for_timeout(300)
        assert pg.evaluate(ctl) == ["hidden", "none"]
        pg.keyboard.press("Control+Comma")                              # alternativa Ctrl + ,
        assert pg.evaluate(ctl)[0] == "visible"
        pg.keyboard.press("n"); pg.keyboard.press("Escape")             # Esc: primero las notas…
        assert pg.evaluate(ctl)[0] == "visible"
        assert not pg.locator("#cm-ppt").evaluate("v => v.classList.contains('con-notas')")
        pg.keyboard.press("Escape")                                     # …luego la barra
        pg.wait_for_timeout(300)
        assert pg.evaluate(ctl)[0] == "hidden"
        pg.keyboard.press("ArrowRight")                                 # (c) con la barra oculta todo sigue
        assert pg.evaluate(i)[0] == "3"
        pg.keyboard.press("n")
        assert pg.locator("#cm-ppt").evaluate("v => v.classList.contains('con-notas')")
        assert styles.PPT_ATAJO_TEXTO in pg.locator(".cm-ppt-notas").text_content()   # pista en el cajón
        pg.keyboard.press("n")
        pg.keyboard.press("f"); pg.wait_for_timeout(500)
        assert pg.evaluate("() => !!document.fullscreenElement")
        assert pg.evaluate(ctl)[0] == "hidden"
        pg.keyboard.press("f"); pg.wait_for_timeout(500)
        assert pg.evaluate("() => !document.fullscreenElement")
        lienzo = pg.evaluate("() => { const r = document.querySelector('.cm-ppt-lienzo').getBoundingClientRect();"
                             " const v = document.getElementById('cm-ppt');"
                             " return [r.width, r.height, v.scrollHeight <= v.clientHeight]; }")
        assert lienzo[0] == 1280 and abs(lienzo[1] - 720) < 1 and lienzo[2]   # llena la ventana, sin scroll
        b.close()


def test_grabar_ni_el_atajo_muestra_controles_en_un_navegador_real():
    """(d) ?grabar=1: Ctrl + . no muestra nada; las teclas siguen funcionando."""
    from app.paginas import presentacion as vista
    sync_playwright, ruta = _chromium()
    pagina = ("<!doctype html><html><head><meta charset='utf-8'>" + styles.CSS.replace("%%", "%") +
              "</head><body><div class='stApp'>" + vista.visor_html(1, grabar=True) + "</div></body></html>")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=ruta, args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1280, "height": 720})
        pg.route("http://cm.test/ppt*", lambda r: r.fulfill(body=pagina, content_type="text/html"))
        pg.goto("http://cm.test/ppt?grabar=1&slide=1")
        pg.add_script_tag(content=styles.PPT_VISOR_NUCLEO)
        pg.mouse.move(600, 600); pg.keyboard.press("Control+Period"); pg.wait_for_timeout(300)
        assert pg.evaluate("() => document.getElementById('cm-ppt').className") == "cm-ppt grabando"
        assert pg.locator(".cm-ppt-ctl").count() == 0
        pg.keyboard.press("ArrowRight")
        assert pg.evaluate("() => document.getElementById('cm-ppt').dataset.i") == "2"
        b.close()


def test_pista_del_atajo_en_la_vista_de_notas():
    assert styles.PPT_ATAJO_TEXTO in _html(_app(notas="1"))


# ----------------------------------------------------------------------------- hilo narrativo de las slides 1 y 2
def test_slide_1_presenta_al_protagonista_y_la_decision():
    s = pr.SLIDES[0]
    for t in (s.titulo, s.notas):
        assert re.search(r"Defensa Civil", t)
    assert re.search(r"responsable de Defensa Civil de una municipalidad", s.notas)
    assert re.search(r"¿A (cuál|quién) .*primero\?", s.notas + " " + s.titulo)       # la pregunta de decisión
    assert "frazadas" in s.notas and "helada" in s.notas
    i_pregunta = s.notas.index("primero?")
    assert s.notas.index("mil ochenta y ocho") > i_pregunta                       # primero el personaje, luego el dato
    assert "Defensa Civil" in _visible(s)


def test_notas_sin_sujeto_vago():
    for s in pr.SLIDES:
        assert not re.search(r"\balguien\b", s.notas, re.I), s.clave
        assert not re.search(r"(?:^|[.?!:]\s*|¿)(?:esto|eso)\b", s.notas, re.I), s.clave   # sin «Esto/Eso» sin referente


def test_slide_2_explica_un_solo_dato_y_la_diferencia():
    s = pr.SLIDES[1]
    assert "un solo dato" in _visible(s).lower() and "un solo dato" in s.notas.lower()
    assert "hasta veintidós grados" in s.notas and "hasta 22" in _visible(s)
    assert "borros" not in (_visible(s) + s.notas + pr.SLIDES[2].titulo).lower()       # sin la metáfora vaga
    assert len(s.titulo.split()) <= 10


def test_ganchos_empalman_de_una_slide_a_la_siguiente():
    n1, n2, n3 = (s.notas for s in pr.SLIDES[:3])
    assert "pronóstico" in n1.split("?")[-2] and n2.startswith("El pronóstico de hoy")    # la 1 pasa el testigo a la 2
    assert "lugar por lugar" in n2 and n2.rstrip().endswith("?")                           # la 2 anuncia lo que falta
    assert n3.startswith("Esa herramienta es Climanchu") and "lugar por lugar" not in n3  # la 3 responde sin repetir


def test_slide_2_ilustraciones_con_rotulos_y_niveles_completos():
    una, cada = il.dibujo("una_zona"), il.dibujo("cada_lugar")
    assert "un solo dato" in _svg_texto(una) and "puna" in _svg_texto(una) and "valle" in _svg_texto(una)
    t = _svg_texto(cada)
    assert "puna: helada" in t and "valle: templado" in t
    assert "!!" in t and "revisar primero" in t and "sin alerta" in t           # color + símbolo + texto
    assert "var(--rojo-f)" in cada and "var(--verde-f)" in cada
    assert not re.search(r"\d", t + _svg_texto(una))                             # sin temperaturas inventadas
    assert pr.SLIDES[1].grande and "sl-dibujo-g" in styles.CSS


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
