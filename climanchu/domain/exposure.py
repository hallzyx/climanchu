"""Exposición meteorológica al frío y al viento y priorización de comunidades (hito 3).

Reglas puras (sin Streamlit, sin red): reciben series horarias y devuelven una evaluación
explicable. Principios (ver propuesta Climanchu, sección 10):
  - El pronóstico es un factor COMPLEMENTARIO: solo mide la exposición exterior prevista;
    no incluye vulnerabilidad, alojamiento ni necesidades reales de las personas.
  - La falta de datos genera una tarea de verificación ("pendiente"), nunca "sin riesgo".
  - El resultado es una sugerencia de REVISIÓN, no una orden; ninguna comunidad queda excluida.
  - No se diagnostica hipotermia ni se estima la temperatura interior de un refugio.

Los umbrales son criterios propuestos por el equipo, NO una norma oficial: deben validarse con
especialistas (p. ej. SENAMHI/INDECI) antes de un uso operativo.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

# ----------------------------------------------------------------------------- umbrales
HELADA_C = 0.0              # T <= 0 °C: helada
FRIO_ALERTA_C = 4.0         # 0 < T <= 4 °C: frío a vigilar
SENSACION_CRITICA_C = -5.0  # sensación térmica <= -5 °C (con viento fuerte) = crítico
VIENTO_FUERTE_KMH = 25.0    # viento >= 25 km/h: fuerte

# Incertidumbre del modelo (RMSE en validación del 16 al 30 de junio, a las 8 horas del test):
# T ≈ 0.79 K, U ≈ 1.54 m/s, V ≈ 1.46 m/s. Se usa un margen de 1 RMSE.
SIGMA_T_C = 0.8
SIGMA_VIENTO_KMH = 5.4      # 1.5 m/s

ROJO, AMBAR, VERDE, PENDIENTE = "rojo", "ambar", "verde", "pendiente"
_ORDEN = {ROJO: 0, AMBAR: 1, VERDE: 2, PENDIENTE: 1}  # pendiente se revisa antes que verde

MIN_HORAS_VALIDAS = 6       # menos horas que esto = datos insuficientes
NOCHE_LIMA = (18, 9)        # de 18:00 a 08:59 hora de Lima se considera "noche"


# ----------------------------------------------------------------------------- físicas
def wind_chill_c(t_c, v_kmh):
    """Sensación térmica (Environment Canada / NWS). Solo si T <= 10 °C y viento > 4.8 km/h."""
    t = np.asarray(t_c, dtype=np.float64)
    v = np.asarray(v_kmh, dtype=np.float64)
    vp = np.power(np.maximum(v, 1e-9), 0.16)
    wc = 13.12 + 0.6215 * t - 11.37 * vp + 0.3965 * t * vp
    return np.where((t <= 10.0) & (v > 4.8), wc, t)


def es_noche(hora_lima: int) -> bool:
    ini, fin = NOCHE_LIMA
    return hora_lima >= ini or hora_lima < fin


def _nivel_hora(t_c: np.ndarray, v_kmh: np.ndarray) -> np.ndarray:
    """Nivel por hora: 0 = rojo, 1 = ámbar, 2 = verde."""
    wc = wind_chill_c(t_c, v_kmh)
    rojo = (t_c <= HELADA_C) | ((wc <= SENSACION_CRITICA_C) & (v_kmh >= VIENTO_FUERTE_KMH))
    ambar = (t_c <= FRIO_ALERTA_C) | (v_kmh >= VIENTO_FUERTE_KMH)
    return np.where(rojo, 0, np.where(ambar, 1, 2))


def _indice_hora(t_c: np.ndarray, v_kmh: np.ndarray) -> np.ndarray:
    """Índice continuo RELATIVO de exposición (>= 0). No es una escala oficial; sirve para ordenar."""
    t_ef = wind_chill_c(t_c, v_kmh)
    frio = np.clip((FRIO_ALERTA_C - t_ef) / 10.0, 0.0, None)
    viento = np.clip((v_kmh - 15.0) / 40.0, 0.0, None)
    return frio + 0.5 * viento


# ----------------------------------------------------------------------------- evaluación
@dataclass
class Evaluacion:
    nombre: str
    nivel: str                          # rojo | ambar | verde | pendiente
    indice: float                       # índice relativo de la peor hora
    peor_hora: int | None               # posición dentro de la ventana
    t_min_c: float | None
    t_min_hora: int | None
    sensacion_min_c: float | None
    viento_max_kmh: float | None
    viento_max_hora: int | None
    de_noche: bool | None               # ¿la peor hora cae de noche (hora de Lima)?
    incierta: bool                      # el nivel cambia dentro del margen de error del modelo
    nivel_peor_caso: str | None
    nivel_mejor_caso: str | None
    motivo: str
    avisos: list[str] = field(default_factory=list)
    # Posición de la peor hora dentro de la ventana ORIGINAL recibida (incluye horas sin dato).
    # `peor_hora` cuenta solo entre horas válidas; se conserva por compatibilidad.
    peor_pos: int | None = None


def _etiqueta(hora_lima: int) -> str:
    return f"{hora_lima:02d}:00"


def evaluar_comunidad(nombre: str, t_c, v_kmh, horas_lima) -> Evaluacion:
    """Evalúa la exposición de una comunidad en una ventana de horas consecutivas.

    t_c: temperatura (°C); v_kmh: rapidez del viento (km/h); horas_lima: hora local (0-23) de cada paso.
    Valores no finitos se tratan como datos faltantes.
    """
    t = np.asarray(t_c, dtype=np.float64)
    v = np.asarray(v_kmh, dtype=np.float64)
    h = np.asarray(horas_lima, dtype=int)
    if not (len(t) == len(v) == len(h)):
        raise ValueError("t_c, v_kmh y horas_lima deben tener la misma longitud")

    ok = np.isfinite(t) & np.isfinite(v)
    if ok.sum() < MIN_HORAS_VALIDAS:
        return Evaluacion(nombre, PENDIENTE, 0.0, None, None, None, None, None, None, None, False, None, None,
                          "Datos meteorológicos insuficientes: pendiente de verificación. "
                          "La falta de datos no significa ausencia de riesgo.",
                          ["datos_insuficientes"])
    avisos = []
    if not ok.all():
        avisos.append(f"faltan {int((~ok).sum())} horas de datos")
    pos_orig = np.where(ok)[0]
    t, v, h = t[ok], v[ok], h[ok]

    nivel_h = _nivel_hora(t, v)
    idx_h = _indice_hora(t, v)
    nivel = int(nivel_h.min())
    k = int(np.argmax(idx_h))                      # peor hora por índice continuo
    wc = wind_chill_c(t, v)

    # peor / mejor caso con el margen de error del modelo
    peor = int(_nivel_hora(t - SIGMA_T_C, v + SIGMA_VIENTO_KMH).min())
    mejor = int(_nivel_hora(t + SIGMA_T_C, np.clip(v - SIGMA_VIENTO_KMH, 0, None)).min())
    nombres = {0: ROJO, 1: AMBAR, 2: VERDE}

    i_t, i_v = int(np.argmin(t)), int(np.argmax(v))
    ev = Evaluacion(
        nombre=nombre, nivel=nombres[nivel], indice=float(idx_h[k]), peor_hora=k,
        t_min_c=float(t[i_t]), t_min_hora=int(h[i_t]), sensacion_min_c=float(wc.min()),
        viento_max_kmh=float(v[i_v]), viento_max_hora=int(h[i_v]),
        de_noche=es_noche(int(h[k])), incierta=bool(peor != mejor),
        nivel_peor_caso=nombres[peor], nivel_mejor_caso=nombres[mejor], motivo="", avisos=avisos,
    )
    ev.peor_pos = int(pos_orig[k])
    ev.motivo = _motivo(ev)
    return ev


def _hora(hora_lima: int) -> str:
    """'04:00 (noche)' o '15:00' en hora de Lima."""
    return f"{_etiqueta(hora_lima)}" + (" (noche)" if es_noche(hora_lima) else "")


def _motivo(ev: Evaluacion) -> str:
    """Texto explicativo. Cada cifra va con su propia hora (hora de Lima) para no confundir."""
    if ev.nivel == ROJO:
        if ev.t_min_c <= HELADA_C:
            base = f"Helada prevista: {ev.t_min_c:.1f} °C a las {_hora(ev.t_min_hora)}"
            if ev.viento_max_kmh >= VIENTO_FUERTE_KMH:
                base += f"; viento de hasta {ev.viento_max_kmh:.0f} km/h a las {_hora(ev.viento_max_hora)}"
        else:
            base = (f"Sensación de {ev.sensacion_min_c:.1f} °C con viento fuerte "
                    f"(hasta {ev.viento_max_kmh:.0f} km/h a las {_hora(ev.viento_max_hora)})")
    elif ev.nivel == AMBAR:
        partes = []
        if ev.t_min_c <= FRIO_ALERTA_C:
            partes.append(f"frío de {ev.t_min_c:.1f} °C a las {_hora(ev.t_min_hora)}")
        if ev.viento_max_kmh >= VIENTO_FUERTE_KMH:
            partes.append(f"viento de hasta {ev.viento_max_kmh:.0f} km/h a las {_hora(ev.viento_max_hora)}")
        base = "Vigilar: " + " y ".join(partes)
    else:
        return f"Sin exposición destacada: mínima {ev.t_min_c:.1f} °C, viento máximo {ev.viento_max_kmh:.0f} km/h"
    if ev.incierta:
        base += (f". Cerca del umbral (margen de error del modelo: ±{SIGMA_T_C} °C y "
                 f"±{SIGMA_VIENTO_KMH:.1f} km/h): confirmar en campo")
    return base


_NOMBRE_NIVEL = {ROJO: "rojo", AMBAR: "ámbar", VERDE: "verde", PENDIENTE: "pendiente de verificación"}


# ----------------------------------------------------------------------------- ranking
def ordenar(evaluaciones: list[Evaluacion]) -> list[dict]:
    """Ordena de mayor a menor prioridad de REVISIÓN.

    Devuelve dicts {evaluacion, posicion, empate_con_siguiente}. Dos comunidades consecutivas
    están en "empate técnico" si sus índices difieren menos que el margen de incertidumbre.
    """
    margen = SIGMA_T_C / 10.0 + 0.5 * SIGMA_VIENTO_KMH / 40.0  # error del modelo en unidades del índice
    orden = sorted(evaluaciones, key=lambda e: (_ORDEN[e.nivel], -e.indice, e.nombre))
    out = []
    for i, e in enumerate(orden):
        sig = orden[i + 1] if i + 1 < len(orden) else None
        empate = bool(sig and e.nivel != PENDIENTE and sig.nivel == e.nivel and abs(e.indice - sig.indice) < margen)
        out.append({"evaluacion": e, "posicion": i + 1, "empate_con_siguiente": empate})
    return out


def razon_nivel(e: Evaluacion) -> str:
    """Qué variable decide el nivel, con su cifra y el umbral (solo texto; las reglas están en `_nivel_hora`).

    Ej.: 'por viento: 28 km/h ≥ 25', 'por helada: mínima -0.1 °C ≤ 0', 'mínima 6.7 °C > 4 y viento máximo 18 km/h < 25'.
    """
    if e.nivel == PENDIENTE or e.t_min_c is None or e.viento_max_kmh is None:
        return "datos meteorológicos insuficientes"
    t, v, s = e.t_min_c, e.viento_max_kmh, e.sensacion_min_c
    if e.nivel == ROJO:
        if t <= HELADA_C:
            return f"por helada: mínima {t:.1f} °C ≤ {HELADA_C:g}"
        return (f"por sensación térmica: {s:.1f} °C ≤ {SENSACION_CRITICA_C:g} con viento de {v:.0f} km/h "
                f"≥ {VIENTO_FUERTE_KMH:g}")
    if e.nivel == AMBAR:
        partes = []
        if t <= FRIO_ALERTA_C:
            partes.append(f"por frío: mínima {t:.1f} °C ≤ {FRIO_ALERTA_C:g}")
        if v >= VIENTO_FUERTE_KMH:
            partes.append(f"por viento: {v:.0f} km/h ≥ {VIENTO_FUERTE_KMH:g}")
        return " y ".join(partes)
    return f"mínima {t:.1f} °C > {FRIO_ALERTA_C:g} y viento máximo {v:.0f} km/h < {VIENTO_FUERTE_KMH:g}"


def comparar_con_global(eval_modelo: list[Evaluacion], eval_global: list[Evaluacion]) -> list[dict]:
    """Qué cambia al usar el modelo de 3 km en lugar del pronóstico global de 27 km.

    Devuelve, por comunidad: nivel y posición con cada pronóstico y si cambian. Ambas listas deben
    contener las mismas comunidades.
    """
    if {e.nombre for e in eval_modelo} != {e.nombre for e in eval_global}:
        raise ValueError("Las evaluaciones deben cubrir las mismas comunidades")
    pos_m = {d["evaluacion"].nombre: d["posicion"] for d in ordenar(eval_modelo)}
    pos_g = {d["evaluacion"].nombre: d["posicion"] for d in ordenar(eval_global)}
    glob = {e.nombre: e for e in eval_global}
    out = []
    for e in eval_modelo:
        g = glob[e.nombre]
        cambia_nivel = e.nivel != g.nivel
        cambia_pos = pos_m[e.nombre] != pos_g[e.nombre]
        txt = ""
        nm, ng = _NOMBRE_NIVEL[e.nivel], _NOMBRE_NIVEL[g.nivel]
        if cambia_nivel:
            txt = (f"El pronóstico global lo clasificaría '{ng}' ({razon_nivel(g)}); "
                   f"Climanchu 3 km lo clasifica '{nm}' ({razon_nivel(e)}).")
        elif cambia_pos:
            txt = (f"Mismo nivel, pero pasa del puesto {pos_g[e.nombre]} (global) al {pos_m[e.nombre]} (Climanchu).")
        out.append({"nombre": e.nombre, "nivel_modelo": e.nivel, "nivel_global": g.nivel,
                    "posicion_modelo": pos_m[e.nombre], "posicion_global": pos_g[e.nombre],
                    "cambia_nivel": cambia_nivel, "cambia_posicion": cambia_pos, "texto": txt})
    return out
