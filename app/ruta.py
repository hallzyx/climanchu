"""Ruta de ayuda y franja de Inicio: funciones puras, sin Streamlit.

Convierte el precálculo de prioridad (app/priorizacion.py, reglas de `climanchu.domain.exposure`) y el
cálculo de Recursos (app/recursos_ui.py, reglas de `climanchu.domain.recursos`) en "estaciones" listas para
dibujar, en el ORDEN de revisión que ya decidió el dominio. Aquí no se evalúa ni se reordena nada.

La ruta solo expresa ORDEN de visita: no hay datos de vías, así que no se muestran distancias ni tiempos.
"""
from __future__ import annotations

import re

from climanchu.domain import exposure as ex
from climanchu.domain import recursos as rc

from . import recursos_ui as ui

# Mismos textos que el tablero y la sección Recursos (color + símbolo + texto; nunca solo color)
NIVEL_TXT = ui.NIVEL_TXT
CLASE_NIVEL = {0: "rojo", 1: "ambar", 2: "verde", 3: "pend"}


def es_num(texto: str) -> str:
    """Cifras en español para mostrar: coma decimal y signo menos tipográfico ('-0.1 °C' -> '−0,1 °C').

    Las horas ('07:00') y los guiones entre palabras no se tocan.
    """
    t = re.sub(r"(?<=\d)\.(?=\d)", ",", texto or "")
    return re.sub(r"(?<![\w])-(?=\d)", "−", t)


def motivo_corto(motivo: str) -> str:
    """Primera frase del motivo del dominio (sin el aviso de margen de error, que se muestra aparte)."""
    txt = (motivo or "").strip()
    corte = txt.find(". ")
    return txt if corte < 0 else txt[:corte]


def _hora(lima: list[str], k) -> str | None:
    if k is None or not lima:
        return None
    k = int(k)
    return lima[k] if 0 <= k < len(lima) else None


def _paso(prio: dict | None, h: int, largo: int, serie: str) -> dict | None:
    if not prio:
        return None
    pasos = (prio.get(serie) or {}).get(str(largo)) or []
    if not pasos:
        return None
    return pasos[max(0, min(int(h), len(pasos) - 1))]


def texto_abrigo(r: rc.Requerimiento | None, error: str | None = None, pp=None) -> tuple[str, bool]:
    """('70 frazadas (70 personas × 1)', False) o ('Faltan datos de la comunidad (…)', True).

    Nunca 0 si falta el dato. `pp`: frazadas por persona usadas para esa comunidad (para explicar la cifra).
    """
    if r is None:
        return "Sin ficha de recursos", True
    if error:
        return "Faltan datos de la comunidad (hay un dato inválido en la ficha)", True
    v = r.requerido.get(rc.FRAZADA)
    if v is None:
        if r.personas is None:
            falta = ", ".join(r.pendientes) if r.pendientes else "personas, alojamiento"
            return f"Faltan datos de la comunidad ({falta})", True
        return "Sin calcular: falta la cantidad de frazadas por persona", True
    txt = f"{ui.fmt_cantidad(v)} frazadas"
    if pp is not None and r.personas is not None:
        txt += f" ({ui.fmt_cantidad(r.personas)} personas × {ui.fmt_cantidad(pp)})"
    return txt, False


def frazadas_por_persona(estado) -> dict:
    """{comunidad: frazadas por persona que se usan para ella} (la general o la propia de la ficha)."""
    general = ui.por_persona_desde_estado(estado)
    return {nm: ui.por_persona_comunidad(estado, i, general).get(rc.FRAZADA)
            for i, nm in enumerate(ui.nombres_demo())}


