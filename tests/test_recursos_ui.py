"""Pruebas de la capa de presentación del hito 4 (app/recursos_ui.py): entradas, formato, filas y estado."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import recursos_ui as ui  # noqa: E402
from climanchu.domain import recursos as rc  # noqa: E402

NOMBRES = ui.nombres_demo()


@pytest.fixture
def est():
    return ui.estado_inicial()


# ----------------------------------------------------------------------------- entradas
@pytest.mark.parametrize("x", [None, "", "  ", float("nan")])
def test_entrada_vacia_es_none_nunca_cero(x):
    assert ui.entrada_a_entero(x) is None and ui.entrada_a_cantidad(x) is None


def test_entrada_a_entero_convierte_sin_validar():
    assert ui.entrada_a_entero(5.0) == 5 and isinstance(ui.entrada_a_entero(5.0), int)
    assert ui.entrada_a_entero("12") == 12
    assert ui.entrada_a_entero(0) == 0                 # cero registrado sigue siendo cero
    assert ui.entrada_a_entero(-3) == -3               # el dominio dará el mensaje
    assert ui.entrada_a_entero(2.5) == 2.5


def test_entrada_a_cantidad_admite_decimales():
    assert ui.entrada_a_cantidad(1.0) == 1 and isinstance(ui.entrada_a_cantidad(1.0), int)
    assert ui.entrada_a_cantidad("0,2") == pytest.approx(0.2)


# ----------------------------------------------------------------------------- formato
def test_formato_none_y_cifras():
    assert ui.fmt_cantidad(None) == "no registrado"
    assert ui.fmt_cantidad(None, ui.SIN_CALCULAR) == "sin calcular"
    assert ui.fmt_cantidad(0) == "0"
    assert ui.fmt_cantidad(1234) == "1 234"
    assert ui.fmt_cantidad(0.25) == "0,25"
    assert ui.fmt_pct(None) == "—" and ui.fmt_pct(100 / 150) == "67 %"


def test_bloques_y_barra_de_cobertura():
    assert ui.bloques_cobertura(None) == 0
    assert ui.bloques_cobertura(0.0) == 0
    assert ui.bloques_cobertura(0.62) == 6
    assert ui.bloques_cobertura(0.999) == 9            # no se ve "lleno" si no es 100 %
    assert ui.bloques_cobertura(1.0) == 10
    assert "sin calcular" in ui.barra_html(None)
    h = ui.barra_html(0.62)
    assert "62 %" in h and h.count('class="on') == 6 and "low" not in h


def test_mensaje_legible_traduce_campos():
    m = ui.mensaje_legible("Caraz: ninos_pequenos: no puede ser negativo")
    assert m == "Caraz: niños pequeños: no puede ser negativo"
    assert "comprometido de frazadas" in ui.mensaje_legible("comprometido[frazada]: no puede ser negativo")
    assert ui.mensaje_legible("cama: la cantidad por persona no puede ser negativa").startswith("Camas:")


# ----------------------------------------------------------------------------- estado inicial y restablecer
def test_estado_inicial_refleja_demo(est):
    demo = rc.datos_demo()
    for i, f in enumerate(demo):
        assert est[ui.clave_ficha(i, "afectadas")] == f.afectadas
        assert est[ui.clave_ficha(i, "alojamiento")] == f.alojamiento
    assert est[ui.clave_pp(rc.FRAZADA)] == 1
    for b in (rc.CAMA, rc.COLCHON, rc.CARPA):
        assert est[ui.clave_pp(b)] is None                # sin referencia: vacío, no 0
    assert est[ui.clave_inv("disponible", rc.FRAZADA)] == 180
    assert not ui.modificado(est) and ui.etiqueta_origen(est) == ui.ETIQUETA_DEMO


def test_restablecer_y_completar(est):
    est[ui.clave_ficha(0, "afectadas")] = 999
    del est[ui.clave_inv("comprometido", rc.CAMA)]
    assert ui.modificado(est) and "con ediciones" in ui.etiqueta_origen(est)
    assert ui.completar_estado(est) == [ui.clave_inv("comprometido", rc.CAMA)]
    assert est[ui.clave_ficha(0, "afectadas")] == 999     # completar no pisa lo editado
    ui.restablecer(est)
    assert est == ui.estado_inicial() and not ui.modificado(est)


def test_ficha_desde_estado_respeta_none(est):
    f = ui.ficha_desde_estado(est, NOMBRES.index("Recuay"), "Recuay")
    assert f.afectadas is None and f.damnificadas is None and f.alojamiento == "sin_dato" and f.zona_fria


# ----------------------------------------------------------------------------- cálculo con el dominio
def test_demo_total_es_minimo_conocido_por_recuay(est):
    c = ui.calcular_todo(est, NOMBRES)
    fz = c["faltantes"][rc.FRAZADA]
    assert fz.requerido == 258 and fz.neto == 160 and fz.faltante == 98 and fz.incompleto
    assert "Recuay" in fz.comunidades_pendientes
    filas = ui.filas_requerimiento(c["reqs"], c["faltantes"], c["errores"])
    tot = filas[-1]
    assert tot["nombre"] == "TOTAL" and tot[rc.FRAZADA] == "258 (mínimo conocido)" and tot[rc.CAMA] == "sin calcular"
    rec = next(f for f in filas if f["nombre"] == "Recuay")
    assert rec["estado"] == ui.PENDIENTE and rec[rc.FRAZADA] == ui.PENDIENTE and rec["personas"] == ui.PENDIENTE
    hz = next(f for f in filas if f["nombre"] == "Huaraz")
    assert hz[rc.CAMA] == "sin calcular" and hz[rc.FRAZADA] == "60"


def test_ejemplo_propuesta_150_requeridas_100_netas_faltan_50():
    est = ui.estado_inicial()
    nombres = ["A", "B", "C"]
    for i in range(3):
        est[ui.clave_ficha(i, "afectadas")] = 50
        est[ui.clave_ficha(i, "damnificadas")] = 0
        est[ui.clave_ficha(i, "alojamiento")] = "basico"
        for campo in ("ninos_pequenos", "adultos_mayores", "movilidad_reducida"):
            est[ui.clave_ficha(i, campo)] = 0
        est[ui.clave_ficha(i, "zona_fria")] = False
    est[ui.clave_inv("disponible", rc.FRAZADA)] = 100
    est[ui.clave_inv("comprometido", rc.FRAZADA)] = 0
    c = ui.calcular_todo(est, nombres)
    fila = next(f for f in ui.filas_faltantes(c["faltantes"]) if f["bien"] == rc.FRAZADA)
    assert (fila["requerido"], fila["neto"], fila["faltante"]) == ("150", "100", "50")
    assert fila["cobertura"] == pytest.approx(100 / 150) and not fila["incompleto"]


def test_campo_vacio_deja_pendiente_y_minimo_conocido(est):
    i = NOMBRES.index("Caraz")
    est[ui.clave_ficha(i, "damnificadas")] = None
    c = ui.calcular_todo(est, NOMBRES)
    fz = c["faltantes"][rc.FRAZADA]
    assert {"Caraz", "Recuay"} <= set(fz.comunidades_pendientes)
    assert fz.requerido == 258 - 50                        # Caraz no se cuenta como 0: se lista aparte
    fila = next(f for f in ui.filas_faltantes(c["faltantes"]) if f["bien"] == rc.FRAZADA)
    assert "(al menos)" in fila["faltante"] and "Caraz" in fila["nota"]


def test_negativo_da_mensaje_en_espanol_y_no_rompe(est):
    i = NOMBRES.index("Carhuaz")
    est[ui.clave_ficha(i, "ninos_pequenos")] = -5
    c = ui.calcular_todo(est, NOMBRES)
    assert c["errores"]["Carhuaz"] == "Carhuaz: niños pequeños: no puede ser negativo"
    r = next(r for r in c["reqs"] if r.nombre == "Carhuaz")
    assert r.estado == "pendiente" and r.requerido[rc.FRAZADA] is None
    assert "Carhuaz" in c["faltantes"][rc.FRAZADA].comunidades_pendientes
    fila = next(f for f in ui.filas_requerimiento(c["reqs"], c["faltantes"], c["errores"]) if f["nombre"] == "Carhuaz")
    assert fila["estado"].startswith("dato inválido") and "negativo" in fila["pendientes"]


def test_grupo_mayor_que_poblacion_es_dato_invalido(est):
    i = NOMBRES.index("Huaraz")
    est[ui.clave_ficha(i, "adultos_mayores")] = 500
    c = ui.calcular_todo(est, NOMBRES)
    assert "no puede superar la población" in c["errores"]["Huaraz"]


def test_cantidad_por_persona_de_camas_quita_sin_calcular(est):
    c0 = ui.calcular_todo(est, NOMBRES)
    assert c0["faltantes"][rc.CAMA].requerido is None
    est[ui.clave_pp(rc.CAMA)] = 1.0
    c = ui.calcular_todo(est, NOMBRES)
    f = c["faltantes"][rc.CAMA]
    assert f.requerido == 258 and f.faltante == 258 - 40
    fila = next(x for x in ui.filas_faltantes(c["faltantes"]) if x["bien"] == rc.CAMA)
    assert not fila["sin_calcular"] and fila["faltante"] == "218 (al menos)"


def test_cantidad_por_persona_negativa_se_informa(est):
    est[ui.clave_pp(rc.CARPA)] = -1.0
    c = ui.calcular_todo(est, NOMBRES)
    assert c["error_pp"] == "Carpas: la cantidad por persona no puede ser negativa"


def test_zona_fria_muestra_aviso_y_frazadas_propias(est):
    i = NOMBRES.index("Huaraz")
    est[ui.clave_ficha(i, "zona_fria")] = True
    c = ui.calcular_todo(est, NOMBRES)
    r = next(r for r in c["reqs"] if r.nombre == "Huaraz")
    assert any("hasta 3 frazadas por persona" in a for a in r.avisos)
    assert r.requerido[rc.FRAZADA] == 60                  # el tope NO se aplica solo
    est[ui.clave_frazada_local(i)] = 2.0                  # el evaluador decide 2 por persona aquí
    r = next(r for r in ui.calcular_todo(est, NOMBRES)["reqs"] if r.nombre == "Huaraz")
    assert r.requerido[rc.FRAZADA] == 120
    otra = next(r for r in ui.calcular_todo(est, NOMBRES)["reqs"] if r.nombre == "Caraz")
    assert otra.requerido[rc.FRAZADA] == 50               # no afecta a otras comunidades


def test_inventario_invalido_no_rompe(est):
    est[ui.clave_inv("comprometido", rc.FRAZADA)] = -1
    c = ui.calcular_todo(est, NOMBRES)
    assert c["faltantes"] is None and "comprometido de frazadas" in c["error_inventario"]


def test_comprometido_mayor_que_disponible_se_anota(est):
    est[ui.clave_inv("comprometido", rc.CARPA)] = 50
    c = ui.calcular_todo(est, NOMBRES)
    fila = next(x for x in ui.filas_faltantes(c["faltantes"]) if x["bien"] == rc.CARPA)
    assert fila["neto"] == "0" and "supera lo disponible" in fila["nota"]


def test_resumen_comunidad_distingue_pendiente_de_sin_calcular(est):
    c = ui.calcular_todo(est, NOMBRES)
    rec = dict(ui.resumen_comunidad(next(r for r in c["reqs"] if r.nombre == "Recuay")))
    hz = dict(ui.resumen_comunidad(next(r for r in c["reqs"] if r.nombre == "Huaraz")))
    assert rec["Frazadas"] == ui.PENDIENTE and hz["Camas"] == ui.SIN_CALCULAR and hz["Frazadas"] == "60"


# ----------------------------------------------------------------------------- contexto del hito 3
def _prio():
    m = lambda nv, pos: {"nv": nv, "pos": pos, "mo": f"motivo {pos}"}  # noqa: E731
    paso0 = {"m": [m(1, 2), m(0, 1), m(2, 3)]}
    paso1 = {"m": [m(2, 3), m(1, 2), m(0, 1)]}
    return {"nombres": ["A", "B", "C"], "real": {"24": [paso0, paso1]}}


def test_contexto_h3_y_orden():
    ctx = ui.contexto_h3(_prio(), 0)
    assert ctx["B"]["nivel"] == "ROJO" and ctx["B"]["pos"] == 1 and ctx["A"]["sym"] == "!"
    assert ui.orden_fichas(["A", "B", "C"], ctx) == [1, 0, 2]
    assert ui.orden_fichas(["A", "B", "C"], ui.contexto_h3(_prio(), 1)) == [2, 1, 0]
    assert ui.contexto_h3(_prio(), 99)["C"]["pos"] == 1      # hora fuera de rango: se acota
    assert ui.contexto_h3(None, 0) == {} and ui.orden_fichas(["A", "B"], {}) == [0, 1]


def test_textos_obligatorios():
    assert "PRELIMINAR" in ui.AVISO_H4 and "EDAN" in ui.AVISO_H4 and "Anexo N.º 06" in ui.AVISO_H4
    assert "no asigna ni entrega bienes" in ui.AVISO_H4
    assert ui.ETIQUETA_DEMO == "DATOS DE DEMOSTRACIÓN (ficticios)"
    assert "agregadas" in ui.AVISO_PRIVACIDAD
    assert ui.PLACEHOLDER_PP == "ingrese la cantidad por persona"


# ----------------------------------------------------------------------------- textos de la página /recursos
def _demo_frazadas():
    """Requerido / neto / faltante de frazadas calculados aparte, desde los datos de demostración."""
    req = sum((f.afectadas + f.damnificadas) * rc.REFERENCIAS[rc.FRAZADA]["por_persona"]
              for f in rc.datos_demo() if f.afectadas is not None and f.damnificadas is not None)
    inv = rc.inventario_demo()
    neto = inv["disponible"][rc.FRAZADA] - inv["comprometido"][rc.FRAZADA]
    sin = [f.nombre for f in rc.datos_demo() if f.afectadas is None or f.damnificadas is None]
    return req, neto, sin


def test_subtitulo_dice_para_que_sirve_que_los_datos_son_de_ejemplo_y_que_la_ia_no_los_calcula():
    para_que, origen = ui.SUBTITULO
    assert "frazadas faltan" in para_que and "almacén" in para_que
    assert "de ejemplo" in origen and "EDAN" in origen
    assert "La IA no calcula estas cifras" in origen and "pronostica el frío" in origen


def test_tarjeta_del_faltante_muestra_la_resta_calculada(est):
    from app import recursos_view as rv
    req, neto, sin = _demo_frazadas()
    assert sin == ["Recuay"]
    c = ui.calcular_todo(est, NOMBRES)
    html_ = rv.kpis_frazadas(c, [])
    assert f"{req} requeridas − {neto} libres en almacén" in html_            # 258 − 160
    assert "al menos, porque falta Recuay" in html_ and f"{req - neto} (al menos)" in html_
    assert "como mínimo" not in html_ and "rojo o ámbar" not in html_
    f = c["faltantes"][rc.FRAZADA]
    assert ui.resta_frazadas(f) == f"{req} requeridas − {neto} libres en almacén · al menos, porque falta Recuay"


def test_resta_singular_plural_y_sin_comunidades_pendientes():
    f = rc.Faltante(rc.FRAZADA, 1, 1, 0, 1, 0, 1.0, True, ["Caraz", "Recuay"])
    assert ui.resta_frazadas(f) == "1 requerida − 1 libre en almacén · al menos, porque faltan Caraz y Recuay"
    f = rc.Faltante(rc.FRAZADA, 10, 4, 0, 4, 6, 0.4, False, [])
    assert ui.resta_frazadas(f) == "10 requeridas − 4 libres en almacén"
    assert ui.resta_frazadas(rc.Faltante(rc.CAMA, None, 4, 0, 4, None, None, True, ["X"])) == ""


def test_bienes_sin_calcular_van_en_una_sola_linea_y_nunca_como_cero(est):
    from app import recursos_view as rv
    c = ui.calcular_todo(est, NOMBRES)
    sin = ui.bienes_sin_cantidad(c["reqs"])
    assert sin == [rc.CAMA, rc.COLCHON, rc.CARPA]
    assert ui.linea_sin_calcular(sin) == ("Camas, colchones y carpas: sin calcular hasta que se ingrese la cantidad "
                                          "por persona (pestaña Inventario).")
    falt = rv.tabla_faltantes(ui.filas_faltantes(c["faltantes"]), sin)
    req = rv.tabla_requerimiento(ui.filas_requerimiento(c["reqs"], c["faltantes"], c["errores"]), sin)
    for t in (falt, req):
        assert "sin calcular" not in t and "Camas" not in t and "Carpas" not in t
    assert "Frazadas" in falt and "Frazadas" in req
    # sin omitir, los bienes sin cantidad se rotulan «sin calcular», nunca 0
    for fila in ui.filas_faltantes(c["faltantes"]):
        if fila["bien"] in sin:
            assert fila["requerido"] == fila["faltante"] == "sin calcular"
    # el dato de que no hay referencia cargada sigue en «¿Cómo se calcula?»
    det = rv.como_se_calcula(c, [])
    assert "Camas, colchones y carpas" in det and "no hay referencia cargada" in det and "IA no interviene" in det


def test_con_cantidad_por_persona_el_bien_vuelve_a_la_tabla(est):
    from app import recursos_view as rv
    est[ui.clave_pp(rc.CAMA)] = 1.0
    c = ui.calcular_todo(est, NOMBRES)
    sin = ui.bienes_sin_cantidad(c["reqs"])
    assert rc.CAMA not in sin and ui.linea_sin_calcular(sin).startswith("Colchones y carpas:")
    assert "Camas" in rv.tabla_faltantes(ui.filas_faltantes(c["faltantes"]), sin)


def test_textos_de_vacio_son_ciertos_para_fichas_e_inventario(est):
    assert "se asume que no hay (0)" in ui.TEXTO_INVENTARIO_VACIO
    assert "nunca se da por disponible lo que no está anotado" in ui.TEXTO_INVENTARIO_VACIO
    assert "no registrado" in ui.TEXTO_FICHA_VACIA and "nunca cero" in ui.TEXTO_FICHA_VACIA
    est[ui.clave_inv("disponible", rc.FRAZADA)] = None          # inventario vacío -> 0 disponible
    est[ui.clave_inv("comprometido", rc.FRAZADA)] = None
    f = ui.calcular_todo(est, NOMBRES)["faltantes"][rc.FRAZADA]
    assert f.disponible == 0 and f.neto == 0 and f.faltante == f.requerido
    est[ui.clave_ficha(0, "afectadas")] = None                   # ficha vacía -> no registrado, no cero
    r = ui.calcular_todo(est, NOMBRES)["reqs"][0]
    assert r.personas is None and r.requerido[rc.FRAZADA] is None and "personas afectadas" in r.pendientes


def test_nota_de_necesidades_particulares_y_que_no_cambian_la_cifra(est):
    assert ui.NOTA_NECESIDADES == "Informativo: no cambia el cálculo de frazadas; ayuda a priorizar la entrega."
    antes = ui.calcular_todo(est, NOMBRES)["faltantes"][rc.FRAZADA]
    for campo in ("ninos_pequenos", "adultos_mayores", "movilidad_reducida"):
        est[ui.clave_ficha(0, campo)] = 0
    est[ui.clave_ficha(0, "alojamiento")] = "danado"
    despues = ui.calcular_todo(est, NOMBRES)["faltantes"][rc.FRAZADA]
    assert (antes.requerido, antes.faltante) == (despues.requerido, despues.faltante)


def test_la_pagina_ya_no_dice_recursos_inventario_ni_cuenta_vacios_como_cero():
    src = (Path(__file__).resolve().parents[1] / "app" / "recursos_view.py").read_text(encoding="utf-8")
    assert "Recursos → Inventario" not in src and "se cuenta como 0" not in src
    assert "ui.NOTA_NECESIDADES" in src and "ui.TEXTO_INVENTARIO_VACIO" in src and "ui.SUBTITULO" in src
