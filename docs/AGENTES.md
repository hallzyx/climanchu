# Climanchu para agentes (servidor MCP)

Un **servidor MCP de solo lectura** que expone las reglas de Climanchu a asistentes y agentes de IA (Claude u otros clientes
compatibles con MCP). Tiene **inicio de sesión propio con OAuth 2.1** (una página del propio servicio, con la contraseña del dueño
y una pantalla de consentimiento por conector), clave de API y verificación de tokens de un servidor de autorización externo.
Agregar otro método de inicio de sesión es configuración, no código nuevo.
Volver al [README](../README.md) · [Índice](INDICE.md).

| Dato | Valor |
|---|---|
| URL del conector en producción | `https://climanchu-mcp.arroz.dev/mcp` |
| Enrutamiento en producción | **Subdominio separado** (`climanchu-mcp.arroz.dev`), distinto del de la app (`climanchu.arroz.dev`) |
| Variable que fija la URL pública | `CLIMANCHU_PUBLIC_URL=https://climanchu-mcp.arroz.dev` (origen, sin `/mcp` ni barra final) |
| Código | `climanchu/agent/` (servidor: `server.py`, herramientas: `tools.py`, HTTP: `http.py`, OAuth: `oauth/`, proveedores: `auth/`) |
| Pruebas | `tests/test_agent_server.py`, `tests/test_agent_auth.py`, `tests/test_agent_oauth.py`, `tests/test_oauth_pages_visual.py` |

## Estado de verificación

| Qué | Estado |
|---|---|
| Servidor, OAuth de un solo dueño, validación de tokens y rechazos | Probado con pruebas automáticas, un cliente OAuth simulado y un proceso real de punta a punta |
| Despliegue en producción | Verificado el 9 dic. 2026: `GET /health` responde 200; `/.well-known/oauth-protected-resource/mcp` y `/.well-known/oauth-authorization-server` devuelven JSON con el emisor `https://climanchu-mcp.arroz.dev/`; `POST /mcp` sin token responde 401 con `WWW-Authenticate` y `resource_metadata` |
| Cliente Claude real | El 9 dic. 2026, una sesión de Claude con el conector «Climanchu (solo lectura)» ya autorizado llamó con éxito `prioridad_de_revision` y `calcular_requerimiento_abrigo` (salidas de ejemplo abajo). **No verificado** desde el repositorio: el registro del flujo de login en Claude.ai y la sintaxis vigente de Claude Code |
| Servidor de autorización externo real (tipo `jwt`) | **No probado** (solo con claves y tokens generados en las pruebas) |
| `CLIMANCHU_SOURCE=live` contra Open-Meteo | **No probado** |

## Qué expone

Todas las herramientas son de **solo lectura** (no guardan nada ni cambian estado) y devuelven JSON estructurado con avisos.

| Herramienta | Parámetros | Para qué sirve |
|---|---|---|
| `listar_comunidades` | — | Comunidades cubiertas, con coordenadas y celda de 3 km (fila 0 = sur) |
| `prioridad_de_revision` | `horas_ventana=24` (6–48), `desde_hora=0` | Orden de revisión por frío y viento: nivel, motivo, hora de Lima de la peor condición, margen de error, empates y nivel con el pronóstico global |
| `comparar_con_global` | `horas_ventana=24`, `desde_hora=0` | Cambios de nivel y de puesto entre el pronóstico de 27 km y el de 3 km |
| `pronostico_comunidad` | `comunidad`, `horas=24`, `desde_hora=0` | Serie horaria (hora de Lima) de una comunidad, con el valor global al lado |
| `calcular_requerimiento_abrigo` | `comunidades`, `inventario`, `cantidad_por_persona` | Calculadora **sin estado** del requerimiento preliminar y los faltantes, con cifras agregadas que da quien llama |

Recurso: `climanchu://metodologia` (cómo se definen los niveles y sus límites).

**Reglas que las respuestas conservan** (también están en las instrucciones del servidor): la prioridad es una sugerencia de
*revisión*, no una orden; «pendiente» significa «verificar», nunca «sin riesgo»; «verde» es «sin exposición destacada»; con
fuente de demostración (`es_demostracion: true`) los datos son de julio de 2024; y la decisión final es de la autoridad.

### Ejemplo: `prioridad_de_revision`

Entrada: `{"horas_ventana": 24, "desde_hora": 0}`. Salida real del servidor desplegado (recortada a una comunidad):

