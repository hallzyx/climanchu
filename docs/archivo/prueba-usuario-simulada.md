# Prueba de usabilidad simulada · Climanchu

Fecha: 7 dic 2026 · Escritorio 1366×768 (DPR 1) y móvil 390×844 · Chromium sin interfaz controlado con Playwright · Modo «Demostración» (GFS del reto, julio 2024).
Capturas en `docs/archivo/capturas-prueba/`.

> Nota de arranque: el comando `python3 -m streamlit run app/app.py` **falla** en este entorno con `ImportError: cannot import name 'contexto' from partially initialized module 'app'` (el paquete `app` choca con el script `app/app.py`, porque `-m` ya mete la raíz en `sys.path` y entonces no se antepone). Con el binario `streamlit run app/app.py` (el que indica el README) arranca bien. La prueba se hizo así. Si alguien del jurado lo lanza con `python -m`, lo primero que ve es una traza de error.

---

## 1. Resumen ejecutivo

- **Rosa (Defensa Civil) lo logró**, en unos **4 min 30 s y 9 clics** (Inicio → Ruta → 2 diálogos de detalle → Informe → descargar). La primera comunidad (Chavín de Huántar, ROJO) se ve en 10 s sin hacer nada. El PDF se descarga de verdad: 54 KB y 3 páginas. **Pero no se siente segura**: la cifra de frazadas sale de una regla que no se explica (1 por persona); «pendiente» quiere decir dos cosas distintas, y el aviso «no es el clima de hoy» choca con su tarea («esta noche hay helada»). Confianza final: 3/5.
- **Daniel (jurado) entendió el producto en unos 40 s**, gracias al titular «¿Dónde revisar primero?» y a las 3 tarjetas. **Entendió qué aporta la IA a los 2 min aprox.**, cuando bajó al mapa y usó el comparador 27 km → 3 km y la pestaña «Qué cambia». Encontró «Conectar un agente» en 5 s (está en el menú superior). Sin embargo, **la dirección MCP (`http://localhost:8610/mcp`) no responde como MCP** con el arranque documentado: GET devuelve el HTML de Streamlit y POST da 405. Total: unos 3 min y 8 clics. Veredicto: «útil y bien pensado, pero el mapa abruma y no pude verificar el agente».

---

## 2. Recorrido paso a paso

### Persona A: Rosa, 46 años, Defensa Civil (Áncash). Escritorio 1366×768, internet lento

