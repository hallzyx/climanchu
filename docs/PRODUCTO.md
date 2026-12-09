# Producto

Para quién es Climanchu, qué responde cada página y con qué reglas decide el orden de revisión.
Volver al [README](../README.md) · [Índice](INDICE.md). Reporte completo para el jurado: [`REPORTE_PRODUCTO.md`](../REPORTE_PRODUCTO.md).

## Usuario y problema

| | |
|---|---|
| **Usuario** | Responsable de gestión del riesgo de desastres o de asistencia humanitaria de una municipalidad del Callejón de Huaylas (Áncash) |
| **Situación** | Tras lluvias o inundaciones, varias comunidades tienen familias en viviendas dañadas o refugios, expuestas a heladas y viento |
| **Decisión** | A qué comunidad llevar abrigo primero, en qué orden y cuántas frazadas faltan |
| **Por qué no basta el pronóstico global** | Un bloque de 27 km da un solo valor para valles y punas. En la demo, dentro de un mismo bloque hay hasta 22,5 °C de diferencia entre celdas de 3 km (texto del mapa en la captura de Inicio) |
| **Quién decide** | La autoridad, con la inspección en campo y la evaluación EDAN. Climanchu sugiere un orden de **revisión** |

Validación con usuarios: **no hubo entrevistas con usuarios reales**. Hubo una prueba de usabilidad simulada, archivada en
[`docs/archivo/prueba-usuario-simulada.md`](archivo/prueba-usuario-simulada.md).

## Recorrido por las páginas

Menú superior: Inicio · Ruta de ayuda · Recursos · Informe · Cómo se lee · Conectar un agente. Hay dos páginas ocultas:
`/ppt` (presentación del video) y `/diseno` (sistema de diseño). Navegación definida en `app/app.py`.

### 1. Inicio: «¿Dónde revisar primero?»

![Inicio: título «¿Dónde revisar primero?», resumen por niveles y mapa 3D de cubitos con las comunidades etiquetadas](img/inicio-donde-revisar-primero.png)

- Resumen de la ventana evaluada (por defecto, 24 horas desde la primera hora del pronóstico) y conteo por nivel.
- **Mapa 3D** (Three.js): 2 450 cubitos de 3 km; altura = relieve; color = capa elegida (Temperatura, Viento, Sensación, Humedad).
- **Comparador**: *Global 27 km* muestra 40 bloques planos; *Climanchu 3 km* muestra los cubitos. Es la forma más directa de ver qué
  aporta la IA.
- Control de hora (48 h en hora de Lima), filtro de noche que sigue al sol, balizas de comunidades con color, símbolo y texto.

| Global 27 km | Climanchu 3 km |
|---|---|
| ![Mapa 3D con 40 bloques planos del pronóstico global de 27 km](img/mapa-global-27km.png) | ![Mapa 3D con los cubitos de 3 km de Climanchu y el relieve](img/mapa-climanchu-3km.png) |

### 2. Ruta de ayuda: «¿En qué orden llevo el abrigo?»

![Ruta de ayuda con el total «Faltan 98 frazadas (al menos)» y el tramo evaluado](img/ruta-de-ayuda.png)

- Lista de la primera a la última comunidad. La línea indica **solo el orden de visita**: no hay datos de vías, distancias ni tiempos.
- Total de abrigo: «Faltan 98 frazadas (al menos)» con los datos de demostración (258 requeridas como mínimo, 160 netas en almacén).
  Comprobado en `tests/test_recursos_ui.py` y `tests/test_paginas.py`.
- Cada comunidad abre un **detalle** con «Por qué en este puesto» (texto generado en `app/ruta.py`, `razon_puesto`), el motivo con
  cifras y horas, el margen de error y «Qué cambia con el modelo de 3 km».

![Detalle de Recuay: ámbar, «Por qué en este puesto», motivo, margen de error y comparación con el pronóstico global](img/ruta-por-que-este-orden.png)

Ejemplos de «Por qué en este puesto» (plantillas de `razon_puesto`):

- «Es la primera porque es ROJO: …»
- «Va después de Chavín de Huántar porque su nivel es menor (ámbar frente a rojo).»
- «Empate técnico con …: la diferencia es menor que el error del modelo, así que el orden entre ambas no es concluyente.»
- «Mismo nivel que … (ámbar), pero con menos frío y viento a la vez.»

