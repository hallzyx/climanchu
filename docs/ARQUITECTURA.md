# Arquitectura

Cómo está organizado Climanchu, por qué, y cómo viajan los datos desde el GFS hasta la pantalla, el PDF y los agentes.
Volver al [README](../README.md) · [Índice](INDICE.md).

## Capas

| Capa | Carpeta | Responsabilidad | Depende de |
|---|---|---|---|
| Datos | `climanchu/data/`, `climanchu/forecast.py`, `models/demo_gfs.npz` | Obtener el GFS (Open-Meteo con caché, o la muestra de demostración) | red (solo en vivo) |
| Modelo | `climanchu/model/` | Arquitectura exp08, preprocesamiento (`features.py`) y predicción en CPU (`predictor.py`) | PyTorch, `models/*.pt`, `models/static.npz` |
| Dominio | `climanchu/domain/` | Reglas **puras**: niveles de exposición y orden (`exposure.py`); requerimiento de abrigo y faltantes (`recursos.py`) | solo NumPy |
| Aplicación | `climanchu/application/` | Casos de uso compartidos: series por comunidad (`series.py`), prioridad (`prioridad.py`), servicio de pronóstico con caché (`forecast_service.py`), geografía y horas (`geo.py`) | dominio, modelo |
| Informe | `climanchu/report.py` | Contenido y dibujo del PDF (ReportLab) | dominio |
| Interfaz | `app/` | Páginas Streamlit, mapa 3D (Three.js), tokens de diseño; funciones puras de presentación separadas de la vista | aplicación, informe |
| Agente | `climanchu/agent/` | Servidor MCP de solo lectura, autenticación intercambiable y servidor OAuth 2.1 de un solo dueño | aplicación |

Regla de dependencia: el dominio no importa nada de Streamlit, MCP ni red. La aplicación no importa Streamlit ni MCP.
Así la app y el agente usan **la misma función** (`evaluar_prioridad`) y dan el mismo resultado.

## Diagrama de componentes

```mermaid
flowchart TB
    subgraph Datos
        OM["Open-Meteo GFS"]
        DEMO["models/demo_gfs.npz"]
        CACHE["gfs_cache.npz"]
    end
    subgraph Modelo
        FEAT["features.py"]
        EXP["exp08.py"]
        PRED["predictor.py"]
    end
    subgraph Dominio
        EXPO["exposure.py"]
        REC["recursos.py"]
    end
    subgraph Aplicacion["Aplicación"]
        FS["forecast_service.py"]
        SER["series.py"]
        PRI["prioridad.py"]
    end
    subgraph Interfaz
        PAG["app/paginas"]
        MAPA["map3d.html"]
        INF["report.py PDF"]
    end
    subgraph Agente
        MCP["server.py y tools.py"]
        AUTH["auth y oauth"]
    end
    OM --> CACHE --> FEAT
    DEMO --> FEAT
    FEAT --> EXP --> PRED --> FS
    FS --> SER --> PRI --> EXPO
    PAG --> PRI
    PAG --> REC
    PAG --> MAPA
    PAG --> INF
    MCP --> PRI
    MCP --> REC
    AUTH --> MCP
```

## Flujo de datos

1. **GFS**: 120 horas de 17 × 13 puntos y 4 variables (RH, T, U, V). En demostración salen de `models/demo_gfs.npz`
   (GFS real del reto, julio de 2024); en vivo, de Open-Meteo, con caché en disco.
2. **Modelo**: cada una de las 5 semillas predice la corrección sobre el GFS interpolado; se promedian. Salida: 48 horas de
   70 × 35 × 4 (≈6 s en CPU).
3. **Series**: para cada comunidad se toma su celda de 3 km y el punto GFS asignado (para comparar con el global).
4. **Dominio**: `evaluar_comunidad` asigna nivel por la peor hora de la ventana; `ordenar` produce el orden y los empates técnicos.
   `requerimiento_comunidad` y `calcular_faltantes` calculan el abrigo.
5. **Salidas**: páginas de la app, mapa 3D, PDF y respuestas JSON del MCP. Todas leen el mismo resultado.

## Decisiones de diseño y por qué

