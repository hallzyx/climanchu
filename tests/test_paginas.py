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
    assert (pend["nivel"], pend["sym"], pend["desc"]) == ("PENDIENTE", "?", "pendiente de verificación")
    assert pend["peor"] is None
    assert est[0]["cambio"] == "cambia"


def test_abrigo_por_estacion_nunca_es_cero_si_falta_el_dato():
    est_ini = ui.estado_inicial()
    calc = ui.calcular_todo(est_ini, NOMBRES)
    prio = _prio()
    est = {e["nombre"]: e for e in rt.estaciones(prio, LIMA, 0, 24, "real", calc)}
    assert est["Huaraz"]["abrigo"] == "60 frazadas" and not est["Huaraz"]["abrigo_pend"]
    assert est["Recuay"]["abrigo"].startswith(ui.PENDIENTE) and est["Recuay"]["abrigo_pend"]
    assert "0" not in est["Recuay"]["abrigo"]
    # dato inválido: pendiente, con el motivo
    est_ini[ui.clave_ficha(NOMBRES.index("Caraz"), "afectadas")] = -3
    calc = ui.calcular_todo(est_ini, NOMBRES)
    caraz = next(e for e in rt.estaciones(prio, LIMA, 0, 24, "real", calc) if e["nombre"] == "Caraz")
    assert caraz["abrigo_pend"] and "dato inválido" in caraz["abrigo"] and caraz["error"]


def test_conteo_y_cierre_de_la_ruta():
    est = rt.estaciones(_prio(), LIMA, 0, 24, "real")
    assert rt.conteo_niveles(est) == {"ROJO": 1, "ÁMBAR": 1, "VERDE": 0, "PENDIENTE": 1}
    assert rt.frase_conteo(est) == "1 en rojo, 1 en ámbar, 0 en verde y 1 pendiente"
    c = rt.cierre_abrigo(ui.calcular_todo(ui.estado_inicial(), NOMBRES))
    assert c["faltante"] == "98 (al menos)" and c["incompleto"] and "Recuay" in c["nota"]
    est_inv = ui.estado_inicial()
    est_inv[ui.clave_inv("comprometido", rc.FRAZADA)] = -1
    assert rt.cierre_abrigo(ui.calcular_todo(est_inv, NOMBRES)) is None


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


# ----------------------------------------------------------------------------- contraste AA
def _lum(hexc):
    h = hexc.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("clase,fondo", [("rojo", "#3b1714"), ("ambar", "#352a0e"), ("verde", "#13301a"),
                                         ("pend", "#262c3a")])
def test_texto_de_nivel_cumple_aa(clase, fondo):
    assert _ratio(styles.NIVEL_COLOR[clase], fondo) >= 4.5
    assert _ratio(styles.NIVEL_COLOR[clase], "#0b0f17") >= 4.5


def test_nivel_html_no_depende_del_color():
    h = styles.nivel_html("pend", "?", "PENDIENTE", "pendiente de verificación")
    assert "?" in h and "PENDIENTE" in h and "pendiente de verificación" in h


def test_textos_base_cumplen_aa():
    for color in ("#eef2f7", "#b9c3d2"):
        assert _ratio(color, "#0b0f17") >= 4.5 and _ratio(color, "#121a27") >= 4.5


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
    assert urls == ["", "agentes", "ayuda", "informe", "recursos", "ruta"]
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
    assert h.count('class="cm-card ') == 3
    assert "Chavín de Huántar" in h                                     # 1.ª en la demostración (24 h desde la 1.ª hora)
    iframes = app.get("iframe")
    assert len(iframes) == 1
    # el mismo HTML de siempre, con los datos del pronóstico en caché (no se recalcula al cambiar de página)
    assert iframes[0].proto.srcdoc == render_html(cx.pronostico("demo", "-")[0])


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