def estaciones(prio: dict | None, lima: list[str], h: int = 0, largo: int = 24, serie: str = "real",
               calc: dict | None = None, pp: dict | None = None) -> list[dict]:
    """Estaciones de la ruta en el orden de revisión del dominio para la ventana que empieza en `h`.

    Cada estación: pos, nombre, nv, nivel, sym, desc, clase, motivo, motivo_corto, peor, noche, tmin, tmin_h,
    sens, vmax, vmax_h, incierta, avisos, empate (con la siguiente), cambio (texto frente al global),
    abrigo (texto), abrigo_pend (bool), req (Requerimiento o None), error (texto o None).
    [] si no hay precálculo.
    """
    p = _paso(prio, h, largo, serie)
    if p is None:
        return []
    nombres = prio.get("nombres", [])
    reqs = {r.nombre: r for r in (calc or {}).get("reqs", [])}
    errores = (calc or {}).get("errores", {}) or {}
    cambios = p.get("c") or [{}] * len(nombres)
    empates = p.get("e") or [False] * len(p["o"])
    out = []
    for k, i in enumerate(p["o"]):
        nm, m = nombres[i], p["m"][i]
        nivel, sym, desc = NIVEL_TXT[m["nv"]]
        r, err = reqs.get(nm), errores.get(nm)
        abrigo, pend = texto_abrigo(r, err, (pp or {}).get(nm)) if calc is not None else ("", False)
        out.append({
            "pos": m["pos"], "nombre": nm, "nv": m["nv"], "nivel": nivel, "sym": sym, "desc": desc,
            "clase": CLASE_NIVEL[m["nv"]], "motivo": es_num(m.get("mo", "")),
            "motivo_corto": es_num(motivo_corto(m.get("mo", ""))),
            "peor": _hora(lima, m.get("ph")), "noche": bool(m.get("no")),
            "tmin": m.get("tm"), "tmin_h": _hora(lima, m.get("tmh")), "sens": m.get("sm"),
            "vmax": m.get("vm"), "vmax_h": _hora(lima, m.get("vmh")), "incierta": bool(m.get("inc")),
            "avisos": list(m.get("av") or []), "empate": bool(empates[k]) if k < len(empates) else False,
            "cambio": es_num((cambios[i] or {}).get("tx", "")) if i < len(cambios) else "",
            "abrigo": abrigo, "abrigo_pend": pend, "req": r, "error": err, "ix": m.get("ix"),
        })
    for k, e in enumerate(out):
        e["razon"] = razon_puesto(out[k - 1] if k else None, e, out[k + 1] if k + 1 < len(out) else None)
    return out


# ----------------------------------------------------------------------------- por qué este orden
# Umbrales y márgenes: se importan del dominio (no se copian) para que lo que se explica sea lo que se aplica.
UMBRALES = {"helada": ex.HELADA_C, "frio": ex.FRIO_ALERTA_C, "sens": ex.SENSACION_CRITICA_C,
            "viento": ex.VIENTO_FUERTE_KMH, "sigma_t": ex.SIGMA_T_C, "sigma_v": ex.SIGMA_VIENTO_KMH}
NIVEL_LLANO = {0: "rojo", 1: "ámbar", 2: "verde", 3: "sin datos de pronóstico"}
TIP_MOMENTO = "Es cuándo llegar: no cambia el orden."
ROTULO_MOMENTO = "Momento de mayor frío y viento"


def num(x: float, dec: int | None = 1) -> str:
    """Cifra en español: coma decimal y signo menos tipográfico (-0.1 -> '−0,1'; 28.4 con dec=0 -> '28';
    dec=None: sin ceros de relleno, para umbrales: -5.0 -> '−5', 0.8 -> '0,8')."""
    return es_num(f"{x:g}") if dec is None else es_num(f"{x:.{dec}f}")