| Decisión | Por qué |
|---|---|
| El orden lo deciden **reglas puras y transparentes**, no la IA | Un responsable debe poder explicar cada puesto («helada de −0,1 °C a las 06:00»). Las reglas están probadas y cada motivo cita su cifra y su umbral |
| La IA **solo afina el pronóstico** | Es donde aporta: pasar de 27 km a 3 km. No decide a quién ayudar |
| Se usa **un modelo reproducible** (exp08), no el ensamblado | El cuaderno regenera exactamente el tipo de pesos que carga la app; el ensamblado de 12 no se reproduce en un solo cuaderno |
| **Presentación separada de la lógica** | `app/ruta.py`, `app/recursos_ui.py`, `app/informe_ui.py`, `app/agentes.py` son funciones puras probadas; las vistas solo dibujan |
| Dato faltante = **pendiente**, nunca cero | Un cero ocultaría a una comunidad sin evaluar. «Pendiente» se ordena antes que verde |
| El margen de error del modelo es visible | Con ±0,8 °C y ±5,4 km/h se marcan «cerca del umbral» y «empate técnico» |
| Servidor MCP **de solo lectura** y que **falla cerrado** | Un agente no puede cambiar datos; sin autenticación configurada, el servicio HTTP no arranca |
| El pronóstico se calcula **una vez** y se reutiliza | `ForecastService` serializa el cálculo con un candado y lo guarda `ttl_s` segundos |

## Secuencia: consulta de prioridad desde la app

```mermaid
sequenceDiagram
    participant U as Usuario
    participant P as Página Inicio o Ruta
    participant C as app/contexto.py
    participant M as Modelo exp08
    participant A as application/prioridad.py
    participant D as domain/exposure.py
    U->>P: Abre la página
    P->>C: Pide el pronóstico (caché)
    C->>M: Predice 48 h (solo la primera vez)
    M-->>C: Mapas 70x35x4
    P->>A: evaluar_prioridad(series, horas, ventana)
    A->>D: evaluar_comunidad y ordenar
    D-->>A: Niveles, motivos, empates
    A-->>P: Resultado 3 km y global 27 km
    P-->>U: Lista, mapa y motivo
```

## Secuencia: consulta de prioridad desde un agente MCP

```mermaid
sequenceDiagram
    participant AG as Agente (Claude)
    participant T as Traefik
    participant MW as BearerAuthMiddleware
    participant S as Servidor MCP
    participant F as ForecastService
    participant A as application/prioridad.py
    AG->>T: POST /mcp con Bearer
    T->>MW: Reenvía a climanchu-mcp:8765
    MW->>MW: Verifica token y scope climanchu:read
    MW->>S: tools/call prioridad_de_revision
    S->>F: snapshot()
    F-->>S: Pronóstico en caché
    S->>A: evaluar_prioridad
    A-->>S: Orden y niveles
    S-->>AG: JSON con meta, comunidades, margen y avisos
```

## Topología de despliegue

```mermaid
flowchart LR
    NAV["Navegador"] -->|"HTTPS climanchu.arroz.dev"| TR["Traefik en Dokploy"]
    CL["Claude u otro agente"] -->|"HTTPS climanchu-mcp.arroz.dev"| TR
    TR -->|"8501"| APP["Servicio climanchu<br/>Streamlit"]
    TR -->|"8765"| MCPS["Servicio climanchu-mcp<br/>MCP + OAuth"]
    MCPS --> VOL[("Volumen climanchu-oauth<br/>/data/oauth.db")]
    APP -.->|"solo en modo En vivo"| OM["api.open-meteo.com"]
```

Los dos servicios usan la **misma imagen** (`Dockerfile`) con distinto comando, comparten la red `dokploy-network` y no publican
puertos en el host. Detalle en [DESPLIEGUE.md](DESPLIEGUE.md).

## Convenciones de grilla y horas

| Dato | Forma | Fila 0 | Columna 0 |
|---|---|---|---|
| GFS `X` | `(H, 17, 13, 4)` | **Norte** | Oeste |
| Salida `Y` (WRF 3 km) | `(H, 70, 35, 4)` | **Sur** | Oeste |
| Relieve `dem` | `(70, 35)` | **Sur** | Oeste |

- Canales: RH (%), T (K), U (m/s hacia el este), V (m/s hacia el norte).
- Horas en UTC con formato `YYYYMMDDHH`. Hora de Lima = UTC−5 (`climanchu/application/geo.py`).
- «Noche» = de 18:00 a 08:59 hora de Lima (`NOCHE_LIMA` en `exposure.py`).
- La orientación de las grillas está cubierta por pruebas (`tests/test_core.py`, `tests/test_app.py`, `tests/test_priorizacion.py`).
