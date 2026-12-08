"""Pruebas del mapa 3D (app/templates/map3d.html + app/map3d.py) tras su rediseño: el mapa es el protagonista,
con pocos controles, letra legible, norte arriba, la ficha cerrada que abre en la n.º 1, y la misma ventana que
la lista de Inicio. La priorización NO se recalcula: el mapa solo recibe la ventana elegida del precálculo.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import tokens  # noqa: E402
from app.map3d import TEMPLATE, para_mapa, render_html  # noqa: E402

PLANTILLA = TEMPLATE.read_text(encoding="utf-8")


def _paso(o, nv):
    m = [{"nv": n, "ix": 0.1, "pos": o.index(j) + 1, "ph": 0, "tm": -1.0, "tmh": 0, "sm": -3.0, "vm": 30.0,
          "vmh": 0, "no": True, "inc": False, "pc": None, "mc": None, "mo": "Motivo", "av": ["x"]}
         for j, n in enumerate(nv)]
    return {"a": 0, "b": 24, "n": 24, "m": m, "o": o, "e": [False] * len(o), "g": [], "c": [{"cn": True}],
            "go": o, "ge": [False] * len(o)}


def _payload():
    real = {"24": [_paso([1, 0, 2], [1, 0, 2]), _paso([0, 1, 2], [0, 1, 2])],
            "48": [_paso([2, 1, 0], [2, 1, 0]), _paso([2, 0, 1], [1, 2, 0])]}
    sim = {"24": [_paso([0, 2, 1], [0, 1, 0]), _paso([0, 2, 1], [0, 1, 0])], "48": real["48"]}
    return {"meta": {"demo": True}, "prio": {"largos": [24, 48], "real": real, "sim": sim, "simC": 8,
                                             "sigma": {"t": 0.8, "wkmh": 5.4, "wms": 1.5}, "umbral": {"minh": 6}}}


def _incrustado(html):
    s = html.split('<script type="application/json" id="payload">', 1)[1].split("</script>", 1)[0]
    return json.loads(s.replace("<\\/", "</"))


def test_el_mapa_recibe_solo_la_ventana_elegida_sin_recalcular():
    p = _payload()
    m = para_mapa(p, h=1, largo=48, sim=False)
    assert m["prio"]["win"] == 48 and m["prio"]["sim"] is False and m["ini"] == {"h": 1}
    assert [x["o"] for x in m["prio"]["pasos"]] == [x["o"] for x in p["prio"]["real"]["48"]]   # mismo orden
    paso = m["prio"]["pasos"][0]
    assert set(paso) == {"a", "b", "n", "m", "o", "e"}                  # sin «qué cambia» (vive en Ruta/Informe)
    assert "ix" not in paso["m"][0] and "av" not in paso["m"][0]
    s = para_mapa(p, h=0, largo=24, sim=True)
    assert s["prio"]["sim"] is True and s["prio"]["pasos"][0]["o"] == [0, 2, 1]
    assert para_mapa(p, h=99, largo=12)["ini"] == {"h": 0} and para_mapa(p, largo=12)["prio"]["win"] == 24
    assert "c" in p["prio"]["real"]["24"][0]                            # el payload de la app no se toca
    assert _incrustado(render_html(p, 1, 48))["prio"]["pasos"][1]["o"] == [2, 0, 1]


def test_sin_jerga_ni_paneles_redundantes():
    for t in ("hito", "Prioridad de revisión</", "Mayor exposición primero", "Qué cambia", "cambian de nivel",
              "Ver detalle", "Simulación didáctica", "data-win", "Vista norte"):
        assert t not in PLANTILLA, t
    assert PLANTILLA.lower().count("hito") == 0


def test_letra_legible_y_tokens_de_la_app():
    assert "Press Start" not in PLANTILLA and "Silkscreen" not in PLANTILLA and "Space Grotesk" not in PLANTILLA
    tamanos = [float(x) for x in re.findall(r"font-size:\s*([\d.]+)px", PLANTILLA.split("</style>")[0])]
    assert tamanos and min(tamanos) >= 13
    html = render_html(_payload())
    assert f"--naranja:{tokens.TOKENS['naranja']};" in html and "Atkinson+Hyperlegible+Next" in html
    assert "__CSS_VARS__" not in html and "__FONTS__" not in html and "__PAYLOAD__" not in html


def test_pocos_controles_de_entrada_y_ficha_cerrada():
    cuerpo = PLANTILLA.split("<body>", 1)[1].split("<script", 1)[0]
    botones = re.findall(r"<button\b", cuerpo)
    assert len(botones) <= 11                                           # 4 capas, 27/3 km, vista, ficha, ▶, cerrar
    assert len(re.findall(r'<input\b', cuerpo)) == 1                    # solo el deslizador de hora
    assert '<aside id="drawer" aria-label="Ficha de la comunidad">' in cuerpo     # sin la clase «open»
    assert "open:false" in PLANTILLA
    # al abrirse (sin comunidad elegida) muestra la n.º 1 de la prioridad de la ventana
    assert "if(!S.userSel && s && s.o.length) S.sel=s.o[0];" in PLANTILLA


def test_niveles_con_color_simbolo_y_texto_y_margen_de_error():
    for nombre, sym in (("ROJO", "!!"), ("ÁMBAR", "!"), ("VERDE", "o"), ("PENDIENTE", "?")):
        assert f"name:'{nombre}', sym:'{sym}'" in PLANTILLA
    assert "no significa «sin riesgo»" in PLANTILLA
    assert "Margen de error del modelo" in PLANTILLA
    assert "DATOS DE DEMOSTRACIÓN" in PLANTILLA and "if(P.meta.demo) $('demo').hidden = false;" in PLANTILLA


def test_norte_arriba_por_defecto():
    # malla 3 km: fila 0 = sur -> z positivo (hacia la cámara); norte = -z. Con th = 0 la cámara está al sur.
    assert "posZ = r => (NR-1)/2 - r" in PLANTILLA
    vistas = re.search(r"const VIEWS = \{ reset:\{([^}]*)\}, top:\{([^}]*)\}", PLANTILLA)
    assert vistas and "th:0" in vistas.group(1) and "th:0" in vistas.group(2)
    assert "ph:0.02" in vistas.group(2)                                 # «Desde arriba»: cenital, norte arriba
