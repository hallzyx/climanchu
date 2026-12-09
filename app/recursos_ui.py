"""Presentación del hito 4 (Recursos): funciones puras, sin Streamlit.

Convierte lo que el usuario escribe en los widgets a objetos de `climanchu.domain.recursos` y los
resultados del dominio a filas de tabla y textos en español. NO contiene reglas de requerimiento ni de
faltantes: todo cálculo lo hace el dominio (requerimiento_comunidad, calcular_faltantes).

Principio clave: un campo vacío es "no registrado" (None) y se muestra como "faltan datos",
nunca como 0.
"""
from __future__ import annotations

import html
import math
import re

from climanchu.domain import recursos as rc

PREFIJO = "h4"                      # prefijo de las claves de st.session_state de esta sección
NO_REGISTRADO = "no registrado"
SIN_CALCULAR = "sin calcular"
# Ficha incompleta. "Pendiente" queda reservado al NIVEL meteorológico (faltan horas de pronóstico), para que
# la palabra no signifique dos cosas. Ninguna de las dos significa "sin riesgo" ni "cero".
PENDIENTE = "faltan datos"
PLACEHOLDER_PP = "ingrese la cantidad por persona"

# Campos numéricos de la ficha (todas son cifras AGREGADAS de la comunidad, nunca datos personales)
CAMPOS_NUM = ("afectadas", "damnificadas", "ninos_pequenos", "adultos_mayores", "movilidad_reducida")
ETIQUETAS_CAMPO = {
    "afectadas": "Personas afectadas",
    "damnificadas": "Personas damnificadas",
    "ninos_pequenos": "Niños pequeños",
    "adultos_mayores": "Adultos mayores",
    "movilidad_reducida": "Movilidad reducida",
    "alojamiento": "Estado del alojamiento",
    "zona_fria": "Zona fría (criterio del evaluador)",
}
ETIQUETAS_CORTAS = {rc.FRAZADA: "Frazadas", rc.CAMA: "Camas", rc.COLCHON: "Colchones", rc.CARPA: "Carpas"}

AVISO_H4 = ("Requerimiento PRELIMINAR y editable, basado en cifras agregadas. Las necesidades reales las "
            "determina el evaluador (EDAN). Las cantidades de referencia (INDECI, Anexo N.º 06) están pendientes "
            "de confirmar con la normativa vigente. Climanchu no asigna ni entrega bienes de forma autónoma.")
AVISO_PRIVACIDAD = ("Privacidad: solo se registran cifras agregadas por comunidad (cuántas personas), "
                    "nunca nombres, documentos ni datos personales.")
ETIQUETA_DEMO = "DATOS DE DEMOSTRACIÓN (ficticios)"

# Subtítulo de la página en dos líneas: primero para qué sirve; luego de dónde salen los datos y qué hace la IA.
SUBTITULO = ("Calcula cuántas frazadas faltan: quien necesita abrigo menos lo libre en almacén.",
             "Personas e inventario son de ejemplo (en la realidad los registran el evaluador EDAN y el "
             "almacén). La IA no calcula estas cifras: solo pronostica el frío y ordena las visitas.")
NOTA_NECESIDADES = "Informativo: no cambia el cálculo de frazadas; ayuda a priorizar la entrega."
AYUDA_ZONA_FRIA = ("Lo marca el evaluador según altitud y clima del lugar; no se deduce del pronóstico. Por sí sola "
                   "no cambia la cifra: muestra el aviso de la referencia (hasta 3 frazadas por persona) y permite "
                   "indicar las frazadas por persona de esta comunidad.")
AYUDA_ALOJAMIENTO = "No cambia la cifra de frazadas; sin este dato la ficha queda con «faltan datos»."
TEXTO_INVENTARIO_VACIO = ("Si no registra existencias, se asume que no hay (0): nunca se da por disponible lo que "
                          "no está anotado.")
TEXTO_FICHA_VACIA = "En las fichas, un dato vacío es «no registrado» (faltan datos), nunca cero."


# ----------------------------------------------------------------------------- claves de estado
def clave(*partes) -> str:
    """Clave de st.session_state: clave(0, 'afectadas') -> 'h4_0_afectadas'."""
    return "_".join([PREFIJO, *(str(p) for p in partes)])


