# Modelo

Qué hace el modelo de IA de Climanchu, cómo se entrenó, cuánto acierta y dónde falla. Cada cifra indica su fuente.
Volver al [README](../README.md) · [Índice](INDICE.md).

## Resumen

| Aspecto | Valor | Fuente |
|---|---|---|
| Tarea | *Downscaling*: GFS ≈27 km → mapa tipo WRF ≈3 km | `REPORTE_PRODUCTO.md` §1 |
| Arquitectura | `DirectGFSConvNeXtUNet` (Exp 08) | `climanchu/model/exp08.py` |
| Parámetros | 2 562 140 por semilla | conteo con PyTorch sobre `models/direct_gfs_s42.pt` (9 dic. 2026) |
| Semillas | 5 (42, 123, 777, 1337, 2026), se promedian | `models/`, `train/submission_notebook.ipynb` |
| Puntaje en validación | 0,4807 | `REPORTE_PRODUCTO.md` §1 |
| Inferencia | ≈6 s para 48 h en CPU de 4 hilos | `REPORTE_PRODUCTO.md` §1; medido de nuevo: 5,8 s |

## Datos del reto

- **Entrada**: GFS en una grilla de 17 × 13 puntos (≈27 km), 4 variables: humedad relativa (%), temperatura (K), viento U y V (m/s).
- **Contexto estático**: relieve y coordenadas de la grilla de 3 km (`models/static.npz`, 70 × 35).
- **Objetivo**: la salida del modelo regional WRF en 70 × 35 celdas de ≈3 km, mismas 4 variables.
- **Archivos oficiales** (Kaggle, competencia `hackathon-ia-pucp-2026`): `train.npz`, `test.npz`, `static.npz`,
  `sample_submission.csv`. No están en el repositorio; el cuaderno los busca en `/kaggle/input/` o en `data/`.
- El entrenamiento usa **solo** la data oficial. El GFS de Open-Meteo se usa solo en el producto (modo En vivo).

## Entrada y salida en el código

```python
from climanchu.model.predictor import Climanchu
from climanchu.data.gfs import get_gfs_forecast

m = Climanchu()                                            # carga las 5 semillas de models/
X, times, info = get_gfs_forecast(m.statics.glat, m.statics.glon, past_hours=72, forecast_hours=48)
Y = m.predict(X, times, target_times=times[-48:])         # (48, 70, 35, 4): RH %, T K, U m/s, V m/s
```

