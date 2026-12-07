"""Pruebas de las reglas de exposición y priorización (hito 3)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from climanchu.domain import exposure as ex  # noqa: E402

H = list(range(18, 24)) + list(range(0, 18))   # 24 horas desde las 18:00 de Lima


def serie(t, v):
    return np.full(24, t, float), np.full(24, v, float)


def test_sensacion_termica_valor_conocido():
    assert float(ex.wind_chill_c(-5.0, 30.0)) == pytest.approx(-13.0, abs=0.5)
    # fuera del rango de validez devuelve la temperatura
    assert float(ex.wind_chill_c(15.0, 30.0)) == 15.0
    assert float(ex.wind_chill_c(0.0, 3.0)) == 0.0


@pytest.mark.parametrize("t,v,nivel", [(-2, 5, "rojo"), (2, 5, "ambar"), (12, 30, "ambar"), (12, 5, "verde"),
                                      (0.0, 5, "rojo"), (4.0, 5, "ambar"), (4.1, 5, "verde")])
def test_niveles_basicos(t, v, nivel):
    ev = ex.evaluar_comunidad("X", *serie(t, v), H)
    assert ev.nivel == nivel


def test_sensacion_critica_con_viento_fuerte_es_rojo():
    # T=2 °C es ámbar por temperatura; solo la sensación térmica con viento fuerte lo vuelve rojo
    assert ex.wind_chill_c(2.0, 70.0) <= ex.SENSACION_CRITICA_C
    assert ex.evaluar_comunidad("X", *serie(2.0, 70.0), H).nivel == "rojo"
    assert ex.evaluar_comunidad("X", *serie(2.0, 10.0), H).nivel == "ambar"   # sin viento fuerte no es rojo


def test_la_peor_hora_decide_y_se_reporta_en_hora_de_lima():
    t = np.full(24, 8.0); t[10] = -3.0            # una sola hora muy fría
    v = np.full(24, 5.0)
    ev = ex.evaluar_comunidad("X", t, v, H)
    assert ev.nivel == "rojo" and ev.t_min_hora == H[10] and ev.de_noche in (True, False)
    assert f"{H[10]:02d}:00" in ev.motivo


def test_falta_de_datos_es_pendiente_nunca_verde():
    t = np.full(24, np.nan); v = np.full(24, np.nan)
    ev = ex.evaluar_comunidad("X", t, v, H)
    assert ev.nivel == "pendiente" and "no significa ausencia de riesgo" in ev.motivo
    ev2 = ex.evaluar_comunidad("X", [10.0] * 3, [5.0] * 3, H[:3])   # ventana demasiado corta
    assert ev2.nivel == "pendiente"


def test_datos_parciales_se_avisan():
    t, v = serie(10, 5); t[:3] = np.nan
    ev = ex.evaluar_comunidad("X", t, v, H)
    assert ev.nivel == "verde" and any("faltan" in a for a in ev.avisos)


def test_cerca_del_umbral_es_incierta():
    ev = ex.evaluar_comunidad("X", *serie(0.5, 5), H)   # peor caso: helada; mejor caso: ámbar
    assert ev.incierta and ev.nivel_peor_caso == "rojo" and "umbral" in ev.motivo
    lejos = ex.evaluar_comunidad("X", *serie(-8, 5), H)
    assert not lejos.incierta


def test_orden_y_nadie_se_excluye():
    evs = [ex.evaluar_comunidad("A", *serie(12, 5), H), ex.evaluar_comunidad("B", *serie(-3, 30), H),
           ex.evaluar_comunidad("C", *serie(2, 5), H), ex.evaluar_comunidad("D", np.full(24, np.nan), np.full(24, np.nan), H)]
    orden = ex.ordenar(evs)
    assert [d["evaluacion"].nombre for d in orden][0] == "B"          # rojo primero
    assert len(orden) == len(evs)                                      # nadie excluido
    nombres = [d["evaluacion"].nombre for d in orden]
    assert nombres.index("D") < nombres.index("A")                     # pendiente se revisa antes que verde
    assert [d["posicion"] for d in orden] == [1, 2, 3, 4]


def test_empate_tecnico():
    a = ex.evaluar_comunidad("A", *serie(2.0, 5), H)
    b = ex.evaluar_comunidad("B", *serie(2.1, 5), H)
    c = ex.evaluar_comunidad("C", *serie(-9.0, 5), H)
    orden = ex.ordenar([a, b, c])
    assert orden[0]["evaluacion"].nombre == "C" and not orden[0]["empate_con_siguiente"]
    assert orden[1]["empate_con_siguiente"]


def test_comparacion_con_el_pronostico_global():
    modelo = [ex.evaluar_comunidad("A", *serie(-2, 5), H), ex.evaluar_comunidad("B", *serie(12, 5), H)]
    glob = [ex.evaluar_comunidad("A", *serie(5, 5), H), ex.evaluar_comunidad("B", *serie(12, 5), H)]
    r = {d["nombre"]: d for d in ex.comparar_con_global(modelo, glob)}
    assert r["A"]["cambia_nivel"] and r["A"]["nivel_global"] == "verde" and r["A"]["nivel_modelo"] == "rojo"
    assert "global" in r["A"]["texto"] and not r["B"]["cambia_nivel"] and r["B"]["texto"] == ""
    with pytest.raises(ValueError):
        ex.comparar_con_global(modelo, glob[:1])


def test_noche_en_hora_de_lima():
    assert ex.es_noche(20) and ex.es_noche(3) and ex.es_noche(8)
    assert not ex.es_noche(9) and not ex.es_noche(12) and not ex.es_noche(17)


def test_longitudes_distintas_dan_error():
    with pytest.raises(ValueError):
        ex.evaluar_comunidad("X", [1, 2, 3], [1, 2], [1, 2, 3])


# ----------------------------------------------------------------------------- regresiones (revisión hito 3)
def test_comparar_no_falla_si_un_lado_es_pendiente():
    nan = np.full(24, np.nan)
    modelo = [ex.evaluar_comunidad("A", nan, nan, H), ex.evaluar_comunidad("B", *serie(12, 5), H)]
    glob = [ex.evaluar_comunidad("A", *serie(12, 5), H), ex.evaluar_comunidad("B", *serie(12, 5), H)]
    r = {d["nombre"]: d for d in ex.comparar_con_global(modelo, glob)}
    assert r["A"]["cambia_nivel"] and "pendiente de verificación" in r["A"]["texto"]


def test_peor_pos_es_la_posicion_real_en_la_ventana():
    t = np.array([np.nan] * 3 + [12.0] * 20 + [-1.0])
    v = np.full(24, 5.0)
    ev = ex.evaluar_comunidad("X", t, v, H)
    assert ev.nivel == "rojo" and ev.peor_pos == 23


def test_motivo_no_cita_horas_contradictorias():
    t = np.full(24, 8.0); v = np.full(24, 5.0); v[10] = 28.0     # ámbar solo por viento
    ev = ex.evaluar_comunidad("X", t, v, H)
    assert ev.nivel == "ambar" and "[" not in ev.motivo and f"{H[10]:02d}:00" in ev.motivo


def test_incertidumbre_menciona_viento_y_temperatura():
    ev = ex.evaluar_comunidad("X", np.full(24, 8.0), np.full(24, 28.0), H)   # viento cerca del umbral
    assert ev.incierta and "km/h" in ev.motivo and "°C" in ev.motivo


def test_todas_pendientes_no_se_marcan_empate():
    nan = np.full(24, np.nan)
    orden = ex.ordenar([ex.evaluar_comunidad(n, nan, nan, H) for n in "ABC"])
    assert not any(d["empate_con_siguiente"] for d in orden)


def test_nivel_con_tilde_en_la_comparacion():
    m = [ex.evaluar_comunidad("A", *serie(2, 5), H)]
    g = [ex.evaluar_comunidad("A", *serie(12, 5), H)]
    assert "ámbar" in ex.comparar_con_global(m, g)[0]["texto"]
