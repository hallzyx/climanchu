# Climanchu para agentes (servidor MCP)

Un **servidor MCP de solo lectura** que expone las reglas de Climanchu a asistentes y agentes de IA (Claude, u otros
clientes compatibles con MCP), con autenticación **OAuth 2.x/OIDC** o **clave de API**, y con una arquitectura en la que
agregar otro método de inicio de sesión (por ejemplo, otro emisor como el de OpenAI) es configuración, no código nuevo.

> **Estado de verificación (léelo antes de desplegar).** El servidor, la validación de tokens y los rechazos están probados
> con pruebas automáticas y con un proceso real. **No se probó contra Claude.ai ni contra un servidor de autorización real**
> (Keycloak, Auth0, etc.): el flujo OAuth completo depende de cómo configures ese servidor y de requisitos de cada cliente que
> debes confirmar en su documentación vigente. Ver «Lo que no se probó».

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

## Cómo conectarse

**1. Agente local (sin red, sin autenticación): transporte stdio**

```bash
python -m climanchu.agent stdio
```
Para Claude Desktop (u otro cliente de escritorio), el bloque de configuración habitual es:
```json
{ "mcpServers": { "climanchu": { "command": "python", "args": ["-m", "climanchu.agent", "stdio"], "cwd": "/ruta/a/climanchu" } } }
```

**2. Servidor remoto con clave de API** (lo más simple)
```bash
python -m climanchu.agent keys new --label mi-agente     # muestra la clave UNA vez y el hash para la configuración
```
Pon el hash en el servidor (`CLIMANCHU_AUTH_APIKEY_KEYS=mi-agente:<sha256>`) y usa la clave como `Authorization: Bearer clm_...`.
Con Claude Code, algo como (confirma la sintaxis con `claude mcp add --help`):
```bash
claude mcp add --transport http climanchu https://mcp.tu-dominio.com/mcp --header "Authorization: Bearer clm_..."
```

**3. Servidor remoto con OAuth** (para conectores como los de Claude.ai): el cliente descubre el servidor de autorización
a partir de `/.well-known/oauth-protected-resource/mcp`, inicia sesión allí y envía el token. Requiere un servidor de
autorización externo (ver abajo).

## Arquitectura de autenticación

```
Cliente (Claude, otro agente) ── Bearer ──►  BearerAuthMiddleware  ── Principal ──►  Servidor MCP ──► AgentTools ──► application ──► domain
                                                    │
                                      CompositeVerifier ──► [ proveedor "claude" (jwt) · proveedor "openai" (jwt) · proveedor "apikey" ... ]
```

- **Este servidor no emite tokens ni guarda contraseñas.** Es un *servidor de recursos* (RFC 9728): publica dónde está el
  servidor de autorización y verifica los tokens que éste emite.
- Cada método de inicio de sesión es un **proveedor** (`AuthProvider`) registrado por *tipo* (`jwt`, `api_key`). Se activan por
  nombre en la configuración y se prueban en orden. Los metadatos publicados listan **todos** los emisores activos.
- **Agregar otro login mañana:**
  - *Otro emisor OAuth/OIDC* (p. ej. el de OpenAI): es **otra instancia del tipo `jwt`** con su propio emisor; no hay código nuevo.
  - *Un mecanismo distinto* (p. ej. introspección de tokens opacos): subclase de `AuthProvider` + `@register_kind("nombre")`
    en `climanchu/agent/auth/registry.py`. El servidor y las herramientas no cambian.

### Configuración (variables de entorno)

| Variable | Significado |
|---|---|
| `CLIMANCHU_PUBLIC_URL` | URL pública del servidor, p. ej. `https://mcp.tu-dominio.com` (sin ruta). **Obligatoria con autenticación**; debe ser https |
| `CLIMANCHU_AUTH_PROVIDERS` | Nombres de las instancias activas, separados por comas (`apikey,claude,openai`). **Si está vacía, el servidor no arranca** |
| `CLIMANCHU_AUTH_<NOMBRE>_KIND` | `jwt` (por defecto) o `api_key` |
| `CLIMANCHU_AUTH_<NOMBRE>_ISSUER` | (jwt) emisor del servidor de autorización; se compara **exacto** con el `iss` del token |
| `CLIMANCHU_AUTH_<NOMBRE>_AUDIENCE` | (jwt) audiencia esperada; por defecto la URL del recurso (`<PUBLIC_URL>/mcp`) |
| `CLIMANCHU_AUTH_<NOMBRE>_JWKS_URL` | (jwt) opcional; si falta se descubre desde el emisor |
| `CLIMANCHU_AUTH_<NOMBRE>_ALGORITHMS` | (jwt) por defecto `RS256,ES256`. Solo se aceptan asimétricos |
| `CLIMANCHU_AUTH_<NOMBRE>_KEYS` | (api_key) `etiqueta:sha256hex[,otra:sha256hex]` |
| `CLIMANCHU_REQUIRED_SCOPE` | scope exigido (por defecto `climanchu:read`; vacío = no exigir) |
| `CLIMANCHU_SOURCE` | `demo` (por defecto) o `live` |
| `CLIMANCHU_RATE_LIMIT_PER_MIN` | solicitudes por minuto por identidad (por defecto 60) |

