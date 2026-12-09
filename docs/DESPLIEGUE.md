# Despliegue

Cómo se despliega Climanchu (app + servidor MCP) con Docker Compose en Dokploy, qué variables usa y cómo diagnosticar los problemas
que ya ocurrieron. Volver al [README](../README.md) · [Índice](INDICE.md).

> **Verificado** (9 dic. 2026): la app responde en <https://climanchu.arroz.dev> y el MCP en <https://climanchu-mcp.arroz.dev>
> (`/health` 200, metadatos OAuth correctos). **No verificado** en esta revisión: `docker build` y `docker compose up` locales (el
> entorno de verificación no tenía demonio Docker) y la configuración exacta de la pestaña *Domains* de Dokploy, que no está en el
> repositorio y se describe aquí a partir de los endpoints públicos.

## Servicios

`docker-compose.yml` define dos servicios con **la misma imagen** (`Dockerfile`, Python 3.13 + PyTorch CPU 2.15.0):

| Servicio | Comando | Puerto interno | Healthcheck | Memoria | Volumen |
|---|---|---|---|---|---|
| `climanchu` (app) | `streamlit run app/app.py` | 8501 | `GET /_stcore/health` = `ok` | límite 2 GB | — |
| `climanchu-mcp` (agentes) | `python -m climanchu.agent http --host 0.0.0.0 --port 8765` | 8765 | `GET /health` contiene `ok` | límite 2 GB | `climanchu-oauth:/data` |

- Ninguno publica puertos en el host: usan `expose` y la red externa `dokploy-network`, por la que enruta **Traefik**.
- La imagen corre con un usuario sin privilegios (uid 10001).
- La app **no depende** del MCP: si `climanchu-mcp` no está configurado, se detiene por seguridad (falla cerrado) y la app sigue funcionando.
- Memoria medida (`README` anterior, no repetida): ≈0,7 GB con 3 sesiones simultáneas de la app.

## Variables de entorno

| Variable | Servicio | Para qué | Obligatoria | Ejemplo (sin secretos) |
|---|---|---|---|---|
| `CLIMANCHU_PUBLIC_URL` | ambos | Origen público del MCP. En el MCP fija el emisor OAuth, el recurso `<url>/mcp` y el host permitido; en la app, la URL que muestra «Conectar un agente» | **Sí** en el MCP con autenticación; opcional en la app | `https://climanchu-mcp.tu-dominio.com` |
| `CLIMANCHU_AUTH_PROVIDERS` | MCP | Proveedores activos, separados por comas. Vacía = el servicio no arranca | **Sí** | `dueno` o `dueno,apikey` |
| `CLIMANCHU_AUTH_DUENO_KIND` | MCP | Tipo del proveedor | **Sí** (si se usa `dueno`) | `oauth_server` |
| `CLIMANCHU_AUTH_DUENO_PASSWORD_HASH` | MCP | Hash scrypt de la contraseña del dueño | **Sí** (o `_PASSWORD`) | `scrypt:32768:8:1:<sal>:<hash>` |
| `CLIMANCHU_AUTH_DUENO_PASSWORD` | MCP | **Solo demos:** contraseña en claro, se convierte en hash al arrancar | alternativa al hash | — |
| `CLIMANCHU_AUTH_DUENO_SESSION_SECRET` | MCP | Firma de la cookie de sesión (≥ 16 caracteres; sin `$` ni comillas). Sin ella, las sesiones se reinician con cada arranque | Recomendada | `<texto aleatorio de 32+ caracteres>` |
| `CLIMANCHU_AUTH_DUENO_DB` | MCP | Base SQLite de clientes y tokens (solo hashes) | No (el compose fija `/data/oauth.db`) | `/data/oauth.db` |
| `CLIMANCHU_AUTH_APIKEY_KIND` / `_KEYS` | MCP | Clave de API opcional (`api_key`; `etiqueta:sha256hex`) | No | `api_key` / `mi-agente:<sha256>` |
| `CLIMANCHU_AUTH_<NOMBRE>_ISSUER`, `_AUDIENCE`, `_JWKS_URL`, `_ALGORITHMS` | MCP | Proveedor `jwt` externo | No | `https://login.ejemplo.org/` |
| `CLIMANCHU_REQUIRED_SCOPE` | MCP | Scope exigido (vacío = no exigir) | No | `climanchu:read` (por defecto) |
| `CLIMANCHU_SOURCE` | MCP | `demo` o `live` | No (el compose fija `demo`) | `demo` |
| `CLIMANCHU_RATE_LIMIT_PER_MIN` | MCP | Solicitudes por minuto por identidad | No | `60` (por defecto) |
| `CLIMANCHU_TTL_S` | MCP | Segundos que se reutiliza el pronóstico calculado | No | `1800` (por defecto) |
| `CLIMANCHU_HOST`, `CLIMANCHU_PORT` | MCP | Dirección y puerto de escucha | No (el compose usa `--host 0.0.0.0 --port 8765`) | `8765` |
| `CLIMANCHU_LOG` | MCP | Nivel de registro | No | `INFO` |
| `CLIMANCHU_DOMAIN` | MCP (etiquetas) | Host para las etiquetas de Traefik del modo «mismo dominio» | Solo en ese modo | `climanchu.tu-dominio.com` |
| `TRAEFIK_ENTRYPOINT`, `TRAEFIK_CERTRESOLVER` | MCP (etiquetas) | Entrypoint y resolutor TLS de las etiquetas | No | `websecure`, `letsencrypt` |
| `OMP_NUM_THREADS`, `MKL_NUM_THREADS` | ambos | Hilos de CPU de PyTorch | No (4 en la app, 2 en el MCP) | `4` |