| # | Acción | Clics acum. | Seg. | ¿Duda? | Confianza (1-5) | Lo que piensa Rosa (en voz alta) |
|---|---|---|---|---|---|---|
| 1 | Abre la URL y espera la carga | 0 | 15–40 (con internet lento; la página pesa unos 5 MB, contando el mapa) | Sí | 2 | «Sale "Calculando el pronóstico de 3 km con el modelo… ≈7 s". ¿Qué modelo? Bueno, espero.» |
| 2 | Lee la portada: «¿Dónde revisar primero?» y 3 tarjetas | 0 | 25 | Poco | 4 | «Chavín de Huántar en ROJO, "Helada prevista −0.1 °C a las 06:00". Ahí va el abrigo primero, por la helada. Eso lo entiendo.» |
| 3 | Lee la franja naranja «Datos de demostración · GFS real del reto, julio 2024 (no es el clima de hoy)» | 0 | 10 | **Sí, mucho** | 2 | «¿Cómo que no es el clima de hoy? Me piden lo de esta noche. ¿Qué es GFS? ¿Y el "reto"? ¿Le hago caso o no?» |
| 4 | Ve las etiquetas «Cerca del umbral: confirmar en campo» y «Empate técnico con la siguiente» | 0 | 10 | Sí | 3 | «¿Umbral? ¿Empate técnico? Suena a fútbol. Supongo que Recuay y Huaraz están igual.» |
| 5 | Clic en «Ver la ruta de ayuda completa» | 1 | 5 | No | 4 | «Esto es lo que busco: "¿En qué orden llevo el abrigo?".» |
| 6 | Lee el orden 1–6 y baja (unas 3 pantallas) hasta «Fin de la ruta · total de abrigo» | 1 (+4 ruedas) | 50 | Un poco | 4 | «Orden: Chavín, Recuay, Huaraz, Caraz, Carhuaz, Yungay. Al final, en letra chica: "faltan: 98 (al menos)". ¿Por qué "al menos"?» |
| 7 | Ve que Recuay dice «pendiente de verificación · falta: personas afectadas, personas damnificadas…» | 1 | 15 | **Sí** | 2 | «¿Pendiente? En la portada decía "0 pendientes" y aquí Recuay está pendiente. ¿Entonces está o no está?» |
| 8 | Clic en «Ver detalle de Recuay» (diálogo) | 2 | 30 | Sí | 2 | «"El pronóstico global lo clasificaría ROJO; Climanchu lo clasifica ámbar". ¿Cuál es el bueno? Si uno dice rojo, yo llevo abrigo igual.» Ve «Frazadaspendiente» todo pegado. |
| 9 | Cierra el diálogo y clic en «Ver detalle de Chavín de Huántar» | 4 | 25 | Sí | 3 | «Frazadas: 70. ¿Por qué 70? No dice cuántas personas son. "Camas: sin calcular".» |
| 10 | Cierra el diálogo y clic en «Siguiente: descargar el informe» (parece texto, no botón) | 6 | 15 | Sí | 3 | «Casi no lo veo, parece una nota. Le doy clic de suerte.» |
| 11 | En «¿Qué reporto?» ve «Frazadas que faltan: 98 (al menos)» y baja para encontrar el botón | 6 (+1 rueda) | 20 | Poco | 4 | «El botón azul no se ve al entrar, hay que bajar.» |
| 12 | Clic en «Descargar informe (PDF)» | 7 | 5 | No | 5 | «Se bajó al instante: climanchu_informe_20261207_1703.pdf.» |
| 13 | Abre el PDF (3 páginas) | 7 | 40 | Sí | 3 | «Dos franjas rojas: "DATOS DE DEMOSTRACIÓN (ficticios)". ¿Le doy esto a mi jefe? Va a decir que es de mentira. En la pág. 2 por fin veo "Personas 70 → Frazadas 70". Ah, es una frazada por persona. Pero abajo dice "la referencia admite hasta 3 frazadas por persona". Entonces, ¿70 o 210?» |
| 14 | (Opcional) Abre «Recursos» para entender la cifra | 8 | 30 | Sí | 3 | «Aquí está la tabla: 258 requeridas, 160 netas, 98 faltan. "Comprometido", "neto"… vale. La tabla se corta por la derecha.» |

**Total Rosa: unos 4 min 30 s, 8–9 clics y 6 ruedas de desplazamiento. Tarea completada.**

Respuestas de Rosa a la tarea:
1. Primero, **Chavín de Huántar**, porque se prevé helada (−0.1 °C a las 06:00). ✔
2. Después: Recuay → Huaraz → Caraz → Carhuaz → Yungay. ✔ (no entiende por qué Recuay va antes que Huaraz si hay «empate técnico»).
3. **Faltan 98 frazadas «al menos»**, porque Recuay no tiene datos. ✔ Pero **no sabe que el 258 incluye a Carhuaz y Yungay, que están en VERDE**. Duda: «¿también les llevo a las verdes?».
4. PDF descargado. ✔

