# Climanchu · Reporte de producto

**Hackathon IA PUCP 2026** · Inteligencia meteorológica localizada para la planificación de ayuda humanitaria
(Cordillera Blanca y Callejón de Huaylas, Áncash).

> Climanchu convierte el pronóstico global GFS (~27 km) en mapas de ~3 km de temperatura, humedad y viento, y los usa
> para ayudar al responsable municipal de gestión del riesgo a decidir **dónde revisar primero** la protección contra el
> frío y el viento de las comunidades afectadas por una emergencia, y **con qué recursos de abrigo** cuenta.

Este reporte responde las seis preguntas del jurado. Distingue siempre lo **medido** de lo **supuesto** y lo **no verificado**.

---

## 1. Arquitectura del modelo y métricas

**Tarea.** Entra el GFS (`17×13` celdas de ~27 km, 4 variables: humedad relativa, temperatura, viento U y V) más el relieve
(`70×35` celdas de 3 km). Sale el mapa de alta resolución `70×35×4` que el modelo físico regional WRF produciría.

**Modelo que usa el producto: `DirectGFSConvNeXtUNet` (Exp 08).** 2.56 M de parámetros, 5 semillas promediadas (~10 MB cada una).

- **Residual directo sobre el GFS:** la red no predice el clima desde cero; predice la **corrección** que hay que sumar al GFS
  interpolado a 3 km (más un sesgo medio por píxel estimado con los datos de entrenamiento). Según las validaciones del
  equipo en la temporada seca, esto reduce el sesgo de la temporada húmeda del entrenamiento (febrero–junio) frente a anclar la
  salida a la climatología.
- **Contexto físico:** relieve y sus derivadas (pendiente, orientación, índices de posición topográfica), 9 pasos de tiempo
  (de −6 h a +6 h), proyección orográfica del viento y estadísticas del último día.
- **Ciclo de WRF:** WRF se reinicia cada día a las 00 UTC; el modelo recibe la hora del día y un indicador de las 00 UTC, y para esa
  hora no mezcla datos del día anterior.
- **Entrenamiento:** pérdida directa sobre la métrica oficial (RMSE normalizado por variable), EMA de pesos, validación del 16 al
  30 de junio para fijar las épocas y luego 5 semillas con el 100 % de `train.npz`.

**Métrica oficial:** `1 − promedio(RMSE_variable / RMSE_climatología)`; 0 = climatología, 1 = perfecto.

| Resultado (validación del 16–30 jun, horas evaluadas del test) | Puntaje | RMSE RH (%) | RMSE T (K) | RMSE U (m/s) | RMSE V (m/s) |
|---|---:|---:|---:|---:|---:|
| Climatología (referencia oficial) | 0 | 25.36 | 2.065 | 2.678 | 2.088 |
| **Exp 08 (el modelo del producto)** | **0.4807** | 9.14 | 0.842 | 1.601 | 1.485 |
| Ensamble del equipo en Kaggle | 0.5059 | 8.20 | 0.786 | 1.536 | 1.460 |

- **Leaderboard público de Kaggle** (30 % del test): el mejor envío del equipo, un ensamble de 12 modelos, obtuvo **0.51466**. El
  resultado final se calcula con el 70 % restante del test y **puede diferir**.
- **Qué usa el producto:** solo el modelo Exp 08, no el ensamble de 12 (que además incluye regresiones de kernel locales). Es una
  decisión consciente de reproducibilidad: el producto carga **exactamente** los pesos de `models/`, que se reproducen con
  `train/submission_notebook.ipynb`.
- **Rendimiento en inferencia (CPU de 4 núcleos, medido):** ~0.13 s por hora pronosticada; 48 horas en ~6 s incluyendo el
  preprocesamiento.
- **Verificación de paridad:** con las mismas 5 semillas, nuestro código de inferencia reproduce las predicciones guardadas durante
  el entrenamiento (diferencias de ~0.003 K en temperatura y ~0.005 m/s en viento).

## 2. Usuario y problema

**Usuario inicial.** El responsable de gestión del riesgo de desastres o de asistencia humanitaria de una municipalidad del
Callejón de Huaylas, que debe organizar la atención de varias comunidades tras una emergencia, con recursos limitados.

**Problema.** Tras lluvias intensas o inundaciones, las personas pueden permanecer en viviendas dañadas o alojamientos temporales
expuestas al frío y al viento. La evaluación de daños (EDAN) describe las necesidades observadas; el clima de las próximas horas
puede cambiarlas, y en una cordillera dos comunidades cercanas pueden vivir noches muy distintas. Un pronóstico global de ~27 km
da casi un solo valor para zonas con relieves muy diferentes.

**Contexto citado** (documento de concepto del equipo; fuentes en la sección 7): ENFEN mantiene la alerta de El Niño costero con
magnitud extraordinaria proyectada hasta febrero de 2027; el COER Áncash registró 1 203 emergencias por lluvias y peligros asociados
en 2026; y INDECI considera clima y altitud en la entrega de bienes de abrigo (Anexo N.º 06).