### 3. Recursos: «¿Alcanza el abrigo?»

![Recursos: aviso de datos de demostración ficticios y pestañas ¿Cuánto falta?, Fichas e Inventario](img/recursos-frazadas.png)

- **De dónde salen los datos.** Personas e inventario son **de ejemplo** (`datos_demo()`, `inventario_demo()` en
  `climanchu/domain/recursos.py`). En la realidad los registran el evaluador EDAN y el almacén. La IA **no** calcula estas cifras.
- Pestañas: *¿Cuánto falta?*, *Fichas* (por comunidad) e *Inventario* (disponible y comprometido). Todo es editable en la sesión.
- **Fórmula de frazadas** (`requerimiento_comunidad` y `calcular_faltantes`):

  ```text
  personas   = afectadas + damnificadas
  requeridas = redondeo hacia arriba(personas × frazadas por persona)      # referencia: 1 por persona
  netas      = max(0, disponible − comprometido)
  faltan     = max(0, requeridas − netas)
  ```

- **Zona fría**: casilla que marca el evaluador (no se deduce del pronóstico). Muestra que la referencia admite **hasta 3** frazadas por
  persona; el tope **no se aplica solo**.
- **«Al menos»**: si una comunidad no tiene datos (en la demo, Recuay a propósito), no se cuenta como cero; el total es un **mínimo
  conocido** y se lista la comunidad pendiente.
- Camas, colchones y carpas no tienen referencia cargada: quedan «sin calcular» hasta que el evaluador indique la cantidad por persona.

Ejemplo de la demo (fichas ficticias):

| Comunidad | Afectadas + damnificadas | Frazadas requeridas |
|---|---:|---:|
| Huaraz | 60 + 0 | 60 |
| Caraz | 40 + 10 | 50 |
| Carhuaz | 28 + 0 | 28 |
| Yungay | 35 + 15 | 50 |
| Chavín de Huántar | 50 + 20 | 70 |
| Recuay | sin dato | pendiente |
| **Total** | | **258 (al menos)** · netas 180 − 20 = 160 · **faltan 98** |

### 4. Informe: «¿Qué reporto?»

![Página Informe «¿Qué reporto?» con el botón «Descargar informe (PDF)», «98 (al menos)» frazadas que faltan y las primeras comunidades a revisar](img/informe-pdf.png)

PDF A4 horizontal (`climanchu/report.py`): rótulos de demostración y de simulación, fecha y ventana, prioridad de revisión, qué cambia
con el modelo de 3 km, requerimiento preliminar, faltantes y limitaciones. Usa las **mismas funciones** que la pantalla
(`tests/test_informe_ui.py`). Fuente DejaVu Sans incluida, para que tildes y «ñ» se vean igual en cualquier equipo.

### 5. Cómo se lee

Explica en lenguaje llano los niveles, el margen de error, qué es el modelo y qué no hace (`app/paginas/ayuda.py`).

### 6. Conectar un agente

![Página «Conectar un agente» capturada en un equipo local: muestra la dirección del conector (aquí localhost) y el aviso de que esa dirección solo sirve en el propio equipo](img/conectar-agente.png)

La captura se tomó en local. Con `CLIMANCHU_PUBLIC_URL` configurada, la página muestra `<CLIMANCHU_PUBLIC_URL>/mcp` (en producción, `https://climanchu-mcp.arroz.dev/mcp`; esta pantalla no se volvió a capturar en producción).

Muestra la URL del conector MCP (de `CLIMANCHU_PUBLIC_URL` si está configurada; si no, de la propia petición), el comando para
Claude Code, las 5 herramientas y preguntas de ejemplo. La página **no** llama al servidor MCP. Detalle en [AGENTES.md](AGENTES.md).

### En el móvil

![Página Inicio vista en un teléfono de 390 px de ancho, con el título y el resumen por niveles](img/inicio-movil.png)

## Reglas de dominio

Fuente: `climanchu/domain/exposure.py`. Pruebas: `tests/test_exposure.py`, `tests/test_priorizacion.py`.

### Niveles