Nunca pongas valores reales de contraseñas, hashes ni claves en el repositorio ni en la documentación.

## Contraseña del dueño

```bash
python -m climanchu.agent owner hash-password                 # pide la contraseña dos veces (12-128 caracteres) y muestra solo el hash
python -c "import secrets; print(secrets.token_urlsafe(32))"   # secreto de sesión
```

El hash no lleva `$` (Compose lo interpretaría como variable). Para una demo rápida existe `CLIMANCHU_AUTH_DUENO_PASSWORD` en claro, pero
queda visible en el entorno del despliegue: **no la uses en producción**.

## Dos formas de enrutar

### A. Subdominio separado (la usada en producción)

| Host | Servicio | Puerto |
|---|---|---|
| `climanchu.arroz.dev` | `climanchu` | 8501 |
| `climanchu-mcp.arroz.dev` | `climanchu-mcp` | 8765 |

1. Dokploy: *Create Service → Compose*, repositorio `hallzyx/climanchu`, rama `main`, archivo `./docker-compose.yml`.
2. *Domains*: un dominio HTTPS por servicio, como en la tabla.
3. *Environment*: `CLIMANCHU_PUBLIC_URL=https://climanchu-mcp.<tu-dominio>` y las variables del dueño. Esta misma variable hace que la
   página «Conectar un agente» de la app muestre la URL del MCP y no la de la app.
4. *Deploy*. Comprueba: `curl https://climanchu-mcp.<tu-dominio>/health` y
   `curl https://climanchu-mcp.<tu-dominio>/.well-known/oauth-authorization-server`.

### B. Mismo dominio, por rutas (etiquetas del compose)

La app en `/` y el MCP en `<dominio>/mcp`. Las etiquetas de Traefik de `climanchu-mcp` (prioridad 100) envían al MCP las rutas `/mcp`,
`/oauth`, `/authorize`, `/token`, `/register`, `/revoke` y `/.well-known`; todo lo demás va a Streamlit.

