"""Filtro de noche del mapa 3D (app/noche.py + app/templates/map3d.html): solo apariencia, sigue al sol.

No es la regla «noche» del análisis de riesgo (18:00–08:59, climanchu/), que no se toca.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import noche, tokens  # noqa: E402
from app.map3d import TEMPLATE, render_html  # noqa: E402

PLANTILLA = TEMPLATE.read_text(encoding="utf-8")


def _rejilla(a, b, paso=1 / 60):
    n = int(round((b - a) / paso))
    return [a + i * paso for i in range(n + 1)]


def test_dia_pleno_al_mediodia_y_noche_plena_de_madrugada():
    assert noche.factor_noche(12.0) == pytest.approx(0.0, abs=1e-9)
    assert noche.factor_noche(1.0) == pytest.approx(1.0, abs=1e-9)
    assert noche.factor_noche(21.0) == pytest.approx(1.0, abs=1e-9)
    assert noche.factor_noche(9.0) == pytest.approx(0.0, abs=1e-9)
    # crepúsculos de julio en Áncash: amanecer ≈ 06:00–06:15, atardecer ≈ 17:30–17:45 (a medio camino)
    assert 0.25 < noche.factor_noche(6.0) < 0.75 and 0.25 < noche.factor_noche(17.5) < 0.75
    assert 0.0 < noche.factor_noche(6.25) < 0.5 < noche.factor_noche(17.75) < 1.0


def test_transiciones_monotonas_suaves_y_sin_salto_a_medianoche():
    m = noche.CREPUSCULO_H / 2
    amanecer = [noche.factor_noche(t) for t in _rejilla(noche.AMANECER_H - m - 0.5, noche.AMANECER_H + m + 0.5)]
    atardecer = [noche.factor_noche(t) for t in _rejilla(noche.ATARDECER_H - m - 0.5, noche.ATARDECER_H + m + 0.5)]
    assert all(b <= a + 1e-12 for a, b in zip(amanecer, amanecer[1:]))          # amanece: baja
    assert all(b >= a - 1e-12 for a, b in zip(atardecer, atardecer[1:]))        # anochece: sube
    assert amanecer[0] == pytest.approx(1) and amanecer[-1] == pytest.approx(0)
    # suave: con pasos de 1 minuto nunca salta más de lo que permite un smoothstep de 60 min (1,5/60 por min)
    todo = [noche.factor_noche(t) for t in _rejilla(0, 24)]
    assert max(abs(b - a) for a, b in zip(todo, todo[1:])) <= 1.5 / (noche.CREPUSCULO_H * 60) + 1e-9
    assert noche.factor_noche(23.999) == pytest.approx(noche.factor_noche(0.0), abs=1e-6)  # medianoche continua
    assert noche.factor_noche(24.5) == noche.factor_noche(0.5) and noche.factor_noche(-1) == noche.factor_noche(23)
    assert all(0.0 <= x <= 1.0 for x in todo)


def test_conversion_utc_a_lima():
    assert noche.hora_lima("2024071712") == 7.0                                   # 12 UTC = 07:00 Lima
    assert noche.hora_lima("2024071702") == 21.0                                  # cruza el día hacia atrás
    assert noche.hora_lima("2024071717", minutos=30) == 12.5
    assert noche.factor_noche(noche.hora_lima("2024071717")) == pytest.approx(0)  # mediodía en Lima
    assert noche.factor_noche(noche.hora_lima("2024071706")) == pytest.approx(1)  # 01:00 en Lima


def test_la_plantilla_lee_las_mismas_constantes():
    html = render_html({"meta": {"demo": True}})
    m = re.search(r"const NOCHE = (\{[^;]*\});", html)
    assert m and json.loads(m.group(1)) == noche.config_js()
    assert "__NOCHE__" not in html


@pytest.mark.skipif(not shutil.which("node"), reason="sin Node.js para ejecutar la función JS")
def test_paridad_js_python():
    fuente = PLANTILLA[PLANTILLA.index("function smooth01("):PLANTILLA.index("function limaHourOf(")]
    horas = [i / 4 for i in range(-8, 100)]
    js = ("const NOCHE=" + json.dumps(noche.config_js()) + ";\n" + fuente +
          "\nconsole.log(JSON.stringify(" + json.dumps(horas) + ".map(nightFactor)));")
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    assert out == pytest.approx([noche.factor_noche(h) for h in horas], abs=1e-12)


def test_control_de_alternancia_accesible_y_movimiento_reducido():
    cuerpo = PLANTILLA.split("<body>", 1)[1].split("<script", 1)[0]
    boton = re.search(r'<button class="btn" id="bNight" role="switch" aria-checked="true"[^>]*>(.*?)</button>',
                      cuerpo, re.S)
    assert boton and "Noche:" in boton.group(1) and "automático" in boton.group(1)
    assert "'apagado'" in PLANTILLA and "setAttribute('aria-checked'" in PLANTILLA
    # sin animación con prefers-reduced-motion: el factor se aplica directo
    assert "matchMedia('(prefers-reduced-motion: reduce)')" in PLANTILLA
    assert "if(NIGHT.cur<0 || RM.matches) NIGHT.cur = g;" in PLANTILLA
    # sin filtro CSS global: la noche son capas bajo el lienzo y uniforms del relieve, no un filter sobre todo
    estilo = PLANTILLA.split("</style>")[0]
    assert "filter:" not in estilo
    assert cuerpo.index('id="sky"') < cuerpo.index('id="labels"')


def test_tokens_de_noche_sin_naranja_ni_ambar():
    html = render_html({"meta": {"demo": True}})
    prohibidos = {tokens.TOKENS[k].lower() for k in ("naranja", "naranja_t", "naranja_h", "naranja_o")}
    prohibidos |= {tokens.NIVEL_COLOR["ambar"].lower(), tokens.NIVEL_RELLENO["ambar"].lower()}
    for k, v in tokens.NOCHE.items():
        assert f"--noche-{k.replace('_', '-')}:{v};" in html
        assert v.lower() not in prohibidos
        r, g, b = (int(v[i:i + 2], 16) for i in (1, 3, 5))
        assert b >= r, (k, v)                                                    # fríos o malva, nunca cálidos