> **Honestidad sobre la validación:** no hemos entrevistado a usuarios reales. Que exista una dificultad no cubierta en la
> evaluación meteorológica futura es una **hipótesis**, no un resultado.

## 3. Propuesta de valor

Climanchu responde cuatro preguntas del usuario:

- **Dónde:** ¿qué comunidades revisar primero por su exposición prevista? (lista de **prioridad de revisión** con semáforo y motivo).
- **Cuándo:** ¿en qué horas se espera lo más adverso? (peor hora en hora de Lima, con indicador de noche).
- **Qué:** ¿qué necesidades de abrigo conviene comprobar? (requerimiento **preliminar y editable**).
- **Con qué recursos:** ¿qué hay y qué falta? (inventario y faltantes por bien).

La **decisión que cambia** se ve en el panel «Qué cambia con el modelo»: compara la prioridad con el pronóstico global de 27 km y con el
de 3 km. Con los datos de demostración (GFS real del reto de julio de 2024, no el clima de hoy), en la hora y ventana inicial **4 de las
6 comunidades cambian de nivel** respecto del pronóstico global (por ejemplo, Huaraz pasa de verde a ámbar por el viento, y Recuay de
rojo a ámbar). Es un ejemplo con datos de demostración, no una medición del impacto humanitario real.

**Entregables para el usuario:** tablero 3D de cubitos, fichas por comunidad, requerimiento y faltantes de abrigo, e **informe en PDF**
descargable para llevar a la reunión de coordinación.

## 4. Diferenciación

| Herramienta o proceso | Función principal | Aporte complementario de Climanchu |
|---|---|---|
| Pronóstico meteorológico convencional | Condiciones generales | Relaciona el clima de cada zona con decisiones humanitarias |
| EDAN | Identifica daños y necesidades reales | Aporta la exposición meteorológica futura |
| Reportes oficiales de emergencias | Documentan eventos y respuesta | Ayuda a preparar y revisar acciones de protección |

No afirmamos que Climanchu sea la primera herramienta de su tipo ni que las demás carezcan de funciones anticipatorias. La
diferenciación propuesta es combinar un **pronóstico localizado de 3 km** con la **planificación humanitaria posterior a una emergencia**,
en un flujo centrado en el evaluador y con las decisiones siempre en manos humanas.

## 5. Flujo técnico: GFS → modelo → producto

```
Open-Meteo (GFS, 17×13 puntos)  ──►  caché en disco  ──►  Climanchu (exp08 ×5, CPU)  ──►  mapas 70×35×4
          │                                                                                  │
   (modo demostración:                                                          ┌─────────────┴──────────────┐
    muestra real del reto)                                                      ▼                            ▼
                                                              reglas de exposición (hito 3)     requerimiento y faltantes (hito 4)
                                                              semáforo + motivo + incertidumbre  editable por el evaluador
                                                                              └────────────┬───────────────┘
                                                                                           ▼
                                                              tablero 3D · fichas · informe PDF (hito 5)
```

- **`climanchu/model/`**: arquitectura, preprocesamiento y predicción (CPU).
- **`climanchu/data/gfs.py`**: cliente de Open-Meteo con caché (5 000 llamadas/h; una descarga completa cuenta 221). El GFS se usa
  **solo en el producto**; el entrenamiento usa únicamente la data oficial de Kaggle.
- **`climanchu/domain/`**: reglas puras y probadas, sin interfaz: `exposure.py` (priorización) y `recursos.py` (abrigo y faltantes).
- **`climanchu/report.py`**: informe PDF. **`app/`**: interfaz Streamlit con tablero Three.js.
- **`climanchu/application/`**: casos de uso compartidos (series por comunidad, prioridad, servicio de pronóstico), sin Streamlit ni MCP.
- **`climanchu/agent/`**: **interfaz para agentes** (servidor MCP de solo lectura). Expone la prioridad de revisión, la comparación con el
  pronóstico global, el pronóstico por comunidad y la calculadora de abrigo, con autenticación OAuth 2.x/OIDC o clave de API y
  proveedores de inicio de sesión intercambiables (agregar otro emisor es configuración). Incluye un **servidor de autorización OAuth 2.1 de un
  solo dueño** embebido (login con contraseña y consentimiento por conector, tokens guardados solo como hash, detección de reuso). Ver `docs/AGENTES.md`.
- **Pruebas:** más de cien pruebas automáticas (orientación de grillas GFS/WRF, conversión del viento, reglas de nivel, datos
  faltantes, faltantes de inventario, contenido del PDF).
- **Convención clave:** en el GFS la fila 0 es el **norte**; en la salida de 3 km y en el relieve, la fila 0 es el **sur**. Está
  cubierta por pruebas.

**Reglas de protección incorporadas:** un dato faltante se muestra como «pendiente de verificación», nunca como «sin riesgo» ni
como cero; la prioridad es una sugerencia de **revisión**, no una orden; nadie queda excluido de la lista; solo se registran cifras
agregadas por comunidad (sin datos personales); y el sistema no asigna ni entrega bienes de forma autónoma.

