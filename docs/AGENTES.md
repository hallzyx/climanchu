# Climanchu para agentes (servidor MCP)

Un **servidor MCP de solo lectura** que expone las reglas de Climanchu a asistentes y agentes de IA (Claude, u otros
clientes compatibles con MCP). Tiene **inicio de sesión propio con OAuth 2.1** (una página de tu propio servicio, con tu
contraseña y una pantalla de consentimiento por conector), clave de API y verificación de tokens de un servidor de
autorización externo. Agregar otro método de inicio de sesión es configuración, no código nuevo.

> **Estado de verificación (léelo antes de desplegar).** El servidor, el servidor de autorización de un solo dueño, la
> validación de tokens y los rechazos están probados con pruebas automáticas, con un cliente OAuth simulado y con un
> **proceso real** de punta a punta. **No se probó con Claude.ai ni con Claude Code reales**: los pasos de la sección
> «Conectar Claude» siguen el estándar de MCP y la documentación del propio equipo, y debes confirmarlos en la interfaz
> vigente. Ver «Lo que no se probó».

## Qué expone

Todas las herramientas son de **solo lectura** (no guardan nada ni cambian estado) y devuelven JSON estructurado con avisos.

| Herramienta | Para qué sirve |
|---|---|
| `listar_comunidades` | Comunidades cubiertas, con coordenadas y celda de 3 km |
| `prioridad_de_revision(horas_ventana=24, desde_hora=0)` | Orden de revisión por frío y viento previstos: nivel, motivo, hora de Lima de la peor condición, margen de error, empates y qué cambia frente al pronóstico global |
| `comparar_con_global(horas_ventana, desde_hora)` | Cambios de nivel y de puesto entre el pronóstico de 27 km y el de 3 km |
| `pronostico_comunidad(comunidad, horas, desde_hora)` | Serie horaria (hora de Lima) de una comunidad, con el valor global al lado |
| `calcular_requerimiento_abrigo(comunidades, inventario, cantidad_por_persona)` | Calculadora **sin estado** del requerimiento preliminar y los faltantes, con cifras agregadas que da quien llama |

Recurso: `climanchu://metodologia` (cómo se definen los niveles y sus límites).

**Reglas que las respuestas conservan** (también están en las instrucciones del servidor): la prioridad es una sugerencia de
*revisión*, no una orden; «pendiente» significa «verificar», nunca «sin riesgo»; «verde» es «sin exposición destacada»; con
fuente de demostración los datos son de julio de 2024; y la decisión final es de la autoridad.

## Conectar Claude (OAuth con tu propio inicio de sesión)

1. Despliega el servicio con el proveedor `oauth_server` configurado (ver «Configurar al dueño»).
2. En Claude (web o escritorio): *Ajustes → Conectores → Añadir conector personalizado*, y pega la URL **`https://climanchu.tu-dominio.com/mcp`**.
3. Claude recibe un 401 con la dirección de los metadatos, descubre que el servidor de autorización es **tu propio dominio**,
   se registra solo (registro dinámico de clientes) y te redirige a `https://climanchu.tu-dominio.com/oauth/consent?...`.
4. Esa página te pide **tu contraseña** (solo la primera vez por sesión) y luego una pantalla de **consentimiento**: qué
   aplicación se conecta, **a dónde volverá** y que será de **solo lectura**. Pulsas *Aprobar*.
5. Claude vuelve con el acceso. No pegas ninguna clave.

**Gestión:** en `https://climanchu.tu-dominio.com/oauth/apps` ves las aplicaciones conectadas, revocas una o todas y cierras sesión.
Desde la terminal: `python -m climanchu.agent owner revoke-all --db /ruta/oauth.db`.

