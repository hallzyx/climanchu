# Climanchu · Hitos 1 (núcleo del modelo), 2 (interfaz y mapa 3D), 3 (priorización) y 4 (recursos)

Convierte el pronóstico global GFS (≈27 km) en mapas de ≈3 km de humedad, temperatura y viento
sobre la Cordillera Blanca (Áncash), usando el modelo entrenado para la Hackathon IA PUCP 2026.

## Ejecutarlo en 3 pasos

```bash
pip install -r requirements.txt              # (torch CPU: ver el comentario del archivo)
python -m pytest -q tests                    # 97 pruebas deben pasar
python -m climanchu.forecast --demo          # sin internet, con datos GFS reales del reto
python -m climanchu.forecast                 # GFS en vivo de Open-Meteo (necesita internet)
```

## Lanzar la app (hito 2) en 3 pasos

```bash
pip install -r requirements.txt              # incluye streamlit==1.68.0
python -m pytest -q tests                    # 97 pruebas
streamlit run app/app.py                     # desde la raíz del proyecto; abre http://localhost:8501
```

Arranca en **modo Demostración** (datos GFS reales del reto, julio 2024, sin internet; la primera carga
tarda ≈7 s por la predicción y luego queda en caché). El modo **En vivo** descarga el GFS de Open-Meteo;
si no hay red o la cuota diaria está agotada, la app lo avisa en español y sigue con la demostración.

### Qué incluye el hito 2

- **Mapa 3D de cubitos** (Three.js r128 desde cdnjs, versión fija con SRI; copia local en `app/static/`
  como respaldo): una columna por cada una de las 2 450 celdas de 3 km, altura = relieve (×3,5; cada franja
  de los cubos = 1000 m), color = capa elegida: Temperatura (heladas < 0 °C en tonos hielo/violeta),
  Viento (con flechas de dirección), Sensación térmica (wind chill solo si T ≤ 10 °C y viento > 4,8 km/h)
  y Humedad.
- **Comparador "Pronóstico global 27 km → Climanchu 3 km"**: deslizador y botones que animan la apertura de
  los 40 bloques GFS (planos, a la altura media de su bloque) en sus cubitos de 3 km, con el rango de valores
  de cada uno y la mayor diferencia dentro de un mismo bloque global.
- **Tiempo**: 48 horas en hora de Lima, botón de reproducir; cambiar la hora solo recolorea la escena.
- **Comunidades** (Huaraz, Caraz, Carhuaz, Yungay, Chavín de Huántar, Recuay): balizas y etiquetas en el
  mapa, tooltip con temperatura, viento (km/h y rumbo), humedad y altitud; lista ordenada por temperatura
  más baja; ficha con gráficos de 48 h (3 km vs global) y comparación global vs 3 km.
- Cámara orbital propia (arrastrar = rotar, clic derecho o Mayús + arrastrar = desplazar, rueda = zoom) con
  botones *Vista norte*, *Desde arriba* y *Reiniciar*. La vista inicial mira desde el oeste (norte a la izquierda);
  los rótulos NORTE/SUR/ESTE/OESTE orientan la escena.
- Estilo "cubitos" original (CSS/SVG propios, logotipo de cubos isométricos), modo oscuro.

| Archivo | Contenido |
|---|---|
| `app/app.py` | Orquesta: modo, caché de la predicción, barra superior, aviso legal |
| `app/services.py` | Funciones puras: unidades, viento, sensación térmica, hora de Lima, celda de cada comunidad, asociación celda 3 km → bloque GFS, datos compactos del mapa |
| `app/map3d.py`, `app/templates/map3d.html` | Tablero 3D (Three.js) y paneles |
| `app/styles.py` | Estilo del armazón de Streamlit y logotipo SVG |
| `app/communities.py` | Comunidades de referencia |
| `tests/test_app.py` | Pruebas de la capa de la app (incluida la orientación de grillas y la geografía) |

## Hito 3 · Prioridad de REVISIÓN de comunidades (semáforo)

Para el responsable municipal de gestión del riesgo: sugiere **dónde revisar primero** la protección contra
frío y viento, según el clima previsto. Las reglas están en `climanchu/domain/exposure.py` (con sus pruebas);
la app solo las aplica.

