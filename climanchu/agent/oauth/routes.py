"""Rutas HTTP de la parte de interfaz del servidor de autorización: login, consentimiento y aplicaciones conectadas."""
from __future__ import annotations

import re
from urllib.parse import urlparse

import anyio
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route

from . import pages
from .passwords import verify_password
from .session import COOKIE, SESION_TTL_S

RID = re.compile(r"^[A-Za-z0-9_-]{20,100}$")
MAX_FORM_BYTES = 4096
CABECERAS = {
    "Cache-Control": "no-store", "Pragma": "no-cache",
    "X-Frame-Options": "DENY",                                   # el consentimiento no puede incrustarse (clickjacking)
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; frame-ancestors 'none'",
    "Referrer-Policy": "same-origin", "X-Content-Type-Options": "nosniff",
}


def _html(cuerpo: str, status: int = 200) -> HTMLResponse:
    return HTMLResponse(cuerpo, status_code=status, headers=CABECERAS)


def _redirigir(url: str) -> RedirectResponse:
    return RedirectResponse(url, status_code=303, headers=CABECERAS)


def _next_valido(n: str | None) -> str:
    """Solo rutas internas del propio servidor de autorización."""
    if isinstance(n, str) and n.startswith("/oauth/") and not n.startswith("//") and len(n) < 400 and not re.search(r"[\\\r\n\x00]", n):
        return n
    return "/oauth/apps"


