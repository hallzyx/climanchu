"""Caso de uso: prioridad de revisión de las comunidades en una ventana de horas.

Une las series (modelo 3 km y GFS global) con las reglas de `climanchu.domain.exposure`. Sin Streamlit ni MCP:
lo consumen tanto la interfaz como el servidor para agentes.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from climanchu.domain import exposure as ex

from .series import enfriar, horas_lima, ventana

VENTANA_MIN_H = ex.MIN_HORAS_VALIDAS
VENTANA_MAX_H = 48


@dataclass
class ResultadoPrioridad:
    inicio: int                                  # índice de la primera hora de la ventana
    fin: int                                     # índice exclusivo
    horas: list[int]                             # hora local de Lima de cada paso de la ventana
    evaluaciones: list[ex.Evaluacion]            # Climanchu 3 km, en el orden de `nombres`
    evaluaciones_global: list[ex.Evaluacion]     # pronóstico global 27 km
    ordenadas: list[dict]                        # salida de `exposure.ordenar` (modelo)
    cambios: list[dict]                          # salida de `exposure.comparar_con_global`


def validar_ventana(largo: int, inicio: int, n_horas: int) -> tuple[int, int]:
    """Valida los parámetros de una ventana y devuelve (inicio, largo) enteros o lanza ValueError."""
    if isinstance(largo, bool) or isinstance(inicio, bool) or int(largo) != largo or int(inicio) != inicio:
        raise ValueError("inicio y largo de la ventana deben ser números enteros")
    largo, inicio = int(largo), int(inicio)
    if not VENTANA_MIN_H <= largo <= VENTANA_MAX_H:
        raise ValueError(f"El largo de la ventana debe estar entre {VENTANA_MIN_H} y {VENTANA_MAX_H} horas")
    if not 0 <= inicio < n_horas:
        raise ValueError(f"El inicio debe estar entre 0 y {n_horas - 1} (horas desde el inicio del pronóstico)")
    return inicio, largo


def evaluar_prioridad(series: dict, times, inicio: int = 0, largo: int = 24,
                      enfriar_c: float = 0.0) -> ResultadoPrioridad:
    """Evalúa todas las comunidades en la ventana [inicio, inicio+largo) (recortada al final del pronóstico).

    `series` es la salida de `series.series_comunidades`. `enfriar_c` > 0 solo sirve para simulaciones didácticas.
    """
    nombres = series["nombres"]
    H = len(times)
    inicio, largo = validar_ventana(largo, inicio, H)
    a, b = ventana(H, inicio, largo)
    hl = horas_lima(times)
    mt = enfriar(series["m_t"], enfriar_c) if enfriar_c else np.asarray(series["m_t"], dtype=np.float64)
    gt = enfriar(series["g_t"], enfriar_c) if enfriar_c else np.asarray(series["g_t"], dtype=np.float64)
    evm, evg = [], []
    for i, nm in enumerate(nombres):
        evm.append(ex.evaluar_comunidad(nm, mt[i, a:b], series["m_v"][i, a:b], hl[a:b]))
        evg.append(ex.evaluar_comunidad(nm, gt[i, a:b], series["g_v"][i, a:b], hl[a:b]))
    return ResultadoPrioridad(a, b, hl[a:b], evm, evg, ex.ordenar(evm), ex.comparar_con_global(evm, evg))