1. *Domains*: **un solo dominio**, `climanchu` → 8501, path `/`. No crees dominio para `climanchu-mcp`.
2. *Environment*: `CLIMANCHU_DOMAIN=climanchu.<tu-dominio>` (solo el host) y `CLIMANCHU_PUBLIC_URL=https://climanchu.<tu-dominio>`.
3. Si tu Traefik no usa `websecure` / `letsencrypt`, ajusta `TRAEFIK_ENTRYPOINT` / `TRAEFIK_CERTRESOLVER`.

## Volumen de datos

`climanchu-oauth` se monta en `/data` del MCP y guarda `oauth.db` (clientes registrados y hashes de tokens). **Sin el volumen**, al
reiniciar se pierden las conexiones y Claude debe volver a conectarse. La caché del GFS de la app (`gfs_cache.npz`) vive dentro del
contenedor y se pierde al reiniciarlo (solo importa en modo En vivo).

## Fuera de Dokploy

No ejecutado en esta revisión (sin Docker en el entorno de verificación).

```bash
docker build -t climanchu .
docker run --rm -p 8501:8501 climanchu                                    # app en http://localhost:8501
docker run --rm -p 8765:8765 -e CLIMANCHU_PUBLIC_URL=http://localhost:8765 \
  -e CLIMANCHU_AUTH_PROVIDERS=apikey -e CLIMANCHU_AUTH_APIKEY_KIND=api_key \
  -e CLIMANCHU_AUTH_APIKEY_KEYS=local:<sha256> \
  climanchu python -m climanchu.agent http --host 0.0.0.0 --port 8765      # MCP con clave de API
```

`docker compose up` necesita la red externa: `docker network create dokploy-network`. Aun así, los servicios solo usan `expose`, así
que sin Traefik no son accesibles desde el host.

## Problemas frecuentes

| Síntoma | Causa | Diagnóstico y solución |
|---|---|---|
| `/authorize`, `/token` o `/.well-known/...` devuelven el HTML de Streamlit | Modo «mismo dominio» con solo `/mcp` enrutado al MCP: las rutas OAuth caen en la app | `curl -i https://<dominio>/.well-known/oauth-authorization-server` debe dar JSON. Usa las etiquetas del compose (todas las rutas y prioridad 100) o el modo de subdominio |
| Traefik responde 404 tras cambiar dominios o etiquetas | Traefik no recoge la nueva configuración hasta que el servicio se vuelve a crear | *Redeploy* del compose en Dokploy y volver a probar |
| Claude no completa el login, o la app muestra una URL del conector equivocada | `CLIMANCHU_PUBLIC_URL` no coincide con el origen público real del MCP (falta `https://`, sobra `/mcp`, o apunta al host de la app) | `curl https://<mcp>/.well-known/oauth-protected-resource/mcp`: `resource` debe ser `<CLIMANCHU_PUBLIC_URL>/mcp`. Corrige la variable y redespliega |
| `climanchu-mcp` se reinicia en bucle | Falta `CLIMANCHU_AUTH_PROVIDERS` o `CLIMANCHU_PUBLIC_URL` (falla cerrado) | Registros del contenedor: `ERROR de configuración: ...`. La app sigue funcionando |
| Hash de contraseña inválido al arrancar | El hash tenía `$` o comillas y Compose lo alteró | Regenera con `owner hash-password` (formato sin `$`) y pégalo sin comillas |
| La app no carga o se queda en blanco detrás de otro proxy | Streamlit usa WebSockets (`/_stcore/stream`) | Habilita WebSockets en el proxy (por ejemplo, Cloudflare, que está delante del dominio de producción) |
| Modo En vivo falla | Sin salida a `api.open-meteo.com` o cuota diaria agotada | La app lo avisa en español y vuelve a la demostración |

## Notas

- PyTorch en versión CPU (la de PyPI arrastra CUDA). Ajusta `OMP_NUM_THREADS` / `MKL_NUM_THREADS` a los núcleos del servidor.
- Lo editado en Recursos no se guarda entre sesiones (vive en `st.session_state`).
