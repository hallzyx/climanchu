# Climanchu

**Frío y viento a 3 km para decidir a qué comunidad llevar abrigo primero** · Cordillera Blanca (Áncash, Perú) · Hackathon IA PUCP 2026

> **Resumen.** Climanchu usa un modelo de IA que reduce la escala del pronóstico global GFS (≈27 km) a mapas de ≈3 km de
> temperatura, humedad y viento sobre la Cordillera Blanca. Con reglas explícitas, una app web ordena las comunidades por su
> exposición prevista al frío, estima cuántas frazadas faltan y genera un informe PDF. Un servidor MCP de solo lectura con login
> OAuth deja que agentes de IA (Claude) consulten lo mismo.
>
> **English summary.** Climanchu downscales the global GFS forecast (~27 km) to ~3 km maps of temperature, humidity and wind over
> Peru's Cordillera Blanca with a 2.56 M-parameter ConvNeXt U-Net. Transparent rules (not the AI) rank communities by forecast cold
> and wind exposure, estimate blanket shortfalls and produce a PDF report for municipal risk managers. A read-only MCP server with
> OAuth 2.1 login exposes the same tools to AI agents. Live demo: <https://climanchu.arroz.dev>. Demo data are fictitious; the demo
> forecast is real GFS data from July 2024.

## Qué problema resuelve y para quién

Tras lluvias o inundaciones, muchas familias de la sierra de Áncash pasan noches en viviendas dañadas o refugios expuestos a heladas
y viento. El **responsable municipal de gestión del riesgo de desastres** debe decidir, con recursos limitados, **a qué comunidad
llevar abrigo primero, en qué orden y cuántas frazadas faltan**. El pronóstico global de 27 km da casi un solo valor para valles y
punas que, en la cordillera, viven noches muy distintas. Climanchu afina ese pronóstico a 3 km y lo traduce en una lista de revisión
explicable; la decisión final sigue siendo humana (autoridad, inspección en campo y evaluación EDAN).

## Hechos clave

