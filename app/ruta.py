"""Ruta de ayuda y franja de Inicio: funciones puras, sin Streamlit.

Convierte el precálculo de prioridad (app/priorizacion.py, reglas de `climanchu.domain.exposure`) y el
cálculo de Recursos (app/recursos_ui.py, reglas de `climanchu.domain.recursos`) en "estaciones" listas para
dibujar, en el ORDEN de revisión que ya decidió el dominio. Aquí no se evalúa ni se reordena nada.

La ruta solo expresa ORDEN de visita: no hay datos de vías, así que no se muestran distancias ni tiempos.
"""
from __future__ import annotations

from climanchu.domain import recursos as rc

from . import recursos_ui as ui

# Mismos textos que el tablero y la sección Recursos (color + símbolo + texto; nunca solo color)
NIVEL_TXT = ui.NIVEL_TXT
CLASE_NIVEL = {0: "rojo", 1: "ambar", 2: "verde", 3: "pend"}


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


def texto_abrigo(r: rc.Requerimiento | None, error: str | None = None) -> tuple[str, bool]:
    """('60 frazadas', False) o ('pendiente de verificación · falta: …', True). Nunca 0 si falta el dato."""
    if r is None:
        return "sin ficha de recursos", True
    if error:
        return f"{ui.PENDIENTE} · dato inválido en la ficha", True
    v = r.requerido.get(rc.FRAZADA)
    if v is None:
        falta = ", ".join(r.pendientes) if r.pendientes else "datos de la ficha"
        return f"{ui.PENDIENTE} · falta: {falta}", True
    return f"{ui.fmt_cantidad(v)} frazadas", False


def estaciones(prio: dict | None, lima: list[str], h: int = 0, largo: int = 24, serie: str = "real",
               calc: dict | None = None) -> list[dict]:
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
        abrigo, pend = texto_abrigo(r, err) if calc is not None else ("", False)
        out.append({
            "pos": m["pos"], "nombre": nm, "nv": m["nv"], "nivel": nivel, "sym": sym, "desc": desc,
            "clase": CLASE_NIVEL[m["nv"]], "motivo": m.get("mo", ""), "motivo_corto": motivo_corto(m.get("mo", "")),
            "peor": _hora(lima, m.get("ph")), "noche": bool(m.get("no")),
            "tmin": m.get("tm"), "tmin_h": _hora(lima, m.get("tmh")), "sens": m.get("sm"),
            "vmax": m.get("vm"), "vmax_h": _hora(lima, m.get("vmh")), "incierta": bool(m.get("inc")),
            "avisos": list(m.get("av") or []), "empate": bool(empates[k]) if k < len(empates) else False,
            "cambio": (cambios[i] or {}).get("tx", "") if i < len(cambios) else "",
            "abrigo": abrigo, "abrigo_pend": pend, "req": r, "error": err,
        })
    return out


def conteo_niveles(est: list[dict]) -> dict:
    """{'ROJO': n, 'ÁMBAR': n, 'VERDE': n, 'PENDIENTE': n} (siempre las cuatro claves)."""
    out = {NIVEL_TXT[k][0]: 0 for k in range(4)}
    for e in est:
        out[e["nivel"]] += 1
    return out


def frase_conteo(est: list[dict]) -> str:
    """'1 en rojo, 3 en ámbar, 2 en verde y 0 pendientes'."""
    c = conteo_niveles(est)
    return (f"{c['ROJO']} en rojo, {c['ÁMBAR']} en ámbar, {c['VERDE']} en verde y "
            f"{c['PENDIENTE']} pendiente{'s' if c['PENDIENTE'] != 1 else ''}")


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
