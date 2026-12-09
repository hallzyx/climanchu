"""Informe descargable (PDF) de prioridad de revisión y recursos (hito 5).

Dos pasos separados y testeables:
  1. `construir_informe(datos)` -> `Informe`: contenido estructurado (texto ya redactado, sin dibujar).
  2. `informe_a_pdf(informe)` -> bytes: dibuja el PDF con ReportLab.

Principios (propuesta Climanchu, sección 10): el informe es un insumo para la REVISIÓN y la coordinación,
no una orden. Declara siempre que la prioridad es solo de clima, que los umbrales son criterios propuestos,
que las cantidades de referencia están por confirmar y que la decisión final es de la autoridad. Lo
pendiente de verificación se muestra como tal (nunca como "sin riesgo" ni como cero) y los datos de
demostración o de simulación se rotulan de forma destacada.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

from .domain import exposure as ex
from .domain import recursos as rc

FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"

AVISO_PRIORIDAD = (
    "Prioridad de REVISIÓN basada solo en el clima previsto. No incluye vulnerabilidad, alojamiento ni "
    "necesidades reales. Los umbrales son criterios propuestos por el equipo, no una norma oficial. La decisión "
    "final es de la autoridad y la inspección en campo."
)
AVISO_RECURSOS = (
    "Requerimiento PRELIMINAR y editable, basado en cifras agregadas. Las necesidades reales las determina el "
    "evaluador (EDAN). Las cantidades de referencia (INDECI, Anexo N.º 06) están pendientes de confirmar con la "
    "normativa vigente. Climanchu no asigna ni entrega bienes de forma autónoma."
)
AVISO_PIE = ("Estimación meteorológica de ~3 km. No sustituye a SENAMHI, a la evaluación EDAN ni a las "
             "decisiones de las autoridades.")
BANNER_DEMO = "DATOS DE DEMOSTRACIÓN: GFS real del reto (julio de 2024); no es el clima de hoy."
BANNER_DEMO_RECURSOS = "DATOS DE DEMOSTRACIÓN (ficticios): las fichas y el inventario no son datos reales."
BANNER_RECURSOS_EDITADOS = ("DATOS EDITADOS POR EL USUARIO sobre una demostración: fichas e inventario sin verificar; "
                            "no son datos oficiales ni validados en campo.")
BANNER_SIMULACION = "SIMULACIÓN DIDÁCTICA: temperaturas reducidas artificialmente. NO ES EL PRONÓSTICO."

NOMBRE_NIVEL = {ex.ROJO: "ROJO · revisar primero", ex.AMBAR: "ÁMBAR · vigilar", ex.VERDE: "VERDE · sin exposición destacada",
                ex.PENDIENTE: "PENDIENTE · verificar"}
NOMBRE_NIVEL_CORTO = {ex.ROJO: "ROJO", ex.AMBAR: "ÁMBAR", ex.VERDE: "VERDE", ex.PENDIENTE: "PENDIENTE"}


# ----------------------------------------------------------------------------- entradas y salida estructurada
@dataclass
class DatosInforme:
    generado: str                              # texto con fecha y hora de Lima de la generación
    ventana: str                               # p. ej. "mié 17 jul 07:00 → jue 18 jul 06:00 (24 h, hora de Lima)"
    fuente: str                                # 'demo' | 'open-meteo' | 'cache'
    evaluaciones: list[ex.Evaluacion]          # Climanchu 3 km
    evaluaciones_global: list[ex.Evaluacion]   # pronóstico global 27 km (mismas comunidades)
    fichas: list[rc.Ficha]
    requerimientos: list[rc.Requerimiento]
    faltantes: dict[str, rc.Faltante] | None
    recursos_son_demo: bool = True
    simulacion: bool = False
    errores_recursos: dict[str, str] = field(default_factory=dict)
    recursos_editados: bool = False             # el usuario modificó las fichas/inventario de demostración
    error_inventario: str | None = None         # motivo legible si el inventario es inválido
    frazadas_por_persona: dict = field(default_factory=dict)   # {comunidad: frazadas por persona usadas} (solo texto)


@dataclass
class Informe:
    titulo: str
    subtitulo: str
    meta: list[tuple[str, str]]
    banners: list[str]
    banner_recursos: str | None
    error_inventario: str | None
    avisos: list[str]
    resumen: list[str]
    prioridad: list[dict]                      # filas de la tabla de prioridad
    cambios: list[str]
    cambios_vacio: str
    recursos_filas: list[dict]
    recursos_total: dict | None
    faltantes_filas: list[dict]
    notas_recursos: list[str]
    limitaciones: list[str]


# ----------------------------------------------------------------------------- formato
def _menos(texto: str) -> str:
    """Usa el signo menos tipográfico (−) delante de cifras, igual que las tablas."""
    return re.sub(r"(?<![\w])-(?=\d)", "−", texto)


def _es(texto: str) -> str:
    """Cifras en español: coma decimal y signo menos tipográfico ('-0.1 °C' -> '−0,1 °C'). Horas intactas."""
    return _menos(re.sub(r"(?<=\d)\.(?=\d)", ",", texto))


def _num(x, dec: int = 1, vacio: str = "—") -> str:
    return vacio if x is None else f"{x:.{dec}f}".replace("-", "−").replace(".", ",")


def frase_cambios(n_alguno: int, n_nivel: int, n_puesto: int, n: int) -> str:
    """Misma frase que la app (app/ruta.py): '5 de 6 comunidades cambian de nivel o de puesto (4 de nivel, 4 de puesto)'."""
    if n_alguno == 0:
        return f"Ninguna de las {n} comunidades cambia de nivel ni de puesto"
    return f"{n_alguno} de {n} comunidades cambian de nivel o de puesto ({n_nivel} de nivel, {n_puesto} de puesto)"


def _ent(n, vacio: str = "—") -> str:
    return vacio if n is None else f"{int(n):,}".replace(",", " ")


def _cobertura(c) -> str:
    return "sin calcular" if c is None else f"{round(c * 100)} %"


def _etiqueta_fuente(f: str) -> str:
    return {"demo": "Demostración (GFS del reto, julio 2024)", "open-meteo": "Open-Meteo (GFS en vivo)",
            "cache": "Open-Meteo (GFS en vivo, caché reciente)"}.get(f, f)


# ----------------------------------------------------------------------------- construcción del contenido
def construir_informe(d: DatosInforme) -> Informe:
    if {e.nombre for e in d.evaluaciones} != {e.nombre for e in d.evaluaciones_global}:
        raise ValueError("Las evaluaciones de Climanchu y del pronóstico global deben cubrir las mismas comunidades")

    orden = ex.ordenar(d.evaluaciones)
    cambios_d = ex.comparar_con_global(d.evaluaciones, d.evaluaciones_global)
    glob = {e.nombre: e for e in d.evaluaciones_global}

    banners = []
    if d.simulacion:
        banners.append(BANNER_SIMULACION)
    if d.fuente == "demo":
        banners.append(BANNER_DEMO)
    banner_recursos = None
    if d.recursos_editados:
        banner_recursos = BANNER_RECURSOS_EDITADOS
    elif d.recursos_son_demo:
        banner_recursos = BANNER_DEMO_RECURSOS
    if banner_recursos:
        banners.append(banner_recursos)

    # --- prioridad
    prioridad = []
    for it in orden:
        e = it["evaluacion"]
        notas = []
        if it["empate_con_siguiente"]:
            notas.append("empate técnico con la siguiente")
        if e.incierta:
            notas.append("cerca del umbral")
        notas += e.avisos
        prioridad.append({
            "puesto": it["posicion"], "comunidad": e.nombre, "nivel": e.nivel,
            "nivel_txt": NOMBRE_NIVEL[e.nivel], "motivo": _es(e.motivo),
            "t_min": _num(e.t_min_c), "sensacion": _num(e.sensacion_min_c), "viento": _num(e.viento_max_kmh, 0),
            "global": NOMBRE_NIVEL_CORTO[glob[e.nombre].nivel], "notas": "; ".join(notas),
        })

    # --- resumen
    n = len(d.evaluaciones)
    cuenta = {k: sum(1 for e in d.evaluaciones if e.nivel == k) for k in (ex.ROJO, ex.AMBAR, ex.VERDE, ex.PENDIENTE)}
    primero = orden[0]["evaluacion"] if orden else None
    resumen = [f"{n} comunidades evaluadas en la ventana indicada: {cuenta[ex.ROJO]} en rojo, "
               f"{cuenta[ex.AMBAR]} en ámbar, {cuenta[ex.VERDE]} en verde y {cuenta[ex.PENDIENTE]} sin datos de pronóstico (pendientes de verificación)."]
    if primero is not None:
        resumen.append(f"Primera en la lista de revisión: {primero.nombre} ({NOMBRE_NIVEL_CORTO[primero.nivel]}). "
                       f"{_es(primero.motivo)}.")
    n_cambian = sum(1 for c in cambios_d if c["cambia_nivel"] or c["cambia_posicion"])
    n_nivel = sum(1 for c in cambios_d if c["cambia_nivel"])
    n_puesto = sum(1 for c in cambios_d if c["cambia_posicion"])
    resumen.append(f"Frente al pronóstico global de 27 km, con el modelo de 3 km: "
                   f"{frase_cambios(n_cambian, n_nivel, n_puesto, n)}.")
    pend_clima = [e.nombre for e in d.evaluaciones if e.nivel == ex.PENDIENTE]
    if pend_clima:
        resumen.append("Sin datos meteorológicos suficientes (verificar): " + ", ".join(pend_clima) + ".")

    # --- qué cambia
    cambios = [_es(f"{c['nombre']}: {c['texto']}") for c in cambios_d if c["texto"]]
    vacio = ("Con las reglas actuales, el nivel y el orden de revisión de todas las comunidades coinciden con los del "
             "pronóstico global en esta ventana.")

    # --- recursos
    fichas = {f.nombre: f for f in d.fichas}
    recursos_filas = []
    for r in d.requerimientos:
        f = fichas.get(r.nombre)
        recursos_filas.append({
            "comunidad": r.nombre, "estado": r.estado, "personas": _ent(r.personas, "no registrado"),
            "alojamiento": rc.ETIQUETAS_ALOJAMIENTO.get(f.alojamiento, "—") if f else "—",
            "bienes": {b: ("sin calcular" if r.requerido.get(b) is None and r.personas is not None else
                            "faltan datos" if r.requerido.get(b) is None else _ent(r.requerido[b])) for b in rc.BIENES},
            "pendientes": ", ".join(r.pendientes) + (f" ({d.errores_recursos[r.nombre]})" if r.nombre in d.errores_recursos else ""),
        })
    for fila, r in zip(recursos_filas, d.requerimientos):
        pp = d.frazadas_por_persona.get(r.nombre)
        if pp is not None and r.personas is not None and r.requerido.get(rc.FRAZADA) is not None:
            fila["bienes"][rc.FRAZADA] += f" ({_ent(r.personas)} pers. × {_es(f'{float(pp):g}')})"
    # El total del requerimiento NO depende del inventario: se calcula aunque el inventario sea inválido.
    tot = d.faltantes or rc.calcular_faltantes(d.requerimientos, {}, {})
    total = {b: ("sin calcular" if tot[b].requerido is None else
                 _ent(tot[b].requerido) + (" (mínimo conocido)" if tot[b].incompleto else ""))
             for b in rc.BIENES} if d.requerimientos else None
    faltantes_filas = []
    notas = []
    if d.faltantes:
        for b in rc.BIENES:
            f = d.faltantes[b]
            obs = []
            if f.requerido is None:
                obs.append("sin cantidad por persona: ingresarla para calcular")
            if f.incompleto and f.requerido is not None:      # sin requerido, "mínimo conocido" no tiene sentido
                obs.append("mínimo conocido; faltan datos de: " + ", ".join(f.comunidades_pendientes))
            if f.exceso_comprometido:
                obs.append(f"lo comprometido supera lo disponible en {_ent(f.exceso_comprometido)}")
            faltantes_filas.append({
                "bien": rc.ETIQUETAS[b], "requerido": _ent(f.requerido, "sin calcular"), "disponible": _ent(f.disponible),
                "comprometido": _ent(f.comprometido), "neto": _ent(f.neto),
                "faltante": ("sin calcular" if f.faltante is None else _ent(f.faltante) + (" (al menos)" if f.incompleto else "")),
                "cobertura": _cobertura(f.cobertura), "obs": "; ".join(obs),
            })
    for r in d.requerimientos:
        notas += [_es(f"{r.nombre}: {a}".replace(rc.DONDE_AJUSTAR, rc.DONDE_AJUSTAR_PDF))
                  for a in r.avisos if "Zona fría" in a]
    for nm, msg in d.errores_recursos.items():
        notas.append(f"{nm}: dato inválido ({msg}); faltan datos: no se calcula hasta corregirlo.")

    limitaciones = [
        "La priorización mide solo la exposición exterior al frío y al viento prevista; no mide vulnerabilidad, "
        "estado del alojamiento ni necesidades reales de las personas.",
        f"El modelo tiene un margen de error (≈ ±{_num(ex.SIGMA_T_C)} °C en temperatura y ±{_num(ex.SIGMA_VIENTO_KMH)} km/h "
        f"(≈ {_num(ex.SIGMA_VIENTO_KMH / 3.6)} m/s) en viento en validación); una celda de 3 km no representa una vivienda o albergue concretos.",
        "Los umbrales de nivel (helada ≤ 0 °C, frío ≤ 4 °C, viento ≥ 25 km/h, sensación crítica ≤ −5 °C) son criterios "
        "propuestos por el equipo y deben validarse con especialistas antes de un uso operativo.",
        "Las cantidades de referencia de bienes (INDECI, Anexo N.º 06) están pendientes de confirmar con la normativa vigente.",
        "Climanchu no predice huaicos, inundaciones ni precipitaciones, no diagnostica hipotermia y no sustituye avisos "
        "de SENAMHI, evaluaciones EDAN, protocolos de INDECI ni decisiones de las autoridades.",
        "Si hay una urgencia vital, una orden de evacuación o una restricción oficial, se sigue el protocolo de emergencia "
        "sin esperar este informe.",
    ]
    meta = [("Generado", d.generado), ("Ventana evaluada", d.ventana), ("Fuente del pronóstico", _etiqueta_fuente(d.fuente)),
            ("Modelo", "Climanchu · exp08 (5 semillas), de GFS 27 km a 3 km")]
    return Informe(
        titulo="Climanchu · Informe de revisión y recursos",
        subtitulo="Inteligencia meteorológica localizada para la planificación de ayuda humanitaria · Cordillera Blanca, Áncash",
        meta=meta, banners=banners, banner_recursos=banner_recursos, error_inventario=d.error_inventario,
        avisos=[AVISO_PRIORIDAD, AVISO_RECURSOS], resumen=resumen, prioridad=prioridad,
        cambios=cambios, cambios_vacio=vacio, recursos_filas=recursos_filas, recursos_total=total,
        faltantes_filas=faltantes_filas, notas_recursos=notas, limitaciones=limitaciones)


# ----------------------------------------------------------------------------- PDF
def informe_a_pdf(inf: Informe) -> bytes:
    """Dibuja el informe en un PDF A4 y devuelve sus bytes."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    for nombre, archivo in (("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf")):
        if nombre not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(nombre, str(FONTS_DIR / archivo)))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")

    C_FONDO, C_TEXTO, C_BORDE = colors.HexColor("#182030"), colors.HexColor("#1b2230"), colors.HexColor("#8a94a6")
    C_NIVEL = {ex.ROJO: colors.HexColor("#c0392b"), ex.AMBAR: colors.HexColor("#e6a100"),
               ex.VERDE: colors.HexColor("#3a8f3a"), ex.PENDIENTE: colors.HexColor("#6b7280")}
    def st(n, **k):
        k.setdefault("fontName", "DejaVu")
        k.setdefault("textColor", C_TEXTO)
        return ParagraphStyle(n, alignment=TA_LEFT, **k)
    s_tit = st("tit", fontName="DejaVu-Bold", fontSize=18, leading=22, spaceAfter=2)
    s_sub = st("sub", fontSize=8.5, leading=11, textColor=colors.HexColor("#4b5563"), spaceAfter=6)
    s_h = st("h", fontName="DejaVu-Bold", fontSize=11, leading=14, spaceBefore=10, spaceAfter=4, textColor=C_FONDO)
    s_p = st("p", fontSize=8.5, leading=11.5, spaceAfter=3)
    s_c = st("c", fontSize=7.5, leading=9.5)
    s_cb = st("cb", fontName="DejaVu-Bold", fontSize=7.5, leading=9.5)
    s_th = st("th", fontName="DejaVu-Bold", fontSize=7.5, leading=9.5, textColor=colors.white)
    s_ban = st("ban", fontName="DejaVu-Bold", fontSize=8.5, leading=11, textColor=colors.white)
    s_av = st("av", fontSize=8, leading=10.5)

    def esc(t: str) -> str:
        return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    P = lambda t, s=s_c: Paragraph(esc(t), s)

    def banner(texto, color):
        t = Table([[Paragraph(esc(texto), s_ban)]], colWidths=[doc.width])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("BOX", (0, 0), (-1, -1), 1.2, colors.black),
                               ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        return t

    def caja(texto, titulo="AVISO"):
        t = Table([[Paragraph(f"<b>{titulo}</b> {esc(texto)}", s_av)]], colWidths=[doc.width])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff6d6")),
                               ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#b8860b")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 4),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        return t

    def tabla(cab, filas, anchos, extra=None):
        data = [[Paragraph(esc(c), s_th) for c in cab]] + filas
        t = Table(data, colWidths=anchos, repeatRows=1)
        est = [("BACKGROUND", (0, 0), (-1, 0), C_FONDO), ("GRID", (0, 0), (-1, -1), 0.5, C_BORDE),
               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 3),
               ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 2.5),
               ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f5f9")])]
        t.setStyle(TableStyle(est + (extra or [])))
        return t

    def pie(canvas, doc_):
        canvas.saveState()
        canvas.setFont("DejaVu", 7)
        canvas.setFillColor(colors.HexColor("#4b5563"))
        canvas.drawString(doc_.leftMargin, 8 * mm, "Climanchu · " + AVISO_PIE)
        canvas.drawRightString(doc_.pagesize[0] - doc_.rightMargin, 8 * mm, f"Página {doc_.page}")
        canvas.restoreState()

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm,
                            bottomMargin=16 * mm, title=inf.titulo, author="Climanchu",
                            subject="Prioridad de revisión meteorológica y recursos de abrigo")
    W = doc.width
    story = [Paragraph(esc(inf.titulo), s_tit), Paragraph(esc(inf.subtitulo), s_sub)]
    for b in inf.banners:
        story += [banner(b, colors.HexColor("#a8322d")), Spacer(1, 3)]
    story.append(tabla(["Dato", "Valor"], [[P(k, s_cb), P(v)] for k, v in inf.meta], [W * 0.2, W * 0.8]))
    story.append(Spacer(1, 6))
    for a in inf.avisos:
        story += [caja(a), Spacer(1, 3)]

    story.append(Paragraph("Resumen", s_h))
    story += [Paragraph("• " + esc(r), s_p) for r in inf.resumen]

    story.append(Paragraph("1. Prioridad de revisión por exposición meteorológica", s_h))
    filas, extra = [], []
    for i, f in enumerate(inf.prioridad, start=1):
        filas.append([P(f"#{f['puesto']}", s_cb), P(f["comunidad"], s_cb), P(f["nivel_txt"], s_cb), P(f["motivo"]),
                      P(f["t_min"]), P(f["sensacion"]), P(f["viento"]), P(f["global"]), P(f["notas"])])
        extra += [("TEXTCOLOR", (2, i), (2, i), C_NIVEL[f["nivel"]]), ("LINEBEFORE", (0, i), (0, i), 4, C_NIVEL[f["nivel"]])]
    anchos = [W * x for x in (0.05, 0.11, 0.13, 0.30, 0.06, 0.07, 0.07, 0.08, 0.13)]
    story.append(tabla(["Puesto", "Comunidad", "Nivel", "Motivo", "T mín. (°C)", "Sensación mín. (°C)",
                        "Viento máx. (km/h)", "Nivel global 27 km", "Notas"], filas, anchos, extra))
    story.append(Paragraph("El color del nivel va siempre acompañado de su nombre; ‘pendiente’ significa que faltan horas de "
                           "pronóstico y hay que verificar, no que no exista riesgo.", st("n", fontSize=7, leading=9, spaceBefore=2)))

    story.append(Paragraph("2. Qué cambia al usar el modelo de 3 km frente al pronóstico global de 27 km", s_h))
    story += ([Paragraph("• " + esc(c), s_p) for c in inf.cambios] if inf.cambios else [Paragraph(esc(inf.cambios_vacio), s_p)])

    story.append(Paragraph("3. Requerimiento preliminar de abrigo", s_h))
    for b in ([inf.banner_recursos] if inf.banner_recursos else []):
        story += [banner(b, colors.HexColor("#a8322d")), Spacer(1, 3)]
    filas = []
    for r in inf.recursos_filas:
        filas.append([P(r["comunidad"], s_cb), P("COMPLETO" if r["estado"] == "completo" else "FALTAN DATOS", s_cb),
                      P(r["personas"]), P(r["alojamiento"])] + [P(r["bienes"][b]) for b in rc.BIENES] + [P(r["pendientes"])])
    if inf.recursos_total:
        filas.append([P("TOTAL", s_cb), P(""), P(""), P("")] + [P(inf.recursos_total[b], s_cb) for b in rc.BIENES] + [P("")])
    anchos = [W * x for x in (0.12, 0.11, 0.07, 0.14, 0.13, 0.07, 0.08, 0.08, 0.20)]
    story.append(tabla(["Comunidad", "Estado", "Personas", "Alojamiento"] + [rc.ETIQUETAS[b] for b in rc.BIENES] + ["Datos que faltan"],
                       filas, anchos))
    story += [Paragraph("• " + esc(n), s_p) for n in inf.notas_recursos]

    bloque4 = [Paragraph("4. Faltantes frente al inventario", s_h)]
    if inf.faltantes_filas:
        filas = [[P(f["bien"], s_cb), P(f["requerido"]), P(f["disponible"]), P(f["comprometido"]), P(f["neto"]),
                  P(f["faltante"], s_cb), P(f["cobertura"]), P(f["obs"])] for f in inf.faltantes_filas]
        anchos = [W * x for x in (0.17, 0.10, 0.09, 0.10, 0.08, 0.13, 0.09, 0.24)]
        bloque4.append(tabla(["Bien", "Requerido", "Disponible", "Comprometido", "Neto", "Faltante", "Cobertura", "Observación"],
                             filas, anchos))
        bloque4.append(Paragraph("Faltante = requerido − neto (disponible − comprometido), nunca negativo. ‘Mínimo conocido’: hay "
                                 "comunidades a las que les faltan datos y no se cuentan como cero. Este cuadro documenta la necesidad para "
                                 "revisarla y confirmarla; no reparte bienes.", st("n2", fontSize=7, leading=9, spaceBefore=2)))
    else:
        motivo = f" Motivo: {inf.error_inventario}." if inf.error_inventario else ""
        bloque4.append(Paragraph(esc("No se pudo calcular el inventario: revisar los datos de inventario ingresados." + motivo), s_p))
    story.append(KeepTogether(bloque4))   # encabezado y tabla no se separan entre páginas

    story.append(KeepTogether([Paragraph("5. Limitaciones y verificaciones pendientes", s_h)]
                              + [Paragraph("• " + esc(x), s_p) for x in inf.limitaciones]))
    doc.build(story, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()


def generar_pdf(datos: DatosInforme) -> bytes:
    """Atajo: construye el contenido y lo dibuja."""
    return informe_a_pdf(construir_informe(datos))