```json
{
  "meta": {
    "fuente": "demo", "es_demostracion": true,
    "modelo": "Climanchu (exp08, 5 semillas): de GFS 27 km a mapas de 3 km",
    "ventana": {"desde_lima": "mié 17 jul · 07:00", "hasta_lima": "jue 18 jul · 06:00", "horas": 24,
                "recortada_al_final_del_pronostico": false},
    "aviso_demostracion": "DATOS DE DEMOSTRACIÓN: GFS real del reto de julio de 2024; no es el clima de hoy."
  },
  "resumen": {"cantidad_por_nivel": {"rojo": 1, "ambar": 3, "verde": 2, "pendiente": 0},
              "primera_en_revisar": "Chavín de Huántar", "comunidades_que_cambian_vs_global": 5},
  "comunidades": [
    {"puesto": 1, "comunidad": "Chavín de Huántar", "nivel": "rojo",
     "motivo": "Helada prevista: -0.1 °C a las 06:00 (noche); viento de hasta 31 km/h a las 16:00. Cerca del umbral (...)",
     "temperatura_minima_c": -0.1, "viento_maximo_kmh": 31.3, "peor_momento_lima": "jue 18 jul · 06:00",
     "cerca_del_umbral": true, "empate_tecnico_con_siguiente": false,
     "nivel_con_pronostico_global_27km": "rojo", "cambia_nivel_vs_global": false}
  ],
  "margen_de_error_del_modelo": {"temperatura_c": 0.8, "viento_kmh": 5.4},
  "avisos": ["Prioridad de REVISIÓN basada solo en el clima previsto. (...)", "(...)", "(...)"]
}
```

`comunidades_que_cambian_vs_global` cuenta cambios de nivel **o** de puesto (5); de ellas, 4 cambian de nivel.

### Ejemplo: `calcular_requerimiento_abrigo`

Entrada:

```json
{"comunidades": [{"nombre": "Caraz", "afectadas": 50, "damnificadas": 0, "alojamiento": "limitado"}],
 "inventario": {"disponible": {"frazada": 100}, "comprometido": {"frazada": 20}}}
```

Salida real (recortada):

```json
{
  "requerimientos": [{"comunidad": "Caraz", "estado": "completo", "personas": 50,
                      "requerido": {"frazada": 50, "cama": null, "colchon": null, "carpa": null}}],
  "faltantes": {"frazada": {"requerido": 50, "disponible": 100, "comprometido": 20, "neto": 80, "faltante": 0, "cobertura": 1},
                "cama": {"requerido": null, "faltante": null, "incompleto": true, "comunidades_pendientes": ["Caraz"]}},
  "avisos": ["Requerimiento PRELIMINAR y editable (...)", "Los datos fueron suministrados por quien llama y NO están verificados.", "(...)"]
}
```

`null` significa «sin calcular» (no hay cantidad por persona de referencia), nunca cero.

## Conectar Claude (OAuth con el inicio de sesión propio)

1. En Claude (web o escritorio): *Ajustes → Conectores → Añadir conector personalizado*, y pega la URL
   **`https://climanchu-mcp.arroz.dev/mcp`** (o la de tu despliegue: `<CLIMANCHU_PUBLIC_URL>/mcp`).
2. Claude recibe un 401 con la dirección de los metadatos, descubre que el servidor de autorización es el propio subdominio,
   se registra solo (registro dinámico de clientes) y redirige a `/oauth/consent?...`.
3. Esa página pide la **contraseña del dueño** (solo la primera vez por sesión) y luego muestra el **consentimiento**: qué aplicación
   se conecta, **a dónde volverá** y que será de **solo lectura**. Se pulsa *Aprobar*.
4. Claude vuelve con el acceso. No se pega ninguna clave.

Solo el dueño del despliegue conoce la contraseña. Un jurado que quiera probar el MCP puede desplegar su propia copia
([DESPLIEGUE.md](DESPLIEGUE.md)) o usar el modo local `stdio`.

**Gestión:** en `<CLIMANCHU_PUBLIC_URL>/oauth/apps` se ven las aplicaciones conectadas, se revocan y se cierra sesión.
Desde la terminal: `python -m climanchu.agent owner revoke-all --db /ruta/oauth.db`.

### Claude Code

Confirma la sintaxis con `claude mcp add --help` (no verificada en este repositorio):

```bash
claude mcp add --transport http climanchu https://climanchu-mcp.arroz.dev/mcp        # luego autentica con /mcp (OAuth)
claude mcp add --transport http climanchu https://climanchu-mcp.arroz.dev/mcp --header "Authorization: Bearer clm_..."   # con clave de API
```

