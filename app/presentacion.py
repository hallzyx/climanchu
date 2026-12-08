"""Contenido de la presentación de apertura del video (/ppt): fuente ÚNICA de slides y notas del orador.

La página app/paginas/presentacion.py solo dibuja lo que hay aquí. Para cambiar un texto, se cambia en este archivo.

Reglas del contenido (ver tests/test_presentacion.py):
- Idea de negocio en lenguaje de calle: problema humano → por qué no alcanza → qué hace Climanchu → qué verás.
  Nada técnico (eso está en el repositorio y la documentación).
- Un solo mensaje por slide y UNA ilustración de cuadritos (app/ilustraciones.py) que se entienda sin leer.
- Cifras: solo las de la lista verificada de la prueba (1 088 distritos con su fuente; hasta 22 °C).
- Las notas son UNA historia: se leen tal cual, en primera persona del plural, con frases cortas. Cada slide cierra
  con una pregunta que abre la siguiente. Los números van en palabras.
"""
from __future__ import annotations

from dataclasses import dataclass

PALABRAS_POR_MINUTO = 140
AVISO_CONTEXTO = "verificar antes de citar: vistas en prensa, no en el PDF oficial"


@dataclass(frozen=True)
class Panel:
    """Un dibujo de la ilustración con su leyenda. `cifra` sustituye al dibujo por un número grande."""
    texto: str                         # leyenda corta, en grande
    dibujo: str = ""                   # clave en app/ilustraciones.py (DIBUJOS)
    cifra: str = ""
    detalle: str = ""                  # segunda línea de la leyenda, opcional


@dataclass(frozen=True)
class Slide:
    clave: str
    etiqueta: str                      # rótulo pequeño sobre el título («El problema»)
    titulo: str                        # el único mensaje de la slide (máx. 10 palabras)
    paneles: tuple[Panel, ...] = ()    # la ilustración: 1 a 3 dibujos con su leyenda
    conector: str = ""                 # rótulo de la flecha entre dibujos («más detalle»); vacío = flecha sola
    cierre: str = ""                   # línea final bajo la ilustración (p. ej., el aviso honesto), opcional
    pie: str = ""                      # fuente o aviso, en pequeño
    url: str = ""                      # URL de la fuente (va en las notas y en el archivo, no en la slide)
    contexto: tuple[str, ...] = ()     # URLs de contexto por verificar (solo notas y archivo, nunca en la slide)
    notas: str = ""                    # lo que se dice, tal cual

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
        titulo="Noche de helada: ¿a quién abrigamos primero?",
        paneles=(
            Panel(dibujo="noche", texto="Pocas frazadas para muchas comunidades."),
            Panel(cifra="1\u00a0088", texto="distritos en riesgo por heladas y friaje.",
                  detalle="Y con la alerta de El Niño costero, lluvias y huaicos dañan casas: "
                          "más familias quedan expuestas al frío."),
        ),
        pie="Fuente: Plan Multisectorial ante Heladas y Friaje 2025-2027, D. S. N.º 009-2025-PCM (El Peruano, 2025).",
        url="https://busquedas.elperuano.pe/dispositivo/NL/2363371-1/",
        contexto=("https://www.gob.pe/institucion/senamhi/colecciones/1308-comunicados-enfen",
                  "https://elperuano.pe/noticia/310031-enfen-ratifica-que-nino-costero-mantendra-su-intensidad-"
                  "extraordinaria-hasta-febrero-de-2027"),
        notas=("Imaginemos una noche de helada en la sierra. "
               "Hay pocas frazadas para muchas comunidades. "
               "Alguien decide a cuál llegar primero. "
               "El Estado cuenta mil ochenta y ocho distritos en riesgo por heladas y friaje. "
               "Y este año, con la alerta de El Niño costero, lluvias y huaicos dañan casas "
               "y dejan más familias expuestas al frío. "
               "¿Con qué información decide?"),
    ),
    Slide(
        clave="brecha",
        etiqueta="Por qué no alcanza",
        titulo="El pronóstico de hoy ve la sierra borrosa.",
        paneles=(
            Panel(dibujo="borroso", texto="Hoy: un solo dato para todo.",
                  detalle="Valle y puna, el mismo frío."),
            Panel(dibujo="mosaico", texto="Climanchu: cada lugar, su frío.",
                  detalle="Azul en la puna, cálido en el valle."),
        ),
        conector="más detalle",
        cierre="En un mismo bloque del pronóstico global, un valle y una puna pueden diferir hasta 22\u00a0°C.",
        notas=("Hoy se decide con un pronóstico que ve la sierra borrosa: "
               "un solo dato para todo. "
               "Pero ahí dentro puede haber hasta veintidós grados de diferencia entre un valle y una puna. "
               "No sabemos qué comunidad pasará la noche más fría. "
               "¿Y si pudiéramos verla de cerca?"),
    ),
    Slide(
        clave="solucion",
        etiqueta="Qué hace Climanchu",
        titulo="Del pronóstico borroso a un plan de abrigo.",
        paneles=(
            Panel(dibujo="cubitos", texto="1. Ve el frío de cerca."),
            Panel(dibujo="orden", texto="2. Ordena a quién ir."),
            Panel(dibujo="abrigo", texto="3. Cuenta lo que falta.",
                  detalle="Y arma el informe para entregar."),
        ),
        cierre="Un asistente de inteligencia artificial también puede consultarlo.",
        notas=("Eso hace Climanchu. "
               "Con inteligencia artificial, vuelve el pronóstico más fino, lugar por lugar. "
               "Luego ordena las comunidades: a quién llevar abrigo primero. "
               "Calcula cuántas frazadas faltan y arma un informe listo para entregar. "
               "Y un asistente de inteligencia artificial también puede consultarlo. "
               "¿Cómo se ve?"),
    ),
    Slide(
        clave="demo",
        etiqueta="Lo que verás ahora",
        titulo="Tres preguntas, tres pantallas.",
        paneles=(
            Panel(dibujo="pantalla_donde", texto="¿Dónde reviso primero?"),
            Panel(dibujo="pantalla_orden", texto="¿En qué orden llevo el abrigo?"),
            Panel(dibujo="pantalla_abrigo", texto="¿Alcanza el abrigo?"),
        ),
        cierre="Pronóstico real de julio de 2024; comunidades de demostración. Prevé frío y viento: "
               "no predice lluvias ni huaicos. Umbrales no oficiales; no reemplaza a SENAMHI ni al EDAN.",
        notas=("Lo veremos con tres preguntas: ¿dónde revisamos primero?, "
               "¿en qué orden llevamos el abrigo? y ¿alcanza? "
               "Usamos un pronóstico real de julio de dos mil veinticuatro. "
               "Climanchu prevé frío y viento; no predice lluvias ni huaicos. "
               "Apoya la decisión y no reemplaza a SENAMHI ni al EDAN."),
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
