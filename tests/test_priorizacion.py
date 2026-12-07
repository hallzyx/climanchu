"""Pruebas de la capa de priorización del tablero (hito 3): series, ventanas, horas de Lima y simulación."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import priorizacion as pz  # noqa: E402
from app.communities import COMUNIDADES, Comunidad  # noqa: E402
from app.map3d import payload_json  # noqa: E402
from app.services import assign_cells_to_gfs, community_cell  # noqa: E402
from climanchu.domain import exposure as ex  # noqa: E402
from climanchu.model.features import Statics  # noqa: E402

H = 48
# 2024-07-17 12 UTC = 07:00 en Lima
TIMES = [f"{(17 + (12 + h) // 24):02d}{(12 + h) % 24:02d}" for h in range(H)]
TIMES = ["202407" + t for t in TIMES]


@pytest.fixture(scope="module")
def st_():
    return Statics(np.load(ROOT / "models" / "static.npz"))


def _campos(nr, nc, t_c, u=3.0, v=0.0):
    """Arreglo (H, nr, nc, 4) con T (°C, se pasa a K) dada por `t_c` (escalar o (H,nr,nc))."""
    a = np.zeros((H, nr, nc, 4))
    a[..., 0] = 60.0
    a[..., 1] = np.broadcast_to(t_c, (H, nr, nc)) + 273.15
    a[..., 2] = u
    a[..., 3] = v
    return a


# ----------------------------------------------------------------------------- series y orientación
def test_series_modelo_fila0_es_sur():
    nr, nc = 70, 35
    T = np.broadcast_to(np.arange(nr, dtype=float)[None, :, None], (H, nr, nc))   # T = número de fila
    Y = _campos(nr, nc, T)
    wlat = np.linspace(-10.0, -8.6, nr)            # creciente: fila 0 = SUR
    wlon = np.linspace(-78.0, -77.0, nc)
    r_sur, _ = community_cell(-10.0, -77.5, wlat, wlon)
    r_norte, _ = community_cell(-8.6, -77.5, wlat, wlon)
    assert r_sur == 0 and r_norte == nr - 1
    t, v = pz.series_modelo(Y, r_sur, 5)
    assert t == pytest.approx(np.zeros(H)) and v == pytest.approx(np.full(H, 10.8))   # 3 m/s = 10.8 km/h
    assert pz.series_modelo(Y, r_norte, 5)[0] == pytest.approx(np.full(H, nr - 1.0))


def test_series_global_fila0_es_norte():
    gr_, gc_ = 17, 13
    T = np.broadcast_to(np.arange(gr_, dtype=float)[None, :, None], (H, gr_, gc_))
    X = _campos(gr_, gc_, T)
    glat = np.linspace(-8.0, -11.0, gr_)            # decreciente: fila 0 = NORTE
    from app.services import nearest_index
    assert nearest_index(glat, -8.0) == 0
    assert pz.series_global(X, 0, 3)[0] == pytest.approx(np.zeros(H))


def test_series_comunidades_usan_celda_correcta(st_):
    nr, nc = len(st_.wlat), len(st_.wlon)
    # modelo: T = fila + columna/100 ; GFS: T = 100 + fila_gfs + col_gfs/100
    T = np.arange(nr)[:, None] + np.arange(nc)[None, :] / 100.0
    Y = _campos(nr, nc, np.broadcast_to(T, (H, nr, nc)))
    G = 100 + np.arange(len(st_.glat))[:, None] + np.arange(len(st_.glon))[None, :] / 100.0
    X = _campos(len(st_.glat), len(st_.glon), np.broadcast_to(G, (H,) + G.shape))
    s = pz.series_comunidades(Y, X, st_.wlat, st_.wlon, st_.glat, st_.glon)
    R, C = assign_cells_to_gfs(st_.wlat, st_.wlon, st_.glat, st_.glon)
    for i, cm in enumerate(COMUNIDADES):
        r, c = community_cell(cm.lat, cm.lon, st_.wlat, st_.wlon)
        assert s["celdas"][i] == (r, c)
        assert s["m_t"][i, 0] == pytest.approx(r + c / 100.0)
        assert s["g_t"][i, 0] == pytest.approx(100 + R[r, c] + C[r, c] / 100.0)
        # geografía: la celda (fila 0 = sur) está cerca de la comunidad
        assert abs(st_.wlat[r] - cm.lat) < 0.03 and abs(st_.wlon[c] - cm.lon) < 0.03
    # Recuay (más al sur) tiene fila menor que Caraz (más al norte)
    n = s["nombres"]
    assert s["celdas"][n.index("Recuay")][0] < s["celdas"][n.index("Caraz")][0]


def test_horas_de_lima():
    assert pz.horas_lima(["2024071712", "2024071805", "2024071804"]) == [7, 0, 23]
    assert pz.horas_lima(TIMES)[:3] == [7, 8, 9]


# ----------------------------------------------------------------------------- ventanas
def test_ventana_y_recorte_al_final():
    assert pz.ventana(48, 0, 24) == (0, 24)
    assert pz.ventana(48, 30, 24) == (30, 48)
    assert pz.ventana(48, 0, 48) == (0, 48)
    assert pz.ventana(48, 47, 24) == (47, 48)
    with pytest.raises(ValueError):
        pz.ventana(48, 48, 24)


def _series_simples(n=2):
    """Comunidad 0: helada solo en la hora 30; comunidad 1: templada siempre."""
    MT = np.full((n, H), 12.0)
    MT[0, 30] = -2.0
    MV = np.full((n, H), 10.0)
    return ["A", "B"][:n], MT, MV, MT + 0.0, MV + 0.0


def test_precalculo_por_hora_de_inicio_sigue_a_la_ventana():
    nombres, MT, MV, GT, GV = _series_simples()
    hl = pz.horas_lima(TIMES)
    pre = pz.precalcular(nombres, MT, MV, GT, GV, hl)
    assert set(pre) == {"24", "48"} and len(pre["24"]) == H and len(pre["48"]) == H
    for h, s in enumerate(pre["24"]):
        assert (s["a"], s["b"]) == (h, min(H, h + 24))
        assert s["n"] == s["b"] - s["a"]
        # coincide con evaluar directamente la ventana
        e = ex.evaluar_comunidad("A", MT[0, s["a"]:s["b"]], MV[0, s["a"]:s["b"]], hl[s["a"]:s["b"]])
        assert pz.NIVELES[s["m"][0]["nv"]] == e.nivel
    rojo = pz.NIVELES.index(ex.ROJO)
    assert pre["24"][6]["m"][0]["nv"] != rojo        # ventana 6..29: aún no incluye la hora 30
    assert pre["24"][7]["m"][0]["nv"] == rojo        # 7..30: sí
    assert pre["24"][30]["m"][0]["nv"] == rojo
    assert pre["24"][31]["m"][0]["nv"] != rojo       # ya pasó
    s = pre["24"][7]
    assert s["m"][0]["ph"] == 30 and s["m"][0]["tmh"] == 30   # posición ABSOLUTA de la peor hora
    assert hl[30] == 13                                       # 30 h después de las 07:00 = 13:00
    assert s["o"][0] == 0 and s["m"][0]["pos"] == 1


def test_ventanas_cortas_al_final_quedan_pendientes():
    nombres, MT, MV, GT, GV = _series_simples()
    pre = pz.precalcular(nombres, MT, MV, GT, GV, pz.horas_lima(TIMES))
    pend = pz.NIVELES.index(ex.PENDIENTE)
    for L in ("24", "48"):
        assert pre[L][H - ex.MIN_HORAS_VALIDAS]["n"] == ex.MIN_HORAS_VALIDAS
        assert all(m["nv"] != pend for m in pre[L][H - ex.MIN_HORAS_VALIDAS]["m"])
        assert all(m["nv"] == pend for m in pre[L][H - ex.MIN_HORAS_VALIDAS + 1]["m"])
        assert pre[L][H - 1]["n"] == 1


def test_datos_faltantes_dan_pendiente_y_no_rompen_la_comparacion():
    nombres, MT, MV, GT, GV = _series_simples()
    MT = MT.copy()
    MT[1, :] = np.nan                                 # el modelo no tiene datos para B; el global sí
    s = pz.paso(nombres, MT, MV, GT, GV, pz.horas_lima(TIMES), 0, 24)
    assert pz.NIVELES[s["m"][1]["nv"]] == ex.PENDIENTE
    assert pz.NIVELES[s["g"][1]["nv"]] != ex.PENDIENTE
    assert s["c"][1]["cn"] is True and s["c"][1]["tx"]
    assert s["m"][1]["tm"] is None and s["m"][1]["ph"] is None
    # "pendiente" se revisa antes que "verde": B (pendiente) queda por delante de A si A es verde
    MT2 = np.full((2, H), 12.0)
    MT2[1, :] = np.nan
    s2 = pz.paso(nombres, MT2, MV, GT, GV, pz.horas_lima(TIMES), 0, 24)
    assert s2["o"] == [1, 0]


def test_huecos_de_datos_mantienen_la_hora_absoluta():
    nombres, MT, MV, GT, GV = _series_simples()
    MT = MT.copy()
    MT[0, 2:5] = np.nan                              # faltan 3 horas antes de la helada de la hora 30
    s = pz.paso(nombres, MT, MV, GT, GV, pz.horas_lima(TIMES), 0, 48)
    assert s["m"][0]["ph"] == 30 and s["m"][0]["tmh"] == 30
    assert any("faltan 3 horas" in a for a in s["m"][0]["av"])


# ----------------------------------------------------------------------------- bloque completo y simulación
def test_build_priorizacion_simulacion_no_altera_datos(st_):
    nr, nc = len(st_.wlat), len(st_.wlon)
    rng = np.random.default_rng(0)
    Y = _campos(nr, nc, 5.0 + rng.normal(0, 2, (H, nr, nc)), u=4.0, v=2.0)
    X = _campos(len(st_.glat), len(st_.glon), 6.0 + rng.normal(0, 2, (H, len(st_.glat), len(st_.glon))))
    Y0, X0 = Y.copy(), X.copy()
    p = pz.build_priorizacion(Y, TIMES, X, st_.wlat, st_.wlon, st_.glat, st_.glon)
    assert np.array_equal(Y, Y0) and np.array_equal(X, X0)      # la simulación trabaja sobre copias
    assert p["nombres"] == [c.nombre for c in COMUNIDADES] and p["simC"] == 8.0
    for L in ("24", "48"):
        for h in (0, 10, 30):
            for mr, ms in zip(p["real"][L][h]["m"], p["sim"][L][h]["m"]):
                assert ms["tm"] == pytest.approx(mr["tm"] - 8.0, abs=0.11)
                assert ms["vm"] == mr["vm"]                       # el viento no cambia
    # la simulación nunca mejora el nivel (0 = rojo es el peor)
    assert all(ms["nv"] <= mr["nv"] for L in ("24", "48") for sr, ss in zip(p["real"][L], p["sim"][L])
               for mr, ms in zip(sr["m"], ss["m"]))
    # JSON estricto (sin NaN) para el tablero
    s = payload_json({"prio": p})
    assert json.loads(s)["prio"]["sigma"]["t"] == ex.SIGMA_T_C


def test_enfriar_devuelve_copia():
    t = np.array([1.0, 2.0])
    out = pz.enfriar(t, 8)
    assert out == pytest.approx([-7.0, -6.0]) and t.tolist() == [1.0, 2.0]


def test_comunidades_personalizadas(st_):
    nr, nc = len(st_.wlat), len(st_.wlon)
    Y = _campos(nr, nc, -3.0)
    X = _campos(len(st_.glat), len(st_.glon), 8.0)
    com = (Comunidad("Prueba", -9.53, -77.53),)
    p = pz.build_priorizacion(Y, TIMES, X, st_.wlat, st_.wlon, st_.glat, st_.glon, comunidades=com, largos=(24,))
    s = p["real"]["24"][0]
    assert pz.NIVELES[s["m"][0]["nv"]] == ex.ROJO and pz.NIVELES[s["g"][0]["nv"]] == ex.VERDE
    assert s["c"][0]["cn"] is True and "Climanchu" in s["c"][0]["tx"]
