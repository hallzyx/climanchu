"""Pruebas de requerimiento, inventario y faltantes (hito 4)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from climanchu.domain import recursos as rc  # noqa: E402


def ficha(nombre, a, d=0, aloj="basico", **kw):
    return rc.Ficha(nombre, a, d, aloj, **kw)


def test_ejemplo_de_la_propuesta_150_necesarias_100_disponibles_faltan_50():
    reqs = [rc.requerimiento_comunidad(ficha(n, 50)) for n in "ABC"]
    f = rc.calcular_faltantes(reqs, {rc.FRAZADA: 100})[rc.FRAZADA]
    assert f.requerido == 150 and f.neto == 100 and f.faltante == 50 and not f.incompleto
    assert f.cobertura == pytest.approx(100 / 150)


def test_poblacion_es_afectadas_mas_damnificadas():
    r = rc.requerimiento_comunidad(ficha("A", 30, 12))
    assert r.personas == 42 and r.requerido[rc.FRAZADA] == 42 and r.estado == "completo"


def test_dato_faltante_es_pendiente_nunca_cero():
    r = rc.requerimiento_comunidad(rc.Ficha("X"))                 # nada registrado
    assert r.estado == "pendiente" and r.personas is None and r.requerido[rc.FRAZADA] is None
    assert "personas afectadas" in r.pendientes and "estado del alojamiento" in r.pendientes
    r2 = rc.requerimiento_comunidad(rc.Ficha("X", 10, None, "basico"))   # falta damnificadas
    assert r2.estado == "pendiente" and r2.requerido[rc.FRAZADA] is None


def test_alojamiento_sin_dato_marca_pendiente_aunque_haya_personas():
    r = rc.requerimiento_comunidad(rc.Ficha("X", 10, 0, "sin_dato"))
    assert r.estado == "pendiente" and r.requerido[rc.FRAZADA] == 10     # se calcula, pero se pide verificar


def test_pendientes_no_cuentan_como_cero_y_marcan_el_total_como_minimo():
    reqs = [rc.requerimiento_comunidad(ficha("A", 50)), rc.requerimiento_comunidad(rc.Ficha("B"))]
    f = rc.calcular_faltantes(reqs, {rc.FRAZADA: 30})[rc.FRAZADA]
    assert f.requerido == 50 and f.faltante == 20 and f.incompleto and "B" in f.comunidades_pendientes


def test_bienes_sin_referencia_no_se_inventan():
    r = rc.requerimiento_comunidad(ficha("A", 50))
    assert r.requerido[rc.CAMA] is None and any("Camas" in a for a in r.avisos)
    r2 = rc.requerimiento_comunidad(ficha("A", 50), por_persona={rc.CAMA: 1})
    assert r2.requerido[rc.CAMA] == 50
    f = rc.calcular_faltantes([r], {rc.CAMA: 10})[rc.CAMA]
    assert f.requerido is None and f.faltante is None and f.cobertura is None


def test_zona_fria_solo_avisa_no_multiplica():
    base = rc.requerimiento_comunidad(ficha("A", 40, zona_fria=False))
    fria = rc.requerimiento_comunidad(ficha("A", 40, zona_fria=True))
    assert base.requerido[rc.FRAZADA] == fria.requerido[rc.FRAZADA] == 40
    assert any("hasta 3 frazadas" in a for a in fria.avisos) and not any("Zona fría" in a for a in base.avisos)


def test_el_evaluador_puede_editar_la_cantidad_por_persona():
    r = rc.requerimiento_comunidad(ficha("A", 40), por_persona={rc.FRAZADA: 2})
    assert r.requerido[rc.FRAZADA] == 80


def test_comprometido_reduce_lo_disponible():
    reqs = [rc.requerimiento_comunidad(ficha("A", 100))]
    f = rc.calcular_faltantes(reqs, {rc.FRAZADA: 120}, {rc.FRAZADA: 50})[rc.FRAZADA]
    assert f.neto == 70 and f.faltante == 30
    f2 = rc.calcular_faltantes(reqs, {rc.FRAZADA: 40}, {rc.FRAZADA: 90})[rc.FRAZADA]
    assert f2.neto == 0 and f2.faltante == 100            # nunca neto negativo


def test_sin_faltante_si_hay_de_sobra():
    reqs = [rc.requerimiento_comunidad(ficha("A", 10))]
    f = rc.calcular_faltantes(reqs, {rc.FRAZADA: 500})[rc.FRAZADA]
    assert f.faltante == 0 and f.cobertura == 1.0


@pytest.mark.parametrize("kw", [dict(afectadas=-1), dict(damnificadas=-5), dict(afectadas=2.5),
                                dict(afectadas=True), dict(alojamiento="palacio")])
def test_datos_invalidos_se_rechazan(kw):
    base = dict(nombre="X", afectadas=10, damnificadas=0, alojamiento="basico")
    base.update(kw)
    with pytest.raises(rc.DatoInvalido):
        rc.requerimiento_comunidad(rc.Ficha(**base))


def test_grupos_vulnerables_no_pueden_superar_la_poblacion():
    with pytest.raises(rc.DatoInvalido, match="no puede superar"):
        rc.requerimiento_comunidad(rc.Ficha("X", 10, 5, "basico", ninos_pequenos=20))


def test_inventario_negativo_se_rechaza():
    with pytest.raises(rc.DatoInvalido):
        rc.calcular_faltantes([], {rc.FRAZADA: -3})


def test_datos_demo_estan_marcados_y_incluyen_un_caso_pendiente():
    fichas = rc.datos_demo()
    assert all(f.es_demo for f in fichas) and any(rc.campos_pendientes(f) for f in fichas)
    reqs = [rc.requerimiento_comunidad(f) for f in fichas]
    inv = rc.inventario_demo()
    r = rc.calcular_faltantes(reqs, inv["disponible"], inv["comprometido"])
    assert r[rc.FRAZADA].incompleto and r[rc.FRAZADA].requerido == 60 + 50 + 28 + 50 + 70


# ----------------------------------------------------------------------------- regresiones (revisión hito 4)
def test_redondeo_hacia_arriba_no_deja_corto():
    r = rc.requerimiento_comunidad(ficha("A", 7), por_persona={rc.CARPA: 0.2})     # 1.4 -> 2
    assert r.requerido[rc.CARPA] == 2
    r2 = rc.requerimiento_comunidad(ficha("A", 5), por_persona={rc.CARPA: 0.5})    # 2.5 -> 3 (no 2)
    assert r2.requerido[rc.CARPA] == 3


def test_redondeo_no_se_infla_por_error_de_punto_flotante():
    r = rc.requerimiento_comunidad(ficha("A", 50), por_persona={rc.CARPA: 0.2})    # 10.000000000000002 -> 10
    assert r.requerido[rc.CARPA] == 10


@pytest.mark.parametrize("valor", [float("nan"), float("inf")])
def test_nan_e_infinito_son_dato_invalido_en_espanol(valor):
    with pytest.raises(rc.DatoInvalido, match="entero"):
        rc.requerimiento_comunidad(rc.Ficha("X", valor, 0, "basico"))
    with pytest.raises(rc.DatoInvalido):
        rc.calcular_faltantes([], {rc.FRAZADA: valor})


def test_comprometido_mayor_que_disponible_se_marca():
    reqs = [rc.requerimiento_comunidad(ficha("A", 100))]
    f = rc.calcular_faltantes(reqs, {rc.FRAZADA: 10}, {rc.FRAZADA: 50})[rc.FRAZADA]
    assert f.neto == 0 and f.exceso_comprometido == 40
    assert rc.calcular_faltantes(reqs, {rc.FRAZADA: 100}, {rc.FRAZADA: 50})[rc.FRAZADA].exceso_comprometido == 0


def test_aviso_de_zona_fria_aparece_aunque_falte_poblacion():
    r = rc.requerimiento_comunidad(rc.Ficha("X", None, None, "sin_dato", zona_fria=True))
    assert r.estado == "pendiente" and any("hasta 3 frazadas" in a for a in r.avisos)


def test_aviso_de_zona_fria_dice_donde_ajustarlo_dentro_de_recursos():
    r = rc.requerimiento_comunidad(ficha("A", 40, zona_fria=True))
    aviso = next(a for a in r.avisos if "Zona fría" in a)
    assert "ajústalo en la pestaña Inventario o en la ficha de la comunidad" in aviso
    assert "Recursos → Inventario" not in aviso and "El evaluador decide" in aviso