Convención de filas: en `X` (GFS) la fila 0 es el **norte**; en `Y` y en el relieve la fila 0 es el **sur**
(ver [ARQUITECTURA.md](ARQUITECTURA.md#convenciones-de-grilla-y-horas)).

## Arquitectura

```mermaid
flowchart LR
    G["GFS 17x13x4<br/>9 pasos de -6 h a +6 h"] --> I["Interpolación a 70x35"]
    S["Relieve y derivadas<br/>pendiente, orientación, TPI"] --> N["U-Net con bloques ConvNeXt"]
    I --> N
    H["Hora del día e indicador 00 UTC"] --> N
    N --> R["Corrección residual"]
    I --> SUM["Suma"]
    B["Sesgo medio por píxel"] --> SUM
    R --> SUM
    SUM --> Y["Mapa 3 km 70x35x4"]
```

- **Residuo sobre el GFS interpolado.** La red no predice el clima desde cero: predice la corrección que se suma al GFS
  interpolado a 3 km, más un sesgo medio por píxel estimado con los datos de entrenamiento.
- **Contexto físico.** Relieve y derivadas (pendiente, orientación, índices de posición topográfica), 9 pasos de tiempo
  (de −6 h a +6 h), proyección orográfica del viento y estadísticas del último día.
- **Ciclo de WRF.** WRF se reinicia cada día a las 00 UTC. El modelo recibe la hora del día y un indicador de las 00 UTC; para esa
  hora no mezcla datos del día anterior.

Fuente: `REPORTE_PRODUCTO.md` §1, primera celda de `train/submission_notebook.ipynb`, `climanchu/model/exp08.py` y `features.py`.

## Entrenamiento y validación

1. Pérdida directa sobre la métrica oficial (RMSE normalizado por variable) con media móvil exponencial (EMA) de los pesos.
2. **Validación** con el periodo del 16 al 30 de junio para elegir el número de épocas (hasta 40).
3. Entrenamiento final de **5 semillas** con el 100 % de `train.npz` por un número fijo de épocas (entre 20 y 30, según la validación).
4. Promedio de las 5 semillas en la predicción.

Fuente: `train/submission_notebook.ipynb` (`EPOCHS_VAL`, `SEEDS`, `FINAL_EP`).

## Métrica

`puntaje = 1 − promedio(RMSE_var / RMSE_climatología_var)` sobre las 4 variables. **0** = igual que la climatología oficial;
**1** = perfecto.

## Resultados

Validación del 16 al 30 de junio, en las horas que evalúa el test (`REPORTE_PRODUCTO.md` §1):

| Modelo | Puntaje | RMSE RH (%) | RMSE T (K) | RMSE U (m/s) | RMSE V (m/s) |
|---|---:|---:|---:|---:|---:|
| Climatología (referencia oficial) | 0 | 25,36 | 2,065 | 2,678 | 2,088 |
| **Exp 08 (modelo de la app)** | **0,4807** | 9,14 | 0,842 | 1,601 | 1,485 |
| Ensamblado del equipo | 0,5059 | 8,20 | 0,786 | 1,536 | 1,460 |

- **Tablero público de Kaggle**: el mejor envío del equipo, un ensamblado de 12 modelos, obtuvo **0,51466**. El tablero público usa
  ≈30 % del test; el puntaje final se calcula con el 70 % restante y **puede diferir**.
- **Qué es qué**: 0,4807 y 0,5059 son de **validación interna**; 0,51466 es del **tablero público**. No son comparables entre sí
  de forma directa.
- **La app usa solo exp08.** Rinde algo menos que el ensamblado a cambio de ser reproducible con un solo cuaderno.

## Margen de error usado en la app

| Variable | Margen | Origen |
|---|---|---|
| Temperatura | ±0,8 °C | ≈1 RMSE de validación (T ≈ 0,79–0,84 K) · `SIGMA_T_C` en `climanchu/domain/exposure.py` |
| Viento | ±5,4 km/h (1,5 m/s) | ≈1 RMSE de U y V (≈1,46–1,60 m/s) · `SIGMA_VIENTO_KMH` |

La app evalúa cada comunidad con el pronóstico, y también con el peor y el mejor caso dentro de ese margen. Si el nivel cambia,
la marca como «cerca del umbral: confirmar en campo».

## Tiempo de inferencia

- `REPORTE_PRODUCTO.md` §1: ≈0,13 s por hora pronosticada; 48 horas en ≈6 s con preprocesamiento (CPU de 4 núcleos).
- Medición repetida para esta documentación (9 dic. 2026, 4 hilos, sin otra carga): `python3 -m climanchu.forecast --demo` informó
  **5,8 s** para 48 horas. Con otro proceso pesado en paralelo, la misma orden tardó 27 s: el tiempo depende de la CPU libre.

## Verificación de paridad

Con las mismas 5 semillas, el código de inferencia de `climanchu/model/` reproduce las predicciones guardadas en el entrenamiento
con diferencias de ≈0,003 K en temperatura y ≈0,005 m/s en viento (GPU con precisión mixta frente a CPU). Fuente:
`REPORTE_PRODUCTO.md` §1. **No hay prueba automática** de esto en `tests/`, porque las predicciones del entrenamiento no están en el
repositorio.

## Sesgos y límites

- **Estación.** El entrenamiento cubre febrero–junio (temporada húmeda y transición). La demo es de julio (temporada seca). El
  residuo sobre el GFS busca reducir ese sesgo, según validaciones del equipo; **no hay una medición independiente** en julio.
- **Una celda no es una casa.** Una celda de 3 km no representa una vivienda ni un albergue concretos.
- **Modo En vivo no validado.** Falta confirmar que las variables de Open-Meteo (`temperature_2m`, `relative_humidity_2m`,
  `wind_speed_10m`, `wind_direction_10m`) son las mismas con las que se construyó el GFS del entrenamiento. Si difieren, el modelo
  podría quedar sesgado.
- **Sin precipitación.** El modelo no predice lluvia, huaicos ni inundaciones.
- **Bits no idénticos.** Volver a entrenar da un puntaje cercano, pero no los mismos pesos (GPU no determinista). Ver
  [REPRODUCIBILIDAD.md](REPRODUCIBILIDAD.md).
