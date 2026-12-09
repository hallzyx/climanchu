"""Pruebas del informe descargable (hito 5)."""
import sys
from io import BytesIO
from pathlib import Path

import numpy as np
import pypdf
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from climanchu import report as rp  # noqa: E402
from climanchu.domain import exposure as ex  # noqa: E402
from climanchu.domain import recursos as rc  # noqa: E402

H = list(range(18, 24)) + list(range(0, 18))


def serie(t, v):
    return np.full(24, t, float), np.full(24, v, float)


def datos(simulacion=False, fuente="demo", recursos_demo=True, nombres=("Chavín de Huántar", "Huaraz", "Recuay")):
    frio = [ex.evaluar_comunidad(nombres[0], *serie(-3, 30), H), ex.evaluar_comunidad(nombres[1], *serie(12, 5), H),
            ex.evaluar_comunidad(nombres[2], np.full(24, np.nan), np.full(24, np.nan), H)]
    glob = [ex.evaluar_comunidad(nombres[0], *serie(2, 30), H), ex.evaluar_comunidad(nombres[1], *serie(12, 5), H),
            ex.evaluar_comunidad(nombres[2], *serie(12, 5), H)]
    fichas = [rc.Ficha(nombres[0], 50, 20, "limitado", zona_fria=True), rc.Ficha(nombres[1], 60, 0, "protegido"),
              rc.Ficha(nombres[2])]
    reqs = [rc.requerimiento_comunidad(f) for f in fichas]
    falt = rc.calcular_faltantes(reqs, {rc.FRAZADA: 100}, {rc.FRAZADA: 10})
    return rp.DatosInforme(generado="lun 7 dic 2026 · 18:30 (hora de Lima)", ventana="mié 17 jul 07:00 → jue 18 jul 06:00",
                           fuente=fuente, evaluaciones=frio, evaluaciones_global=glob, fichas=fichas,
                           requerimientos=reqs, faltantes=falt, recursos_son_demo=recursos_demo, simulacion=simulacion)


def texto_pdf(pdf: bytes) -> str:
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(pdf)).pages)


def test_el_contenido_resume_niveles_y_primera_comunidad():
    inf = rp.construir_informe(datos())
    assert "1 en rojo, 0 en ámbar, 1 en verde y 1 sin datos de pronóstico (pendientes de verificación)" in inf.resumen[0]
    assert "Chavín de Huántar" in inf.resumen[1]
    assert [f["comunidad"] for f in inf.prioridad][0] == "Chavín de Huántar"
    assert inf.prioridad[0]["nivel"] == "rojo" and inf.prioridad[0]["puesto"] == 1


def test_banners_segun_el_origen_de_los_datos():
    assert rp.BANNER_DEMO in rp.construir_informe(datos()).banners
    assert rp.BANNER_DEMO_RECURSOS in rp.construir_informe(datos()).banners
    assert rp.BANNER_SIMULACION in rp.construir_informe(datos(simulacion=True)).banners
    limpio = rp.construir_informe(datos(fuente="open-meteo", recursos_demo=False))
    assert limpio.banners == []


def test_lo_pendiente_nunca_se_presenta_como_cero_ni_como_sin_riesgo():
    inf = rp.construir_informe(datos())
    recuay = [f for f in inf.recursos_filas if f["comunidad"] == "Recuay"][0]
    assert recuay["estado"] == "pendiente" and recuay["personas"] == "no registrado"
    assert recuay["bienes"][rc.FRAZADA] == "faltan datos"          # ficha incompleta: nunca 0
    assert "(mínimo conocido)" in inf.recursos_total[rc.FRAZADA]
    pend = [f for f in inf.prioridad if f["nivel"] == "pendiente"][0]
    assert "pendiente" in pend["nivel_txt"].lower() and "sin riesgo" not in pend["motivo"].lower()
    falt = inf.faltantes_filas[0]
    assert "(al menos)" in falt["faltante"]


def test_bienes_sin_referencia_dicen_sin_calcular():
    inf = rp.construir_informe(datos())
    camas = [f for f in inf.faltantes_filas if f["bien"] == rc.ETIQUETAS[rc.CAMA]][0]
    assert camas["faltante"] == "sin calcular" and camas["cobertura"] == "sin calcular"


def test_cambios_frente_al_global_se_reportan():
    inf = rp.construir_informe(datos())
    assert any("Chavín de Huántar" in c and "'ámbar'" in c for c in inf.cambios)
    assert not inf.cambios_vacio == ""


def test_sin_cambios_se_dice_con_claridad():
    d = datos()
    d.evaluaciones_global = d.evaluaciones
    inf = rp.construir_informe(d)
    assert inf.cambios == [] and "coinciden" in inf.cambios_vacio


def test_comunidades_distintas_dan_error():
    d = datos()
    d.evaluaciones_global = d.evaluaciones_global[:2]
    with pytest.raises(ValueError):
        rp.construir_informe(d)


def test_faltantes_none_no_rompe():
    d = datos()
    d.faltantes = None
    inf = rp.construir_informe(d)
    assert inf.faltantes_filas == []
    assert inf.recursos_total is not None and "(mínimo conocido)" in inf.recursos_total[rc.FRAZADA]   # el total no depende del inventario
    assert rp.informe_a_pdf(inf).startswith(b"%PDF")


def test_el_pdf_es_valido_y_conserva_acentos_y_avisos():
    pdf = rp.generar_pdf(datos())
    assert pdf.startswith(b"%PDF") and len(pdf) > 10_000
    t = " ".join(texto_pdf(pdf).split())            # normaliza saltos de línea
    for esperado in ("Informe de revisión y recursos", "DATOS DE DEMOSTRACIÓN", "Chavín de Huántar", "Áncash",
                     "no una norma oficial", "decisión final es de la autoridad", "Prioridad de revisión",
                     "FALTAN DATOS", "PENDIENTE", "Faltantes frente al inventario", "Limitaciones y verificaciones pendientes"):
        assert esperado in t, esperado
    assert "°C" in t and "±" in t and "−" in t


