"""Contenido de la presentación de apertura del video (/ppt): fuente ÚNICA de slides y notas del orador.

La página app/paginas/presentacion.py solo dibuja lo que hay aquí. Para cambiar un texto, se cambia en este archivo.

Reglas del contenido (ver tests/test_presentacion.py):
- Un solo mensaje por slide. Cifras de contexto SOLO con fuente verificable (`fuente` + `url`); las cifras del
  modelo salen del repositorio (REPORTE_PRODUCTO.md, mapa 3D, pruebas) y están en la lista de la prueba.
- Las notas son el guion íntegro, en primera persona del plural, con frases cortas para leer en voz alta. Los
  números van en palabras para que se lean sin tropezar.
"""
from __future__ import annotations

from dataclasses import dataclass, field

PALABRAS_POR_MINUTO = 140
AVISO_CONTEXTO = "verificar antes de citar: vistas en prensa, no en el PDF oficial"


@dataclass(frozen=True)
class Slide:
    clave: str
    etiqueta: str                      # rótulo pequeño sobre el título («El problema»)
    titulo: str                        # el único mensaje de la slide
    cuerpo: str = ""                   # una frase de apoyo, opcional
    cifra: str = ""                    # cifra destacada, opcional
    cifra_txt: str = ""                # qué significa la cifra
    puntos: tuple[str, ...] = ()       # lista corta, opcional (máx. 3)
    cierre: str = ""                   # línea final tras los puntos (p. ej., el aviso honesto), opcional
    pie: str = ""                      # fuente o aviso, en pequeño
    url: str = ""                      # URL de la fuente (va en las notas y en el archivo, no en la slide)
    contexto: tuple[str, ...] = ()     # URLs de contexto por verificar (solo notas y archivo, nunca en la slide)
    notas: str = ""                    # lo que se dice, tal cual
    extra: dict = field(default_factory=dict)

    @property
    def palabras(self) -> int:
        return len(self.notas.split())

    @property
    def segundos(self) -> int:
        return round(self.palabras * 60 / PALABRAS_POR_MINUTO)


SLIDES: tuple[Slide, ...] = (
    Slide(
        clave="problema",
        etiqueta="El problema",
        titulo="Cuando llega el frío, alguien decide a qué comunidad llevar primero el abrigo.",
        cuerpo="Heladas, friaje y, hoy, lluvias y huaicos con alerta de El Niño costero: "
               "en todos los casos hay familias expuestas al frío.",
        cifra="1\u00a0088",
        cifra_txt="distritos del Perú en riesgo alto y muy alto ante heladas y friaje, según el plan del Estado.",
        pie="Fuente: Plan Multisectorial ante Heladas y Friaje 2025-2027, D. S. N.º 009-2025-PCM (El Peruano, 2025).",
        url="https://busquedas.elperuano.pe/dispositivo/NL/2363371-1/",
        contexto=("https://www.gob.pe/institucion/senamhi/colecciones/1308-comunicados-enfen",
                  "https://elperuano.pe/noticia/310031-enfen-ratifica-que-nino-costero-mantendra-su-intensidad-"
                  "extraordinaria-hasta-febrero-de-2027"),
        notas=("Imagina una noche de helada en la Cordillera Blanca. "
               "Alguien tiene que decidir a qué comunidad llevar primero el abrigo. "
               "El Estado ya prioriza mil ochenta y ocho distritos en riesgo, "
               "y hoy hay alerta por El Niño costero: lluvias, huaicos y familias en viviendas dañadas, "
               "expuestas al frío. "
               "¿Con qué información decide?"),
    ),
    Slide(
        clave="brecha",
        etiqueta="Por qué no alcanza",
        titulo="El pronóstico global ve la sierra en bloques de 27\u00a0km.",
        cifra="22,5\u00a0°C",
        cifra_txt="de diferencia, como máximo, entre valles y punas dentro de un mismo bloque de 27\u00a0km.",
        cuerpo="Un solo valor por bloque esconde qué comunidad pasa la noche más fría.",
        pie="Fuente: pronóstico GFS del reto (julio de 2024) frente a la salida de Climanchu a 3\u00a0km.",
        notas=("Decide con un pronóstico global que ve la sierra en bloques de veintisiete kilómetros. "
               "En los datos del reto, dentro de un solo bloque, vimos hasta veintidós grados y medio "
               "de diferencia entre un valle y una puna. "
               "El mismo número para comunidades con noches muy distintas."),
    ),
    Slide(
        clave="solucion",
        etiqueta="La solución",
        titulo="Climanchu afina el pronóstico de 27\u00a0km a 3\u00a0km.",
        puntos=("Red convolucional de 2,5\u00a0M de parámetros: 48\u00a0h en unos 6\u00a0s en una CPU común.",
                "Prioriza comunidades, calcula el abrigo que falta y arma el informe PDF.",
                "Conexión para agentes de IA (MCP)."),
        cifra="0,48",
        cifra_txt="en validación con el modelo de la app. 0,515 en el tablero público, con 12 modelos.",
        pie="Puntaje del reto Hackathon IA PUCP 2026: 0 = climatología, 1 = perfecto. "
            "El tablero público cuenta ≈ 30 % de los datos de prueba.",
        notas=("Por eso creamos Climanchu: un modelo de inteligencia artificial que afina ese pronóstico "
               "a tres kilómetros, dos días en unos seis segundos. "
               "Ordena las comunidades, calcula el abrigo que falta y arma el informe. "
               "En el reto, cero coma cuarenta y ocho en validación, "
               "y cero coma quinientos quince en el tablero público con doce modelos."),
    ),
    Slide(
        clave="demo",
        etiqueta="Lo que verás ahora",
        titulo="Tres preguntas, tres pantallas.",
        puntos=("¿Dónde reviso primero?", "¿En qué orden llevo el abrigo?", "¿Alcanza el abrigo?"),
        cierre="Datos reales del reto (julio de 2024). Prevé frío y viento: no predice lluvias ni huaicos. "
               "Umbrales del equipo, no oficiales. No reemplaza a SENAMHI ni a la evaluación EDAN.",
        pie="Datos: pronóstico GFS del reto de la Hackathon IA PUCP 2026.",
        notas=("Veámoslo con tres preguntas: ¿dónde reviso primero?, ¿en qué orden llevo el abrigo? "
               "y ¿alcanza el abrigo? "
               "Los datos son reales, de julio de dos mil veinticuatro. "
               "Climanchu no predice lluvias ni huaicos: prevé frío y viento, "
               "y apoya la decisión sin reemplazar a SENAMHI ni al EDAN."),
    ),
)


def total_palabras() -> int:
    return sum(s.palabras for s in SLIDES)


def total_segundos() -> int:
    return sum(s.segundos for s in SLIDES)


def notas_texto() -> str:
    """Todas las notas en Markdown, slide por slide, con duración estimada (para el teleprompter)."""
    out = ["# Climanchu · notas del orador", "",
           f"Total: {total_palabras()} palabras, unos {total_segundos()} s a {PALABRAS_POR_MINUTO} palabras/min.", ""]
    for i, s in enumerate(SLIDES, 1):
        out += [f"## Slide {i} de {len(SLIDES)} · {s.etiqueta} (≈ {s.segundos} s, {s.palabras} palabras)", "",
                s.notas, ""]
        if s.pie:
            out += [f"Pie de la slide: {s.pie}", ""]
        if s.url:
            out += [f"Fuente: {s.url}", ""]
        for u in s.contexto:
            out += [f"Contexto de la alerta ({AVISO_CONTEXTO}): {u}", ""]
    return "\n".join(out)
