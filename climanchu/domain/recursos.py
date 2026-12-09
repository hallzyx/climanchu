"""Recursos humanitarios: requerimiento preliminar de abrigo, inventario y faltantes (hito 4).

Reglas puras (sin Streamlit, sin red). Principios (propuesta Climanchu, sección 10):
  - Las necesidades REALES verificadas por el evaluador mandan; aquí solo hay un requerimiento
    PRELIMINAR y EDITABLE, nunca una asignación automática derivada del pronóstico.
  - Dato faltante = tarea de verificación ("pendiente"), jamás cero necesidad.
  - Solo cifras AGREGADAS por comunidad: no se registran datos personales.
  - El sistema no asigna ni entrega bienes de forma autónoma; solo documenta necesidad y faltante.

Las cantidades de referencia (INDECI, Anexo N.º 06) provienen del documento de concepto del equipo y
están PENDIENTES DE CONFIRMAR contra la normativa vigente. Son configurables.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# ----------------------------------------------------------------------------- referencias
FRAZADA = "frazada"
CAMA = "cama"
COLCHON = "colchon"
CARPA = "carpa"
BIENES = (FRAZADA, CAMA, COLCHON, CARPA)

ETIQUETAS = {FRAZADA: "Frazadas / mantas", CAMA: "Camas", COLCHON: "Colchones", CARPA: "Carpas / protección temporal"}

# Solo la frazada tiene una referencia cargada (propuesta Climanchu §4.2: 1 por persona, hasta 3 en zonas frías).
# Para el resto NO hay referencia verificada: el usuario debe indicar la cantidad por persona.
REFERENCIAS: dict[str, dict] = {
    FRAZADA: {"por_persona": 1, "max_zona_fria": 3,
              "fuente": "INDECI, Anexo N.º 06 (cantidad de referencia; confirmar normativa vigente)"},
    CAMA: {"por_persona": None, "max_zona_fria": None, "fuente": "sin referencia cargada"},
    COLCHON: {"por_persona": None, "max_zona_fria": None, "fuente": "sin referencia cargada"},
    CARPA: {"por_persona": None, "max_zona_fria": None, "fuente": "sin referencia cargada"},
}

# Dónde se ajusta la cantidad por persona. El texto lo muestra la página Recursos (con pestañas); el PDF, que no
# tiene pestañas, lo cambia por DONDE_AJUSTAR_PDF.
DONDE_AJUSTAR = "ajústalo en la pestaña Inventario o en la ficha de la comunidad"
DONDE_AJUSTAR_PDF = "ajústalo en Recursos (Inventario o la ficha de la comunidad)"

ALOJAMIENTOS = ("sin_dato", "protegido", "basico", "limitado", "danado")
ETIQUETAS_ALOJAMIENTO = {
    "sin_dato": "Sin dato (verificar)", "protegido": "Protección adecuada",
    "basico": "Protección básica", "limitado": "Refugio con protección limitada",
    "danado": "Vivienda con daños parciales",
}


# ----------------------------------------------------------------------------- modelos de datos
@dataclass
class Ficha:
    """Datos AGREGADOS de una comunidad. `None` = dato no registrado (pendiente de verificación)."""
    nombre: str
    afectadas: int | None = None
    damnificadas: int | None = None
    alojamiento: str = "sin_dato"
    ninos_pequenos: int | None = None
    adultos_mayores: int | None = None
    movilidad_reducida: int | None = None
    zona_fria: bool = False             # criterio del evaluador (altitud/clima); NO se deduce del pronóstico
    es_demo: bool = False


@dataclass
class Requerimiento:
    nombre: str
    estado: str                         # 'completo' | 'pendiente'
    personas: int | None
    requerido: dict[str, int | None]    # bien -> cantidad (None = sin referencia o pendiente)
    pendientes: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


@dataclass
class Faltante:
    bien: str
    requerido: int | None               # suma de lo conocido
    disponible: int
    comprometido: int
    neto: int                           # disponible - comprometido (no negativo)
    faltante: int | None
    cobertura: float | None             # 0..1 (None si no hay requerido)
    incompleto: bool                    # hay comunidades pendientes: el requerido es un MÍNIMO conocido
    comunidades_pendientes: list[str] = field(default_factory=list)
    exceso_comprometido: int = 0        # cuánto se comprometió por encima de lo disponible (dato a revisar)


class DatoInvalido(ValueError):
    """Un dato registrado no tiene sentido (negativo, tipo erróneo...)."""


# ----------------------------------------------------------------------------- validación
def _entero_no_negativo(x, campo: str) -> int | None:
    if x is None:
        return None
    if isinstance(x, bool):
        raise DatoInvalido(f"{campo}: debe ser un número entero")
    try:
        entero = int(x) == x
    except (ValueError, OverflowError):      # NaN o infinito
        entero = False
    if not entero:
        raise DatoInvalido(f"{campo}: debe ser un número entero")
    x = int(x)
    if x < 0:
        raise DatoInvalido(f"{campo}: no puede ser negativo")
    return x


def validar_ficha(f: Ficha) -> Ficha:
    """Devuelve la ficha normalizada o lanza DatoInvalido."""
    if f.alojamiento not in ALOJAMIENTOS:
        raise DatoInvalido(f"alojamiento desconocido: {f.alojamiento!r}")
    for campo in ("afectadas", "damnificadas", "ninos_pequenos", "adultos_mayores", "movilidad_reducida"):
        setattr(f, campo, _entero_no_negativo(getattr(f, campo), f"{f.nombre}: {campo}"))
    total = (f.afectadas or 0) + (f.damnificadas or 0)
    for campo in ("ninos_pequenos", "adultos_mayores", "movilidad_reducida"):
        n = getattr(f, campo)
        if n is not None and n > total and f.afectadas is not None and f.damnificadas is not None:
            raise DatoInvalido(f"{f.nombre}: {campo} ({n}) no puede superar la población ({total})")
    return f


# ----------------------------------------------------------------------------- requerimiento
def _cifra(x) -> str:
    """1 -> '1'; 1.5 -> '1,5' (solo para textos)."""
    x = float(x)
    return str(int(x)) if x.is_integer() else f"{x:g}".replace(".", ",")


def campos_pendientes(f: Ficha) -> list[str]:
    pend = []
    if f.afectadas is None:
        pend.append("personas afectadas")
    if f.damnificadas is None:
        pend.append("personas damnificadas")
    if f.alojamiento == "sin_dato":
        pend.append("estado del alojamiento")
    return pend


def requerimiento_comunidad(f: Ficha, por_persona: dict[str, int | None] | None = None,
                            referencias: dict[str, dict] | None = None) -> Requerimiento:
    """Requerimiento PRELIMINAR de bienes de una comunidad.

    por_persona: cantidad por persona que el evaluador confirma, por bien. Si falta, se usa la referencia
    (solo la frazada tiene una). La referencia de "zona fría" es un TOPE a revisar, no se aplica sola.
    La población base es afectadas + damnificadas (se asume que no se solapan; evitar duplicidades al registrar).
    """
    f = validar_ficha(f)
    refs = referencias or REFERENCIAS
    pend = campos_pendientes(f)
    personas_ok = f.afectadas is not None and f.damnificadas is not None
    personas = (f.afectadas + f.damnificadas) if personas_ok else None

    req: dict[str, int | None] = {}
    avisos: list[str] = []
    pp_usada: dict[str, float | None] = {}
    for bien in BIENES:
        pp = (por_persona or {}).get(bien)
        if pp is None:
            pp = refs.get(bien, {}).get("por_persona")
        pp_usada[bien] = pp
        if pp is not None and pp < 0:
            raise DatoInvalido(f"{bien}: la cantidad por persona no puede ser negativa")
        if personas is None or pp is None:
            req[bien] = None
        else:
            req[bien] = math.ceil(round(personas * pp, 9))   # hacia arriba; round() evita 10.000000000000002
    if f.zona_fria and refs.get(FRAZADA, {}).get("max_zona_fria"):
        tope = refs[FRAZADA]["max_zona_fria"]
        pp = pp_usada.get(FRAZADA)
        calc = "" if pp is None else f"se calcula {_cifra(pp)} frazada{'' if pp == 1 else 's'} por persona; "
        avisos.append(f"Zona fría: {calc}la referencia permite hasta {tope} frazadas por persona en zona fría: "
                      f"{DONDE_AJUSTAR}. El evaluador decide "
                      "según la necesidad real.")
    sin_ref = [ETIQUETAS[b] for b in BIENES if personas_ok and req[b] is None]
    if sin_ref:
        avisos.append("Sin cantidad por persona para: " + ", ".join(sin_ref) + ". Ingresarla para calcular.")
    return Requerimiento(f.nombre, "pendiente" if pend else "completo", personas, req, pend, avisos)


# ----------------------------------------------------------------------------- inventario y faltantes
def calcular_faltantes(requerimientos: list[Requerimiento],
                       disponible: dict[str, int], comprometido: dict[str, int] | None = None) -> dict[str, Faltante]:
    """Faltante por bien comparando el requerimiento total con el inventario municipal.

    Las comunidades pendientes NO se cuentan como cero: se listan y el requerido se marca como mínimo conocido.
    """
    comprometido = comprometido or {}
    out: dict[str, Faltante] = {}
    pend = [r.nombre for r in requerimientos if r.estado == "pendiente"]
    for bien in BIENES:
        disp = _entero_no_negativo(disponible.get(bien, 0), f"disponible[{bien}]") or 0
        comp = _entero_no_negativo(comprometido.get(bien, 0), f"comprometido[{bien}]") or 0
        conocidos = [r.requerido[bien] for r in requerimientos if r.requerido.get(bien) is not None]
        sin_cifra = [r.nombre for r in requerimientos if r.requerido.get(bien) is None and r.personas is not None]
        requerido = sum(conocidos) if conocidos else None
        neto = max(0, disp - comp)
        falt = None if requerido is None else max(0, requerido - neto)
        cob = None if not requerido else min(1.0, neto / requerido)
        pendientes = sorted(set(pend) | set(sin_cifra))
        out[bien] = Faltante(bien, requerido, disp, comp, neto, falt, cob, bool(pendientes), pendientes,
                             exceso_comprometido=max(0, comp - disp))
    return out


# ----------------------------------------------------------------------------- datos de demostración
def datos_demo() -> list[Ficha]:
    """Fichas FICTICIAS para la demostración (no son datos reales de ninguna comunidad)."""
    f = [
        Ficha("Huaraz", 60, 0, "protegido", 6, 9, 2, False),
        Ficha("Caraz", 40, 10, "basico", 5, 6, 1, False),
        Ficha("Carhuaz", 28, 0, "danado", 4, 3, 0, False),
        Ficha("Yungay", 35, 15, "basico", 7, 5, 2, False),
        Ficha("Chavín de Huántar", 50, 20, "limitado", 9, 8, 3, True),
        Ficha("Recuay", None, None, "sin_dato", None, None, None, True),   # a propósito: dato pendiente
    ]
    for x in f:
        x.es_demo = True
    return f


def inventario_demo() -> dict[str, dict[str, int]]:
    """Inventario FICTICIO de ejemplo."""
    return {"disponible": {FRAZADA: 180, CAMA: 40, COLCHON: 60, CARPA: 10},
            "comprometido": {FRAZADA: 20, CAMA: 0, COLCHON: 10, CARPA: 0}}