## Flujo OAuth 2.1

```mermaid
sequenceDiagram
    participant C as Cliente MCP (Claude)
    participant M as climanchu-mcp
    participant D as Dueño (navegador)
    C->>M: POST /mcp sin token
    M-->>C: 401 con resource_metadata
    C->>M: GET /.well-known/oauth-protected-resource/mcp
    M-->>C: authorization_servers
    C->>M: GET /.well-known/oauth-authorization-server
    M-->>C: authorize, token, register y revoke
    C->>M: POST /register (registro dinámico)
    M-->>C: client_id
    C->>D: Abre /authorize con PKCE S256
    D->>M: GET /oauth/consent
    D->>M: POST /oauth/login con la contraseña
    D->>M: POST /oauth/consent Aprobar
    M-->>C: Redirección con code e iss
    C->>M: POST /token con code y code_verifier
    M-->>C: access_token y refresh_token
    C->>M: POST /mcp con Bearer
    M-->>C: Resultado de la herramienta
```

## Otros modos de conexión

**Agente local (sin red ni autenticación): stdio**

```bash
python -m climanchu.agent stdio
```

```json
{ "mcpServers": { "climanchu": { "command": "python", "args": ["-m", "climanchu.agent", "stdio"], "cwd": "/ruta/a/climanchu" } } }
```

**Clave de API** (para agentes que no usan OAuth):

```bash
python -m climanchu.agent keys new --label mi-agente     # muestra la clave UNA vez y el hash para la configuración
```

Pon el hash en el servidor (`CLIMANCHU_AUTH_APIKEY_KEYS=mi-agente:<sha256>`) y usa la clave como `Authorization: Bearer clm_...`.

**HTTP local sin autenticación** (solo pruebas, solo en `127.0.0.1`): `python -m climanchu.agent http --insecure-no-auth`.

## Configurar al dueño (servidor de autorización embebido)

Un solo dueño: quien despliega Climanchu. No hay cuentas ni registro.

```bash
python -m climanchu.agent owner hash-password        # pide la contraseña (12-128 caracteres) y muestra SOLO su hash
python -c "import secrets; print(secrets.token_urlsafe(32))"      # secreto de sesión
```

Variables del servicio `climanchu-mcp` (en Dokploy, pestaña *Environment*; valores sin comillas). Ejemplo con subdominio separado:

```text
CLIMANCHU_PUBLIC_URL=https://climanchu-mcp.tu-dominio.com
CLIMANCHU_AUTH_PROVIDERS=dueno
CLIMANCHU_AUTH_DUENO_KIND=oauth_server
CLIMANCHU_AUTH_DUENO_PASSWORD_HASH=scrypt:32768:8:1:<sal>:<hash>
CLIMANCHU_AUTH_DUENO_SESSION_SECRET=<el secreto generado>
CLIMANCHU_AUTH_DUENO_DB=/data/oauth.db        # el compose ya lo fija y monta un volumen en /data
```

El hash usa el formato `scrypt:n:r:p:sal:hash` **sin `$`**: Compose y los archivos `.env` interpretan `$nombre` como variable y
corromperían un hash con `$` en silencio. La contraseña nunca se guarda ni se escribe en la configuración.

**Atajo solo para demos:** `CLIMANCHU_AUTH_DUENO_PASSWORD=<contraseña>` en lugar de `_PASSWORD_HASH`; se convierte en hash al arrancar,
pero queda visible en el entorno del despliegue. Para producción, usa el hash.