Con Claude Code (confirma la sintaxis con `claude mcp add --help`):
```bash
claude mcp add --transport http climanchu https://climanchu.tu-dominio.com/mcp        # luego autentica con /mcp (OAuth)
claude mcp add --transport http climanchu https://climanchu.tu-dominio.com/mcp --header "Authorization: Bearer clm_..."   # con clave de API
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

## Configurar al dueño (servidor de autorización embebido)

Un solo dueño: quien despliega Climanchu. No hay cuentas ni registro.

```bash
python -m climanchu.agent owner hash-password        # pide la contraseña (12-128 caracteres) y muestra SOLO su hash
python -c "import secrets; print(secrets.token_urlsafe(32))"      # secreto de sesión
```

Variables del servicio (en Dokploy, pestaña *Environment*; usa los valores tal cual, sin comillas):
```
CLIMANCHU_DOMAIN=climanchu.tu-dominio.com
CLIMANCHU_PUBLIC_URL=https://climanchu.tu-dominio.com
CLIMANCHU_AUTH_PROVIDERS=dueno
CLIMANCHU_AUTH_DUENO_KIND=oauth_server
CLIMANCHU_AUTH_DUENO_PASSWORD_HASH=scrypt:32768:8:1:...
CLIMANCHU_AUTH_DUENO_SESSION_SECRET=<el secreto generado>
CLIMANCHU_AUTH_DUENO_DB=/data/oauth.db        # el compose ya monta un volumen en /data
```
El hash usa el formato `scrypt:n:r:p:sal:hash` **sin `$`**: Compose y los archivos `.env` interpretan `$nombre` como una variable y
corromperían un hash con `$` en silencio. La contraseña nunca se guarda ni se escribe en la configuración.

## Arquitectura de autenticación

```
Cliente (Claude, otro agente) ── Bearer ──►  BearerAuthMiddleware ── Principal ──►  Servidor MCP ──► AgentTools ──► application ──► domain
                                                    │
                                      CompositeVerifier ──► [ oauth_server "dueno" · jwt "claude" · jwt "openai" · api_key "apikey" ... ]
                                                    │
                       rutas públicas aportadas por los proveedores: /authorize /token /register /revoke /oauth/*
```

Cada método de inicio de sesión es un **proveedor** (`AuthProvider`) de un *tipo* registrado, que se activa por nombre:

| Tipo | Qué hace | Cuándo usarlo |
|---|---|---|
| `oauth_server` | **Servidor de autorización propio de un solo dueño**: registro dinámico de clientes, login con contraseña, consentimiento, código + PKCE, tokens opacos con solo su hash en SQLite, refresco con rotación y revocación | Lo que quieres para Claude sin depender de nadie más |
| `jwt` | Verifica tokens JWT de un servidor de autorización **externo** (Keycloak, Auth0, Authentik…) | Si ya tienes un servidor de login y quieres reutilizarlo |
| `api_key` | Claves estáticas (solo hashes) | Scripts, Claude Code con `--header`, pruebas |

**Agregar otro login mañana** (por ejemplo, el de OpenAI):
- *Otro emisor OAuth/OIDC externo:* **otra instancia del tipo `jwt`** con su emisor; no hay código nuevo. Los metadatos listan todos los emisores activos.
- *Otro cliente que se conecta a tu servidor de autorización propio* (p. ej. ChatGPT): ya funciona sin cambios, porque el registro de clientes
  es dinámico y estándar.
- *Un mecanismo distinto* (p. ej. introspección de tokens opacos): subclase de `AuthProvider` + `@register_kind("nombre")` en
  `climanchu/agent/auth/registry.py`. Un proveedor puede aportar sus propias rutas (`routes()`) y rutas públicas (`public_prefixes()`).

### Variables de entorno

| Variable | Significado |
|---|---|
| `CLIMANCHU_PUBLIC_URL` | URL pública del servidor (sin ruta), p. ej. `https://climanchu.tu-dominio.com`. **Obligatoria con autenticación**; https |
| `CLIMANCHU_AUTH_<NOMBRE>_PASSWORD` | **Solo demos:** contraseña en claro (12-128 caracteres) en lugar de `_PASSWORD_HASH`; se convierte en hash al arrancar. Queda visible en el entorno del despliegue; para producción usa el hash |
| `CLIMANCHU_AUTH_PROVIDERS` | Nombres de las instancias activas, separados por comas. **Si está vacía, el servidor no arranca** |
| `CLIMANCHU_AUTH_<NOMBRE>_KIND` | `jwt` (por defecto), `api_key` u `oauth_server` |
| `…_PASSWORD_HASH`, `…_SESSION_SECRET`, `…_DB` | (`oauth_server`) hash de la contraseña, secreto de sesión (≥ 16 caracteres) y ruta de la base SQLite |
| `…_ISSUER`, `…_AUDIENCE`, `…_JWKS_URL`, `…_ALGORITHMS` | (`jwt`) emisor (comparado **exacto**), audiencia (por defecto `<PUBLIC_URL>/mcp`), JWKS opcional y algoritmos (por defecto `RS256,ES256`; solo asimétricos) |
| `…_KEYS` | (`api_key`) `etiqueta:sha256hex[,otra:sha256hex]` |
| `CLIMANCHU_REQUIRED_SCOPE` | scope exigido (por defecto `climanchu:read`; vacío = no exigir) |
| `CLIMANCHU_SOURCE` | `demo` (por defecto) o `live` |
| `CLIMANCHU_RATE_LIMIT_PER_MIN` | solicitudes por minuto por identidad (por defecto 60) |

## Seguridad: lo que está implementado

**Servidor de autorización de un solo dueño**
- **Contraseña** con scrypt (parámetros acotados al verificar), comparación de tiempo constante; **bloqueo** global de 15 min tras 5 intentos fallidos.
- **Sesión** en cookie firmada (HMAC) `HttpOnly`, `Secure`, `SameSite=Lax`, de 12 h, ligada a la contraseña: cambiarla invalida todas las sesiones.
- **CSRF**: token por formulario ligado a la sesión y a la solicitud, más verificación de `Origin`/`Referer` en cada POST.
- **Consentimiento obligatorio** por conector, mostrando el nombre (declarado, **no verificado**) y el **destino de retorno**.
- **Anti-clickjacking** (`X-Frame-Options: DENY`, `frame-ancestors 'none'`), CSP estricta sin JavaScript ni recursos externos, `no-store`, y todo texto dinámico escapado.
- **Registro de clientes**: solo redirecciones `https` (o `http` en localhost), sin fragmento ni credenciales, máx. 10 por cliente, nombre saneado (sin caracteres de control ni de dirección), tope de clientes.
- **PKCE (S256) obligatorio**, códigos de un solo uso y 5 min, **reuso de código o de refresco ⇒ se revoca toda la familia** de tokens, refresco con rotación,
  el refresco no amplía permisos, tokens ligados al recurso (RFC 8707), emisor idéntico en metadatos, recurso y retorno (RFC 9207).
- **Solo hashes** de códigos y tokens en la base (SQLite con permisos `0600`); una filtración no permite reutilizarlos.
- Revocación desde `/oauth/apps`, desde la terminal o por el endpoint estándar `/revoke`.

**Servidor MCP**
- **Falla cerrado:** en modo HTTP, sin proveedores el servidor **no arranca**; `--insecure-no-auth` solo se acepta en localhost.
- **JWT** (tipo `jwt`): firma, `iss` exacto, `aud`, `exp` obligatorio, `nbf`, lista blanca de algoritmos (nunca `none` ni HS*), claves del JWKS solo asimétricas.
- **Solo lectura**, sin sesiones en el servidor MCP (*stateless*), sin datos personales: la calculadora usa cifras agregadas y no guarda nada.
- **Protección contra DNS rebinding**, **límite de uso por identidad**, errores esperados con mensaje claro y fallos inesperados con mensaje genérico.
- **Los tokens y las contraseñas nunca se registran** en logs ni en excepciones.

## Desplegar en Dokploy (mismo servicio Compose que la app)

El `docker-compose.yml` de la raíz define los dos servicios: `climanchu` (la app, puerto 8501) y `climanchu-mcp` (agentes, puerto 8765; misma imagen,
otro comando, `expose`, `dokploy-network` y un volumen para la base de tokens).
1. Crea **un** servicio *Compose* con `./docker-compose.yml`.
2. En *Domains* crea **un solo dominio** con HTTPS: `climanchu` → `8501`, path `/`. El MCP y el OAuth salen por el mismo dominio: las etiquetas de Traefik de `climanchu-mcp` enrutan `/mcp`, `/oauth`, `/authorize`, `/token`, `/register`, `/revoke` y `/.well-known`. No crees dominio para `climanchu-mcp`. Define `CLIMANCHU_DOMAIN` (solo el host, sin `https://`) y `CLIMANCHU_PUBLIC_URL` (con `https://`, sin `/mcp`). Si tu Traefik no usa `websecure`/`letsencrypt`, ajusta `TRAEFIK_ENTRYPOINT` / `TRAEFIK_CERTRESOLVER`.
3. En *Environment* define las variables de arriba. **Si faltan, `climanchu-mcp` se detiene** (falla cerrado) y se reiniciará en bucle, pero **la app no depende de él y sigue funcionando**.
El healthcheck de agentes usa `/health` (público y sin datos). **Sin el volumen**, los clientes y tokens se pierden al reiniciar y Claude tendrá que reconectarse.

## Lo que no se probó

- **Claude.ai / Claude Code / otros clientes reales** conectándose (ni por OAuth ni por clave de API). Los menús y comandos citados provienen del
  estándar y de la documentación del equipo; confírmalos en la interfaz vigente. Cada cliente puede tener requisitos propios (p. ej., cómo trata `resource` o el registro de clientes).
- **Un servidor de autorización externo real** (el tipo `jwt` se probó con claves y tokens generados en las pruebas).
- **El modo en vivo** (`CLIMANCHU_SOURCE=live`) contra la API real de Open-Meteo, y **el build de la imagen y el despliegue en Dokploy**.
- **Peculiaridad del SDK:** el endpoint estándar `/revoke` exige que la petición incluya el campo `client_secret` (vacío en clientes públicos); un cliente
  que lo omita recibirá 400. La revocación desde `/oauth/apps` no depende de esto.
- **Denegación de servicio al login:** tras 5 intentos fallidos el login se bloquea 15 min (contador global, porque detrás de un proxy no se puede confiar en la IP).
  Un atacante que conozca la URL podría **mantener bloqueado el inicio de sesión del dueño** repitiendo intentos, pero no entrar; las conexiones ya
  autorizadas siguen funcionando y reiniciar el servicio reinicia el contador.
- **Registro de clientes anónimo (por estándar):** limitado a 20 registros por hora en total, 500 clientes y 200 solicitudes de conexión en curso; un abuso
  sostenido podría impedir *nuevas* conexiones temporalmente, no acceder a tus datos.
- **El identificador de la solicitud** (`request=...`) aparece en la URL de la pantalla de consentimiento y por tanto en los registros de acceso del
  servidor; es de un solo uso, vence a los 10 minutos y no sirve sin tu contraseña.
- **Límites de diseño:** un solo dueño; los clientes registrados dinámicamente son anónimos hasta que apruebas (por eso la pantalla de consentimiento
  es la defensa principal, y hay un tope de clientes); el bloqueo de login y el límite de uso están en memoria (se reinician con el proceso y no se
  comparten entre réplicas); un JWT externo válido se acepta hasta su `exp`.
