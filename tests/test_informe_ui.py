"""Pruebas de la integración del informe descargable en la app (hito 5): app/informe_ui.py."""
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pypdf
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import informe_ui as iu  # noqa: E402
from app import priorizacion as pz  # noqa: E402
from app import recursos_ui as ru  # noqa: E402
from app.services import align_gfs  # noqa: E402
from climanchu import report as rp  # noqa: E402
from climanchu.domain import recursos as rc  # noqa: E402

AHORA = datetime(2026, 12, 7, 23, 30, tzinfo=timezone.utc)      # 18:30 en Lima


@pytest.fixture(scope="module")
def demo():
    """Pipeline de demostración real (modelo + GFS del reto), como lo arma app.py."""
    from climanchu.forecast import run_forecast
    from climanchu.model.predictor import Climanchu
    m = Climanchu()
    f = run_forecast(m, hours=48, demo=True)
    X = align_gfs(f.X, f.X_times, f.times)
    prio = pz.build_priorizacion(f.Y, f.times, X, m.wrf_lats, m.wrf_lons, m.statics.glat, m.statics.glon)
    ctx = iu.contexto_pronostico(f.Y, f.times, X, m.wrf_lats, m.wrf_lons, m.statics.glat, m.statics.glon, f.source)
    return prio, ctx


def texto_pdf(pdf: bytes) -> str:
    return "\n".join(p.extract_text() for p in pypdf.PdfReader(BytesIO(pdf)).pages)


# ----------------------------------------------------------------------------- textos y nombre de archivo
def test_nombre_de_archivo_y_generado_en_hora_de_lima():
    assert iu.nombre_archivo(AHORA) == "climanchu_informe_20261207_1830.pdf"
    # pasada la medianoche UTC sigue siendo el día anterior en Lima
    assert iu.nombre_archivo(datetime(2026, 12, 8, 2, 5, tzinfo=timezone.utc)) == "climanchu_informe_20261207_2105.pdf"
    assert iu.nombre_archivo(datetime(2026, 12, 8, 2, 5)) == "climanchu_informe_20261207_2105.pdf"   # sin zona = UTC
    assert iu.texto_generado(AHORA) == "lun 7 dic 2026 · 18:30 (hora de Lima)"


def test_texto_ventana_avisa_si_esta_recortada():
    times = ["2024071712", "2024071713", "2024071811"]
    assert iu.texto_ventana(times, 0, 3, 3) == "mié 17 jul · 07:00 → jue 18 jul · 06:00 (3 h, hora de Lima)"
    assert "solo 2 h de 24 h" in iu.texto_ventana(times, 1, 3, 24)


def test_huella_estable_y_sensible_a_ediciones():
    a = ru.estado_inicial()
    b = dict(reversed(list(a.items())))
    b["otra_clave_de_la_app"] = 1                        # lo ajeno a Recursos no cuenta
    assert iu.huella_estado(a) == iu.huella_estado(b)
    a[ru.clave_ficha(0, "afectadas")] = 999
    assert iu.huella_estado(a) != iu.huella_estado(b)
    hash(iu.huella_estado(a))


# ----------------------------------------------------------------------------- fallos -> mensaje
def test_un_fallo_se_convierte_en_mensaje(monkeypatch):
    r = iu.preparar_informe({}, 0, 24, ru.estado_inicial(), False, AHORA)      # contexto vacío
    assert r.pdf is None and r.error.startswith("No se pudo generar el informe PDF")
    assert r.nombre == "climanchu_informe_20261207_1830.pdf"


def test_fallo_del_dibujo_del_pdf_no_rompe(demo, monkeypatch):
    _, ctx = demo

    def explota(_):
        raise RuntimeError("fuente no encontrada")
    monkeypatch.setattr(rp, "generar_pdf", explota)
    r = iu.preparar_informe(ctx, 0, 24, ru.estado_inicial(), False, AHORA)
    assert r.pdf is None and "fuente no encontrada" in r.error and r.ventana


# ----------------------------------------------------------------------------- igual que en pantalla
@pytest.mark.parametrize("largo", [24, 48])
@pytest.mark.parametrize("sim", [False, True])
def test_evaluaciones_iguales_a_las_de_pantalla(demo, largo, sim):
    prio, ctx = demo
    serie = "sim" if sim else "real"
    for h in (0, 7, 30, 44, 47):
        evm, evg, a, b = iu.evaluaciones(ctx, h, largo, sim)
        paso = prio[serie][str(largo)][h]
        assert (a, b) == (paso["a"], paso["b"])
        assert [pz.NIVELES.index(e.nivel) for e in evm] == [m["nv"] for m in paso["m"]]
        assert [e.motivo for e in evm] == [m["mo"] for m in paso["m"]]
        assert [pz.NIVELES.index(e.nivel) for e in evg] == [g["nv"] for g in paso["g"]]
        # y lo mismo que muestra la sección Recursos (contexto_h3)
        ctx_r = ru.contexto_h3(prio, h, largo, serie)
        assert {e.nombre: pz.NIVELES.index(e.nivel) for e in evm} == {k: v["nv"] for k, v in ctx_r.items()}
        primero = [e.nombre for e in evm][paso["o"][0]]
        assert ctx_r[primero]["pos"] == 1


