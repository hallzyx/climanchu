"""Pruebas de la interfaz multipágina: ruta de ayuda (app/ruta.py), conector MCP (app/agentes.py), contraste de
los colores de nivel y la app completa con AppTest (páginas, estado compartido entre páginas, diálogo, informe).
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import agentes as ag  # noqa: E402
from app import recursos_ui as ui  # noqa: E402
from app import ruta as rt  # noqa: E402
from app import styles  # noqa: E402
from climanchu.domain import recursos as rc  # noqa: E402

NOMBRES = ui.nombres_demo()


def _prio():
    """Precálculo mínimo con la forma de app/priorizacion.py (3 comunidades, 2 horas de inicio)."""
    def m(nv, pos, ph=0, mo="Motivo. Cerca del umbral (margen): confirmar"):
        return {"nv": nv, "pos": pos, "ph": ph, "tm": -1.0, "tmh": ph, "sm": -3.0, "vm": 30.0, "vmh": ph,
                "no": True, "inc": True, "mo": mo, "av": []}
    p0 = {"m": [m(1, 2, 1), m(0, 1, 0), m(3, 3, None, "Pendiente de verificación: menos de 6 horas válidas")],
          "o": [1, 0, 2], "e": [False, True, False], "c": [{"tx": ""}, {"tx": "cambia"}, {"tx": ""}]}
    p1 = {"m": [m(0, 1), m(2, 3), m(1, 2)], "o": [0, 2, 1], "e": [False, False, False], "c": [{}, {}, {}]}
    return {"nombres": ["Huaraz", "Caraz", "Recuay"], "real": {"24": [p0, p1]}, "sim": {"24": [p1, p0]}}


LIMA = ["mié 17 jul · 07:00", "mié 17 jul · 08:00"]


# ----------------------------------------------------------------------------- ruta
def test_estaciones_siguen_el_orden_del_dominio_sin_reordenar():
    est = rt.estaciones(_prio(), LIMA, 0, 24, "real")
    assert [e["nombre"] for e in est] == ["Caraz", "Huaraz", "Recuay"]          # = paso["o"]
    assert [e["pos"] for e in est] == [1, 2, 3]
    assert est[0]["empate"] is False and est[1]["empate"] is True
    assert [e["nombre"] for e in rt.estaciones(_prio(), LIMA, 1, 24, "real")] == ["Huaraz", "Recuay", "Caraz"]
    assert [e["nombre"] for e in rt.estaciones(_prio(), LIMA, 0, 24, "sim")][0] == "Huaraz"   # serie de simulación
    assert rt.estaciones(_prio(), LIMA, 99, 24)[0]["nombre"] == "Huaraz"     # hora fuera de rango: se acota
    assert rt.estaciones(None, LIMA) == [] and rt.estaciones(_prio(), LIMA, 0, 48) == []


def test_estacion_lleva_nivel_con_simbolo_y_texto_y_hora_de_lima():
    est = rt.estaciones(_prio(), LIMA, 0, 24, "real")
    rojo, pend = est[0], est[2]
    assert (rojo["nivel"], rojo["sym"], rojo["clase"]) == ("ROJO", "!!", "rojo")
    assert rojo["peor"] == LIMA[0] and rojo["noche"] and rojo["incierta"]
    assert rojo["motivo_corto"] == "Motivo" and "Cerca del umbral" in rojo["motivo"]
    # "pendiente" NUNCA se presenta como sin riesgo y sin hora inventada
    assert (pend["nivel"], pend["sym"]) == ("PENDIENTE", "?") and "verificar" in pend["desc"]
    assert "sin riesgo" not in pend["desc"] and "riesgo" not in pend["motivo"].replace("ausencia de riesgo", "")
    assert pend["peor"] is None
    assert est[0]["cambio"] == "cambia"


def test_abrigo_por_estacion_nunca_es_cero_si_falta_el_dato():
    est_ini = ui.estado_inicial()
    calc = ui.calcular_todo(est_ini, NOMBRES)
    prio = _prio()
    est = {e["nombre"]: e for e in rt.estaciones(prio, LIMA, 0, 24, "real", calc)}
    assert est["Huaraz"]["abrigo"] == "60 frazadas" and not est["Huaraz"]["abrigo_pend"]
    # la ficha incompleta dice qué falta, con palabras distintas de «pendiente» (que es el nivel del pronóstico)
    assert est["Recuay"]["abrigo"].startswith("Faltan datos de la comunidad (") and est["Recuay"]["abrigo_pend"]
    assert "personas afectadas" in est["Recuay"]["abrigo"] and "pendiente" not in est["Recuay"]["abrigo"]
    assert "0" not in est["Recuay"]["abrigo"]
    # con la cantidad por persona, la cifra se explica: personas × frazadas por persona
    pp = rt.frazadas_por_persona(est_ini)
    con = {e["nombre"]: e for e in rt.estaciones(prio, LIMA, 0, 24, "real", calc, pp)}
    assert con["Huaraz"]["abrigo"] == "60 frazadas (60 personas × 1)"
    est_ini[ui.clave_ficha(NOMBRES.index("Huaraz"), "zona_fria")] = True
    est_ini[ui.clave_frazada_local(NOMBRES.index("Huaraz"))] = 1.5
    calc2 = ui.calcular_todo(est_ini, NOMBRES)
    hz = next(e for e in rt.estaciones(prio, LIMA, 0, 24, "real", calc2, rt.frazadas_por_persona(est_ini))
              if e["nombre"] == "Huaraz")
    assert hz["abrigo"] == "90 frazadas (60 personas × 1,5)"
    est_ini[ui.clave_ficha(NOMBRES.index("Huaraz"), "zona_fria")] = False
    est_ini[ui.clave_frazada_local(NOMBRES.index("Huaraz"))] = None
    # dato inválido: pendiente, con el motivo
    est_ini[ui.clave_ficha(NOMBRES.index("Caraz"), "afectadas")] = -3
    calc = ui.calcular_todo(est_ini, NOMBRES)
    caraz = next(e for e in rt.estaciones(prio, LIMA, 0, 24, "real", calc) if e["nombre"] == "Caraz")
    assert caraz["abrigo_pend"] and "dato inválido" in caraz["abrigo"] and caraz["error"]


def test_conteo_y_cierre_de_la_ruta():
    est = rt.estaciones(_prio(), LIMA, 0, 24, "real")
    assert rt.conteo_niveles(est) == {"ROJO": 1, "ÁMBAR": 1, "VERDE": 0, "PENDIENTE": 1}
    assert rt.frase_conteo(est) == "1 en rojo, 1 en ámbar, 0 en verde y 1 sin datos de pronóstico"
    c = rt.cierre_abrigo(ui.calcular_todo(ui.estado_inicial(), NOMBRES))
    assert c["faltante"] == "98 (al menos)" and c["incompleto"] and "Recuay" in c["nota"]
    est_inv = ui.estado_inicial()
    est_inv[ui.clave_inv("comprometido", rc.FRAZADA)] = -1
    assert rt.cierre_abrigo(ui.calcular_todo(est_inv, NOMBRES)) is None


def test_cifras_en_espanol_y_frases_iguales_que_el_pdf():
    from climanchu import report as rp
    assert rt.es_num("Helada -0.1 °C a las 07:00 (±0.8 °C y ±5.4 km/h)") == "Helada −0,1 °C a las 07:00 (±0,8 °C y ±5,4 km/h)"
    for args in ((5, 4, 4, 6), (0, 0, 0, 6), (1, 1, 0, 6)):
        assert rt.frase_cambios_conteo(*args) == rp.frase_cambios(*args)
    prio = _prio()
    prio["real"]["24"][0]["c"] = [{"cn": True, "cp": True}, {"cn": False, "cp": True}, {"cn": False, "cp": False}]
    assert rt.frase_cambios(prio, 0) == "2 de 3 comunidades cambian de nivel o de puesto (1 de nivel, 2 de puesto)"


def test_requerido_aclara_cuanto_es_para_rojo_y_ambar():
    calc = ui.calcular_todo(ui.estado_inicial(), NOMBRES)
    est = rt.estaciones(_prio(), LIMA, 0, 24, "real", calc)   # Caraz rojo, Huaraz ámbar, Recuay pendiente
    total, sin = rt.requerido_rojo_ambar(est)
    assert total == 50 + 60 and sin == []
    assert rt.frase_requerido(calc, est) == "258 (mín.) para las 6 comunidades (110 para las que están en rojo o ámbar)"


def test_ediciones_legibles():
    est = ui.estado_inicial()
    assert rt.ediciones(est) == []
    est[ui.clave_ficha(NOMBRES.index("Huaraz"), "afectadas")] = 200
    est[ui.clave_inv("disponible", rc.CAMA)] = 3
    est[ui.clave_pp(rc.CARPA)] = 0.2
    assert rt.ediciones(est) == ["Huaraz: personas afectadas", "Cantidad por persona: carpas",
                                 "Inventario: disponible de camas"]


# ----------------------------------------------------------------------------- conector MCP
def test_url_mcp_desde_la_peticion():
    assert ag.url_mcp({"Host": "climanchu.ejemplo.org", "X-Forwarded-Proto": "https"}) == \
        ("https://climanchu.ejemplo.org/mcp", "peticion")
    h = {"host": "interno:8501", "x-forwarded-host": "clima.ejemplo.org", "x-forwarded-proto": "https, http"}
    assert ag.url_mcp(h)[0] == "https://clima.ejemplo.org/mcp"
    assert ag.url_mcp({"Host": "clima.ejemplo.org"})[0] == "https://clima.ejemplo.org/mcp"     # sin proto: https
    assert ag.url_mcp({"Host": "localhost:8501"})[0] == "http://localhost:8501/mcp"


def test_url_mcp_respaldo_y_nunca_inventa_dominio():
    env = {"CLIMANCHU_PUBLIC_URL": "https://clima.ejemplo.org/"}
    assert ag.url_mcp({}, env) == ("https://clima.ejemplo.org/mcp", "entorno")
    assert ag.url_mcp({"Host": "evil.com/<script>"}, env)[1] == "entorno"       # cabecera inválida: se ignora
    assert ag.url_mcp({}, {"CLIMANCHU_PUBLIC_URL": "javascript:alert(1)"}) == (None, "sin_configurar")
    assert ag.url_mcp(None, None) == (None, "sin_configurar")
    assert ag.comando_claude_code("https://x.org/mcp") == "claude mcp add --transport http climanchu https://x.org/mcp"
    assert len(ag.HERRAMIENTAS) == 5 and len(ag.EJEMPLOS) >= 2
    assert ag.es_local("http://localhost:8599/mcp") and ag.es_local("http://127.0.0.1/mcp")
    assert not ag.es_local("https://clima.ejemplo.org/mcp") and not ag.es_local("")


# ----------------------------------------------------------------------------- contraste AA
def _lum(hexc):
    h = hexc.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


FONDOS = ("bg", "s1", "s2", "sunk")   # todo texto debe poder ir sobre cualquiera de los grises


@pytest.mark.parametrize("clase", ["rojo", "ambar", "verde", "pend"])
@pytest.mark.parametrize("fondo", FONDOS)
def test_texto_de_nivel_cumple_aa(clase, fondo):
    assert _ratio(styles.NIVEL_COLOR[clase], styles.TOKENS[fondo]) >= 4.5


def test_nivel_html_no_depende_del_color():
    h = styles.nivel_html("pend", "?", "PENDIENTE", "pendiente de verificación")
    assert "?" in h and "PENDIENTE" in h and "pendiente de verificación" in h


@pytest.mark.parametrize("fondo", FONDOS)
def test_textos_base_cumplen_aa(fondo):
    for color in ("text", "muted", "faint", "papel", "naranja_t"):     # naranja_t: la marca como texto
        assert _ratio(styles.TOKENS[color], styles.TOKENS[fondo]) >= 4.5, (color, fondo)
    assert _ratio(styles.TOKENS["tinta"], styles.TOKENS["naranja"]) >= 4.5       # texto del botón principal (naranja)
    assert _ratio(styles.TOKENS["tinta"], styles.TOKENS["naranja_h"]) >= 4.5     # … también al pasar el ratón
    assert _ratio(styles.TOKENS["tinta"], styles.TOKENS["papel"]) >= 4.5         # selección activa (papel)
    assert _ratio(styles.TOKENS["naranja"], styles.TOKENS[fondo]) >= 3           # relleno de marca como objeto gráfico
    assert _ratio(styles.TOKENS["line2"], styles.TOKENS["bg"]) >= 3              # bordes de controles (WCAG 1.4.11)


def test_gris_plomo_neutro_no_azulado_y_sin_borde_lateral_de_color():
    """El gris base es neutro-cálido (R ≥ G ≥ B) y los avisos no usan la franja lateral de color."""
    import re
    for k in ("sunk", "bg", "s1", "s2", "line"):
        h = styles.TOKENS[k].lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        assert r >= g >= b and r - b <= 12, k
    assert not re.search(r"border-left:\s*[3-9]px", styles.CSS)
    import tomllib
    tema = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))["theme"]
    assert tema["backgroundColor"] == styles.TOKENS["bg"] and tema["textColor"] == styles.TOKENS["text"]


# ----------------------------------------------------------------------------- la app completa (AppTest)
@pytest.fixture(scope="module")
def app():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=180)
    at.run()
    assert not at.exception
    return at


def ir(at, url_path: str):
    """Cambia a la página con ese url_path ("" = Inicio) y ejecuta. AppTest solo cambia de página por archivo,
    así que se usa el registro de páginas de st.navigation de la última ejecución."""
    hashes = [h for h, info in at._registered_pages.items() if info.get("url_pathname") == url_path]
    assert hashes, f"no hay página con url_path={url_path!r}"
    at._page_hash = hashes[0]
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _html(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_paginas_registradas_con_url_y_titulos_en_pregunta(app):
    urls = sorted(i["url_pathname"] for i in app._registered_pages.values())
    assert urls == ["", "agentes", "ayuda", "diseno", "informe", "ppt", "recursos", "ruta"]
    for url, pregunta in (("", "¿Dónde revisar primero?"), ("ruta", "¿En qué orden llevo el abrigo?"),
                          ("recursos", "¿Alcanza el abrigo?"), ("informe", "¿Qué reporto?"),
                          ("ayuda", "¿Cómo se lee Climanchu?"), ("agentes", "asistente de IA")):
        h = _html(ir(app, url))
        assert pregunta in h
        assert styles.DISCLAIMER in h                                   # aviso legal en todas las páginas
        assert "Datos de demostración" in h                             # la fuente siempre visible
        assert app.button_group(key="modo").value == "Demostración"   # selector compartido en todas


def test_inicio_tiene_mapa_intacto_y_tres_primeras(app):
    from app import contexto as cx
    from app.map3d import render_html
    ir(app, "")
    h = _html(app)
    assert h.count('class="cm-fila ') == 3
    assert "Chavín de Huántar" in h                                     # 1.ª en la demostración (24 h desde la 1.ª hora)
    iframes = [f for f in app.get("iframe") if "cm-cierra-menu" not in f.proto.srcdoc]
    assert len(iframes) == 1                                            # el mapa (el otro es el cierre del menú móvil)
    # el HTML del mapa con los datos del pronóstico en caché (no se recalcula al cambiar de página) y la MISMA
    # ventana que la lista (hora 0, 24 h, sin simulación por defecto)
    assert iframes[0].proto.srcdoc == render_html(cx.pronostico("demo", "-")[0], 0, 24, False)


def test_el_mapa_arranca_en_la_misma_ventana_que_la_lista(app):
    from app import contexto as cx
    ir(app, "")
    app.session_state[cx.K_HORA] = 5
    app.session_state[cx.K_LARGO] = 48
    app.run()
    doc = [f for f in app.get("iframe") if "cm-cierra-menu" not in f.proto.srcdoc][0].proto.srcdoc
    assert '"ini":{"h":5}' in doc and '"win":48' in doc and "hito" not in doc


def test_lo_editado_en_recursos_persiste_entre_paginas_y_avisa_en_el_informe(app):
    ir(app, "recursos")
    app.session_state["rec_tab"] = "Fichas"
    app.session_state["rec_com"] = "Huaraz"
    app.run()
    clave = ui.clave_ficha(NOMBRES.index("Huaraz"), "afectadas")
    app.number_input(key=clave).set_value(200).run()
    ir(app, "informe")
    h = _html(app)
    assert "Hay 1 cifra editada a mano, sin confirmar" in h and "Huaraz: personas afectadas" in h
    assert app.get("download_button")                                    # el PDF está listo para descargar
    ir(app, "ruta")
    ir(app, "recursos")
    assert app.session_state[clave] == 200 and app.session_state["rec_tab"] == "Fichas"
    app.button(key=ui.clave("reset")).click().run()
    assert app.session_state[clave] == ui.estado_inicial()[clave]


def test_ruta_abre_el_dialogo_de_una_estacion(app):
    ir(app, "ruta")
    assert len([b for b in app.button if b.key and b.key.startswith("ruta_ver_")]) == 6
    app.button(key="ruta_ver_0").click().run()
    assert not app.exception
    h = _html(app)
    assert "Margen de error del modelo" in h and "Requerimiento preliminar de esta comunidad" in h


def test_agentes_muestra_la_url_sin_llamar_al_servidor(app, monkeypatch):
    monkeypatch.setenv("CLIMANCHU_PUBLIC_URL", "https://clima.ejemplo.org")
    ir(app, "agentes")
    codigos = [c.value for c in app.code]
    assert "https://clima.ejemplo.org/mcp" in codigos
    assert ag.comando_claude_code("https://clima.ejemplo.org/mcp") in codigos
    assert "/oauth/apps" in _html(app)


def test_agentes_avisa_si_la_direccion_es_local_y_no_afirma_que_ya_funciona(app, monkeypatch):
    monkeypatch.delenv("CLIMANCHU_PUBLIC_URL", raising=False)
    monkeypatch.setattr(ag, "url_mcp", lambda *_: ("http://localhost:8501/mcp", "peticion"))
    ir(app, "agentes")
    h = _html(app)
    assert "localhost solo sirve para pruebas en tu equipo" in h
    assert "Antes de empezar" not in h and "el servidor de agentes debe estar desplegado" not in h
    bajo = h.lower()                                                    # nunca afirma que el conector ya funciona
    assert not any(f in bajo for f in ("ya funciona", "está activo", "esta activo", "está conectado",
                                       "conectado correctamente", "conexión verificada", "conexión activa"))
    assert "botón de copiar del recuadro" not in h and "icono de copiar" in h


def test_en_vivo_fallido_vuelve_a_demostracion_con_aviso_en_espanol(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from app import contexto as cx
    real = cx.pronostico

    def falla_en_vivo(modo, hora):
        if modo == "vivo":
            raise RuntimeError("429 Client Error: Too Many Requests")
        return real(modo, hora)
    monkeypatch.setattr(cx, "pronostico", falla_en_vivo)
    at = AppTest.from_file(str(ROOT / "app" / "app.py"), default_timeout=180)
    at.run()
    at.button_group(key="modo").set_value("En vivo").run()
    assert not at.exception
    assert at.button_group(key="modo").value == "Demostración"           # el conmutador no miente
    avisos = [w.value for w in at.warning]
    assert avisos == [cx.AVISO_VIVO] and "Too Many Requests" not in " ".join(avisos)
    assert any("Too Many Requests" in c.value for c in at.code)            # el detalle, dentro del desplegable
    assert [e.label for e in at.expander if e.label == "Detalle técnico"]
    h = _html(at)
    assert "Datos de demostración" in h and "GFS" not in h.split("cm-fuente")[1].split("title=")[0]
    at.button(key="cm_aviso_vivo_ok").click().run()
    assert not at.warning


def test_fuente_sin_jerga_en_el_texto_visible():
    h = styles.source_html("demo", "del miércoles 17 de julio, 7:00 a. m., al viernes 19 de julio, 6:00 a. m. (hora de Lima)",
                           6, "del 17 al 19 de julio de 2024")
    visible = h.split(">", 1)[1]
    import re
    texto = re.sub(r'title="[^"]*"', "", h)
    texto = re.sub(r"<[^>]+>", "", texto)
    assert "GFS" not in texto and "reto" not in texto and "modelo" not in texto
    assert "Datos de demostración" in texto and "17 al 19 de julio de 2024" in texto and "No es el de hoy" in texto
    assert "→" not in h and "19 de julio" in h                            # sin flechas; el rango completo va en el tooltip
    assert "GFS" in h                                                     # lo técnico queda en el tooltip
    assert visible


def test_fuente_en_vivo_sin_la_palabra_demostracion():
    h = styles.source_html("open-meteo", "del jueves 9 de diciembre, 7:00 a. m., al sábado 11 de diciembre, 6:00 a. m. (hora de Lima)", 6)
    assert "emostración" not in h and "Pronóstico de hoy" in h and "9 de diciembre" in h and "→" not in h


def test_inicio_frase_de_apoyo_en_lenguaje_natural(app):
    ir(app, "")
    md = [m.value for m in app.markdown]
    lead = next(v for v in md if 'class="cm-lead"' in v)
    assert "miércoles 17 de julio" in lead and ("24 horas" in lead or "48 horas" in lead) and ("a. m." in lead or "p. m." in lead)
    assert "comunidad en rojo" in lead or "comunidades en rojo" in lead
    assert "0 sin datos" not in lead and "→" not in lead
    cab = next(v for v in md if 'class="cm-fuente"' in v)
    assert "Datos de demostración" in cab and "→" not in cab and "2024" in cab


def test_conteo_natural_singular_plural_y_sin_datos():
    def e(n): return [{"nivel": n}]
    est = e("ROJO") + e("ÁMBAR") * 3 + e("VERDE") * 2
    assert rt.frase_conteo_natural(est) == "1 comunidad en rojo, 3 en ámbar y 2 en verde"
    assert rt.frase_conteo_natural(est * 2 + e("PENDIENTE")) == (
        "2 comunidades en rojo, 6 en ámbar, 4 en verde y 1 sin datos de pronóstico")


def test_tiempo_fechas_en_espanol():
    from app import tiempo
    assert tiempo.desde_texto("2024071712", True) == "el miércoles 17 de julio a las 7:00 a. m."
    assert tiempo.rango_corto(["2024071712", "2024071911"]) == "del 17 al 19 de julio de 2024"
    from datetime import date
    assert tiempo.desde_texto("2026120919", False, date(2026, 12, 9)) == "hoy a las 2:00 p. m."


def test_arranque_con_python_m_no_rompe_por_import_circular():
    """`python -m streamlit run app/app.py` deja la raíz en sys.path y Streamlit antepone app/: antes rompía."""
    import subprocess
    codigo = (
        "import sys\n"
        f"sys.path[0:1] = [{str(ROOT / 'app')!r}, {str(ROOT)!r}]\n"
        f"src = open({str(ROOT / 'app' / 'app.py')!r}, encoding='utf-8').read()\n"
        "pre = src.split('st.set_page_config')[0]\n"
        f"g = {{'__file__': {str(ROOT / 'app' / 'app.py')!r}, '__name__': '__main__'}}\n"
        "exec(compile(pre, 'app.py', 'exec'), g)\n"
        "print('OK', g['cx'].__name__, sys.path[0])\n")
    r = subprocess.run([sys.executable, "-c", codigo], cwd="/", capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    assert f"OK app.contexto {ROOT}" in r.stdout


def test_el_menu_movil_se_cierra_al_navegar():
    assert "stSidebarCollapseButton" in styles.CIERRA_MENU_JS and "innerWidth < 768" in styles.CIERRA_MENU_JS
    assert 'iframe[srcdoc*="cm-cierra-menu"]' in styles.CSS              # el iframe auxiliar no ocupa espacio


def test_recursos_avisos_obligatorios_compactos_pero_presentes(app):
    """El aviso de una línea sigue diciendo lo esencial; el texto completo vive en «Más información»."""
    ir(app, "recursos")
    h = _html(app)
    assert "Preliminar y editable." in h and "evaluador (EDAN)" in h and "(INDECI)" in h
    assert "pendientes de confirmar" in h and "Climanchu no reparte bienes" in h
    assert ui.ETIQUETA_DEMO in h                                         # datos ficticios, siempre visibles
    assert ui.AVISO_H4 in h and ui.AVISO_PRIVACIDAD in h                 # el detalle completo, en el popover
    assert "cm-callout warn" not in h                                    # ya no es una caja de aviso grande


def test_inicio_pregunta_luego_mapa_luego_franja_de_tres_y_boton(app):
    """Orden de Inicio (prueba de usabilidad): la pregunta con una línea de apoyo → el mapa 3D → la franja fina con
    las 3 primeras → el botón a la ruta. El mapa debe llegar antes que la lista."""
    from app import tokens as tk
    ir(app, "")
    orden = []
    for el in app.main:                                                 # recorrido en el orden de la página
        tipo = getattr(el, "type", "")
        if tipo == "markdown":
            v = el.value
            if 'class="cm-h1"' in v:
                assert "¿Dónde revisar primero?" in v and "próximas" in v     # la pregunta + su línea de apoyo
                orden.append("titulo")
            if 'class="cm-top3 cm-franja3"' in v:
                assert v.count('class="cm-fila ') == 3
                orden.append("franja")
        elif tipo == "iframe" and "cm-cierra-menu" not in el.proto.srcdoc:
            orden.append("mapa")
        elif tipo == "button" and el.label == "Ver la ruta de ayuda completa":
            orden.append("boton")
    assert orden == ["titulo", "mapa", "franja", "boton"], orden
    # el alto del mapa sale de los tokens (generoso: se acepta scroll), ya no del cálculo antiguo
    assert "100vh - 128px" not in styles.CSS and "height:var(--mapa-alto) !important" in styles.CSS
    assert "100vh" in tk.LIENZO["mapa-alto"] and f"--mapa-alto:{tk.LIENZO['mapa-alto']};" in styles.CSS
    # en la franja, «cerca del umbral» y «empate técnico» son marcas discretas con su explicación en el tooltip
    h = _html(app)
    franja = h[h.index('class="cm-top3 cm-franja3"'):]
    assert 'class="cm-mk"' in franja and styles.tag_html("umbral", "umbral", warn=True) in franja


def test_inicio_enmarca_el_mapa_como_ventana(app):
    ir(app, "")
    h = _html(app)
    assert 'class="cm-ventana"' in h and "Mapa 3D" in h
    assert ".st-key-cm_mapa{" in styles.CSS


def test_ppt_y_diseno_existen_por_url_pero_no_salen_en_el_menu():
    """«Presentación» y «Sistema de diseño» son accesibles escribiendo su ruta, pero no aparecen en la navegación."""
    import ast
    src = (RAIZ_APP / "app.py").read_text(encoding="utf-8") if "RAIZ_APP" in globals() else None
    if src is None:
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "app" / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    ocultas, visibles = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "Page":
            kw = {k.arg: k.value for k in n.keywords}
            url = kw["url_path"].value
            (ocultas if "visibility" in kw and kw["visibility"].value == "hidden" else visibles).add(url)
    assert ocultas == {"ppt", "diseno"}
    assert {"inicio", "ruta", "recursos", "informe", "ayuda", "agentes"} <= visibles


# ----------------------------------------------------------------------------- ¿por qué este orden?
def _est_sinteticas():
    """Estaciones con evaluaciones REALES del dominio (app/priorizacion.paso → exposure.ordenar) sobre series sintéticas."""
    import numpy as np
    from app import priorizacion as pz
    H = 24
    filas = {"Helada": (-2.0, 10.0), "Viento A": (2.0, 30.0), "Viento B": (2.0, 29.5), "Fresco": (3.9, 5.0),
             "Templada": (10.0, 5.0), "Sin datos": (np.nan, np.nan)}
    nombres = list(filas)
    T = np.array([[t] * H for t, _ in filas.values()], dtype=float)
    V = np.array([[v] * H for _, v in filas.values()], dtype=float)
    paso = pz.paso(nombres, T, V, T, V, np.arange(H) % 24, 0, H)
    prio = {"nombres": nombres, "real": {"24": [paso]}}
    return {e["nombre"]: e for e in rt.estaciones(prio, [f"h{k}" for k in range(H)], 0, 24, "real")}


def test_razon_puesto_cubre_cada_caso_con_datos_reales():
    est = _est_sinteticas()
    assert [e["nombre"] for e in sorted(est.values(), key=lambda e: e["pos"])] == [
        "Helada", "Viento A", "Viento B", "Fresco", "Sin datos", "Templada"]
    assert est["Helada"]["razon"] == "Es la primera porque es ROJO: helada de −2,0 °C (≤ 0 °C)."
    assert est["Viento A"]["razon"] == "Va después de Helada porque su nivel es menor (ámbar frente a rojo)."
    assert est["Viento A"]["empate"] and est["Viento B"]["razon"].startswith("Empate técnico con Viento A:")
    assert "no es concluyente" in est["Viento B"]["razon"]
    assert est["Fresco"]["razon"] == "Mismo nivel que Viento B (ámbar), pero con menos frío y viento a la vez."
    assert est["Sin datos"]["razon"].startswith("Sin datos de pronóstico completos: se revisa antes que las verdes")
    assert "sin riesgo" not in est["Sin datos"]["razon"]
    assert est["Templada"]["razon"].startswith("Va después de Sin datos porque las verdes van al final")
    # la función pura, directamente: primero ámbar (sin rojas) y nivel distinto
    a = dict(est["Viento A"])
    assert rt.razon_puesto(None, a).startswith("Es la primera porque es ÁMBAR: frío de 2,0")
    assert rt.razon_puesto(est["Fresco"], est["Templada"]) == (
        "Va después de Fresco porque su nivel es menor (verde frente a ámbar).")
    for e in est.values():                                          # corto: ≤ 2 líneas de ~90 caracteres
        assert len(e["razon"]) <= 180


def test_umbrales_mostrados_salen_del_dominio():
    from climanchu.domain import exposure as ex
    from app.paginas import ruta_ayuda as ra
    assert rt.UMBRALES == {"helada": ex.HELADA_C, "frio": ex.FRIO_ALERTA_C, "sens": ex.SENSACION_CRITICA_C,
                           "viento": ex.VIENTO_FUERTE_KMH, "sigma_t": ex.SIGMA_T_C, "sigma_v": ex.SIGMA_VIENTO_KMH}
    txt = (ra.por_que_html() + ra.umbrales_html()).replace(" ", " ")
    for v in (ex.HELADA_C, ex.FRIO_ALERTA_C, ex.SENSACION_CRITICA_C, ex.VIENTO_FUERTE_KMH, ex.SIGMA_T_C,
              ex.SIGMA_VIENTO_KMH):
        assert rt.num(v, None) in txt
    assert f"±{rt.num(ex.SIGMA_T_C, None)} °C y ±{rt.num(ex.SIGMA_VIENTO_KMH, None)} km/h" in txt


def test_ruta_explica_por_que_este_orden(app):
    ir(app, "ruta")
    assert not app.exception
    h = _html(app)
    assert "¿Por qué este orden?" in h and "Primero, el nivel." in h
    assert "índice de exposición" in h and "más frío" in h and "empate técnico" in h
    assert "no de la IA" in h and "no oficiales" in h
    assert any(e.label == "Ver los umbrales exactos" for e in app.expander)
    assert "La peor hora" not in h and "Peor hora" not in h
    assert "Momento de mayor frío y viento" in h and rt.TIP_MOMENTO in h
    assert h.count("Por qué en este puesto:") == 6
    assert h.index("¿Por qué este orden?") < h.index("Por qué en este puesto:")    # antes de la línea de estaciones
    app.button(key="ruta_ver_1").click().run()
    h = _html(app)
    assert not app.exception and "Momento de mayor frío y viento" in h and "Margen de error del modelo" in h
    assert "Va después de" in h


def test_inicio_rotula_el_momento_de_mayor_frio_y_viento(app):
    h = _html(app)
    assert "Peor hora" not in h and "Momento de mayor frío y viento" in h and rt.TIP_MOMENTO in h


def test_url_mcp_el_entorno_manda_sobre_la_peticion():
    """Si el MCP vive en otro subdominio que la app, lo configurado a propósito gana a la dirección de la petición."""
    env = {"CLIMANCHU_PUBLIC_URL": "https://climanchu-mcp.ejemplo.org"}
    h = {"Host": "climanchu.ejemplo.org", "X-Forwarded-Proto": "https"}
    assert ag.url_mcp(h, env) == ("https://climanchu-mcp.ejemplo.org/mcp", "entorno")
    assert ag.url_mcp(h, {"CLIMANCHU_PUBLIC_URL": ""})[1] == "peticion"          # sin configurar: se deduce de la petición
    assert ag.url_mcp(h, None)[1] == "peticion"


def test_compose_pasa_la_url_publica_a_la_app():
    import re
    from pathlib import Path
    txt = (Path(__file__).resolve().parents[1] / "docker-compose.yml").read_text(encoding="utf-8")
    app = txt.split("climanchu-mcp:")[0]                      # bloque del servicio `climanchu` (la app)
    assert re.search(r"CLIMANCHU_PUBLIC_URL:\s*\$\{CLIMANCHU_PUBLIC_URL:-\}", app)