Ejemplo con una clave de API y un emisor OAuth:
```
CLIMANCHU_PUBLIC_URL=https://mcp.tu-dominio.com
CLIMANCHU_AUTH_PROVIDERS=apikey,claude
CLIMANCHU_AUTH_APIKEY_KIND=api_key
CLIMANCHU_AUTH_APIKEY_KEYS=mi-agente:3f9c...e1
CLIMANCHU_AUTH_CLAUDE_ISSUER=https://idp.tu-dominio.com/realms/climanchu
```

### Qué debe cumplir el servidor de autorización (OAuth)
Para que el flujo funcione, el servidor de autorización que elijas debe:
1. emitir **tokens de acceso JWT** firmados con un algoritmo asimétrico y publicar su **JWKS**;
2. poner en el claim **`aud` la URL de este recurso** (`<PUBLIC_URL>/mcp`); en muchos servidores esto exige un *audience mapper*
   o el soporte de *resource indicators* (RFC 8707). Si el `aud` no coincide, el token se rechaza;
3. incluir `exp`, `iss` y, si exigimos scope, el scope `climanchu:read` (o desactivar la exigencia con `CLIMANCHU_REQUIRED_SCOPE=`);
4. permitir que el cliente se registre (registro dinámico de clientes o un cliente preconfigurado) y autorizar sus URL de retorno.
Los requisitos exactos de cada cliente (Claude, otros) cambian: **confírmalos en su documentación vigente**.

## Seguridad: lo que está implementado

- **Falla cerrado:** en modo HTTP, sin proveedores el servidor **no arranca**; `--insecure-no-auth` solo se acepta en localhost.
- **Claves de API:** solo se guardan **hashes** SHA-256; comparación de tiempo constante; la clave se muestra una vez.
- **JWT:** firma, `iss` exacto, `aud`, `exp` obligatorio, `nbf`, lista blanca de algoritmos (nunca `none` ni HS*: evita la
  confusión de algoritmos), claves del JWKS solo asimétricas, recarga del JWKS limitada (un token falso no fuerza descargas),
  JWKS/emisor solo por https (o localhost).
- **Solo lectura**, sin estado de sesión (modo *stateless*), sin datos personales: la calculadora usa cifras agregadas y no guarda nada.
- **Protección contra DNS rebinding:** solo se aceptan los `Host` del dominio público y de localhost.
- **Límite de uso por identidad**, errores esperados con mensaje claro y fallos inesperados con mensaje genérico (sin filtrar detalles).
- **Los tokens nunca se registran** en logs ni en excepciones.

## Desplegar en Dokploy (segundo servicio)

`docker-compose.agentes.yml` define el servicio `climanchu-mcp` (misma imagen, otro comando, `expose: 8765` y `dokploy-network`).
1. Crea un servicio *Compose* nuevo con ese archivo.
2. En *Environment*, define las variables de arriba.
3. En *Domains*: servicio `climanchu-mcp`, puerto `8765`, tu dominio y HTTPS.
El healthcheck usa `/health` (público y sin datos).

## Lo que no se probó

- **Claude.ai / Claude Code / otros clientes reales** conectándose (ni por OAuth ni por clave de API).
- **Un servidor de autorización real** (la validación de JWT se probó con claves y tokens generados en las pruebas).
- **El modo en vivo** (`CLIMANCHU_SOURCE=live`) contra la API real de Open-Meteo.
- **El build de la imagen y el despliegue en Dokploy.**
- **Revocación de tokens:** un JWT válido se acepta hasta su `exp`; usa tokens de corta duración. Quitar una clave de API
  exige quitarla de la configuración y reiniciar.
- El límite de uso está en memoria: con varias réplicas, cada una lleva su propia cuenta.
