"""Priorización de comunidades para el tablero (hito 3). Funciones puras, sin Streamlit.

Toma el pronóstico ya calculado (Climanchu 3 km y GFS global 27 km alineado a las mismas horas),
extrae las series horarias de cada comunidad y, para CADA hora de inicio posible, evalúa una ventana
de 24 h (o 48 h) con las reglas de `climanchu.domain.exposure` (que no se modifican aquí).
El resultado es un bloque JSON compacto que el tablero usa sin volver a Python al mover la hora.

Convenciones (ver README):
  * Salida Y (H,70,35,4): fila 0 = SUR.  GFS X (H,17,13,4): fila 0 = NORTE.
  * Horas UTC 'YYYYMMDDHH'; las horas que ve el usuario son de Lima (UTC-5).
"""
from __future__ import annotations

import numpy as np

from climanchu.domain import exposure as ex

from .communities import COMUNIDADES, Comunidad
from .services import assign_cells_to_gfs, community_cell, k_to_c, utc_to_lima, wind_speed_kmh

VENTANAS_H = (24, 48)          # largo de ventana que se ofrece en el tablero
SIMULACION_ENFRIAR_C = 8.0     # "Simulación didáctica": se restan 8 °C SOLO a las series de priorización
NIVELES = (ex.ROJO, ex.AMBAR, ex.VERDE, ex.PENDIENTE)   # índice = código numérico en el JSON


# ----------------------------------------------------------------------------- series
def series_modelo(Y, r: int, c: int) -> tuple[np.ndarray, np.ndarray]:
    """(T °C, viento km/h) de la celda de 3 km (r, c) de la salida Y. Fila 0 = SUR."""
    Y = np.asarray(Y, dtype=np.float64)
    return k_to_c(Y[:, r, c, 1]), wind_speed_kmh(Y[:, r, c, 2], Y[:, r, c, 3])


def series_global(X_gfs, gr: int, gc: int) -> tuple[np.ndarray, np.ndarray]:
    """(T °C, viento km/h) del punto GFS (gr, gc) del GFS alineado. Fila 0 = NORTE."""
    X = np.asarray(X_gfs, dtype=np.float64)
    return k_to_c(X[:, gr, gc, 1]), wind_speed_kmh(X[:, gr, gc, 2], X[:, gr, gc, 3])


def series_comunidades(Y, X_gfs, wlat, wlon, glat, glon,
                       comunidades: tuple[Comunidad, ...] = COMUNIDADES) -> dict:
    """Series de cada comunidad: celda de 3 km más cercana y el punto GFS asignado a esa celda.

    Devuelve {'nombres', 'celdas' [(r,c)], 'gfs' [(gr,gc)], 'm_t', 'm_v', 'g_t', 'g_v'} con arreglos (ncom, H).
    """
    R, C = assign_cells_to_gfs(wlat, wlon, glat, glon)
    out = {"nombres": [], "celdas": [], "gfs": [], "m_t": [], "m_v": [], "g_t": [], "g_v": []}
    for cm in comunidades:
        r, c = community_cell(cm.lat, cm.lon, wlat, wlon)
        gr, gc = int(R[r, c]), int(C[r, c])
        mt, mv = series_modelo(Y, r, c)
        gt, gv = series_global(X_gfs, gr, gc)
        out["nombres"].append(cm.nombre)
        out["celdas"].append((r, c))
        out["gfs"].append((gr, gc))
        for k, v in (("m_t", mt), ("m_v", mv), ("g_t", gt), ("g_v", gv)):
            out[k].append(v)
    for k in ("m_t", "m_v", "g_t", "g_v"):
        out[k] = np.stack(out[k]) if out[k] else np.zeros((0, 0))
    return out


def horas_lima(times) -> list[int]:
    """Hora local de Lima (0-23) de cada hora UTC 'YYYYMMDDHH'."""
    return [utc_to_lima(str(t)).hour for t in times]


def ventana(n_horas: int, inicio: int, largo: int) -> tuple[int, int]:
    """Índices [a, b) de la ventana que empieza en `inicio`; se recorta al final del pronóstico."""
    if not 0 <= inicio < n_horas:
        raise ValueError(f"inicio {inicio} fuera de 0..{n_horas - 1}")
    return inicio, min(n_horas, inicio + int(largo))