Preguntas específicas:
- **¿Entiende colores y símbolos?** Sí. Rojo/ámbar/verde con «!!», «!» y «o» se entienden. Usaría «amarillo» en vez de «ámbar». La «o» del verde parece una letra, no un símbolo.
- **¿Qué significa para ella «pendiente»?** «Que falta hacer algo.» En la app hay **dos pendientes distintos**: el del nivel del clima («0 pendientes» = faltan horas de pronóstico) y el de la ficha («Recuay pendiente de verificación» = faltan personas/alojamiento). Se confunde.
- **¿Entiende de dónde sale la cifra de frazadas?** No desde la Ruta ni desde el diálogo. Solo lo deduce en el PDF o en Recursos (personas = frazadas), y la nota «hasta 3 por persona» la desorienta.
- **¿Se siente segura para decidir?** A medias (3/5). Le da seguridad el orden. Le quitan seguridad «no es el clima de hoy», «ficticios» y «el global dice ROJO».
- **Palabras que no entiende:** GFS, reto, modelo, umbral, empate técnico, exposición destacada, ventana (evaluada), celda/cubito, sensación térmica mínima (más o menos), comprometido/neto, EDAN (le suena), MCP, «hito 4», «Simulación didáctica: enfriar 8 °C», «afina el pronóstico».
- **Mapa 3D:** lo ve al bajar en Inicio y se desorienta. «Muchos cuadraditos, letras de videojuego, NORTE a la izquierda y SUR a la derecha… no reconozco dónde está Huaraz.» Le parece bonito pero no lo usa para decidir. La ficha de la derecha muestra **Huaraz** (#3) seleccionada por defecto, no Chavín (#1), y eso la confunde: «¿por qué me enseña Huaraz si la primera es Chavín?».

### Persona B: Daniel, 38 años, jurado técnico (3 minutos)

| # | Acción | Clics acum. | Seg. (acum.) | ¿Duda? | Confianza | Lo que piensa Daniel |
|---|---|---|---|---|---|---|
| 1 | Abre la app y lee la portada | 0 | 0–25 | No | 4 | «Prioriza comunidades por frío y viento, con datos de 3 km. Titular claro. La franja "Datos de demostración · GFS real del reto" es honesta.» |
| 2 | Ve las 3 tarjetas y el botón de la ruta | 0 | 25–40 | No | 4 | **A los 40 s ya puede explicarlo**: «Ordena 6 comunidades para revisar abrigo ante heladas, a partir de un pronóstico afinado a 3 km.» |
| 3 | Baja al mapa 3D | 0 (+1 rueda) | 40–70 | Sí | 3 | «Es vistoso, pero son 3 columnas con unos 30 controles. ¿Dónde está la IA?» |
| 4 | Clic en «27 KM» en «Comparar: pronóstico global → Climanchu» | 1 | 70–90 | Poco | 4 | «Los bloques planos de 27 km frente a los cubitos de 3 km: aquí se ve el downscaling. "Dentro de un mismo bloque global hay hasta 22.5 °C de diferencia": buen argumento.» Nota que las etiquetas (ESTE, Caraz) quedan tapadas por el panel. |
| 5 | Clic en la pestaña «QUÉ CAMBIA 5» | 2 | 90–115 | **Sí** | 3 | «La insignia dice 5, el texto dice "4 de 6 cambian de nivel y 4 de puesto" y el PDF dice "5 de 6". ¿Cuál es? Huaraz: global VERDE (mín. 4.4 °C) → 3 km ÁMBAR (mín. 6.3 °C). ¿Más cálido y más riesgo? Ah, es por el viento (20 → 28 km/h), pero el texto principal solo habla de la mínima.» |
| 6 | Clic en «En vivo» | 3 | 115–135 | Sí | 2 | «Aviso amarillo: Open-Meteo 429, cuota agotada. Lo maneja bien, pero el botón queda en "En vivo" mientras muestra datos de demostración. Y el detalle técnico está en inglés.» |
| 7 | Clic en «Conectar un agente» en el menú superior | 4 | 135–145 | No | 5 | «Lo encuentro enseguida. Pasos 1-2-3 claros, ejemplos de preguntas y las 5 herramientas de solo lectura. Muy bien explicado.» |
| 8 | Busca el botón de copiar de la URL | 4 | 145–155 | Sí | 3 | «"Usa el botón de copiar del recuadro"… no veo ningún botón (solo sale al pasar el ratón).» |
| 9 | Prueba la URL `http://localhost:8610/mcp` (curl/navegador) | 5 | 155–180 | **Sí** | 1 | «GET devuelve la página de Streamlit y POST da 405. El conector anunciado no responde. Además, Claude web no llega a "localhost".» |
| 10 | Mira «Cómo se lee» de pasada | 6 | 180+ | No | 4 | «Buen glosario de niveles y umbrales. Debería estar a un clic desde la portada.» |

**Total Daniel: unos 3 min y 6–8 clics.** Explica el producto a los 40 s, el valor de la IA a unos 1 min 30 s y el apartado de agentes a 2 min 30 s (lo encuentra y lo entiende, pero no puede verificar que funcione).

- **Le impresiona:** el titular orientado a la decisión, el comparador animado 27 km → 3 km, el «Qué cambia con el modelo», los avisos de honestidad (SENAMHI/EDAN, umbrales «no oficiales», márgenes ±0,8 °C) y el PDF completo.
- **Le hace dudar:** las cifras incoherentes (5 frente a 4 frente a 5), Huaraz «más cálido pero más riesgo», un mapa demasiado denso, el MCP que no responde, «hito 4» (jerga interna del equipo) en la interfaz y que «En vivo» no funcione durante la demo.
- **¿La usaría?** «Para una oficina de Defensa Civil, sí, como apoyo. Para la demo, quitaría ruido del mapa.»

### Móvil 390×844 (recorrido de Rosa abreviado)

| Paso | Resultado |
|---|---|
| Inicio | Correcto, sin scroll horizontal (scrollWidth = 390). Las 3 tarjetas se apilan bien. **El mapa 3D no se ve**: el iframe mide 716 px de alto, pero su contenido mide 2609 px. Solo se ve la lista de prioridad, y el visor 3D queda escondido en un scroll interno del iframe (captura 11). |
| Menú → Ruta | El botón «Menú» abre la barra lateral, pero **la barra no se cierra al elegir una página**: tapa la Ruta y hay que cerrarla a mano (captura 12). La Ruta mide unos 3560 px de alto. La insignia «VERDE · sin exposición destacada» de Yungay toca el borde de la tarjeta. |
| Informe | Correcto. Botón a ancho completo. El PDF se descarga (54 KB). |

---

## 3. Hallazgos priorizados

### CRÍTICO

**C1. La dirección del conector MCP no responde (en el arranque documentado).**
- Evidencia: captura `08-agente-localhost.png`. `GET http://localhost:8610/mcp` devuelve HTML de Streamlit (200) y `POST` con `initialize` JSON-RPC devuelve `405 Method Not Allowed`. `/oauth/apps` también devuelve la página de Streamlit.
- Por qué importa: el jurado puntúa la integración con agentes. Si la prueba en vivo, falla, y la página afirma que funciona.
- Corrección: si el MCP solo existe en otro despliegue (Docker o servidor aparte), la página «Conectar un agente» debe comprobar `/mcp` al cargarse y, si no responde, mostrar: «El conector no está activo en esta instalación. Para activarlo: `<comando exacto>`». Y añadir al README una línea con el comando que levanta app + MCP juntos.

**C2. «No es el clima de hoy» contradice la tarea real, y «En vivo» falla durante la demo.**
- Evidencia: `01-inicio-escritorio.png` (franja naranja) y `10-en-vivo-fallo-429.png` (Open-Meteo 429, cuota diaria agotada). Tras el fallo, el conmutador sigue marcado en «En vivo» aunque muestra datos de demostración.
- Por qué importa: Rosa duda de si puede usar la herramienta esta noche, y el jurado ve un error en inglés en la pantalla principal.
- Corrección: (a) tras un fallo, devolver el conmutador a «Demostración». (b) Reescribir el aviso: «No se pudo traer el pronóstico de hoy (servicio saturado). Te mostramos un ejemplo real de julio 2024.», y pasar «Detalle técnico» a un desplegable. (c) Para la demo, cachear una respuesta en vivo del día para no depender de la cuota.

### ALTO

**A1. No se explica de dónde sale la cifra de frazadas, y hay una nota contradictoria.**
- Evidencia: `04-ruta-total-frazadas.png` y `06-pdf-pagina2.png`. En la Ruta y en el diálogo solo aparece «70 frazadas». El PDF dice «Personas 70 → Frazadas 70» y luego «la referencia admite hasta 3 frazadas por persona».
- Por qué importa: es la cifra que Rosa entrega a su jefe. Si no puede justificarla, no la usa.
- Corrección: en la tarjeta de la Ruta y en el diálogo, cambiar «70 frazadas» por «70 frazadas (70 personas × 1)». Cambiar la nota del PDF a «Se calcula 1 frazada por persona; en zona fría la referencia permite hasta 3: ajústalo en Recursos → Inventario».

**A2. «Pendiente» tiene dos significados.**
- Evidencia: la portada dice «0 pendientes» (nivel meteorológico) y la Ruta y Recursos dicen «Recuay: pendiente de verificación» (falta la ficha). Captura `05-dialogo-recuay-pendiente.png`.
- Corrección: dejar «pendiente» solo para el nivel meteorológico y renombrar el de la ficha como «Faltan datos de la comunidad (personas, alojamiento)». En la portada, escribir «0 sin datos de pronóstico».

**A3. El mapa 3D abruma y la ficha arranca en la comunidad equivocada.**
- Evidencia: `02-mapa3d-inicio.png`. Hay 3 columnas, unos 30 controles, fuente pixelada de 9–10 px, NORTE a la izquierda y SUR a la derecha, etiquetas tapadas por el panel «Comparar» (`09-…png`), y la ficha muestra **Huaraz (#3)** en vez de Chavín (#1).
- Por qué importa: es lo más llamativo para el jurado, pero confunde al usuario objetivo.
- Corrección: (a) seleccionar por defecto la comunidad #1. (b) Plegar por defecto «Simulación didáctica», «Humedad» y «Sensación térmica» en un desplegable «Más capas». (c) Subir la fuente mínima del panel lateral a 12 px. (d) Mover el panel «Comparar» a la barra inferior para que no tape etiquetas.

**A4. Cifras incoherentes de «qué cambia con el modelo».**
- Evidencia: `09-mapa-que-cambia-5-vs-4.png`. La insignia dice «QUÉ CAMBIA 5», el texto dice «4 de 6 cambian de nivel y 4 de puesto» y el PDF dice «5 de 6 cambian de nivel o de puesto».
- Corrección: usar la misma frase en todas partes: «5 de 6 comunidades cambian de nivel o de puesto (4 de nivel, 4 de puesto)».

**A5. La explicación «global VERDE (mín. 4.4 °C) → 3 km ÁMBAR (mín. 6.3 °C)» parece absurda.**
- Evidencia: el PDF (sección 2) y la pestaña «Qué cambia». El cambio se debe al viento (20 → 28 km/h), pero la frase solo menciona la mínima.
- Por qué importa: un jurado técnico lo interpreta como un error del modelo.
- Corrección: incluir en la frase la variable que decide el nivel, por ejemplo «…lo clasifica ámbar **por viento** (28 km/h ≥ 25)».

### MEDIO

**M1. El arranque con `python3 -m streamlit` rompe con ImportError por importación circular.** La pantalla muestra una traza roja. Corrección: dentro de `app/app.py`, insertar siempre la raíz en `sys.path[0]` (quitarla primero si ya está), o renombrar el script de entrada (por ejemplo `app/main.py`).

**M2. El encabezado no es coherente entre páginas.** En Inicio es ancho, con el conmutador Demostración/En vivo a la derecha. En las demás páginas el contenido es más estrecho y el conmutador baja debajo de las insignias, a la izquierda (`03-ruta-encabezado-movido.png`). Corrección: usar el mismo ancho máximo y la misma fila del encabezado en todas las páginas.

**M3. El total de frazadas está escondido al final de la Ruta y en letra pequeña**, después de unas 3 pantallas de scroll (`04-…png`). Corrección: repetir «Faltan 98 frazadas (al menos)» en una tarjeta grande arriba de la Ruta, junto a la ventana.

**M4. «Siguiente: descargar el informe» no parece un botón** (es texto con un icono). Corrección: darle el mismo estilo de botón primario que «Ver la ruta de ayuda completa».

**M5. El botón «Descargar informe (PDF)» queda bajo el pliegue a 1366×768.** Corrección: moverlo debajo del titular «¿Qué reporto?», antes de las tarjetas de resumen.

**M6. Móvil: el mapa 3D no se ve** (scroll interno del iframe de 716 px con contenido de 2609 px; `11-movil-mapa-oculto.png`), y **la barra lateral no se cierra al navegar** (`12-…png`). Corrección: en pantallas de menos de 640 px, poner el visor 3D primero dentro del iframe y la lista después, o ajustar la altura del iframe a su contenido. Cerrar la barra lateral tras elegir una página.

**M7. Peso de la página: unos 3 MB de recursos y unos 2 MB del mapa (srcdoc).** Con internet lento de municipio, eso son más de 30 s. Corrección: cargar el mapa 3D solo al pulsar «Ver mapa 3D» (carga diferida).

### BAJO

- **B1. Errores de texto:** «Frazadaspendiente de verificación» (falta un espacio; `05-…png`). Se mezclan separadores decimales «±0.8» y «±0,8», y redondeos «±5» y «±5,4». «mié 17 jul · 07:00 (noche)» en Yungay: las 07:00 no es de noche.
- **B2. Jerga interna:** «llega en el hito 4» en el panel del mapa, que es una referencia a la planificación del equipo. Corrección: eliminar la frase.
- **B3. Términos poco claros para Rosa:** «empate técnico», «exposición destacada», «ventana evaluada», «comprometido/neto». Corrección: añadir un tooltip de una línea, por ejemplo «Empate técnico: el riesgo es casi igual al de la siguiente comunidad».
- **B4. «Usa el botón de copiar del recuadro»:** el botón solo aparece al pasar el ratón. Corrección: «Pasa el ratón por el recuadro y pulsa el icono de copiar», o un `st.button` visible.
- **B5. La URL `localhost` en «Conectar un agente»:** Claude web no puede llegar a ella. Corrección: añadir «Para Claude web necesitas una dirección pública (https://…)».
- **B6. Recursos:** la tabla «Faltantes frente al inventario» se corta por la derecha a 1366 px («Sin cantidad por person…», `07-…png`). Corrección: reducir el ancho de la columna «Observación» o permitir el ajuste de línea.
- **B7.** El total de 258 frazadas incluye comunidades en VERDE (Carhuaz y Yungay). Corrección: aclararlo, por ejemplo «258 para las 6 comunidades (de ellas, 180 para las que están en rojo o ámbar)».

---

## 4. Lo que SÍ funciona bien

- **La portada responde la pregunta en 10 s**: titular «¿Dónde revisar primero?», tres tarjetas ordenadas y botón claro a la Ruta.
- Los títulos son preguntas de la usuaria («¿En qué orden llevo el abrigo?», «¿Alcanza el abrigo?», «¿Qué reporto?»), lo que da una navegación con sentido.
- Los niveles combinan **color + símbolo + texto** (accesible sin depender solo del color).
- Hay honestidad en todas partes: demo frente a real, umbrales «no oficiales», margen de error, «no sustituye a SENAMHI/EDAN», «mínimo conocido».
- El **PDF** se descarga al instante (54 KB, 3 páginas), con tablas legibles, avisos y la comparación 27 km frente a 3 km. También funciona en móvil.
- El comparador **27 km → 3 km** del mapa es la mejor demostración visual del valor de la IA.
- La página de agentes está muy bien redactada: pasos numerados, preguntas de ejemplo y herramientas de solo lectura.
- El fallo de «En vivo» se maneja sin romper la app (vuelve a los datos de demostración).
- En móvil no hay scroll horizontal y el informe funciona.

## 5. Limitaciones

- Es una **simulación hecha por un modelo de IA** que interpreta a dos personas; no sustituye a usuarios reales. Los tiempos son estimaciones y no mediciones de comportamiento humano.
- No detecta: estrés real, cansancio o lectura en diagonal; dificultades de lectura o de vista; familiaridad real con el vocabulario de INDECI/EDAN; reacciones emocionales ante «ficticios»; lo que haría un jefe con el PDF.
- La red era local y rápida. El «internet lento» se infirió del peso de la página, no se simuló con limitación de red.
- La interacción con el mapa 3D (arrastrar, girar, zoom) se probó de forma limitada: se usaron botones, no gestos táctiles reales. No se probó con lector de pantalla ni teclado.
- El MCP se probó con peticiones HTTP manuales, no con un cliente Claude real ni con el flujo OAuth.
- «En vivo» no se pudo evaluar con datos reales porque la cuota de Open-Meteo estaba agotada.
- Solo se probaron Chromium, una resolución de escritorio y una móvil.