def clave_ficha(i: int, campo: str) -> str:
    return clave("f", i, campo)


def clave_pp(bien: str) -> str:
    return clave("pp", bien)


def clave_inv(tipo: str, bien: str) -> str:
    return clave("inv", tipo, bien)


def clave_frazada_local(i: int) -> str:
    """Frazadas por persona propias de una comunidad (opcional; vacío = usar el valor general)."""
    return clave("f", i, "pp_frazada")


# ----------------------------------------------------------------------------- entradas de widgets
def _es_vacio(x) -> bool:
    return x is None or (isinstance(x, str) and not x.strip()) or (isinstance(x, float) and math.isnan(x))


def entrada_a_entero(x):
    """Valor de un widget de conteo -> int, o None si está vacío ('no registrado').

    No valida: un negativo o un decimal se devuelven tal cual para que el dominio dé su mensaje (DatoInvalido).
    """
    if _es_vacio(x):
        return None
    if isinstance(x, str):
        x = float(x.strip().replace(",", "."))
    if isinstance(x, float) and x.is_integer():
        return int(x)
    return x


def entrada_a_cantidad(x):
    """Cantidad por persona (puede ser decimal, p. ej. 0,2 carpas por persona). Vacío -> None."""
    if _es_vacio(x):
        return None
    if isinstance(x, str):
        x = float(x.strip().replace(",", "."))
    x = float(x)
    return int(x) if x.is_integer() else x


# ----------------------------------------------------------------------------- estado inicial / demo
def nombres_demo() -> list[str]:
    return [f.nombre for f in rc.datos_demo()]


def estado_inicial() -> dict:
    """Valores iniciales de TODOS los widgets de la sección (fichas e inventario de demostración)."""
    st: dict = {}
    for i, f in enumerate(rc.datos_demo()):
        for campo in CAMPOS_NUM:
            st[clave_ficha(i, campo)] = getattr(f, campo)
        st[clave_ficha(i, "alojamiento")] = f.alojamiento
        st[clave_ficha(i, "zona_fria")] = bool(f.zona_fria)
        st[clave_frazada_local(i)] = None
    for bien in rc.BIENES:
        ref = rc.REFERENCIAS[bien]["por_persona"]
        st[clave_pp(bien)] = None if ref is None else float(ref)
    inv = rc.inventario_demo()
    for tipo in ("disponible", "comprometido"):
        for bien in rc.BIENES:
            st[clave_inv(tipo, bien)] = inv[tipo].get(bien)
    return st


def completar_estado(estado: dict) -> list[str]:
    """Rellena (sin pisar) las claves que falten con el valor inicial. Devuelve las claves añadidas."""
    nuevas = []
    for k, v in estado_inicial().items():
        if k not in estado:
            estado[k] = v
            nuevas.append(k)
    return nuevas


def restablecer(estado: dict) -> None:
    """Vuelve a los datos de demostración (pisa todos los valores de la sección)."""
    for k, v in estado_inicial().items():
        estado[k] = v


def modificado(estado: dict) -> bool:
    """True si algún valor difiere de los datos de demostración."""
    return any(estado.get(k) != v for k, v in estado_inicial().items())


def etiqueta_origen(estado: dict) -> str:
    """Rótulo de origen de los datos: siguen siendo ficticios aunque se editen (no hay carga de datos reales)."""
    return ETIQUETA_DEMO + (" · con ediciones del usuario" if modificado(estado) else "")


# ----------------------------------------------------------------------------- estado -> dominio
def ficha_desde_estado(estado: dict, i: int, nombre: str) -> rc.Ficha:
    kw = {c: entrada_a_entero(estado.get(clave_ficha(i, c))) for c in CAMPOS_NUM}
    return rc.Ficha(nombre, alojamiento=estado.get(clave_ficha(i, "alojamiento")) or "sin_dato",
                    zona_fria=bool(estado.get(clave_ficha(i, "zona_fria"))), es_demo=True, **kw)


def por_persona_desde_estado(estado: dict) -> dict:
    return {b: entrada_a_cantidad(estado.get(clave_pp(b))) for b in rc.BIENES}


