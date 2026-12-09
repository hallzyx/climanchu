"""Climanchu · fuente única de tokens de diseño («Aguayo sobre plomo»).

Todo el CSS (app/styles.py), los motivos andinos (app/motivos.py), los SVG y la página «Sistema de diseño»
(/diseno) leen de aquí. Nada de valores sueltos: si un color, un espacio o un radio no está aquí, no existe.
Las pruebas (tests/test_diseno.py, tests/test_paginas.py) leen estos mismos valores para comprobar contraste AA,
que el gris sea neutro-cálido y que el naranja de la marca no se confunda con el ÁMBAR del semáforo.
"""
from __future__ import annotations

# ----------------------------------------------------------------------------- color
# Gris «plomo rata»: un solo gris neutro-cálido (R ≥ G ≥ B, nunca azulado), un paso más oscuro que la versión
# anterior (#2a2927), para que el naranja y los niveles destaquen. Cada clave tiene un rol, no un tono.
TOKENS = {
    "sunk": "#1a1917",    # hundido: marco del mapa, campos, código
    "bg": "#211f1d",      # fondo de página
    "s1": "#2a2826",      # superficie: avisos, diálogos, ventanas emergentes
    "s2": "#34322f",      # elevado: campos, botón secundario al pasar
    "line": "#44413d",    # renglón fino (separadores)
    "line2": "#8c867c",   # borde de control (≥ 3:1 sobre los fondos, WCAG 1.4.11)
    "text": "#f4efe7",    # texto principal
    "muted": "#d4cdc2",   # texto secundario
    "faint": "#b5aea3",   # rótulos y notas (≥ 4,5:1)
    "papel": "#efe6d6",   # crema de libreta: foco con teclado y trama clara de los motivos
    "tinta": "#1a1612",   # texto sobre naranja o papel
    # Naranja de identidad (marca, botón principal, motivos). Terracota rojizo y de luminancia media: nunca es un
    # nivel de riesgo. El ÁMBAR del semáforo es amarillo y mucho más claro (ver tests/test_diseno.py).
    "naranja": "#e8662a",     # relleno: botón principal, guardas, marca
    "naranja_t": "#ff8a4c",   # naranja como texto o línea fina sobre el gris (≥ 4,5:1)
    "naranja_h": "#f47a3e",   # botón principal al pasar el ratón
    "naranja_o": "#8f3a14",   # naranja quemado: segundo tono de los textiles (solo decorativo, nunca texto)
}

# Niveles del semáforo: color de texto (≥ 4,5:1 sobre todos los grises), relleno del símbolo y tinta del símbolo.
# Un nivel SIEMPRE va con color + símbolo + texto. «Pendiente» nunca es «sin riesgo».
NIVEL_COLOR = {"rojo": "#ff9aa6", "ambar": "#ffd25e", "verde": "#8fdc86", "pend": "#d8d1c6"}
NIVEL_RELLENO = {"rojo": "#c62f3e", "ambar": "#f2b01c", "verde": "#2e7d32", "pend": "#6f6a62"}
NIVEL_TINTA = {"rojo": "#ffffff", "ambar": "#1a1000", "verde": "#ffffff", "pend": "#ffffff"}
NIVEL_RAYA = "#4f4b45"          # segunda raya del relleno de «pendiente» (rayado = falta dato)

# Avisos (no son niveles): borde del aviso de error y rótulo/trama de «sin dato» en campos.
ESTADO = {
    "err_borde": "#8a3a40",
    "na_trama1": "#35301f",     # campo vacío: rayado ámbar apagado = «no registrado» (nunca cero)
    "na_trama2": "#2a2619",
    "na_texto": "#ffd970",      # texto de ayuda dentro de un campo vacío
}

# Paleta del mapa 3D y del esquema «27 km → 3 km» (cubitos). Solo para ilustrar celdas; nunca en la interfaz.
MAPA = {"tierra": "#7a5230", "piedra": "#a39d93", "piedra_l": "#8a857c", "hielo": "#8fd3ff", "pasto": "#5fa83a",
        "nieve": "#eef4fa", "azul": "#5b9bd5", "lila": "#b98be0", "azul_g": "#7fa9cf"}

# Filtro de noche del mapa 3D (app/noche.py): solo la escena (cielo, luz, niebla, estrellas). Azules fríos y un
# malva para el crepúsculo; nunca naranja ni ámbar. Las etiquetas, la leyenda y los controles no cambian.
NOCHE = {"cielo": "#0e1528", "cielo_alto": "#1c2742", "crepusculo": "#4a3d5e", "luna": "#c8d6f5",
         "estrella": "#e4ebff", "chip": "#1f2a44"}