Tabla completa de variables y las dos formas de enrutar: [DESPLIEGUE.md](DESPLIEGUE.md#variables-de-entorno).

## Arquitectura de autenticación

```mermaid
flowchart LR
    CL["Cliente MCP"] -->|"Bearer"| MW["BearerAuthMiddleware"]
    MW --> CV["CompositeVerifier"]
    CV --> P1["oauth_server dueno"]
    CV --> P2["jwt emisor externo"]
    CV --> P3["api_key"]
    MW -->|"Principal"| SRV["Servidor MCP"]
    SRV --> TOOLS["AgentTools"]
    TOOLS --> APP["climanchu/application"]
    APP --> DOM["climanchu/domain"]
```

Rutas públicas (sin token): `/health`, `/.well-known/*` y las que aportan los proveedores (`/authorize`, `/token`, `/register`,
`/revoke`, `/oauth/*`). Todo lo demás exige `Authorization: Bearer` válido y el scope `climanchu:read`.

| Tipo | Qué hace | Cuándo usarlo |
|---|---|---|
| `oauth_server` | Servidor de autorización propio de un solo dueño: registro dinámico, login con contraseña, consentimiento, código + PKCE, tokens opacos con solo su hash en SQLite, refresco con rotación y revocación | Conectar Claude sin depender de terceros |
| `jwt` | Verifica tokens JWT de un servidor de autorización **externo** (Keycloak, Auth0, Authentik…) | Si ya hay un servidor de login |
| `api_key` | Claves estáticas (solo hashes) | Scripts, Claude Code con `--header`, pruebas |

**Agregar otro login:** otro emisor OAuth/OIDC externo es **otra instancia del tipo `jwt`** (sin código nuevo). Un mecanismo distinto
es una subclase de `AuthProvider` con `@register_kind("nombre")` en `climanchu/agent/auth/registry.py`.

## Seguridad: lo que está implementado

**Servidor de autorización de un solo dueño**
- **Contraseña** con scrypt (parámetros acotados al verificar), comparación de tiempo constante; **bloqueo** global de 15 min tras 5 intentos fallidos.
- **Sesión** en cookie firmada (HMAC) `HttpOnly`, `Secure`, `SameSite=Lax`, de 12 h, ligada a la contraseña: cambiarla invalida todas las sesiones.
- **CSRF**: token por formulario ligado a la sesión y a la solicitud, más verificación de `Origin`/`Referer` en cada POST.
- **Consentimiento obligatorio** por conector, mostrando el nombre (declarado, **no verificado**) y el **destino de retorno**.
- **Anti-clickjacking** (`X-Frame-Options: DENY`, `frame-ancestors 'none'`), CSP estricta sin JavaScript ni recursos externos, `no-store`, y todo texto dinámico escapado.
- **Registro de clientes**: solo redirecciones `https` (o `http` en localhost), sin fragmento ni credenciales, máx. 10 por cliente, nombre saneado, tope de clientes.
- **PKCE (S256) obligatorio**, códigos de un solo uso y 5 min, **reuso de código o de refresco ⇒ se revoca toda la familia** de tokens, refresco con
  rotación, el refresco no amplía permisos, tokens ligados al recurso (RFC 8707), emisor idéntico en metadatos, recurso y retorno (RFC 9207).
- **Solo hashes** de códigos y tokens en la base (SQLite con permisos `0600`).
- Revocación desde `/oauth/apps`, desde la terminal o por el endpoint estándar `/revoke`.

**Servidor MCP**
- **Falla cerrado:** en modo HTTP, sin proveedores el servidor **no arranca**; `--insecure-no-auth` solo se acepta en localhost.
- **JWT**: firma, `iss` exacto, `aud`, `exp` obligatorio, `nbf`, lista blanca de algoritmos (nunca `none` ni HS*), claves del JWKS solo asimétricas.
- **Solo lectura**, sin sesiones en el servidor MCP (*stateless*), sin datos personales.
- **Protección contra DNS rebinding** (hosts permitidos: localhost y el host de `CLIMANCHU_PUBLIC_URL`), **límite de uso por identidad**
  (60/min por defecto), errores esperados con mensaje claro y fallos inesperados con mensaje genérico.
- **Los tokens y las contraseñas nunca se registran** en logs ni en excepciones.

## Límites conocidos

- **Peculiaridad del SDK:** el endpoint estándar `/revoke` exige el campo `client_secret` (vacío en clientes públicos); un cliente que lo omita
  recibe 400. La revocación desde `/oauth/apps` no depende de esto.
- **Denegación de servicio al login:** tras 5 intentos fallidos el login se bloquea 15 min (contador global). Un atacante podría mantener
  bloqueado el inicio de sesión del dueño, pero no entrar; las conexiones ya autorizadas siguen funcionando.
- **Registro anónimo (por estándar):** limitado a 20 registros por hora, 500 clientes y 200 solicitudes de conexión en curso.
- **El identificador de la solicitud** (`request=...`) aparece en la URL de consentimiento y en los registros de acceso; es de un solo uso,
  vence a los 10 minutos y no sirve sin la contraseña.
- **Diseño:** un solo dueño; el bloqueo de login y el límite de uso están en memoria (se reinician con el proceso y no se comparten entre
  réplicas); un JWT externo válido se acepta hasta su `exp`.
- **Un agente podría presentar mal una recomendación.** Por eso cada respuesta lleva sus avisos y las instrucciones del servidor piden
  presentarla como sugerencia de revisión.