## 6. Limitaciones y próximos pasos

**Limitaciones conocidas**

- **Modo en vivo no probado contra la API real.** El cliente de Open-Meteo está probado con simulaciones; en el entorno de desarrollo
  se agotó la cuota diaria. Además, **falta confirmar** que las variables que descargamos (temperatura y humedad a 2 m, viento a 10 m)
  sean las mismas con las que se construyó el GFS del entrenamiento: si difieren, las predicciones en vivo podrían quedar sesgadas.
- **El producto usa un modelo, no el ensamble completo.** Rinde menos en validación (0.4807 frente a 0.5059) a cambio de ser
  reproducible de punta a punta.
- **Los umbrales de nivel** (helada ≤ 0 °C, frío ≤ 4 °C, viento ≥ 25 km/h, sensación crítica ≤ −5 °C) son criterios propuestos por el
  equipo, **no una norma oficial**; deben validarse con especialistas (SENAMHI, INDECI).
- **Las cantidades de referencia de bienes** (INDECI, Anexo N.º 06: una frazada por persona; hasta tres en zonas frías) provienen del
  documento de concepto y están **pendientes de confirmar** con la normativa vigente. Para camas, colchones y carpas no hay
  referencia cargada y no se inventan cifras.
- **La priorización mide solo la exposición meteorológica exterior**: no incluye vulnerabilidad, estado del alojamiento ni necesidades
  reales. Una celda de 3 km no representa una vivienda o albergue concretos, y el modelo tiene un error medido (≈ ±0.8 °C en
  temperatura y ≈ ±1.5 m/s en viento) que la interfaz muestra y usa para marcar empates y casos «cerca del umbral».
- **Datos de demostración.** El pronóstico de la demo es real pero de julio de 2024; las fichas y el inventario son **ficticios**; ambos
  están rotulados en pantalla y en el informe. Lo que el usuario edita no se guarda al cerrar la sesión.
- **No predice** huaicos, inundaciones, precipitación ni cortes de carretera; **no diagnostica** hipotermia ni estima la temperatura
  interior de un refugio; no sustituye avisos de SENAMHI, evaluaciones EDAN ni decisiones de las autoridades. Ante una urgencia vital
  u orden de evacuación se sigue el protocolo oficial sin esperar a Climanchu.
- **El puntaje de Kaggle público es el 30 % del test**; el resultado final puede variar.
- **La interfaz para agentes** está probada con pruebas automáticas (más de cien casos de autenticación y de servidor, y un proceso real), pero
  **no con Claude.ai ni con Claude Code reales**: el flujo OAuth se verificó con un cliente simulado y un proceso real de punta a punta (ver `docs/AGENTES.md`).
  Es de solo lectura, falla cerrado sin autenticación y mantiene los avisos y la semántica de «pendiente», pero **un agente podría
  presentar mal una recomendación**: por eso cada respuesta incluye sus avisos y sus instrucciones piden presentarla como sugerencia de revisión.

**Próximos pasos**

1. Probar el modo en vivo con la API real y confirmar las variables del GFS con la plantilla oficial.
2. Validar umbrales y cantidades de referencia con evaluadores EDAN y especialistas; entrevistar a responsables municipales.
3. Comparar decisiones con y sin pronóstico de 3 km en casos reales (la prueba que sí mediría el valor).
4. Integrar más componentes del ensamble de Kaggle si se logra mantener la reproducibilidad.
5. Guardado de casos, soporte en pantallas pequeñas y alertas sobre cambios de condiciones.
6. Probar la interfaz para agentes con clientes reales (Claude y otros) y un servidor de autorización, y añadir alertas automáticas
   (por ejemplo, avisar cuando una comunidad pase a rojo) apoyadas en ella.

## 7. Cómo reproducir

```bash
pip install -r requirements.txt
python -m pytest -q tests                  # pruebas
streamlit run app/app.py                   # aplicación (modo demostración por defecto)
```

Entrenamiento y submission: `train/submission_notebook.ipynb` (Kaggle con GPU T4, o local con los cuatro archivos oficiales en `data/`).

**Fuentes del contexto** (citadas del documento de concepto del equipo; no verificadas de forma independiente en esta versión):

1. ENFEN, Comunicado Oficial N.º 21-2026 (30 de noviembre de 2026).
2. Agencia Andina (4 de diciembre de 2026), cifras atribuidas al COER Áncash.
3. COEN–INDECI, reporte complementario sobre lluvias intensas en el distrito de Anta (1 de diciembre de 2026).
4. INDECI, EDAN y Anexo N.º 06, *Información para la entrega de bienes de ayuda humanitaria*.
5. Mateo et al. (2022), *High-temporal-resolution hydrometeorological data collected in the tropical Cordillera Blanca, Peru (2004–2020)*, *Earth System Science Data*, 14, 2865–2882.
6. DSC PUCP / IA-PUCP, *Hackathon IA PUCP 2026: El reto* y *Bases*.
