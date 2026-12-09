# Guion del video (máx. 5 min) · Climanchu

Objetivo: que el jurado entienda en 5 minutos **qué problema resuelve, qué hace la IA, cómo se usa y qué límites tiene**.
Ritmo: ~140 palabras por minuto. El guion de abajo son ~680 palabras para dejar aire (no leas de corrido: habla con tus palabras).

## Antes de grabar (15 min)
1. Abre la app desplegada en modo **Demostración** y recorre todas las páginas una vez, para que el modelo y el pronóstico estén en caché (la primera carga es lenta; en pantalla no debe verse esa espera).
2. **No uses «En vivo»**: el servicio de Open-Meteo tiene cuota diaria y puede fallar delante del jurado.
3. Para la escena de agentes: prueba ANTES la conexión real del conector (`https://<tu-dominio>/mcp`) con Claude. Si funciona, grábala; si no, muestra solo la página «Conectar un agente» y di que es opcional. No muestres una conexión que no hayas probado.
4. Pantalla a 1920×1080, zoom del navegador 100–110 %, sin pestañas ni notificaciones, tema oscuro de la app. Micrófono cerca; graba un minuto de prueba y escúchalo.
5. Herramienta: OBS Studio, o la Barra de juegos de Windows (Win + G), o Loom. Exporta en MP4 1080p y súbelo como **no listado** (YouTube) o con enlace público de Drive; verifica el enlace en una ventana de incógnito.

## Guion con tiempos

**0:00 – 0:30 · El problema** (pantalla: Inicio, sin mover el ratón)
«En la Cordillera Blanca, en Áncash, las heladas y el frío golpean comunidades enteras. Quien decide a dónde llevar abrigo tiene una pregunta urgente: ¿a quién voy primero? El pronóstico global, el GFS, mira el mundo en cuadrículas de 27 kilómetros. Dentro de uno solo de esos bloques puede haber hasta 22 grados de diferencia entre valles y punas. Para decidir, ese detalle no alcanza.»

**0:30 – 1:15 · La IA** (pantalla: mapa 3D → botón «Comparar», 27 km → 3 km)
«Climanchu usa un modelo de IA que toma ese pronóstico de 27 kilómetros y lo afina a 3 kilómetros. Es una red convolucional que corrige el GFS usando la topografía. Tiene 2,5 millones de parámetros, y corre en una CPU normal: unos 6 segundos para 48 horas. Aquí se ve la diferencia: a la izquierda los bloques planos del pronóstico global; a la derecha los cubitos de 3 kilómetros. En el reto, el modelo midió 0,48 en validación y el ensamblado llegó a 0,515 en el tablero público, que cuenta con aproximadamente el 30 % de los datos de prueba.»

**1:15 – 2:00 · Dónde revisar primero** (pantalla: Inicio, tarjetas)
«La app responde una sola pregunta por pantalla. Esta: ¿dónde revisar primero? Chavín de Huántar sale en rojo, por una helada prevista de menos 0,1 grados a las seis de la mañana. Los niveles siempre llevan color, símbolo y texto, para que se entiendan también sin ver los colores. Y si falta información, la comunidad queda como "pendiente", nunca como "sin riesgo".»

**2:00 – 2:50 · La ruta de ayuda** (pantalla: Ruta de ayuda → abrir el detalle de una comunidad)
«Aquí está el orden sugerido para llevar el abrigo. Esta línea solo indica orden de visita: no tenemos datos de vías, así que no inventamos distancias ni tiempos. Al abrir una comunidad vemos por qué: por ejemplo, el pronóstico global la dejaría en verde, pero con el detalle de 3 kilómetros pasa a ámbar por el viento: 28 kilómetros por hora, por encima del umbral de 25. Esa es la diferencia que aporta el modelo.»

**2:50 – 3:30 · Recursos** (pantalla: Recursos → «¿Cuánto falta?»)
«Con el inventario, Climanchu calcula cuánto abrigo hace falta: una frazada por persona, con la referencia de INDECI como tope en zona fría. En esta demo faltan al menos 98 frazadas. Dice "al menos" porque una comunidad no tiene datos todavía, y un dato que falta nunca se convierte en cero. Todo es preliminar y editable: las necesidades reales las determina el evaluador de EDAN. Climanchu documenta la necesidad y el faltante; no reparte bienes.»

**3:30 – 4:00 · Informe** (pantalla: Informe → Descargar PDF → abrir el PDF)
«Con un clic se descarga un informe en PDF, con las comunidades en orden, los motivos, el faltante de abrigo y los avisos. Es lo que la funcionaria le entrega a su jefe.»

**4:00 – 4:30 · Para agentes de IA** (pantalla: Conectar un agente; si lo probaste, la conversación con Claude)
«Y para quien trabaje con asistentes de IA, Climanchu expone un servidor MCP de solo lectura. Con la dirección de esta página, un agente como Claude puede preguntar: "¿a qué comunidad reviso primero esta noche?", y recibe la misma respuesta que ve la persona en pantalla. La conexión pide iniciar sesión con la contraseña del dueño.»

**4:30 – 5:00 · Límites y cierre** (pantalla: Cómo se lee, y luego el repositorio de GitHub)
«Somos honestos con los límites. Esta demostración usa datos reales del reto, de julio de 2024, no el clima de hoy. Los umbrales no son oficiales y las cantidades de referencia están pendientes de confirmar con la norma vigente: Climanchu apoya la decisión, no sustituye al SENAMHI ni al evaluador. El código, los pesos y el cuaderno están en GitHub. Gracias.»

## Si te sobra o te falta tiempo
- **Sobra tiempo:** muestra la página «Cómo se lee» (leyenda de niveles y umbrales) o el cambio de nivel con y sin modelo en el mapa.
- **Falta tiempo:** quita la escena del informe (3:30–4:00) y resume en una frase que existe un PDF descargable.
- **No digas** cifras que no puedas respaldar. Usa solo las de este guion (0,48 en validación, 0,515 en el tablero público, ~6 s para 48 h, 98 frazadas en la demo).