def razon_nivel_llana(e: dict) -> str:
    """Qué cifra decide el nivel de una estación, en palabras: 'helada de −0,1 °C (≤ 0 °C)'.

    Misma regla que `exposure._nivel_hora` (solo se describe, no se recalcula el nivel). '' si falta el dato."""
    t, v, s = e.get("tmin"), e.get("vmax"), e.get("sens")
    u = UMBRALES
    if e["nv"] == 3 or t is None or v is None:
        return ""
    if e["nv"] == 0:
        if t <= u["helada"]:
            return f"helada de {num(t)} °C (≤ {num(u['helada'], None)} °C)"
        return (f"sensación térmica de {num(s)} °C (≤ {num(u['sens'], None)} °C) con viento de {num(v, 0)} km/h "
                f"(≥ {num(u['viento'], None)} km/h)")
    if e["nv"] == 1:
        partes = []
        if t <= u["frio"]:
            partes.append(f"frío de {num(t)} °C (≤ {num(u['frio'], None)} °C)")
        if v >= u["viento"]:
            partes.append(f"viento de {num(v, 0)} km/h (≥ {num(u['viento'], None)} km/h)")
        return " y ".join(partes)
    return "sin helada, frío ni viento fuerte previstos"


def razon_puesto(anterior: dict | None, actual: dict, siguiente: dict | None = None) -> str:
    """«Por qué en este puesto», en una o dos líneas, con los datos de la estación y la anterior.

    Describe el orden que ya decidió `exposure.ordenar` (nivel → índice de exposición → nombre; empate técnico si
    los índices difieren menos que el error del modelo). `siguiente` no cambia el texto: el empate con la
    siguiente se marca en su propia estación. No reordena nada.
    """
    del siguiente
    if actual["nv"] == 3:
        return "Sin datos de pronóstico completos: se revisa antes que las verdes, pero hay que verificarla."
    nivel = NIVEL_LLANO[actual["nv"]]
    if anterior is None:
        rz = razon_nivel_llana(actual)
        return f"Es la primera porque es {nivel.upper()}" + (f": {rz}." if rz else ".")
    previa = anterior["nombre"]
    if anterior.get("empate"):
        return (f"Empate técnico con {previa}: la diferencia es menor que el error del modelo, así que el orden "
                "entre ambas no es concluyente.")
    if anterior["nv"] != actual["nv"]:
        if anterior["nv"] == 3 and actual["nv"] == 2:
            return (f"Va después de {previa} porque las verdes van al final; {previa} no tiene datos de pronóstico "
                    "y se revisa antes.")
        if anterior["nv"] == 3:
            return (f"Se revisa a la par que {previa} (sin datos de pronóstico); va después porque su exposición "
                    "prevista es igual o menor.")
        return f"Va después de {previa} porque su nivel es menor ({nivel} frente a {NIVEL_LLANO[anterior['nv']]})."
    return f"Mismo nivel que {previa} ({nivel}), pero con menos frío y viento a la vez."


def conteo_niveles(est: list[dict]) -> dict:
    """{'ROJO': n, 'ÁMBAR': n, 'VERDE': n, 'PENDIENTE': n} (siempre las cuatro claves)."""
    out = {NIVEL_TXT[k][0]: 0 for k in range(4)}
    for e in est:
        out[e["nivel"]] += 1
    return out


def frase_conteo(est: list[dict]) -> str:
    """'1 en rojo, 3 en ámbar, 2 en verde y 0 sin datos de pronóstico'.

    "Sin datos de pronóstico" (nivel PENDIENTE) significa verificar, nunca "sin riesgo".
    """
    c = conteo_niveles(est)
    return (f"{c['ROJO']} en rojo, {c['ÁMBAR']} en ámbar, {c['VERDE']} en verde y "
            f"{c['PENDIENTE']} sin datos de pronóstico")


def frase_conteo_natural(est: list[dict]) -> str:
    """'1 comunidad en rojo, 3 en ámbar y 2 en verde' (+ ' y N sin datos de pronóstico' solo si hay).

    «Sin datos de pronóstico» (PENDIENTE) significa verificar, nunca «sin riesgo»."""
    c = conteo_niveles(est)
    r = c["ROJO"]
    partes = [f"{r} comunidad{'' if r == 1 else 'es'} en rojo", f"{c['ÁMBAR']} en ámbar", f"{c['VERDE']} en verde"]
    if c["PENDIENTE"]:
        partes.append(f"{c['PENDIENTE']} sin datos de pronóstico")
    return ", ".join(partes[:-1]) + " y " + partes[-1]