def por_persona_comunidad(estado: dict, i: int, general: dict) -> dict:
    """Cantidades por persona para la comunidad i: la general, salvo frazadas propias si se ingresaron."""
    pp = dict(general)
    local = entrada_a_cantidad(estado.get(clave_frazada_local(i)))
    if local is not None:
        pp[rc.FRAZADA] = local
    return pp


def inventario_desde_estado(estado: dict) -> tuple[dict, dict]:
    disp = {b: entrada_a_entero(estado.get(clave_inv("disponible", b))) for b in rc.BIENES}
    comp = {b: entrada_a_entero(estado.get(clave_inv("comprometido", b))) for b in rc.BIENES}
    return disp, comp


def mensaje_legible(msg: str) -> str:
    """Mensaje de DatoInvalido con nombres de campo legibles ('ninos_pequenos' -> 'niños pequeños')."""
    txt = str(msg)
    for campo, etq in ETIQUETAS_CAMPO.items():
        txt = re.sub(rf"\b{campo}\b", etq.lower(), txt)
    for tipo in ("disponible", "comprometido"):
        for bien in rc.BIENES:
            txt = txt.replace(f"{tipo}[{bien}]", f"{tipo} de {ETIQUETAS_CORTAS[bien].lower()}")
    for bien in rc.BIENES:
        txt = re.sub(rf"^{bien}:", f"{ETIQUETAS_CORTAS[bien]}:", txt)
    return txt


def requerimiento_pendiente(nombre: str, motivo: str) -> rc.Requerimiento:
    """Requerimiento 'pendiente' para una ficha con un dato inválido: se lista, no cuenta como cero."""
    return rc.Requerimiento(nombre, "pendiente", None, {b: None for b in rc.BIENES}, [motivo], [])


def calcular_todo(estado: dict, nombres: list[str]) -> dict:
    """Aplica el dominio a lo que hay en pantalla.

    Devuelve {'reqs': [Requerimiento], 'errores': {nombre: msg}, 'faltantes': {bien: Faltante} | None,
    'error_inventario': msg | None, 'error_pp': msg | None}.
    Un dato inválido no rompe nada: esa comunidad queda con 'faltan datos' y el mensaje.
    """
    general = por_persona_desde_estado(estado)
    # la cantidad por persona general se valida con el propio dominio sobre una ficha mínima de prueba
    try:
        rc.requerimiento_comunidad(rc.Ficha("prueba", 1, 0, "basico"), general)
        error_pp = None
    except rc.DatoInvalido as e:
        error_pp = mensaje_legible(str(e))
    reqs, errores = [], {}
    for i, nm in enumerate(nombres):
        f = ficha_desde_estado(estado, i, nm)
        try:
            r = rc.requerimiento_comunidad(f, por_persona_comunidad(estado, i, general))
        except rc.DatoInvalido as e:
            errores[nm] = mensaje_legible(str(e))
            r = requerimiento_pendiente(nm, "dato inválido")
        reqs.append(r)
    disp, comp = inventario_desde_estado(estado)
    try:
        falt, error_inv = rc.calcular_faltantes(reqs, disp, comp), None
    except rc.DatoInvalido as e:
        falt, error_inv = None, mensaje_legible(str(e))
    return {"reqs": reqs, "errores": errores, "faltantes": falt, "error_inventario": error_inv,
            "error_pp": error_pp}


# ----------------------------------------------------------------------------- formato
def fmt_entero(n: int) -> str:
    """1234 -> '1 234' (espacio fino como separador de miles)."""
    return f"{int(n):,}".replace(",", " ")


def fmt_cantidad(x, vacio: str = NO_REGISTRADO) -> str:
    """Cantidad para mostrar: None -> `vacio` (nunca '0'); decimales con coma."""
    if x is None:
        return vacio
    if isinstance(x, float) and not x.is_integer():
        return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    return fmt_entero(x)


def fmt_pct(c) -> str:
    return "—" if c is None else f"{round(100 * c):d} %"


def bloques_cobertura(c, n: int = 10) -> int:
    """Número de bloques llenos (0..n) de la barra de cobertura. None -> 0. Nunca llena si no es 100 %."""
    if c is None:
        return 0
    k = int(math.floor(max(0.0, min(1.0, c)) * n + 1e-9))
    return k