| Aspecto | Valor | Fuente verificable |
|---|---|---|
| Región y resolución | Cordillera Blanca, grilla de 70 × 35 celdas de ≈3 km (2 450 celdas); entrada GFS de 17 × 13 puntos (≈27 km) | [`README` · convenciones](#convenciones-de-datos), `climanchu/model/features.py` |
| Modelo | `DirectGFSConvNeXtUNet` (Exp 08), residuo sobre el GFS interpolado; **2 562 140 parámetros**; promedio de 5 semillas | `climanchu/model/exp08.py`, `models/direct_gfs_s*.pt` |
| Métrica oficial del reto | `1 − promedio(RMSE_var / RMSE_climatología)` sobre RH, T, U, V (0 = climatología, 1 = perfecto) | [`REPORTE_PRODUCTO.md` §1](REPORTE_PRODUCTO.md#1-arquitectura-del-modelo-y-métricas) |
| Puntaje del modelo de la app | **0,4807** en validación interna (16–30 jun.) | [`REPORTE_PRODUCTO.md` §1](REPORTE_PRODUCTO.md#1-arquitectura-del-modelo-y-métricas) |
| Puntaje del ensamblado (no usado en la app) | **0,51466** en el tablero público de Kaggle (≈30 % del test; el final puede diferir). En validación: 0,5059 | [`REPORTE_PRODUCTO.md` §1](REPORTE_PRODUCTO.md#1-arquitectura-del-modelo-y-métricas) |
| Margen de error usado en la app | ±0,8 °C y ±5,4 km/h (1 RMSE de validación) | `climanchu/domain/exposure.py` (`SIGMA_T_C`, `SIGMA_VIENTO_KMH`) |
| Inferencia en CPU | 48 horas en **≈6 s** (4 hilos; medido de nuevo el 9 dic. 2026: 5,8 s con `python -m climanchu.forecast --demo`) | [`docs/MODELO.md`](docs/MODELO.md#tiempo-de-inferencia) |
| Pruebas automáticas | **468 pruebas**, en verde con `python3 -m pytest -q` | `tests/` |
| Despliegue | App: <https://climanchu.arroz.dev> · MCP: <https://climanchu-mcp.arroz.dev/mcp> (Docker Compose en Dokploy + Traefik) | [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md) |
| Licencia | **Sin licencia declarada aún** (no hay archivo `LICENSE`) | raíz del repositorio |

**Cómo leer las cifras.** 0,4807 significa que el modelo reduce, en promedio, alrededor de un 48 % el error de la climatología
de referencia. Es una cifra de **validación interna**. 0,51466 es del **tablero público** (≈30 % del test) y corresponde a un
ensamblado de 12 modelos que la app **no** usa. Detalle en [`docs/MODELO.md`](docs/MODELO.md).

## Evalúalo en 5 minutos

1. **Abre la demo:** <https://climanchu.arroz.dev>. Arranca en modo *Demostración* (pronóstico real de julio de 2024, datos de
   comunidades ficticios). La primera carga calcula el pronóstico (≈6–7 s).
2. **Recorre 5 pantallas** (menú superior):
   1. **Inicio** → «¿Dónde revisar primero?» y el mapa 3D. Pulsa *Global 27 km* y luego *Climanchu 3 km* para ver qué aporta la IA.
   2. **Ruta de ayuda** → orden de visita y «Faltan 98 frazadas (al menos)». Abre el detalle de una comunidad: «Por qué en este puesto».
   3. **Recursos** → de dónde salen las cifras (fichas, inventario) y la fórmula de frazadas.
   4. **Informe** → descarga el PDF.
   5. **Conectar un agente** → URL del conector MCP.
3. **Conecta un agente (opcional):** en Claude, *Ajustes → Conectores → Añadir conector personalizado* con
   `https://climanchu-mcp.arroz.dev/mcp`. El login es del dueño del despliegue; ver [`docs/AGENTES.md`](docs/AGENTES.md).
4. **Corre las pruebas:** `python3 -m pytest -q` (ver [Arranque rápido](#arranque-rápido)).
5. **Lee las limitaciones:** [Limitaciones y honestidad](#limitaciones-y-honestidad).

## Capturas

| | |
|---|---|
| ![Inicio: título «¿Dónde revisar primero?», resumen de 1 comunidad en rojo, 3 en ámbar y 2 en verde, y el mapa 3D de cubitos con las comunidades etiquetadas](docs/img/inicio-donde-revisar-primero.png) | ![Ruta de ayuda: «¿En qué orden llevo el abrigo?» con el total «Faltan 98 frazadas (al menos)» y el tramo evaluado de 24 horas](docs/img/ruta-de-ayuda.png) |
| **Inicio**: dónde revisar primero y mapa 3D. | **Ruta de ayuda**: orden de visita y faltante total. |
| ![Mapa 3D en modo «Global 27 km»: 40 bloques planos, un solo valor de temperatura por bloque](docs/img/mapa-global-27km.png) | ![Mapa 3D en modo «Climanchu 3 km»: 2 450 cubitos con el relieve y la temperatura de cada celda](docs/img/mapa-climanchu-3km.png) |
| **Antes**: pronóstico global, 27 km. | **Después**: Climanchu, 3 km. |
| ![Diálogo de detalle de Recuay: nivel ámbar, «Por qué en este puesto», motivo con viento de 28 km/h, margen de error y «Qué cambia con el modelo de 3 km»](docs/img/ruta-por-que-este-orden.png) | ![Recursos: «¿Alcanza el abrigo?», aviso de datos de demostración ficticios y pestañas ¿Cuánto falta?, Fichas e Inventario](docs/img/recursos-frazadas.png) |
| **Por qué este orden**: motivo, margen y cambio frente al global. | **Recursos**: de dónde salen las cifras de abrigo. |

Más capturas (informe, agente, móvil) en [`docs/PRODUCTO.md`](docs/PRODUCTO.md).

## Arquitectura

```mermaid
flowchart LR
    GFS["GFS global 27 km<br/>Open-Meteo o demo_gfs.npz"] --> MOD["Modelo exp08 x5 semillas<br/>climanchu/model"]
    DEM["Relieve static.npz"] --> MOD
    MOD --> MAP["Mapas 3 km<br/>70x35x4: RH, T, U, V"]
    MAP --> APL["Aplicación<br/>climanchu/application"]
    APL --> DOM["Dominio puro<br/>exposure.py y recursos.py"]
    DOM --> APL
    APL --> UI["App Streamlit<br/>app/"]
    APL --> MCP["Servidor MCP + OAuth<br/>climanchu/agent"]
    UI --> PDF["Informe PDF<br/>climanchu/report.py"]
```

La IA solo **afina el pronóstico**. El orden de revisión y el cálculo de frazadas son **reglas puras y probadas** en
`climanchu/domain/`. Detalle en [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md).

## Flujo de usuario

```mermaid
flowchart TD
    A["Inicio: ¿Dónde revisar primero?"] --> B["Mapa 3D: comparar 27 km y 3 km"]
    A --> C["Ruta de ayuda: orden de visita"]
    C --> D["Detalle: ¿por qué este orden?"]
    C --> E["Recursos: fichas, inventario y faltantes"]
    E --> F["Informe: descargar PDF"]
    F --> G["Reunión de coordinación: decide la autoridad"]
```

## Arranque rápido

Probado el 9 dic. 2026 con Python 3.13, en Linux, con las versiones fijas de `requirements.txt`.

```bash
git clone https://github.com/hallzyx/climanchu.git && cd climanchu
python3 -m venv .venv && . .venv/bin/activate
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.15.0   # PyTorch CPU (la de PyPI trae CUDA)
pip install -r requirements.txt
python3 -m pytest -q                          # todas las pruebas deben pasar
python3 -m climanchu.forecast --demo          # pronóstico de 48 h sin internet (≈6 s)
streamlit run app/app.py                      # abre http://localhost:8501
```

- Usa el binario `streamlit run app/app.py`, no `python -m streamlit`: con `-m`, el paquete `app` choca con el script
  `app/app.py` (`ImportError`).
- Comprobación hecha: la app responde `ok` en `/_stcore/health` y las páginas `/` y `/ruta` devuelven 200.

**Con Docker** (no se pudo ejecutar en el entorno de verificación de esta documentación, que no tiene demonio Docker; la imagen
sí está desplegada en producción):

```bash
docker build -t climanchu .
docker run --rm -p 8501:8501 climanchu        # http://localhost:8501
```

`docker compose up` usa la red externa `dokploy-network` de Dokploy; para usarlo fuera de Dokploy, ver
[`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md#fuera-de-dokploy).

**Servidor MCP local** (sin red ni autenticación): `python3 -m climanchu.agent stdio`.

## Mapa del repositorio

```text
climanchu/                 Paquete de Python (sin interfaz)
├── model/                 Arquitectura exp08, preprocesamiento y predicción en CPU
├── data/gfs.py            Cliente de Open-Meteo (GFS) con caché
├── forecast.py            Flujo GFS → modelo → mapas de 3 km
├── domain/                Reglas puras: exposure.py (niveles y orden), recursos.py (abrigo y faltantes)
├── application/           Casos de uso compartidos por la app y el MCP (series, prioridad, servicio de pronóstico)
├── report.py              Informe PDF (ReportLab, fuente DejaVu incluida en assets/fonts/)
└── agent/                 Servidor MCP de solo lectura, autenticación y servidor OAuth 2.1 de un solo dueño
app/                       Interfaz Streamlit
├── app.py                 Punto de entrada y navegación (6 páginas visibles + /ppt y /diseno ocultas)
├── paginas/               Una página por pregunta del usuario
├── templates/map3d.html   Mapa 3D (Three.js; copia local en static/)
└── tokens.py              Tokens de diseño (colores, espaciado)
tests/                     Pruebas automáticas (pytest)
train/submission_notebook.ipynb   Cuaderno reproducible del modelo exp08
models/                    Pesos (5 semillas), relieve (static.npz) y muestra GFS de demostración (demo_gfs.npz)
docs/                      Documentación (índice: docs/INDICE.md); docs/archivo/ = material de proceso
Dockerfile, docker-compose.yml   Imagen y despliegue (app + MCP)
REPORTE_PRODUCTO.md        Reporte de producto para el jurado
CLAUDE.md                  Reglas de trabajo para asistentes de IA
llms.txt                   Índice del repositorio para LLMs
```

## Entregables del reto

| Entregable | Dónde está |
|---|---|
| Repositorio público | <https://github.com/hallzyx/climanchu> |
| Cuaderno reproducible (exp08) | [`train/submission_notebook.ipynb`](train/submission_notebook.ipynb) · ver [`docs/REPRODUCIBILIDAD.md`](docs/REPRODUCIBILIDAD.md) |
| Pesos del modelo | [`models/`](models/) (5 archivos `direct_gfs_s*.pt`, ≈10 MB cada uno) |
| Informe / reporte | [`REPORTE_PRODUCTO.md`](REPORTE_PRODUCTO.md) y la documentación de [`docs/`](docs/INDICE.md) |
| Producto desplegado | <https://climanchu.arroz.dev> y MCP en <https://climanchu-mcp.arroz.dev/mcp> |
| Video (máx. 5 min) | **[pendiente: enlace al video]** |
| Envíos a Kaggle | Mejor envío público: ensamblado de 12 modelos, 0,51466. **[pendiente: el equipo indica cuáles son los 2 envíos finales elegidos]** |

## Convenciones de datos

| Dato | Forma | Fila 0 | Unidades |
|---|---|---|---|
| GFS `X` | `(H, 17, 13, 4)` | **Norte** | RH %, T K, U m/s (hacia el este), V m/s (hacia el norte) |
| Salida `Y` | `(H, 70, 35, 4)` | **Sur** | igual que arriba |
| Relieve `dem` | `(70, 35)` | **Sur** | metros |

Las horas van en UTC (`YYYYMMDDHH`); la app las muestra en hora de Lima (UTC−5).

## Limitaciones y honestidad

- **Datos de demostración.** El pronóstico de la demo es el GFS **real** del reto, del 17 al 19 de julio de 2024, no el clima de hoy.
  Las fichas de comunidades y el inventario son **ficticios** (`datos_demo()`, `inventario_demo()`).
- **Umbrales propios.** Helada ≤ 0 °C, frío ≤ 4 °C, viento ≥ 25 km/h y sensación ≤ −5 °C con viento fuerte son criterios del equipo,
  **no una norma oficial**. Deben validarse con SENAMHI e INDECI.
- **Modo En vivo sin validar.** El cliente de Open-Meteo está probado con simulaciones, no contra la API real con datos validados; falta
  confirmar que las variables coinciden con las del GFS de entrenamiento.
- **Solo frío y viento.** No predice lluvias, huaicos, inundaciones ni cortes de vía.
- **No reemplaza** a SENAMHI, a la evaluación EDAN ni a las decisiones de las autoridades. Climanchu no reparte bienes.
- **Reproducibilidad parcial.** El cuaderno reproduce solo exp08 (el modelo de la app). El ensamblado de 12 modelos del mejor envío
  usa piezas de otros integrantes y **no** es reproducible en un solo cuaderno.
- **Fuentes humanitarias.** La cifra de 1 088 distritos en riesgo por heladas y friaje (Plan Multisectorial ante Heladas y Friaje 2025-2027, D. S. N.º 009-2025-PCM, El Peruano, 2025) está verificada.
  Las demás fuentes de contexto del reporte (ENFEN, COER, COEN, INDECI Anexo N.º 06) están **por confirmar por el equipo**.
- **Sin usuarios reales.** No se entrevistó a responsables municipales; el valor para el usuario es una hipótesis.

Más en [`docs/PREGUNTAS_FRECUENTES.md`](docs/PREGUNTAS_FRECUENTES.md).

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/INDICE.md`](docs/INDICE.md) | Mapa de toda la documentación |
| [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md) | Capas, flujo de datos, decisiones de diseño, despliegue |
| [`docs/MODELO.md`](docs/MODELO.md) | Datos, modelo, métrica, resultados y límites |
| [`docs/PRODUCTO.md`](docs/PRODUCTO.md) | Usuario, páginas y reglas de dominio |
| [`docs/AGENTES.md`](docs/AGENTES.md) | Servidor MCP, OAuth y conexión de Claude |
| [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md) | Docker, Dokploy, variables y problemas frecuentes |
| [`docs/REPRODUCIBILIDAD.md`](docs/REPRODUCIBILIDAD.md) | Qué se reproduce y cómo |
| [`docs/PREGUNTAS_FRECUENTES.md`](docs/PREGUNTAS_FRECUENTES.md) | Dudas habituales de un evaluador |
| [`REPORTE_PRODUCTO.md`](REPORTE_PRODUCTO.md) | Reporte de producto (seis preguntas del jurado) |

## Créditos y enlaces

- Equipo **Climanchu**, Hackathon IA PUCP 2026 (DSC PUCP / IA-PUCP).
- Datos de entrenamiento: competencia oficial del reto en Kaggle (GFS y WRF). GFS en vivo: Open-Meteo.
- Mapa 3D con Three.js r128; PDF con ReportLab y la fuente DejaVu Sans (licencia en `climanchu/assets/fonts/LICENSE_DEJAVU`).
- Demo: <https://climanchu.arroz.dev> · MCP: <https://climanchu-mcp.arroz.dev/mcp> · Repositorio: <https://github.com/hallzyx/climanchu>
