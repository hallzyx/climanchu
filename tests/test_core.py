"""Pruebas del núcleo: orientaciones de grilla, conversión de viento, caché y predicción."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from climanchu.data import gfs  # noqa: E402
from climanchu.model.features import Statics  # noqa: E402
from climanchu.model.predictor import Climanchu  # noqa: E402


@pytest.fixture(scope="module")
def statics():
    return Statics(np.load(ROOT / "models" / "static.npz"))


@pytest.fixture(scope="module")
def model():
    return Climanchu()


@pytest.fixture(scope="module")
def demo():
    d = np.load(ROOT / "models" / "demo_gfs.npz")
    return d["X"], d["times"].astype(str)


def test_orientacion_de_grillas(statics):
    # GFS: fila 0 = NORTE (latitud decreciente); WRF: fila 0 = SUR (latitud creciente)
    assert statics.glat[0] > statics.glat[-1]
    assert statics.wlat[0] < statics.wlat[-1]
    # ambas con columna 0 = OESTE
    assert statics.glon[0] < statics.glon[-1]
    assert statics.wlon[0] < statics.wlon[-1]
    assert statics.dem.shape == (70, 35)


def test_interpolacion_conserva_campo_constante(statics):
    X = np.full((2, 17, 13, 4), 7.5, dtype=np.float32)
    out = statics.interp_gfs_base(X)
    assert out.shape == (2, 70, 35, 4)
    assert np.allclose(out, 7.5, atol=1e-4)


def test_interpolacion_respeta_el_norte(statics):
    # Campo que crece hacia el norte: en la salida (fila 0 = sur) debe crecer con el índice de fila.
    lat = np.asarray(statics.glat)
    X = np.broadcast_to(lat[None, :, None, None], (1, 17, 13, 4)).astype(np.float32).copy()
    out = statics.interp_gfs_base(X)[0, :, 0, 0]
    assert out[-1] > out[0]
    assert np.allclose(out, statics.wlat, atol=0.05)


def test_conversion_de_viento():
    u, v = gfs.wind_to_uv(10.0, 0.0)      # viento DEL norte -> sopla hacia el sur
    assert abs(u) < 1e-9 and v == pytest.approx(-10.0)
    u, v = gfs.wind_to_uv(10.0, 270.0)    # viento DEL oeste -> sopla hacia el este
    assert u == pytest.approx(10.0) and abs(v) < 1e-9


def test_prediccion_forma_y_rangos(model, demo):
    X, t = demo
    Y = model.predict(X, t, target_times=t[-6:])
    assert Y.shape == (6, 70, 35, 4)
    assert np.isfinite(Y).all()
    assert Y[..., 0].min() >= 0 and Y[..., 0].max() <= 100
    tc = Y[..., 1] - 273.15
    assert -40 < tc.min() and tc.max() < 45
    assert np.abs(Y[..., 2:]).max() < 60


def test_el_relieve_enfria_la_temperatura(model, demo):
    # A mayor altitud, más frío: correlación negativa entre el relieve y la T prevista.
    X, t = demo
    T = model.predict(X, t, target_times=t[-3:])[..., 1].mean(axis=0)
    r = np.corrcoef(model.dem.ravel(), T.ravel())[0, 1]
    assert r < -0.5


def test_cache_evita_nueva_descarga(tmp_path, monkeypatch, statics):
    llamadas = []

    def falso(glat, glon, past_hours, forecast_hours):
        llamadas.append(1)
        return np.zeros((3, 17, 13, 4), np.float32), np.array(["2026120700", "2026120701", "2026120702"])

    monkeypatch.setattr(gfs, "fetch_gfs", falso)
    cache = tmp_path / "c.npz"
    a = gfs.get_gfs_forecast(statics.glat, statics.glon, cache_path=cache)
    b = gfs.get_gfs_forecast(statics.glat, statics.glon, cache_path=cache)
    assert len(llamadas) == 1 and a[2]["source"] == "open-meteo" and b[2]["source"] == "cache"


def test_gfs_con_cuota_agotada_da_error_claro(monkeypatch, statics):
    class R:
        status_code = 429
        def json(self): return {"reason": "limite"}
    monkeypatch.setattr(gfs.requests, "get", lambda *a, **k: R())
    with pytest.raises(gfs.GFSError, match="429"):
        gfs.fetch_gfs(statics.glat[:1], statics.glon[:1])