def frase_cambios(prio: dict | None, h: int = 0, largo: int = 24, serie: str = "real") -> str:
    """'5 de 6 comunidades cambian de nivel o de puesto (4 de nivel, 4 de puesto)' frente al global de 27 km.

    Misma frase que el informe PDF (`climanchu.report`). '' si no hay precálculo.
    """
    p = _paso(prio, h, largo, serie)
    if p is None or not p.get("c"):
        return ""
    return frase_cambios_conteo(sum(1 for c in p["c"] if c.get("cn") or c.get("cp")),
                                sum(1 for c in p["c"] if c.get("cn")), sum(1 for c in p["c"] if c.get("cp")),
                                len(p["c"]))


def frase_cambios_conteo(n_alguno: int, n_nivel: int, n_puesto: int, n: int) -> str:
    if n_alguno == 0:
        return f"Ninguna de las {n} comunidades cambia de nivel ni de puesto"
    return (f"{n_alguno} de {n} comunidades cambian de nivel o de puesto "
            f"({n_nivel} de nivel, {n_puesto} de puesto)")


def requerido_rojo_ambar(est: list[dict]) -> tuple[int | None, list[str]]:
    """Frazadas requeridas para las comunidades en rojo o ámbar (las conocidas) y las que no tienen dato."""
    total, sin = 0, []
    hay = False
    for e in est:
        if e["nv"] not in (0, 1):
            continue
        r = e.get("req")
        v = None if r is None or e.get("error") else r.requerido.get(rc.FRAZADA)
        if v is None:
            sin.append(e["nombre"])
        else:
            total += v
            hay = True
    return (total if hay else None), sin


def cierre_abrigo(calc: dict | None) -> dict | None:
    """Total de frazadas al final de la ruta, con el mismo texto que la tabla de faltantes de Recursos.

    {'requerido','neto','faltante','incompleto','nota'} o None si el inventario tiene un dato inválido.
    """
    if not calc or calc.get("faltantes") is None:
        return None
    fila = next(f for f in ui.filas_faltantes(calc["faltantes"]) if f["bien"] == rc.FRAZADA)
    return {k: fila[k] for k in ("requerido", "neto", "faltante", "incompleto", "nota")}


def ediciones(estado) -> list[str]:
    """Lista legible de lo que difiere de los datos de demostración ('Huaraz: personas afectadas', …)."""
    ini = ui.estado_inicial()
    nombres = ui.nombres_demo()
    out = []
    for k, v in ini.items():
        if estado.get(k, v) == v:
            continue
        partes = k.split("_")
        if partes[1] == "f":
            i = int(partes[2])
            campo = "_".join(partes[3:])
            etq = "frazadas por persona propias" if campo == "pp_frazada" else ui.ETIQUETAS_CAMPO.get(campo, campo)
            out.append(f"{nombres[i]}: {etq.lower()}")
        elif partes[1] == "pp":
            out.append(f"Cantidad por persona: {ui.ETIQUETAS_CORTAS.get(partes[2], partes[2]).lower()}")
        elif partes[1] == "inv":
            out.append(f"Inventario: {partes[2]} de {ui.ETIQUETAS_CORTAS.get(partes[3], partes[3]).lower()}")
    return out


def frase_requerido(calc: dict | None, est: list[dict]) -> str | None:
    """'258 (mín.) para las 6 comunidades (180 para las que están en rojo o ámbar)'. None si el inventario es inválido.

    Aclara que el total incluye a las comunidades en verde (B7). Solo suma lo que ya calculó el dominio.
    """
    c = cierre_abrigo(calc)
    if c is None:
        return None
    n = len((calc or {}).get("reqs") or [])
    txt = f"{c['requerido']} para las {n} comunidades"
    ra, sin = requerido_rojo_ambar(est)
    if ra is not None:
        txt += (f" ({ui.fmt_cantidad(ra)}{' como mínimo' if sin else ''} para las que están en rojo o ámbar"
                + (f"; sin datos: {', '.join(sin)}" if sin else "") + ")")
    return txt