def barra_html(c, n: int = 10) -> str:
    """Barra de bloques estilo cubo + texto numérico (no depender solo del color)."""
    if c is None:
        return f'<span class="h4-bar-na">{SIN_CALCULAR}</span>'
    k = bloques_cobertura(c, n)
    nivel = "ok" if c >= 1 else ("mid" if c >= 0.5 else "low")
    cel = "".join(f'<i class="{"on " + nivel if j < k else "off"}"></i>' for j in range(n))
    return (f'<span class="h4-bar" role="img" aria-label="cobertura {fmt_pct(c)}">{cel}</span>'
            f'<b class="h4-pct">{fmt_pct(c)}</b>')


def esc(s) -> str:
    return html.escape(str(s), quote=True)


# ----------------------------------------------------------------------------- filas de tablas
def estado_texto(r: rc.Requerimiento, error: str | None = None) -> str:
    if error:
        return "dato inválido: " + PENDIENTE
    return "completo" if r.estado == "completo" else PENDIENTE


def filas_requerimiento(reqs: list[rc.Requerimiento], faltantes: dict | None,
                        errores: dict | None = None) -> list[dict]:
    """Filas de la tabla de requerimiento por comunidad + fila TOTAL.

    Cada fila: {'nombre','estado','pendiente'(bool),'personas', <bien>: texto, 'pendientes': texto}.
    El total de cada bien es el `requerido` de calcular_faltantes (suma de lo conocido); si hay comunidades
    pendientes se rotula 'mínimo conocido'.
    """
    errores = errores or {}
    filas = []
    for r in reqs:
        err = errores.get(r.nombre)
        fila = {"nombre": r.nombre, "estado": estado_texto(r, err), "pendiente": r.estado != "completo",
                "personas": fmt_cantidad(r.personas, PENDIENTE)}
        for b in rc.BIENES:
            if r.requerido.get(b) is not None:
                fila[b] = fmt_cantidad(r.requerido[b])
            elif r.personas is None:
                fila[b] = PENDIENTE
            else:
                fila[b] = SIN_CALCULAR
        fila["pendientes"] = err or ", ".join(r.pendientes)
        filas.append(fila)
    conocidas = [r.personas for r in reqs if r.personas is not None]
    hay_pend = any(r.estado != "completo" for r in reqs)
    total = {"nombre": "TOTAL", "estado": "mínimo conocido" if hay_pend else "completo", "pendiente": hay_pend,
             "personas": fmt_cantidad(sum(conocidas) if conocidas else None, PENDIENTE)
             + (" (mínimo conocido)" if hay_pend and conocidas else ""), "pendientes": ""}
    for b in rc.BIENES:
        f = (faltantes or {}).get(b)
        if f is None or f.requerido is None:
            total[b] = SIN_CALCULAR
        else:
            total[b] = fmt_cantidad(f.requerido) + (" (mínimo conocido)" if f.incompleto else "")
    filas.append(total)
    return filas


def filas_faltantes(faltantes: dict) -> list[dict]:
    """Filas de la tabla de faltantes por bien (textos listos y la cobertura numérica para la barra)."""
    filas = []
    for b in rc.BIENES:
        f = faltantes[b]
        sin = f.requerido is None
        nota = ""
        if f.incompleto:
            nota = "Mínimo conocido. Faltan datos de: " + ", ".join(f.comunidades_pendientes)
        if f.comprometido > f.disponible:
            nota = (nota + ". " if nota else "") + "Lo comprometido supera lo disponible: neto 0."
        filas.append({
            "bien": b, "etiqueta": rc.ETIQUETAS[b], "sin_calcular": sin,
            "requerido": SIN_CALCULAR if sin else fmt_cantidad(f.requerido) + (" (mín.)" if f.incompleto else ""),
            "disponible": fmt_cantidad(f.disponible), "comprometido": fmt_cantidad(f.comprometido),
            "neto": fmt_cantidad(f.neto),
            "faltante": SIN_CALCULAR if f.faltante is None
            else fmt_cantidad(f.faltante) + (" (al menos)" if f.incompleto else ""),
            "cobertura": f.cobertura, "incompleto": f.incompleto, "nota": nota,
        })
    return filas