# Barra de completitud de datos (h4-bar en Recursos)
BARRA = {"off": "#4a4844", "ok": "#5fa83a", "mid": "#f2b01c", "low": "#c62f3e"}

# ----------------------------------------------------------------------------- tipografía
FUENTE = {
    "body": '"Atkinson Hyperlegible Next","Atkinson Hyperlegible",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif',
    "head": '"Newsreader",Georgia,"Times New Roman",serif',
    "icon": '"Material Symbols Rounded"',
}
FONTS_URL = ("https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Next:wght@400;500;700"
             "&family=Newsreader:opsz,wght@6..72,500;6..72,600&display=swap")
# Escala de tamaños (rem; 1rem = 17 px por config.toml). Nada de texto corrido por debajo de t-s (≈16 px).
TAMANO = {
    "t-s": ".9375rem",     # notas, rótulos
    "t-m": "1rem",         # texto base
    "t-l": "1.0625rem",    # párrafo de lectura
    "t-xl": "1.125rem",    # entradilla
    "t-h3": "1.125rem",
    "t-name": "1.45rem",   # nombre de comunidad
    "t-h2": "1.6rem",
    "t-num": "2rem",       # cifra
    "t-num-xl": "2.6rem",  # cifra destacada
    "t-h1": "clamp(2rem,1.4rem + 1.8vw,2.85rem)",
}
PESO = {"normal": "400", "medio": "600", "fuerte": "700"}
INTERLINEA = {"apretada": "1.15", "titulo": "1.25", "texto": "1.6"}

# ----------------------------------------------------------------------------- espacio, forma, movimiento
ESPACIO = {"e0": ".25rem", "e1": ".5rem", "e2": ".75rem", "e3": "1rem", "e4": "1.5rem", "e5": "2.5rem", "e6": "4rem"}
RADIO = {"r0": "2px", "r1": "4px", "r2": "6px", "r3": "10px", "full": "999px"}
BORDE = {"b1": "1px", "b2": "2px", "b3": "3px", "b4": "4px"}
SOMBRA = {"s-pop": "0 8px 24px rgba(0,0,0,.45)", "s-foco": "0 0 0 3px"}
DURACION = {"d-rapida": "120ms", "d-media": "180ms"}           # ≤ 200 ms; se anulan con prefers-reduced-motion
ICONO = {"i-s": "1.125rem", "i-m": "1.375rem", "i-l": "1.75rem", "i-gap": ".5rem"}
Z = {"z-base": "0", "z-nodo": "1", "z-banda": "2", "z-pop": "1000",
     "z-lienzo": "1000000"}   # visor de /ppt: por encima de la cabecera de Streamlit (z ≈ 999990)
TACTIL = {"min-tactil": "44px", "lectura": "68ch", "contenido": "1200px"}
MOTIVO = {"m-banda": "12px", "m-sep": "10px", "m-franja": "8px"}
# Respiración: espacios MÍNIMOS entre bloques (1rem = 17 px). Regla: los elementos respiran; entre bloques hermanos
# nunca menos de --aire-grupo (≈ 26 px, que con el hueco de 1rem de Streamlit da ≈ 42 px). El scroll es preferible a
# la compresión: ninguna página recorta estos espacios para que algo «quepa» en la primera pantalla.
RESPIRACION = {
    "aire-cabecera": "2.5rem",  # cabecera (guarda) → título de la página (≈ 42 px)
    "aire-bloque": "2.5rem",    # entre bloques grandes: mapa → franja, sección → sección (≈ 42 px + hueco)
    "aire-grupo": "1.5rem",     # título → su contenido principal, lista → botón, aviso → tabla (≈ 26 px + hueco)
    "aire-pie": "4rem",         # último bloque → pie de la página (≈ 68 px)
    "aire-fila": "1.25rem",     # relleno vertical de una fila o tarjeta (≈ 21 px)
    "aire-columna": "1.5rem",   # entre columnas de una franja o rejilla (≈ 26 px)
    "aire-linea": ".625rem",    # entre líneas de una misma fila: nombre, nivel, motivo, hora (≈ 11 px)
}
# Alto del mapa 3D en Inicio: generoso; a 1366×768 se ven el título y la parte superior del mapa (capas y comparador)
# y el resto llega con un scroll natural. El iframe nunca tiene scroll interno: el mapa se adapta al alto que recibe.
LIENZO = {"mapa-alto": "clamp(520px, 100vh - 220px, 760px)", "mapa-alto-movil": "clamp(560px, 100vh - 200px, 680px)"}

