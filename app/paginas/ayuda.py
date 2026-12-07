"""Cómo se lee (/ayuda): niveles, qué hace el modelo (27 km → 3 km) y límites de la herramienta."""
from __future__ import annotations

from .. import contexto as cx
from .. import ruta as rt
from .. import styles
from . import esc, md, titulo

NIVELES = (
    (0, "Revisar primero: helada prevista o frío y viento fuertes en la ventana."),
    (1, "Vigilar: frío o viento cerca de los umbrales; confirmar en campo."),
    (2, "Sin exposición destacada en la ventana. No es una garantía."),
    (3, "Pendiente: faltan horas de pronóstico (menos de 6 válidas) y hay que verificar. <b>Nunca significa «sin "
        "riesgo»</b>. No confundir con «Faltan datos de la comunidad» (ficha incompleta en Recursos)."),
)


def _c(x) -> str:
    """Número con coma decimal y signo menos tipográfico (−5, 0,8)."""
    return f"{x:g}".replace(".", ",").replace("-", "−")


def _nombre(k: int) -> str:
    n = rt.NIVEL_TXT[k][0]
    return "ÁMBAR (amarillo)" if n == "ÁMBAR" else n


def render(d: cx.Datos) -> None:
    titulo("¿Cómo se lee Climanchu?",
           "Climanchu convierte el pronóstico global (≈27 km) en mapas de ≈3 km sobre la Cordillera Blanca y sugiere "
           "<b>dónde revisar primero</b> la protección contra el frío y el viento. Es una ayuda para decidir, no una orden.")

    md('<h2 class="cm-h2">En cuatro pasos</h2><ol class="cm-p">'
       '<li><b>Inicio:</b> mira las tres primeras comunidades a revisar y el mapa.</li>'
       '<li><b>Ruta:</b> recorre las comunidades en orden de prioridad; abre una para ver el detalle.</li>'
       '<li><b>Recursos:</b> registra personas e inventario; verás cuánto abrigo falta.</li>'
       '<li><b>Informe:</b> revisa el resumen y descarga el PDF.</li></ol>')

    md('<h2 class="cm-h2">Los niveles: color, símbolo y texto</h2><div class="cm-ley">'
       + "".join(f'<div>{styles.nivel_html(rt.CLASE_NIVEL[k], rt.NIVEL_TXT[k][1], _nombre(k))}<br>{t}</div>'
                 for k, t in NIVELES) + "</div>")

    md('<h2 class="cm-h2">Palabras que aparecen en la app</h2><ul class="cm-p">'
       + "".join(f"<li>{esc(t)}</li>" for t in styles.GLOSARIO.values())
       + '<li>Faltan datos de la comunidad: la ficha no tiene personas o alojamiento registrados; su abrigo no se '
         'calcula y los totales se rotulan «mínimo conocido».</li>'
         '<li>Noche: de 18:00 a 08:59, hora de Lima (criterio de las reglas de Climanchu; por eso las 07:00 cuentan '
         'como noche).</li>'
         '<li>Datos de demostración: un pronóstico global real (GFS) de julio 2024, el del reto de la Hackathon IA PUCP '
         '2026. Sirve para probar la app sin internet; no es el pronóstico de hoy.</li></ul>')

    md('<h2 class="cm-h2">Qué hace el modelo: de 27 km a 3 km</h2>'
       f'<div class="cm-explica">{styles.explica_svg()}<p class="cm-p" style="flex:1;min-width:220px;margin:0">'
       'El pronóstico global da <b>un solo valor</b> para un bloque de unos 27 km, que en la sierra mezcla valles y '
       'nevados. Climanchu lo abre en <b>celdas de 3 km</b> que siguen el relieve. En el mapa 3D cada cubito es una de '
       'esas celdas: su altura es el relieve y su color, la variable elegida.</p></div>')

    u = d.prio.get("umbral") or {}
    s = d.prio.get("sigma") or {}
    md('<h2 class="cm-h2">Límites que conviene saber</h2><ul class="cm-p">'
       f'<li>Umbrales: helada ≤ {u.get("helada", 0):g} °C, frío ≤ {u.get("frio", 4):g} °C, viento ≥ '
       f'{u.get("viento", 25):g} km/h, sensación ≤ {_c(u.get("sens", -5))} °C con viento fuerte. Son <b>criterios '
       'propuestos por el equipo, no una norma oficial</b>.</li>'
       f'<li>Margen de error del modelo: ±{_c(s.get("t", 0.8))} °C y ±{_c(s.get("wkmh", 5))} km/h. «Cerca del umbral» '
       'significa que el nivel podría cambiar dentro de ese margen.</li>'
       '<li>Todas las horas son <b>hora de Lima</b> (UTC−5).</li>'
       '<li>La prioridad usa solo el clima previsto: no incluye vulnerabilidad ni necesidades reales, que vienen de la '
       'evaluación en campo (EDAN).</li>'
       '<li>En Recursos, un campo vacío es «no registrado»: nunca se cuenta como cero, y los totales se rotulan '
       '«mínimo conocido».</li>'
       '<li>La ruta indica solo el <b>orden</b> de visita: no hay datos de vías, distancias ni tiempos.</li>'
       f'<li>{esc(styles.DISCLAIMER)}</li></ul>')

    md('<h2 class="cm-h2">El mapa 3D</h2><p class="cm-p">Arrastra para girar; clic derecho o Mayús + arrastrar para '
       'desplazar; rueda para acercar. Botones <b>Vista norte</b>, <b>Desde arriba</b> y <b>Reiniciar</b>. El '
       'deslizador «Pronóstico global 27 km → Climanchu 3 km» anima cómo cada bloque global se abre en sus cubitos.</p>')