def resumen_comunidad(r: rc.Requerimiento) -> list[tuple[str, str]]:
    """[(bien corto, cantidad o 'sin calcular'/'faltan datos')] para la tarjeta de la ficha."""
    out = []
    for b in rc.BIENES:
        v = r.requerido.get(b)
        out.append((ETIQUETAS_CORTAS[b], fmt_cantidad(v) if v is not None
                    else (PENDIENTE if r.personas is None else SIN_CALCULAR)))
    return out


def lista_y(partes: list[str]) -> str:
    """['a'] -> 'a'; ['a', 'b', 'c'] -> 'a, b y c'."""
    partes = list(partes)
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def resta_frazadas(f: rc.Faltante | None) -> str:
    """'258 requeridas − 160 libres en almacén · al menos, porque falta Recuay' (desde el Faltante del dominio).

    '' si no hay requerido calculado. No calcula nada: solo pone en palabras la resta que ya hizo el dominio.
    """
    if f is None or f.requerido is None:
        return ""
    txt = (f"{fmt_entero(f.requerido)} requerida{'' if f.requerido == 1 else 's'} − {fmt_entero(f.neto)} "
           f"libre{'' if f.neto == 1 else 's'} en almacén")
    if f.incompleto and f.comunidades_pendientes:
        n = f.comunidades_pendientes
        txt += f" · al menos, porque falta{'' if len(n) == 1 else 'n'} {lista_y(n)}"
    return txt


def bienes_sin_cantidad(reqs: list[rc.Requerimiento]) -> list[str]:
    """Bienes que no se calculan para NINGUNA comunidad con población registrada (no hay cantidad por persona).

    Se agrupan en una sola línea en vez de repetir «sin calcular» fila por fila. Nunca se muestran como cero.
    """
    con_personas = [r for r in reqs if r.personas is not None]
    if not con_personas:
        return []
    return [b for b in rc.BIENES if all(r.requerido.get(b) is None for r in con_personas)]


def linea_sin_calcular(bienes: list[str]) -> str:
    """'Camas, colchones y carpas: sin calcular hasta que se ingrese la cantidad por persona (pestaña Inventario).'"""
    if not bienes:
        return ""
    s = lista_y([ETIQUETAS_CORTAS[b].lower() for b in bienes])
    return f"{s[0].upper()}{s[1:]}: {SIN_CALCULAR} hasta que se ingrese la cantidad por persona (pestaña Inventario)."


# ----------------------------------------------------------------------------- contexto del hito 3
NIVEL_TXT = {0: ("ROJO", "!!", "revisar primero"), 1: ("ÁMBAR", "!", "vigilar"),
             2: ("VERDE", "o", "sin exposición destacada"), 3: ("PENDIENTE", "?", "sin datos de pronóstico suficientes: verificar")}


def contexto_h3(prio: dict | None, h: int, largo: int = 24, serie: str = "real") -> dict:
    """{nombre: {'nv','pos','nivel','sym','desc','motivo'}} para la ventana que empieza en la hora h.

    Solo lee el precálculo del hito 3 (app/priorizacion.py); no evalúa nada nuevo. {} si no hay datos.
    `serie`: 'real' o 'sim' (simulación didáctica, −8 °C).
    """
    if not prio:
        return {}
    pasos = (prio.get(serie) or {}).get(str(largo)) or []
    if not pasos:
        return {}
    s = pasos[max(0, min(int(h), len(pasos) - 1))]
    out = {}
    for nm, m in zip(prio.get("nombres", []), s["m"]):
        nivel, sym, desc = NIVEL_TXT[m["nv"]]
        out[nm] = {"nv": m["nv"], "pos": m["pos"], "nivel": nivel, "sym": sym, "desc": desc, "motivo": m.get("mo", "")}
    return out


def orden_fichas(nombres: list[str], ctx: dict) -> list[int]:
    """Índices de las fichas en el orden de revisión del hito 3 (las que no tienen contexto, al final)."""
    return sorted(range(len(nombres)), key=lambda i: (ctx.get(nombres[i], {}).get("pos", 10 ** 6), i))