def test_pdf_desde_el_pipeline_demo(demo):
    prio, ctx = demo
    r = iu.preparar_informe(ctx, 0, 24, ru.estado_inicial(), False, AHORA)
    assert r.error is None and r.pdf.startswith(b"%PDF")
    txt = texto_pdf(r.pdf)
    assert "Climanchu · Informe de revisión y recursos" in txt
    assert "DATOS DE DEMOSTRACIÓN" in txt and "(ficticios)" in txt
    assert "SIMULACIÓN" not in txt
    assert "lun 7 dic 2026 · 18:30 (hora de Lima)" in txt
    assert r.ventana in txt.replace("\n", " ") or "mié 17 jul · 07:00" in txt
    primero = prio["nombres"][prio["real"]["24"][0]["o"][0]]
    assert f"Primera en la lista de revisión: {primero}" in txt


def test_simulacion_en_datos_y_banner(demo):
    prio, ctx = demo
    d = iu.construir_datos(ctx, 0, 24, ru.estado_inicial(), True, AHORA)
    assert d.simulacion is True
    assert [pz.NIVELES.index(e.nivel) for e in d.evaluaciones] == [m["nv"] for m in prio["sim"]["24"][0]["m"]]
    assert rp.BANNER_SIMULACION in rp.construir_informe(d).banners
    txt = texto_pdf(iu.preparar_informe(ctx, 0, 24, ru.estado_inicial(), True, AHORA).pdf)
    assert "SIMULACIÓN DIDÁCTICA" in txt


def test_la_ventana_y_las_ediciones_llegan_al_informe(demo):
    _, ctx = demo
    est = ru.estado_inicial()
    d0 = iu.construir_datos(ctx, 0, 24, est, False, AHORA)
    d1 = iu.construir_datos(ctx, 12, 24, est, False, AHORA)
    assert d0.ventana != d1.ventana and d1.ventana.startswith("mié 17 jul · 19:00")
    huaraz = ru.nombres_demo().index("Huaraz")
    est[ru.clave_ficha(huaraz, "afectadas")] = 200
    d2 = iu.construir_datos(ctx, 0, 24, est, False, AHORA)
    req = {r.nombre: r for r in d2.requerimientos}
    assert req["Huaraz"].personas == 200 + (est[ru.clave_ficha(huaraz, "damnificadas")] or 0)
    assert d2.faltantes[rc.FRAZADA].requerido > d0.faltantes[rc.FRAZADA].requerido
    assert iu.resumen_contenido(ctx, 0, 24, False, est).endswith("con ediciones del usuario")


def test_dato_invalido_queda_pendiente_en_el_informe(demo):
    _, ctx = demo
    est = ru.estado_inicial()
    est[ru.clave_ficha(0, "afectadas")] = -5
    r = iu.preparar_informe(ctx, 0, 24, est, False, AHORA)
    assert r.error is None
    assert "dato inválido" in texto_pdf(r.pdf)


def test_ventana_casi_al_final_del_pronostico_no_rompe(demo):
    _, ctx = demo
    r = iu.preparar_informe(ctx, 44, 24, ru.estado_inicial(), False, AHORA)      # quedan 4 h: todo pendiente
    assert r.error is None and "solo 4 h de 24 h" in r.ventana
    assert "0 en rojo, 0 en ámbar, 0 en verde y 6 sin datos de pronóstico (pendientes de verificación)" in texto_pdf(r.pdf).replace("\n", " ")


def test_ediciones_se_rotulan_como_datos_editados_sin_verificar(demo):
    _, ctx = demo
    est = ru.estado_inicial()
    sin = iu.preparar_informe(ctx, 0, 24, est, False, AHORA)
    assert "DATOS DE DEMOSTRACIÓN (ficticios)" in " ".join(texto_pdf(sin.pdf).split())
    est[ru.clave_ficha(ru.nombres_demo().index("Huaraz"), "afectadas")] = 200
    con = iu.preparar_informe(ctx, 0, 24, est, False, AHORA)
    t = " ".join(texto_pdf(con.pdf).split())
    assert "DATOS EDITADOS POR EL USUARIO" in t and "DATOS DE DEMOSTRACIÓN (ficticios)" not in t


def test_inventario_invalido_en_la_app_explica_el_motivo(demo):
    _, ctx = demo
    est = ru.estado_inicial()
    est[ru.clave_inv("disponible", rc.FRAZADA)] = -3
    r = iu.preparar_informe(ctx, 0, 24, est, False, AHORA)
    assert r.error is None
    t = " ".join(texto_pdf(r.pdf).split())
    assert "No se pudo calcular el inventario" in t and "Motivo:" in t