def enfriar(t_c, grados: float):
    """Copia de la serie de temperatura con `grados` °C menos (simulación didáctica). No muta la entrada."""
    return np.asarray(t_c, dtype=np.float64) - float(grados)


# ----------------------------------------------------------------------------- evaluación de una ventana
def _pos_valida(t, v, k: int | None) -> int | None:
    """Convierte una posición dentro de las horas VÁLIDAS (como la devuelve el dominio) a posición en la ventana."""
    if k is None:
        return None
    ok = np.flatnonzero(np.isfinite(t) & np.isfinite(v))
    return int(ok[k]) if 0 <= k < len(ok) else None


def _argpos(t, v, fn) -> int | None:
    ok = np.isfinite(t) & np.isfinite(v)
    if not ok.any():
        return None
    a = np.where(ok, t, np.nan)
    return int(fn(a))


def _r1(x):
    return None if x is None else round(float(x), 1)


def evaluar_ventana(nombres, T, V, hl, a: int, b: int):
    """Evalúa todas las comunidades en la ventana [a, b). T, V: (ncom, H). Devuelve (evaluaciones, extras)."""
    evs, extras = [], []
    for i, nm in enumerate(nombres):
        t, v = T[i, a:b], V[i, a:b]
        e = ex.evaluar_comunidad(nm, t, v, hl[a:b])
        evs.append(e)
        # posiciones ABSOLUTAS (índice de hora del pronóstico) para mostrar la fecha y hora de Lima
        p = _pos_valida(t, v, e.peor_hora)
        pt = _argpos(t, v, np.nanargmin) if e.t_min_c is not None else None
        pv = _argpos(v, t, np.nanargmax) if e.viento_max_kmh is not None else None
        extras.append({"peor": None if p is None else a + p, "tmin": None if pt is None else a + pt,
                       "vmax": None if pv is None else a + pv})
    return evs, extras


def _comparar(evs_m, evs_g) -> list[dict]:
    """`comparar_con_global` del dominio, protegido si un lado está 'pendiente' (sin mínima que citar)."""
    try:
        return ex.comparar_con_global(evs_m, evs_g)
    except TypeError:
        # El dominio formatea t_min_c con :.1f y falla cuando uno de los dos es 'pendiente' (t_min_c None).
        # Se reconstruye lo mismo sin la cifra; ver informe del hito 3.
        pos_m = {d["evaluacion"].nombre: d["posicion"] for d in ex.ordenar(evs_m)}
        pos_g = {d["evaluacion"].nombre: d["posicion"] for d in ex.ordenar(evs_g)}
        glob = {e.nombre: e for e in evs_g}
        out = []
        for e in evs_m:
            g = glob[e.nombre]
            cn, cp = e.nivel != g.nivel, pos_m[e.nombre] != pos_g[e.nombre]
            txt = ""
            if cn:
                txt = f"El pronóstico global lo clasificaría '{g.nivel}'; Climanchu 3 km lo clasifica '{e.nivel}'."
            elif cp:
                txt = f"Mismo nivel, pero pasa del puesto {pos_g[e.nombre]} (global) al {pos_m[e.nombre]} (Climanchu)."
            out.append({"nombre": e.nombre, "nivel_modelo": e.nivel, "nivel_global": g.nivel,
                        "posicion_modelo": pos_m[e.nombre], "posicion_global": pos_g[e.nombre],
                        "cambia_nivel": cn, "cambia_posicion": cp, "texto": txt})
        return out