def ui_routes(provider) -> list[Route]:
    origen = provider.public_url
    seguro = origen.startswith("https://")

    def sesion(request: Request) -> str | None:
        return provider.sesiones.leer(request.cookies.get(COOKIE))

    def origen_ok(request: Request) -> bool:
        """Defensa en profundidad contra CSRF: el POST debe venir de este mismo origen.

        Un navegador envía `Origin` con el origen real. Si falta o vale "null" (ocurre con ciertas políticas de
        referencia y con iframes aislados), solo se acepta si el propio navegador declara `Sec-Fetch-Site: same-origin`
        (cabecera que ninguna página puede falsificar) o si el `Referer` es de este origen.
        """
        o = request.headers.get("origin")
        if o not in (None, "null"):
            return o.rstrip("/") == origen
        if request.headers.get("sec-fetch-site") == "same-origin":
            return True
        ref = request.headers.get("referer")
        return bool(ref) and urlparse(ref)._replace(path="", query="", fragment="").geturl().rstrip("/") == origen

    async def formulario(request: Request) -> dict | None:
        if int(request.headers.get("content-length") or 0) > MAX_FORM_BYTES:
            return None
        if "application/x-www-form-urlencoded" not in request.headers.get("content-type", ""):
            return None
        f = await request.form()
        return {k: v for k, v in f.items() if isinstance(v, str) and len(v) <= 2048}

    def login_html(siguiente: str, error: str | None = None, status: int = 200) -> HTMLResponse:
        return _html(pages.pagina_login(siguiente=siguiente, csrf=provider.sesiones.csrf("login", siguiente), error=error,
                                        bloqueo_s=provider.bloqueo.bloqueado()), status)

    # ------------------------------------------------------------------ login
    async def login_post(request: Request) -> Response:
        f = await formulario(request)
        if f is None or not origen_ok(request):
            return _html(pages.pagina_error("Solicitud no válida", "No se pudo procesar el formulario."), 400)
        siguiente = _next_valido(f.get("next"))
        if not provider.sesiones.csrf_valido(f.get("csrf"), "login", siguiente):
            return _html(pages.pagina_error("Solicitud no válida", "El formulario expiró o no es auténtico. Vuelve a empezar."), 403)
        if provider.bloqueo.bloqueado():
            return login_html(siguiente, status=429)
        ok = await anyio.to_thread.run_sync(verify_password, f.get("password", ""), provider.password_hash)
        if not ok:
            provider.bloqueo.fallo()
            await anyio.sleep(0.3)
            return login_html(siguiente, "Contraseña incorrecta.", 401)
        provider.bloqueo.exito()
        valor, _ = provider.sesiones.nueva()
        r = _redirigir(siguiente)
        r.set_cookie(COOKIE, valor, max_age=SESION_TTL_S, httponly=True, secure=seguro, samesite="lax", path="/oauth")
        return r

    # ------------------------------------------------------------------ consentimiento
    async def consent_get(request: Request) -> Response:
        rid = request.query_params.get("request", "")
        p = provider.almacen.pendiente(rid) if RID.match(rid) else None
        if p is None:
            return _html(pages.pagina_error("Solicitud vencida", "Esta solicitud de conexión no existe o venció. Vuelve a iniciarla desde la aplicación."), 400)
        sid = sesion(request)
        if sid is None:
            return login_html(f"/oauth/consent?request={rid}")
        c = await provider.get_client(p["client_id"])
        if c is None:
            return _html(pages.pagina_error("Aplicación desconocida", "La aplicación no está registrada."), 400)
        host = urlparse(p["redirect_uri"]).netloc
        return _html(pages.pagina_consentimiento(rid=rid, csrf=provider.sesiones.csrf(sid, "consent:" + rid), nombre=c.client_name or "Aplicación sin nombre",
                                                 redirect_uri=p["redirect_uri"], redirect_host=host, scopes=p["scopes"]))

    async def consent_post(request: Request) -> Response:
        f = await formulario(request)
        if f is None or not origen_ok(request):
            return _html(pages.pagina_error("Solicitud no válida", "No se pudo procesar el formulario."), 400)
        rid = f.get("request", "")
        sid = sesion(request)
        if sid is None or not RID.match(rid):
            return _html(pages.pagina_error("Sesión no válida", "Inicia sesión de nuevo."), 401)
        if not provider.sesiones.csrf_valido(f.get("csrf"), sid, "consent:" + rid):
            return _html(pages.pagina_error("Solicitud no válida", "El formulario expiró o no es auténtico."), 403)
        decision = f.get("decision")
        if decision not in ("approve", "deny"):
            return _html(pages.pagina_error("Solicitud no válida", "Decisión no reconocida."), 400)
        url = provider.aprobar(rid) if decision == "approve" else provider.denegar(rid)
        if url is None:
            return _html(pages.pagina_error("Solicitud vencida", "Esta solicitud ya se usó o venció."), 400)
        return _redirigir(url)

    # ------------------------------------------------------------------ aplicaciones conectadas
    async def apps_get(request: Request) -> Response:
        sid = sesion(request)
        if sid is None:
            return login_html("/oauth/apps")
        return _html(pages.pagina_apps(apps=provider.almacen.clientes_con_acceso(), csrf=provider.sesiones.csrf(sid, "apps"),
                                       mensaje=request.query_params.get("m") and "Cambios aplicados."))

    async def apps_revoke(request: Request) -> Response:
        f = await formulario(request)
        sid = sesion(request)
        if f is None or not origen_ok(request) or sid is None or not provider.sesiones.csrf_valido(f.get("csrf"), sid, "apps"):
            return _html(pages.pagina_error("Solicitud no válida", "No se pudo procesar la solicitud."), 403)
        if f.get("all") == "1":
            provider.almacen.revocar_todo()
        elif f.get("client_id"):
            provider.almacen.revocar_cliente(f["client_id"])
        return _redirigir("/oauth/apps?m=1")

    async def logout(request: Request) -> Response:
        f = await formulario(request)
        sid = sesion(request)
        if f is None or not origen_ok(request) or sid is None or not provider.sesiones.csrf_valido(f.get("csrf"), sid, "apps"):
            return _html(pages.pagina_error("Solicitud no válida", "No se pudo procesar la solicitud."), 403)
        r = _redirigir("/oauth/apps")
        r.delete_cookie(COOKIE, path="/oauth")
        return r

    return [Route("/oauth/consent", consent_get, methods=["GET"]), Route("/oauth/consent", consent_post, methods=["POST"]),
            Route("/oauth/login", login_post, methods=["POST"]), Route("/oauth/apps", apps_get, methods=["GET"]),
            Route("/oauth/apps/revoke", apps_revoke, methods=["POST"]), Route("/oauth/logout", logout, methods=["POST"])]
