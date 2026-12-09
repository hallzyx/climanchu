# Preguntas frecuentes

Dudas habituales de un evaluador, con respuesta corta y dónde comprobarla. Volver al [README](../README.md) · [Índice](INDICE.md).

## ¿La IA decide el orden de las comunidades?

**No.** La IA solo afina el pronóstico de 27 km a 3 km. El orden lo deciden reglas fijas y explicables en
`climanchu/domain/exposure.py` (helada ≤ 0 °C, frío ≤ 4 °C, viento ≥ 25 km/h, sensación ≤ −5 °C con viento fuerte). Ver
[PRODUCTO.md](PRODUCTO.md#reglas-de-dominio).

## ¿Los datos de personas e inventario son reales?

**No.** Son de ejemplo y ficticios (`datos_demo()` e `inventario_demo()` en `climanchu/domain/recursos.py`). Están rotulados en
pantalla y en el PDF. Recuay queda sin datos a propósito, para mostrar cómo se trata lo pendiente.

## ¿El pronóstico es en vivo?

La demo usa un pronóstico **guardado**: el GFS real del reto, del 17 al 19 de julio de 2024. Existe un modo *En vivo* (Open-Meteo), pero
**no está validado** con datos reales: falta confirmar que las variables coinciden con las del entrenamiento.

## ¿Qué tan bueno es el modelo?

0,4807 en validación interna con la métrica oficial (0 = climatología, 1 = perfecto). El mejor envío público del equipo, un ensamblado
de 12 modelos que la app no usa, obtuvo 0,51466 en el tablero público (≈30 % del test). Ver [MODELO.md](MODELO.md#resultados).

## ¿Por qué la app no usa el ensamblado, si puntúa más?

Por reproducibilidad: el cuaderno del repositorio regenera exp08, el modelo que carga la app. El ensamblado usa piezas de otros
integrantes que no se reproducen en un solo cuaderno.

## ¿Predice lluvias o huaicos?

**No.** Solo temperatura, humedad y viento; la priorización usa frío y viento.

## ¿Reemplaza a SENAMHI, a INDECI o a la evaluación EDAN?

**No.** Es una ayuda para preparar la revisión. Las necesidades reales las determina el evaluador EDAN y la decisión es de la autoridad.
Climanchu no reparte bienes.

## ¿Qué significa «pendiente»?

Que falta información y hay que verificarla. **Nunca** significa «sin riesgo» y nunca se cuenta como cero. «Pendiente» se revisa antes
que «verde».

## ¿Por qué dice «faltan 98 frazadas (al menos)»?

Porque una comunidad (Recuay) no tiene datos de personas; su necesidad no se cuenta como cero. 258 es el mínimo conocido; con 160
frazadas netas en almacén faltan al menos 98.

## ¿Puedo probar el servidor MCP sin la contraseña del dueño?

Sí, en local: `python3 -m climanchu.agent stdio` (sin red ni autenticación), o desplegando una copia propia con tu propia contraseña o
clave de API. Ver [AGENTES.md](AGENTES.md).

## ¿Qué falta?

- Validar umbrales y cantidades de referencia con especialistas (SENAMHI, INDECI) y entrevistar a responsables municipales.
- Probar el modo En vivo con la API real y confirmar las variables del GFS.
- Ejecutar el cuaderno completo en GPU y guardar sus salidas.
- Confirmar las fuentes humanitarias de contexto (ENFEN, COER, COEN, INDECI Anexo N.º 06).
- Declarar una licencia.
- Publicar el video. [pendiente: enlace al video]