- **Ventana de 24 h (o 48 h) que empieza en la hora elegida** en el control de tiempo. Python precalcula la
  evaluación para cada hora de inicio (`app/priorizacion.py`) y el tablero solo cambia de fila al mover la hora.
  Cerca del final del pronóstico se usan las horas que quedan; con menos de 6 la comunidad queda
  *pendiente de verificación*.
- **Lista "Prioridad de revisión"** (izquierda): orden del dominio, semáforo de cubito con color + símbolo + texto
  (ROJO `!!` revisar primero · ÁMBAR `!` vigilar · VERDE `o` sin exposición destacada · gris `?` pendiente de
  verificación), puesto, motivo abreviado y marcas *empate técnico* / *cerca del umbral*.
- **Ficha**: semáforo, motivo completo, peor hora (hora de Lima, con marca de noche), mínima, sensación térmica
  mínima, viento máximo y el margen de error del modelo (±0,8 °C, ±5 km/h ≈ 1,5 m/s). En el gráfico de
  temperatura, la franja dorada marca la ventana.
- **Balizas del mapa** coloreadas con el semáforo (la seleccionada es más grande y con poste dorado).
- **"Qué cambia con el modelo"** (franja bajo el control de tiempo y pestaña a la derecha): aplica las mismas reglas
  al pronóstico global de 27 km (punto GFS asignado a la celda de cada comunidad) y a Climanchu 3 km, y lista
  los cambios de nivel o de puesto con el texto del dominio. Si nada cambia, lo dice.
- **Simulación didáctica: enfriar 8 °C** (apagada por defecto): resta 8 °C a copias de las series usadas solo para
  el semáforo, con el rótulo "SIMULACIÓN, NO ES EL PRONÓSTICO". No cambia el mapa, los datos ni las pruebas.

> **Aviso.** Prioridad de REVISIÓN basada solo en el clima previsto. No incluye vulnerabilidad, alojamiento ni
> necesidades reales (llega en el hito 4). Los umbrales (helada ≤ 0 °C, frío ≤ 4 °C, viento ≥ 25 km/h,
> sensación ≤ −5 °C con viento fuerte) son **criterios propuestos por el equipo, no una norma oficial**, y deben
> validarse con especialistas (SENAMHI/INDECI). La decisión final es de la autoridad y la inspección en campo.

| Archivo | Contenido |
|---|---|
| `climanchu/domain/exposure.py` | Reglas de exposición, orden y comparación con el global |
| `app/priorizacion.py` | Series por comunidad (3 km y 27 km), ventanas, precálculo por hora de inicio, simulación |
| `tests/test_priorizacion.py` | Orientación de filas, horas de Lima, ventanas, pendientes, simulación sin efectos |

## Hito 4 · Recursos: requerimiento preliminar de abrigo, inventario y faltantes

Sección **RECURSOS** bajo el tablero 3D (botón dorado *RECURSOS ↓* arriba a la derecha). Está hecha con widgets
nativos de Streamlit dentro de un `st.fragment`: editar una ficha o el inventario vuelve a ejecutar solo esa
sección; el tablero 3D no se recalcula ni se recarga. Las reglas están en `climanchu/domain/recursos.py` (con sus
pruebas); la app solo convierte entradas y presenta resultados.

1. **Fichas por comunidad** (ordenadas según la prioridad de revisión del hito 3 para la hora elegida en la propia
   sección, con su semáforo): personas afectadas y damnificadas, estado del alojamiento, grupos con necesidades
   particulares (niños pequeños, adultos mayores, movilidad reducida) y la casilla *zona fría (criterio del
   evaluador)*. **Campo vacío = no registrado**: se ve rayado y la comunidad queda *pendiente de verificación*,
   nunca se cuenta como 0. Un dato inválido (negativo, grupo mayor que la población…) muestra el mensaje del
   dominio en español y deja esa comunidad pendiente, sin romper la app.
2. **Cantidad por persona** por bien: frazadas arranca en 1 (referencia); camas, colchones y carpas arrancan vacías
   (*ingrese la cantidad por persona*) y quedan **sin calcular** hasta que el evaluador la ingrese. En zona fría se
   muestra el aviso "hasta 3 frazadas por persona; el evaluador decide" y se puede indicar, solo para esa comunidad,
   otra cantidad de frazadas por persona (vacío = valor general). El tope no se aplica solo.