# Presentación (/ppt): la slide escala con su propio ancho (unidades cqw del lienzo 16:9). Con max() nunca baja de
# la escala base de la app: en un teléfono la slide crece en alto (scroll) en vez de encoger la letra.
SLIDE = {
    "sl-proporcion": "16 / 9",
    "sl-titulo": "3.7cqw",     # ≈ 44 px en una slide de 1200 px (título de una línea)
    "sl-cifra": "6.2cqw",      # ≈ 74 px
    "sl-dibujo": "14cqw",      # alto máximo de cada ilustración (≈ 270 px a 1920); en un teléfono manda el ancho
    "sl-dibujo-g": "17cqw",    # alto máximo de las ilustraciones con rótulos que deben leerse (slides 1 y 2)
    "sl-leyenda-ancho": "40cqw",  # ancho máximo de la leyenda con dos dibujos: escala con el lienzo (no se parte)
    "sl-cuerpo": "2.45cqw",    # ≈ 29 px
    "sl-leyenda": "2.1cqw",    # ≈ 25 px: lo que dice cada ilustración
    "sl-etiqueta": "1.9cqw",   # ≈ 23 px
    "sl-pie": "1.5cqw",        # ≈ 18 px (fuente, en pequeño)
    "sl-margen": "5cqw",       # relleno interior de la slide
    "sl-hueco": "2.6cqw",       # aire entre bloques dentro de la slide
    "sl-notas": "1.375rem",    # notas del orador: ≈ 23 px, cómodas para leer mientras se graba
}

GRUPOS = {"tamano": TAMANO, "peso": PESO, "interlinea": INTERLINEA, "espacio": ESPACIO, "radio": RADIO,
          "borde": BORDE, "sombra": SOMBRA, "duracion": DURACION, "icono": ICONO, "z": Z, "tactil": TACTIL,
          "motivo": MOTIVO, "respiracion": RESPIRACION, "lienzo": LIENZO, "slide": SLIDE}

# ----------------------------------------------------------------------------- iconos
# Un solo set: Material Symbols Rounded, el mismo que Streamlit ya trae empaquetado (sin CDN, funciona sin red).
# Mismo trazo y tamaño en navegación, botones, desplegables y avisos. Clave semántica → nombre del símbolo.
ICONOS = {
    "inicio": "home", "ruta": "route", "recursos": "inventory_2", "informe": "description", "ayuda": "help",
    "agente": "smart_toy", "diseno": "palette", "descargar": "download", "editar": "edit", "abrir": "open_in_full",
    "reiniciar": "restart_alt", "info": "info", "calcular": "calculate", "hora": "schedule", "lista": "list",
    "umbral": "thermostat", "glosario": "menu_book", "mapa3d": "3d_rotation", "sin_red": "cloud_off",
    "aviso": "warning", "error": "error", "ok": "check_circle", "pendiente": "pending", "marca": "landscape",
    "presentacion": "co_present", "anterior": "arrow_back", "siguiente": "arrow_forward", "grabar": "videocam",
    "salir": "close", "pantalla": "fullscreen", "notas": "speaker_notes",
}


def ic(clave: str) -> str:
    """Icono para widgets de Streamlit (st.button, st.Page, st.expander…): ':material/nombre:'."""
    return f":material/{ICONOS[clave]}:"


def css_vars() -> str:
    """Bloque de variables CSS generado de los tokens (única fuente)."""
    out = [f"--{k.replace('_', '-')}:{v};" for k, v in TOKENS.items()]
    out += [f"--{k}:{v};" for k, v in NIVEL_COLOR.items()]
    out += [f"--{k}-f:{v};" for k, v in NIVEL_RELLENO.items()]
    out += [f"--{k}-i:{v};" for k, v in NIVEL_TINTA.items()]
    out += [f"--pend-raya:{NIVEL_RAYA};"]
    out += [f"--{k.replace('_', '-')}:{v};" for k, v in ESTADO.items()]
    out += [f"--barra-{k}:{v};" for k, v in BARRA.items()]
    out += [f"--noche-{k.replace('_', '-')}:{v};" for k, v in NOCHE.items()]
    out += [f"--mapa-{k.replace('_', '-')}:{v};" for k, v in MAPA.items()]     # cuadritos de las ilustraciones
    out += [f"--f-{k}:{v};" for k, v in FUENTE.items()]
    for nombre, g in GRUPOS.items():
        pref = {"peso": "w-", "interlinea": "lh-"}.get(nombre, "")
        out += [f"--{pref}{k}:{v};" for k, v in g.items()]
    return "\n  ".join(out)
