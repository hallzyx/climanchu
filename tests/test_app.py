"""Pruebas de la capa de la app (hito 2): unidades, viento, horas, celdas, bloques GFS y datos del mapa."""
import base64
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import services as sv  # noqa: E402
from app.communities import COMUNIDADES  # noqa: E402
from app.map3d import payload_json, render_html  # noqa: E402
from climanchu.model.features import Statics  # noqa: E402


@pytest.fixture(scope="module")
def st_():
    return Statics(np.load(ROOT / "models" / "static.npz"))


def _dec(b64, dtype):
    return np.frombuffer(base64.b64decode(b64), dtype=dtype)


# ----------------------------------------------------------------------------- unidades y viento
def test_kelvin_a_celsius():
    assert sv.k_to_c(273.15) == pytest.approx(0.0)
    assert sv.k_to_c(300.0) == pytest.approx(26.85)


def test_rapidez_y_direccion_del_viento():
    assert sv.wind_speed_kmh(3.0, 4.0) == pytest.approx(18.0)
    assert sv.wind_dir_deg(0.0, -10.0) == pytest.approx(0.0)     # sopla hacia el sur: viene del NORTE
    assert sv.wind_dir_deg(10.0, 0.0) == pytest.approx(270.0)    # sopla hacia el este: viene del OESTE
    assert sv.wind_dir_deg(-10.0, 0.0) == pytest.approx(90.0)    # viene del ESTE
    assert sv.wind_dir_deg(0.0, 10.0) == pytest.approx(180.0)    # viene del SUR
    assert [sv.rumbo(d) for d in (0, 44, 90, 135, 180, 225, 270, 315, 359)] == \
        ["N", "NE", "E", "SE", "S", "SO", "O", "NO", "N"]


def test_sensacion_termica():
    # Tabla de Environment Canada: -10 °C con 30 km/h -> -19.5 °C
    assert sv.wind_chill_c(-10.0, 30.0) == pytest.approx(-19.5, abs=0.1)
    assert sv.wind_chill_c(15.0, 40.0) == 15.0    # T > 10 °C: no aplica
    assert sv.wind_chill_c(5.0, 3.0) == 5.0       # viento <= 4.8 km/h: no aplica
    out = sv.wind_chill_c(np.array([5.0, 12.0]), np.array([20.0, 20.0]))
    assert out[0] < 5.0 and out[1] == 12.0


# ----------------------------------------------------------------------------- horas de Lima
def test_hora_de_lima():
    assert sv.utc_to_lima("2024071712").hour == 7
    assert sv.lima_label("2024071712") == "mié 17 jul · 07:00"
    assert sv.lima_label("2024071803") == "mié 17 jul · 22:00"   # cruza la medianoche hacia atrás


# ----------------------------------------------------------------------------- grillas y orientación
def test_comunidad_a_celda_fila0_sur(st_):
    r_hz, c_hz = sv.community_cell(-9.53, -77.53, st_.wlat, st_.wlon)
    assert abs(st_.wlat[r_hz] - (-9.53)) < 0.014 and abs(st_.wlon[c_hz] - (-77.53)) < 0.014
    r_caraz, c_caraz = sv.community_cell(-9.05, -77.81, st_.wlat, st_.wlon)
    r_recuay, _ = sv.community_cell(-9.72, -77.45, st_.wlat, st_.wlon)
    _, c_chavin = sv.community_cell(-9.59, -77.18, st_.wlat, st_.wlon)
    assert r_caraz > r_hz > r_recuay          # más al norte = fila mayor (fila 0 = sur)
    assert c_chavin > c_hz > c_caraz           # más al este = columna mayor
    assert sv.community_cell(-20, -90, st_.wlat, st_.wlon) == (0, 0)   # fuera: esquina SUROESTE


def test_celdas_3km_a_bloque_gfs(st_):
    R, C = sv.assign_cells_to_gfs(st_.wlat, st_.wlon, st_.glat, st_.glon)
    assert R.shape == (70, 35)
    # fila 0 de 3 km = sur (-10.26) -> fila GFS de -10.25; la última (norte, -8.40) -> -8.5
    assert st_.glat[R[0, 0]] == pytest.approx(-10.25)
    assert st_.glat[R[-1, 0]] == pytest.approx(-8.5)
    assert R[0, 0] > R[-1, 0]                  # en GFS el norte tiene índice MENOR
    assert st_.glon[C[0, 0]] == pytest.approx(-78.0)
    assert st_.glon[C[0, -1]] == pytest.approx(-77.0)
    # cada celda pertenece al punto GFS más cercano
    d = np.abs(st_.glat[R] - st_.wlat[:, None])
    assert d.max() <= 0.125 + 1e-6