| Nivel | Símbolo | Condición en alguna hora de la ventana | Qué significa |
|---|---|---|---|
| **Rojo** | `!!` | Helada: T ≤ 0 °C, **o** sensación térmica ≤ −5 °C con viento ≥ 25 km/h | Revisar primero |
| **Ámbar** | `!` | Frío: T ≤ 4 °C, **o** viento ≥ 25 km/h | Vigilar |
| **Verde** | `o` | Ninguna de las anteriores | Sin exposición destacada (**no** «sin riesgo») |
| **Pendiente** | `?` | Menos de 6 horas con datos válidos | Falta información: verificar. **Nunca** «sin riesgo» |

- Sensación térmica: fórmula de Environment Canada / NWS, solo si T ≤ 10 °C y viento > 4,8 km/h.
- Se toma la **peor hora** de la ventana (24 o 48 h). «Noche» = 18:00–08:59 hora de Lima.
- Los umbrales son **criterios del equipo, no una norma oficial**.
- En la app, «pendiente» aparece también en **Recursos** cuando faltan datos de la ficha (personas, alojamiento). Son dos casos
  distintos: falta de pronóstico o falta de ficha. En ambos, el dato faltante nunca es cero.

### Margen de error, «cerca del umbral» y «empate técnico»

- Margen: ±0,8 °C y ±5,4 km/h (ver [MODELO.md](MODELO.md#margen-de-error-usado-en-la-app)).
- **Cerca del umbral**: el nivel cambia entre el peor caso (T − 0,8; viento + 5,4) y el mejor caso. Mensaje: «confirmar en campo».
- **Índice de exposición** (solo para ordenar, no es una escala oficial), en la peor hora:
  `max(0, (4 − sensación) / 10) + 0,5 × max(0, (viento − 15) / 40)`.
- **Empate técnico**: dos comunidades seguidas del mismo nivel cuyos índices difieren menos que el error del modelo expresado en el índice
  (0,8 / 10 + 0,5 × 5,4 / 40 = 0,1475).

### Orden de prioridad

```mermaid
flowchart TD
    A["Series de T y viento por comunidad en la ventana"] --> B{"¿6 horas o más con datos?"}
    B -- "No" --> P["PENDIENTE: verificar"]
    B -- "Sí" --> C{"¿Helada o sensación crítica con viento fuerte?"}
    C -- "Sí" --> R["ROJO"]
    C -- "No" --> D{"¿T de 4 °C o menos, o viento de 25 km/h o más?"}
    D -- "Sí" --> AM["ÁMBAR"]
    D -- "No" --> V["VERDE"]
    R --> O["Ordenar: rojo, luego ámbar y pendiente, luego verde"]
    AM --> O
    P --> O
    V --> O
    O --> E["Dentro del mismo grupo: mayor índice de exposición primero, luego por nombre"]
    E --> F["Marcar empate técnico si la diferencia es menor que el margen"]
```

Ninguna comunidad queda fuera de la lista. «Pendiente» se revisa **antes** que «verde».

### Ejemplo real de la demo (ventana de 24 h desde el 17 jul. 2024, 07:00 de Lima)

Respuesta de la herramienta MCP `prioridad_de_revision` (servidor desplegado, 9 dic. 2026):

| Puesto | Comunidad | Nivel 3 km | Nivel global 27 km | Motivo resumido |
|---:|---|---|---|---|
| 1 | Chavín de Huántar | rojo | rojo | Helada de −0,1 °C a las 06:00 (noche); cerca del umbral |
| 2 | Recuay | ámbar | rojo | Viento de hasta 28 km/h; empate técnico con la siguiente |
| 3 | Huaraz | ámbar | verde | Viento de hasta 28 km/h; empate técnico con la siguiente |
| 4 | Caraz | ámbar | ámbar | Viento de hasta 27 km/h |
| 5 | Carhuaz | verde | ámbar | Mínima 6,7 °C, viento máximo 18 km/h |
| 6 | Yungay | verde | ámbar | Mínima 8,3 °C, viento máximo 13 km/h |

En esta ventana, **4 de 6 comunidades cambian de nivel** frente al pronóstico global. Es un ejemplo con datos de demostración, no una
medición del impacto humanitario.

## Avisos que siempre se muestran

Requerimiento preliminar y editable · el evaluador (EDAN) decide · cifras de referencia (INDECI, Anexo N.º 06) por confirmar · datos de
demostración ficticios · solo cifras agregadas, sin datos personales · Climanchu no reparte bienes · ante una urgencia vital se sigue el
protocolo oficial.