def paso(nombres, MT, MV, GT, GV, hl, a: int, b: int) -> dict:
    """Resultado compacto de UNA ventana [a, b) (modelo y global) listo para JSON.

    Claves: a, b, n (horas), m (por comunidad, en el orden de `nombres`), o (orden de revisión con
    Climanchu: índices de comunidad), e (empate técnico con el siguiente, por posición),
    go (orden con el global), g (por comunidad: nivel y mínima del global), c (cambios por comunidad).
    """
    idx = {nm: i for i, nm in enumerate(nombres)}
    evs_m, xm = evaluar_ventana(nombres, MT, MV, hl, a, b)
    evs_g, _ = evaluar_ventana(nombres, GT, GV, hl, a, b)
    om, og = ex.ordenar(evs_m), ex.ordenar(evs_g)
    pos = {d["evaluacion"].nombre: d["posicion"] for d in om}
    m = []
    for e, x in zip(evs_m, xm):
        m.append({"nv": NIVELES.index(e.nivel), "ix": round(e.indice, 3), "pos": pos[e.nombre],
                  "ph": x["peor"], "tm": _r1(e.t_min_c), "tmh": x["tmin"], "sm": _r1(e.sensacion_min_c),
                  "vm": _r1(e.viento_max_kmh), "vmh": x["vmax"], "no": e.de_noche, "inc": e.incierta,
                  "pc": None if e.nivel_peor_caso is None else NIVELES.index(e.nivel_peor_caso),
                  "mc": None if e.nivel_mejor_caso is None else NIVELES.index(e.nivel_mejor_caso),
                  "mo": e.motivo, "av": list(e.avisos)})
    g = [{"nv": NIVELES.index(e.nivel), "tm": _r1(e.t_min_c), "vm": _r1(e.viento_max_kmh)} for e in evs_g]
    cmp_ = {d["nombre"]: d for d in _comparar(evs_m, evs_g)}
    c = []
    for nm in nombres:
        d = cmp_[nm]
        c.append({"cn": d["cambia_nivel"], "cp": d["cambia_posicion"], "pg": d["posicion_global"],
                  "pm": d["posicion_modelo"], "tx": d["texto"]})
    return {"a": a, "b": b, "n": b - a, "m": m, "g": g, "c": c,
            "o": [idx[d["evaluacion"].nombre] for d in om], "e": [d["empate_con_siguiente"] for d in om],
            "go": [idx[d["evaluacion"].nombre] for d in og], "ge": [d["empate_con_siguiente"] for d in og]}


def precalcular(nombres, MT, MV, GT, GV, hl, largos=VENTANAS_H) -> dict:
    """Para cada largo de ventana y CADA hora de inicio: el resultado de `paso`. {str(largo): [paso por inicio]}."""
    H = len(hl)
    return {str(L): [paso(nombres, MT, MV, GT, GV, hl, *ventana(H, h, L)) for h in range(H)] for L in largos}


def build_priorizacion(Y, times, X_gfs, wlat, wlon, glat, glon,
                       comunidades: tuple[Comunidad, ...] = COMUNIDADES,
                       largos=VENTANAS_H, enfriar_c: float = SIMULACION_ENFRIAR_C) -> dict:
    """Bloque 'prio' del payload del tablero: datos reales y, aparte, la simulación didáctica.

    La simulación resta `enfriar_c` °C a copias de las series (modelo y global) usadas SOLO para la
    priorización; no altera Y, X_gfs ni los mapas.
    """
    s = series_comunidades(Y, X_gfs, wlat, wlon, glat, glon, comunidades)
    hl = horas_lima(times)
    real = precalcular(s["nombres"], s["m_t"], s["m_v"], s["g_t"], s["g_v"], hl, largos)
    sim = precalcular(s["nombres"], enfriar(s["m_t"], enfriar_c), s["m_v"],
                      enfriar(s["g_t"], enfriar_c), s["g_v"], hl, largos)
    return {
        "nombres": s["nombres"], "gfs": [list(x) for x in s["gfs"]], "largos": list(largos),
        "niveles": list(NIVELES), "simC": enfriar_c,
        "sigma": {"t": ex.SIGMA_T_C, "wkmh": ex.SIGMA_VIENTO_KMH, "wms": round(ex.SIGMA_VIENTO_KMH / 3.6, 1)},
        "umbral": {"helada": ex.HELADA_C, "frio": ex.FRIO_ALERTA_C, "sens": ex.SENSACION_CRITICA_C,
                   "viento": ex.VIENTO_FUERTE_KMH, "minh": ex.MIN_HORAS_VALIDAS},
        "real": real, "sim": sim,
    }