3. **Inventario municipal**: disponible y comprometido por bien (valores iniciales de `inventario_demo()`).
4. **Requerimiento preliminar** por comunidad y TOTAL; con comunidades pendientes el total es **mínimo conocido**.
5. **Faltantes** por bien: requerido, disponible, comprometido, neto, faltante y cobertura (barra de bloques + %),
   con las comunidades pendientes listadas. Ejemplo de la propuesta (probado): 3 comunidades × 50 personas y
   100 frazadas netas → 150 requeridas, faltan 50.

> **Aviso.** Requerimiento PRELIMINAR y editable, basado en cifras agregadas. Las necesidades reales las determina
> el evaluador (EDAN). Las cantidades de referencia (INDECI, Anexo N.º 06) están **pendientes de confirmar con la
> normativa vigente**. Climanchu no asigna ni entrega bienes de forma autónoma: solo documenta necesidad y faltante.
> Las fichas y el inventario son **DATOS DE DEMOSTRACIÓN (ficticios)** (`datos_demo()`, `inventario_demo()`;
> Recuay queda pendiente a propósito); el botón *Restablecer datos de demostración* los recupera. Solo se registran
> cifras agregadas por comunidad (sin datos personales). Lo editado vive en la sesión del navegador (`st.session_state`)
> y se pierde al cerrarla; no hay carga ni guardado de datos reales todavía.

| Archivo | Contenido |
|---|---|
| `climanchu/domain/recursos.py` | Reglas de requerimiento, validación, faltantes y datos de demostración |
| `app/recursos_ui.py` | Funciones puras: entradas vacías → `None`, estado inicial/restablecer, filas de tablas, formato, contexto del hito 3 |
| `app/recursos_view.py` | Sección Recursos (Streamlit, `st.fragment`) |
| `tests/test_recursos_ui.py` | Pruebas de la capa de presentación (incluido el ejemplo 150 − 100 = 50) |

## Uso desde Python

```python
from climanchu.model.predictor import Climanchu
from climanchu.data.gfs import get_gfs_forecast

m = Climanchu()
X, times, info = get_gfs_forecast(m.statics.glat, m.statics.glon, past_hours=72, forecast_hours=48)
Y = m.predict(X, times, target_times=times[-48:])   # (48, 70, 35, 4): RH %, T K, U m/s, V m/s
```

## Estructura

| Carpeta | Contenido |
|---|---|
| `climanchu/model/` | Arquitectura (`exp08.py`), preprocesamiento (`features.py`) y carga/predicción (`predictor.py`) |
| `climanchu/data/gfs.py` | Cliente de Open-Meteo con caché (5 000 llamadas/h; cada descarga completa cuenta 221) |
| `climanchu/forecast.py` | Flujo de punta a punta GFS → modelo → mapas de 3 km |
| `models/` | Pesos (5 semillas de `exp08`), `static.npz` (relieve y coordenadas) y `demo_gfs.npz` (muestra GFS del reto) |
| `tests/` | Orientación de grillas, conversión de viento, caché, predicción, exposición y priorización |

## Convenciones de datos (fuente frecuente de errores)

| Dato | Forma | Fila 0 | Unidades |
|---|---|---|---|
| GFS `X` | `(H, 17, 13, 4)` | **Norte** | RH %, T K, U m/s (este), V m/s (norte) |
| Salida `Y` | `(H, 70, 35, 4)` | **Sur** | igual que arriba |
| `dem` | `(70, 35)` | **Sur** | metros |

Las horas van en UTC (`YYYYMMDDHH`); hora de Lima = UTC − 5.

## Verificación del modelo

Con las mismas 5 semillas, `Climanchu.predict` reproduce las predicciones del test que se guardaron
durante el entrenamiento (diferencias de ~0.003 K en T y ~0.005 m/s en viento, atribuibles a que el
entrenamiento corrió en GPU con precisión mixta y esto corre en CPU).

## Estado y límites conocidos

- Este hito usa **solo `exp08`** (5 semillas). Los pesos de `exp09`/`exp11` y los kernels locales del
  ensamble de Kaggle no están integrados todavía.
- El GFS en vivo usa `temperature_2m`, `relative_humidity_2m` y `wind_speed_10m/wind_direction_10m`.
  **Pendiente de confirmar** con el `gfs_forecast.py` de la plantilla oficial que sean las mismas variables
  con las que se construyó el GFS del entrenamiento.
- Esta máquina de desarrollo agotó la cuota diaria de Open-Meteo, por lo que el modo en vivo no pudo
  probarse aquí contra la API real; sí está probado con simulaciones (caché y errores).
