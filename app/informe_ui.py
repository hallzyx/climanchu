"""Informe descargable (hito 5): funciones puras, sin Streamlit.

Arma los `DatosInforme` de `climanchu.report` a partir del estado de la app y devuelve los bytes del PDF.
No contiene reglas nuevas: las evaluaciones salen de `app.priorizacion.evaluar_ventana` (la MISMA función
y las MISMAS series con las que se precalcula lo que el usuario ve en pantalla) y los recursos de
`app.recursos_ui.calcular_todo` (el mismo cálculo de la sección Recursos).

Un fallo al generar nunca se propaga: se devuelve un mensaje en español (`ResultadoInforme.error`).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from climanchu import report as rp

from climanchu.domain.recursos import FRAZADA as rc_FRAZADA

from . import priorizacion as pr
from . import recursos_ui as ru
from .services import _DIAS, _MESES, LIMA_UTC_OFFSET_H, lima_label

LIMA = timezone(timedelta(hours=LIMA_UTC_OFFSET_H))
MIME = "application/pdf"


# ----------------------------------------------------------------------------- contexto del pronóstico
def contexto_pronostico(Y, times, X_gfs, wlat, wlon, glat, glon, fuente: str) -> dict:
    """Lo que el informe necesita del pronóstico (se calcula una vez por pronóstico y se guarda en caché).

    Usa `priorizacion.series_comunidades` y `horas_lima`, exactamente como `build_priorizacion`.
    `X_gfs` debe estar ya alineado a `times` (`services.align_gfs`).
    """
    s = pr.series_comunidades(Y, X_gfs, wlat, wlon, glat, glon)
    return {"series": s, "hl": pr.horas_lima(times), "times": [str(t) for t in times], "fuente": fuente}


def evaluaciones(ctx: dict, inicio: int, largo: int = 24, simulacion: bool = False):
    """(evaluaciones Climanchu 3 km, evaluaciones global 27 km, a, b) de la ventana que empieza en `inicio`.

    Igual que `priorizacion.build_priorizacion`: con la simulación didáctica se restan
    `SIMULACION_ENFRIAR_C` °C a copias de las temperaturas del modelo Y del global.
    """
    s, hl = ctx["series"], ctx["hl"]
    inicio = max(0, min(int(inicio), len(hl) - 1))
    a, b = pr.ventana(len(hl), inicio, largo)
    MT, GT = s["m_t"], s["g_t"]
    if simulacion:
        MT, GT = pr.enfriar(MT, pr.SIMULACION_ENFRIAR_C), pr.enfriar(GT, pr.SIMULACION_ENFRIAR_C)
    evm, _ = pr.evaluar_ventana(s["nombres"], MT, s["m_v"], hl, a, b)
    evg, _ = pr.evaluar_ventana(s["nombres"], GT, s["g_v"], hl, a, b)
    return evm, evg, a, b


# ----------------------------------------------------------------------------- textos
def texto_ventana(times, a: int, b: int, largo: int = 24) -> str:
    """'mié 17 jul · 07:00 → jue 18 jul · 06:00 (24 h, hora de Lima)'. Avisa si la ventana quedó recortada."""
    n = b - a
    dur = f"{n} h" if n >= largo else f"solo {n} h de {largo} h: fin del pronóstico"
    return f"{lima_label(times[a])} → {lima_label(times[b - 1])} ({dur}, hora de Lima)"


def a_lima(ahora: datetime) -> datetime:
    if ahora.tzinfo is None:          # se asume UTC
        ahora = ahora.replace(tzinfo=timezone.utc)
    return ahora.astimezone(LIMA)


def texto_generado(ahora: datetime) -> str:
    """'lun 7 dic 2026 · 18:30 (hora de Lima)'."""
    d = a_lima(ahora)
    return f"{_DIAS[d.weekday()]} {d.day} {_MESES[d.month - 1]} {d.year} · {d:%H:%M} (hora de Lima)"


def nombre_archivo(ahora: datetime) -> str:
    """'climanchu_informe_AAAAMMDD_HHMM.pdf' con la fecha y hora de LIMA de la generación."""
    return f"climanchu_informe_{a_lima(ahora):%Y%m%d_%H%M}.pdf"


# ----------------------------------------------------------------------------- estado -> datos del informe
def estado_recursos(estado) -> dict:
    """Copia solo las claves de la sección Recursos (las de `recursos_ui.estado_inicial`)."""
    return {k: estado.get(k, v) for k, v in ru.estado_inicial().items()}


def huella_estado(estado) -> tuple:
    """Tupla estable y hashable con los valores de la sección Recursos (clave de caché del PDF)."""
    return tuple(sorted(estado_recursos(estado).items()))


def construir_datos(ctx: dict, inicio: int, largo: int, estado, simulacion: bool, ahora: datetime) -> rp.DatosInforme:
    evm, evg, a, b = evaluaciones(ctx, inicio, largo, simulacion)
    est = estado_recursos(estado)
    nombres = ru.nombres_demo()           # mismo índice de ficha que usa la sección Recursos
    calc = ru.calcular_todo(est, nombres)
    fichas = [ru.ficha_desde_estado(est, i, nm) for i, nm in enumerate(nombres)]
    return rp.DatosInforme(
        generado=texto_generado(ahora), ventana=texto_ventana(ctx["times"], a, b, largo), fuente=ctx["fuente"],
        evaluaciones=evm, evaluaciones_global=evg, fichas=fichas, requerimientos=calc["reqs"],
        faltantes=calc["faltantes"],
        # La app no tiene carga de datos reales: aunque se editen, las fichas parten de la demostración y no están
        # verificadas (mismo criterio que `recursos_ui.etiqueta_origen`). Se mantiene el rótulo de demostración.
        recursos_son_demo=True, simulacion=bool(simulacion), errores_recursos=calc["errores"],
        recursos_editados=ru.modificado(est), error_inventario=calc["error_inventario"],
        frazadas_por_persona=_pp_frazadas(est, nombres))


def _pp_frazadas(est: dict, nombres: list[str]) -> dict:
    """Frazadas por persona usadas en cada comunidad (para explicar la cifra: '70 (70 pers. × 1)')."""
    general = ru.por_persona_desde_estado(est)
    return {nm: ru.por_persona_comunidad(est, i, general).get(rc_FRAZADA) for i, nm in enumerate(nombres)}


@dataclass
class ResultadoInforme:
    pdf: bytes | None
    nombre: str
    ventana: str
    error: str | None = None


def preparar_informe(ctx: dict, inicio: int, largo: int, estado, simulacion: bool, ahora: datetime) -> ResultadoInforme:
    """Genera el PDF. Nunca lanza: si algo falla, `pdf` es None y `error` explica qué pasó en español."""
    nombre, vent = nombre_archivo(ahora), ""
    try:
        datos = construir_datos(ctx, inicio, largo, estado, simulacion, ahora)
        vent = datos.ventana
        return ResultadoInforme(rp.generar_pdf(datos), nombre, vent)
    except Exception as e:  # noqa: BLE001 - se informa al usuario, la app sigue funcionando
        return ResultadoInforme(None, nombre, vent, "No se pudo generar el informe PDF. El resto de la app sigue "
                                                  f"funcionando; revise los datos e inténtelo de nuevo. Detalle técnico: {e}")


def resumen_contenido(ctx: dict, inicio: int, largo: int, simulacion: bool, estado) -> str:
    """Frase que se muestra junto al botón: qué ventana y qué datos incluirá el informe."""
    a, b = pr.ventana(len(ctx["hl"]), max(0, min(int(inicio), len(ctx["hl"]) - 1)), largo)
    partes = [f"Ventana: {texto_ventana(ctx['times'], a, b, largo)}",
              "Pronóstico: " + ("DEMOSTRACIÓN: ejemplo real de julio 2024, no es el pronóstico de hoy"
                                if ctx["fuente"] == "demo" else "pronóstico de hoy, en vivo"),
              "Fichas e inventario: " + ru.etiqueta_origen(estado_recursos(estado))]
    if simulacion:
        partes.append(f"SIMULACIÓN DIDÁCTICA (−{pr.SIMULACION_ENFRIAR_C:g} °C): NO ES EL PRONÓSTICO")
    return " · ".join(partes)