def test_alinear_gfs():
    X = np.arange(5)[:, None, None, None] * np.ones((5, 17, 13, 4))
    t = np.array(["2024010100", "2024010101", "2024010102", "2024010103", "2024010104"])
    out = sv.align_gfs(X, t, t[2:4])
    assert out[:, 0, 0, 0].tolist() == [2, 3]
    with pytest.raises(ValueError):
        sv.align_gfs(X, t, ["2030010100"])


def test_geografia_nevados_al_este_del_valle(st_):
    # Huaraz está en el valle del Santa; en su latitud, el relieve > 5000 m queda al ESTE (Cordillera Blanca)
    r, c = sv.community_cell(-9.53, -77.53, st_.wlat, st_.wlon)
    band = st_.dem[r - 2 : r + 3]
    assert band[:, c + 1 :].max() > 5000
    assert band[:, : c].max() < band[:, c + 1 :].max()
    assert st_.dem[r, c] < 3600                 # el valle es más bajo que las cumbres


# ----------------------------------------------------------------------------- datos del mapa
def test_payload_respeta_orientacion_y_valores(st_):
    H = 3
    rng = np.random.default_rng(0)
    Y = np.zeros((H, 70, 35, 4), np.float32)
    Y[..., 0] = rng.uniform(0, 100, (H, 70, 35))
    Y[..., 1] = 273.15 + np.linspace(-10, 20, 70)[None, :, None]     # más cálido hacia el norte (fila mayor)
    Y[..., 2], Y[..., 3] = 10.0, 0.0                                   # viento del oeste
    X = np.zeros((H, 17, 13, 4), np.float32)
    X[..., 1] = 273.15 + st_.glat[None, :, None]                       # T(°C) = latitud del punto GFS
    times = ["2024071712", "2024071713", "2024071714"]
    p = sv.build_payload(Y, times, X, st_.dem, st_.wlat, st_.wlon, st_.glat, st_.glon, "demo")
    T = _dec(p["m"]["T"], "<i2").reshape(H, 70, 35) / 10
    assert T[0, 0, 0] == pytest.approx(-10, abs=0.06) and T[0, -1, 0] == pytest.approx(20, abs=0.06)
    D = _dec(p["m"]["D"], "<u2").reshape(H, 70, 35)
    assert (D == 270).all()
    W = _dec(p["m"]["W"], "<u2") / 10
    assert np.allclose(W, 36.0)
    dem = _dec(p["dem"], "<i2").reshape(70, 35)
    assert abs(dem - st_.dem).max() <= 0.5
    # bloque GFS de la celda suroeste: su T es la latitud del punto GFS más cercano (-10.25)
    block = _dec(p["block"], "u1").reshape(70, 35)
    b_sw, b_nw = block[0, 0], block[-1, 0]
    assert p["g"]["T"][0][b_sw] == pytest.approx(-10.25, abs=0.06)
    assert p["g"]["T"][0][b_nw] == pytest.approx(-8.5, abs=0.06)
    assert sum(b["n"] for b in p["blocks"]) == 70 * 35
    assert p["meta"]["lima"][0] == "mié 17 jul · 07:00" and p["meta"]["demo"] is True
    names = [c["name"] for c in p["comms"]]
    assert names == [c.nombre for c in COMUNIDADES]
    hz = p["comms"][0]
    assert hz["cell"] == hz["r"] * 35 + hz["c"]


def test_html_seguro_y_cdn_fija():
    s = payload_json({"a": "</script><script>alert(1)</script>"})
    assert "</script" not in s
    assert json.loads(s.replace("<\\/", "</"))["a"].startswith("</script>")
    html = render_html({"meta": {}})
    assert "cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js" in html
    assert 'integrity="sha512-' in html and "__PAYLOAD__" not in html
    assert (ROOT / "app" / "static" / "three.min.js").exists()