def test_el_pdf_marca_la_simulacion_cuando_esta_activa():
    assert "SIMULACIÓN DIDÁCTICA" in texto_pdf(rp.generar_pdf(datos(simulacion=True)))
    assert "SIMULACIÓN DIDÁCTICA" not in texto_pdf(rp.generar_pdf(datos(simulacion=False)))


def test_nombres_con_caracteres_especiales_no_rompen_el_pdf():
    d = datos(nombres=("Cerro <Alto> & Co.", "Huaraz", "Recuay"))
    t = texto_pdf(rp.generar_pdf(d))
    assert "Cerro <Alto> & Co." in t


def test_no_hay_lenguaje_de_orden_ni_diagnostico():
    t = texto_pdf(rp.generar_pdf(datos())).lower()
    for prohibido in ("debe evacuar", "evacúe", "hipotermia grave", "diagnóstico de"):
        assert prohibido not in t
    assert "sin riesgo" not in t.replace("no que no exista riesgo", "")


def test_bien_sin_cantidad_por_persona_no_lista_a_todas_como_pendientes():
    inf = rp.construir_informe(datos())
    camas = [f for f in inf.faltantes_filas if f["bien"] == rc.ETIQUETAS[rc.CAMA]][0]
    assert "sin cantidad por persona" in camas["obs"] and "faltan datos de:" not in camas["obs"]
    frazadas = [f for f in inf.faltantes_filas if f["bien"] == rc.ETIQUETAS[rc.FRAZADA]][0]
    assert "faltan datos de: Recuay" in frazadas["obs"]


# ----------------------------------------------------------------------------- regresiones (revisión hito 5)
def test_datos_editados_se_rotulan_distinto_de_la_demostracion_pura():
    d = datos()
    d.recursos_editados = True
    inf = rp.construir_informe(d)
    assert rp.BANNER_RECURSOS_EDITADOS in inf.banners and rp.BANNER_DEMO_RECURSOS not in inf.banners
    assert inf.banner_recursos == rp.BANNER_RECURSOS_EDITADOS
    t = " ".join(texto_pdf(rp.informe_a_pdf(inf)).split())
    assert "DATOS EDITADOS POR EL USUARIO" in t and "sin verificar" in t
    assert rp.construir_informe(datos()).banner_recursos == rp.BANNER_DEMO_RECURSOS
    limpio = rp.construir_informe(datos(fuente="open-meteo", recursos_demo=False))
    assert limpio.banner_recursos is None


def test_inventario_invalido_explica_el_motivo_y_conserva_el_total():
    d = datos()
    d.faltantes = None
    d.error_inventario = "disponible de frazadas: no puede ser negativo"
    t = " ".join(texto_pdf(rp.generar_pdf(d)).split())
    assert "Motivo: disponible de frazadas: no puede ser negativo" in t
    assert "(mínimo conocido)" in t                                    # sigue apareciendo el total del requerimiento


def test_signo_menos_tipografico_tambien_en_los_textos_del_dominio():
    inf = rp.construir_informe(datos())
    # signo menos tipográfico y coma decimal (español) también en los textos que vienen del dominio
    assert "−3,0 °C" in inf.prioridad[0]["motivo"] and "-3.0" not in inf.prioridad[0]["motivo"]
    assert "-3.0 °C" not in " ".join(inf.resumen) and "−3,0 °C" in " ".join(inf.resumen)
    assert rp._menos("entre -2.5 y 3 °C, 10-12 h, x-y") == "entre −2.5 y 3 °C, 10-12 h, x-y"   # guiones normales intactos


def test_es_coma_decimal_sin_tocar_horas():
    assert rp._es("Helada -0.1 °C a las 06:00 (±0.8 °C y ±5.4 km/h), 10-12 h") == \
        "Helada −0,1 °C a las 06:00 (±0,8 °C y ±5,4 km/h), 10-12 h"
    assert rp._num(-3.04) == "−3,0" and rp._num(None) == "—"


def test_frase_de_cambios_con_desglose():
    assert rp.frase_cambios(5, 4, 4, 6) == "5 de 6 comunidades cambian de nivel o de puesto (4 de nivel, 4 de puesto)"
    assert rp.frase_cambios(0, 0, 0, 6).startswith("Ninguna de las 6")


def test_frazadas_explican_personas_por_cantidad_y_la_nota_de_zona_fria_es_coherente():
    d = datos()
    d.frazadas_por_persona = {r.nombre: 1 for r in d.requerimientos}
    inf = rp.construir_informe(d)
    con = [f for f in inf.recursos_filas if f["bienes"][rc.FRAZADA][0].isdigit()]
    assert con and all("pers. × 1)" in f["bienes"][rc.FRAZADA] for f in con)
    assert all("contradic" not in n for n in inf.notas_recursos)
    for n in inf.notas_recursos:
        if "Zona fría" in n:
            assert "se calcula 1 frazada por persona" in n and "hasta 3 frazadas por persona" in n


def test_nota_de_zona_fria_del_pdf_no_habla_de_pestanas():
    inf = rp.construir_informe(datos())
    notas = [n for n in inf.notas_recursos if "Zona fría" in n]
    assert notas and all("ajústalo en Recursos (Inventario o la ficha de la comunidad)" in n for n in notas)
    assert all("pestaña" not in n and "Recursos → Inventario" not in n for n in notas)
