"""Servidor de autorización de un solo dueño: flujo completo (como lo hace un cliente MCP) y ataques."""
import base64
import hashlib
import json
import re
import secrets
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from climanchu.agent.auth import AuthConfigError, CompositeVerifier, build_providers  # noqa: E402
from climanchu.agent.config import Settings  # noqa: E402
from climanchu.agent.http import build_http_app  # noqa: E402
from climanchu.agent.oauth import pages, passwords  # noqa: E402
from climanchu.agent.oauth.provider import OwnerOAuthProvider, limpiar_nombre, redirect_permitido  # noqa: E402
from climanchu.agent.oauth.session import BloqueoLogin, Sesiones  # noqa: E402
from climanchu.agent.oauth.store import Almacen  # noqa: E402
from climanchu.agent.ratelimit import RateLimiter  # noqa: E402
from climanchu.agent.tools import AgentTools  # noqa: E402
from climanchu.application.forecast_service import ForecastService  # noqa: E402

PUB = "https://mcp.example.com"
AUD = PUB + "/mcp"
CLAVE = "una contraseña larga de prueba"
CB = "https://claude.example.com/api/mcp/auth_callback"
HEAD = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
ORIGEN = {"Origin": PUB}


@pytest.fixture(scope="module")
def hash_pw():
    return passwords.hash_password(CLAVE, n=2**10)         # costo mínimo: solo para que las pruebas sean rápidas


@pytest.fixture(scope="module")
def servicio():
    s = ForecastService("demo")
    s.snapshot()
    return s


class Entorno:
    """Servidor completo en memoria, con un reloj adelantable para probar expiraciones."""

    def __init__(self, hash_pw, servicio, **kw):
        self.offset = 0.0
        reloj = lambda: time.time() + self.offset                                  # noqa: E731
        self.almacen = Almacen(":memory:", reloj)
        self.prov = OwnerOAuthProvider("owner", public_url=PUB, resource_url=AUD, almacen=self.almacen, password_hash=hash_pw,
                                       session_secret=b"s" * 32, reloj=reloj, **kw)
        app = build_http_app(Settings(public_url=PUB, rate_limit_per_min=10_000),
                             AgentTools(servicio, RateLimiter(10_000)), CompositeVerifier([self.prov]))
        self.cm = TestClient(app, base_url=PUB, follow_redirects=False)
        self.c = self.cm.__enter__()

    def cerrar(self):
        self.cm.__exit__(None, None, None)


@pytest.fixture()
def env(hash_pw, servicio):
    e = Entorno(hash_pw, servicio)
    yield e
    e.cerrar()


def pkce():
    v = secrets.token_urlsafe(48)
    return v, base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


def registrar(c, uris=(CB,), nombre="Claude", auth="none"):
    r = c.post("/register", json={"redirect_uris": list(uris), "client_name": nombre, "token_endpoint_auth_method": auth,
                                  "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"], "scope": "climanchu:read"})
    return r


def autorizar(c, cid, challenge, *, uri=CB, state="est", resource=AUD, scope="climanchu:read"):
    q = {"response_type": "code", "client_id": cid, "redirect_uri": uri, "code_challenge": challenge, "code_challenge_method": "S256",
         "state": state, "scope": scope}
    if resource:
        q["resource"] = resource
    return c.get("/authorize", params=q)


def campo(html, nombre):
    m = re.search(rf'name="{nombre}" value="([^"]*)"', html)
    return m.group(1).replace("&amp;", "&") if m else None


def login(c, siguiente, csrf, password=CLAVE):
    return c.post("/oauth/login", data={"next": siguiente, "csrf": csrf, "password": password}, headers=ORIGEN)


def flujo_hasta_consentimiento(env, *, nombre="Claude"):
    c = env.c
    cid = registrar(c, nombre=nombre).json()["client_id"]
    v, ch = pkce()
    r = autorizar(c, cid, ch)
    assert r.status_code == 302, r.text
    consent = r.headers["location"]
    assert consent.startswith(PUB + "/oauth/consent?request=")
    pag = c.get(consent.replace(PUB, ""))                       # sin sesión: pide login
    assert pag.status_code == 200 and 'action="/oauth/login"' in pag.text
    sig = campo(pag.text, "next")
    assert login(c, sig, campo(pag.text, "csrf")).status_code == 303
    return cid, v, consent.replace(PUB, "")


def aprobar(env, consent_path, decision="approve"):
    c = env.c
    pag = c.get(consent_path)
    assert pag.status_code == 200 and 'action="/oauth/consent"' in pag.text
    return c.post("/oauth/consent", data={"request": campo(pag.text, "request"), "csrf": campo(pag.text, "csrf"), "decision": decision}, headers=ORIGEN)


def canjear(c, cid, code, verifier, uri=CB):
    return c.post("/token", data={"grant_type": "authorization_code", "code": code, "redirect_uri": uri, "client_id": cid, "code_verifier": verifier})


def obtener_tokens(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    r = aprobar(env, consent)
    assert r.status_code == 303
    q = parse_qs(urlparse(r.headers["location"]).query)
    assert q["state"] == ["est"] and q["iss"] == [env.prov.issuer]
    t = canjear(env.c, cid, q["code"][0], v)
    assert t.status_code == 200, t.text
    return cid, q["code"][0], v, t.json()


def mcp(c, token, metodo="tools/list", params=None):
    h = dict(HEAD); h["Authorization"] = f"Bearer {token}"
    return c.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 1, "method": metodo, "params": params or {}})


# =========================================================================== el flujo feliz
def test_metadatos_de_autorizacion_y_de_recurso(env):
    m = env.c.get("/.well-known/oauth-authorization-server").json()
    assert m["issuer"].rstrip("/") == PUB and m["code_challenge_methods_supported"] == ["S256"]
    for k in ("authorization_endpoint", "token_endpoint", "registration_endpoint", "revocation_endpoint"):
        assert m[k].startswith(PUB + "/")
    prm = env.c.get("/.well-known/oauth-protected-resource/mcp").json()
    assert [x.rstrip("/") for x in prm["authorization_servers"]] == [PUB] and prm["resource"].rstrip("/") == AUD
    assert env.c.post("/mcp", headers=HEAD, json={}).headers["www-authenticate"].count("resource_metadata=") == 1


def test_el_emisor_es_identico_en_metadatos_recurso_y_retorno(env):
    """RFC 9207/8414: la cadena del emisor debe coincidir exactamente en los tres sitios (clientes estrictos la comparan)."""
    m = env.c.get("/.well-known/oauth-authorization-server").json()["issuer"]
    prm = env.c.get("/.well-known/oauth-protected-resource/mcp").json()["authorization_servers"][0]
    cid, v, consent = flujo_hasta_consentimiento(env)
    iss = parse_qs(urlparse(aprobar(env, consent).headers["location"]).query)["iss"][0]
    assert m == prm == iss == env.prov.issuer


def test_flujo_completo_registro_login_consentimiento_token_y_uso(env):
    cid, code, v, t = obtener_tokens(env)
    assert t["token_type"].lower() == "bearer" and t["access_token"].startswith("cmo_") and t["refresh_token"].startswith("cmr_")
    assert t["expires_in"] == 3600 and t["scope"] == "climanchu:read"
    r = mcp(env.c, t["access_token"])
    assert r.status_code == 200 and "prioridad_de_revision" in r.text
    ok = mcp(env.c, t["access_token"], "tools/call", {"name": "listar_comunidades", "arguments": {}}).json()["result"]["structuredContent"]
    assert any(x["nombre"] == "Huaraz" for x in ok["comunidades"])


def test_la_base_solo_guarda_hashes(env):
    cid, code, v, t = obtener_tokens(env)
    volcado = env.almacen.volcado_secretos_crudos()
    for secreto in (t["access_token"], t["refresh_token"], code, v):
        assert secreto not in volcado
    assert hashlib.sha256(t["access_token"].encode()).hexdigest() in volcado


# =========================================================================== PKCE, código y reuso
def test_canje_con_verificador_incorrecto_falla(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    code = parse_qs(urlparse(aprobar(env, consent).headers["location"]).query)["code"][0]
    assert canjear(env.c, cid, code, pkce()[0]).status_code == 400


def test_un_codigo_solo_se_canjea_una_vez_y_su_reuso_revoca_la_familia(env):
    cid, code, v, t = obtener_tokens(env)
    assert mcp(env.c, t["access_token"]).status_code == 200
    r = canjear(env.c, cid, code, v)                               # reuso del mismo código
    assert r.status_code == 400
    assert mcp(env.c, t["access_token"]).status_code == 401        # y el token emitido con ese código queda revocado


def test_el_codigo_expira_a_los_5_minutos(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    code = parse_qs(urlparse(aprobar(env, consent).headers["location"]).query)["code"][0]
    env.offset = 301
    assert canjear(env.c, cid, code, v).status_code == 400


def test_un_codigo_no_sirve_con_otro_cliente_ni_otra_redirect_uri(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    code = parse_qs(urlparse(aprobar(env, consent).headers["location"]).query)["code"][0]
    otro = registrar(env.c, nombre="Otro").json()["client_id"]
    assert canjear(env.c, otro, code, v).status_code == 400
    assert canjear(env.c, cid, code, v, uri="https://claude.example.com/otra").status_code == 400


# =========================================================================== refresco y expiración
def test_refresco_rota_y_el_reuso_revoca_toda_la_familia(env):
    cid, code, v, t = obtener_tokens(env)
    r1 = env.c.post("/token", data={"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": cid})
    assert r1.status_code == 200
    n = r1.json()
    assert n["access_token"] != t["access_token"] and n["refresh_token"] != t["refresh_token"]
    assert mcp(env.c, n["access_token"]).status_code == 200
    r2 = env.c.post("/token", data={"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": cid})   # reuso del viejo
    assert r2.status_code == 400
    assert mcp(env.c, n["access_token"]).status_code == 401 and env.almacen.contar_tokens() == 0


def test_el_refresco_no_amplia_permisos(env):
    cid, code, v, t = obtener_tokens(env)
    r = env.c.post("/token", data={"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": cid, "scope": "climanchu:read admin"})
    assert r.status_code == 400


def test_el_acceso_expira_a_la_hora_y_el_refresco_a_los_30_dias(env):
    cid, code, v, t = obtener_tokens(env)
    env.offset = 3601
    assert mcp(env.c, t["access_token"]).status_code == 401
    ok = env.c.post("/token", data={"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": cid})
    assert ok.status_code == 200
    env.offset = 3601 + 31 * 86400
    assert env.c.post("/token", data={"grant_type": "refresh_token", "refresh_token": ok.json()["refresh_token"], "client_id": cid}).status_code == 400


def test_revocar_deja_inservible_el_acceso_y_un_cliente_ajeno_no_puede_revocar(env):
    cid, code, v, t = obtener_tokens(env)
    # El SDK valida que la petición traiga el campo client_secret (vacío en un cliente público).
    otro = registrar(env.c, nombre="Otro").json()["client_id"]
    assert env.c.post("/revoke", data={"token": t["access_token"], "client_id": otro, "client_secret": ""}).status_code == 200
    assert mcp(env.c, t["access_token"]).status_code == 200                   # el ajeno NO logró revocar
    assert env.c.post("/revoke", data={"token": t["refresh_token"], "client_id": cid, "client_secret": ""}).status_code == 200
    assert mcp(env.c, t["access_token"]).status_code == 401                   # el dueño del token sí


# =========================================================================== registro de clientes y redirecciones
@pytest.mark.parametrize("uri", ["http://evil.example.com/cb", "javascript:alert(1)", "https://a.example.com/x#frag", "https://u:p@a.example.com/",
                                 "myapp://callback", "data:text/html,hi"])
def test_registro_rechaza_redirecciones_peligrosas(env, uri):
    assert registrar(env.c, uris=(uri,)).status_code == 400


def test_registro_acepta_https_y_loopback(env):
    for uri in (CB, "http://localhost:53124/callback", "http://127.0.0.1:9/cb"):
        assert registrar(env.c, uris=(uri,)).status_code == 201


def test_registro_con_demasiadas_redirecciones_o_con_scope_ajeno(env):
    assert registrar(env.c, uris=[f"https://a.example.com/{i}" for i in range(11)]).status_code == 400
    r = env.c.post("/register", json={"redirect_uris": [CB], "scope": "admin", "token_endpoint_auth_method": "none"})
    assert r.status_code == 400


def test_el_registro_anonimo_tiene_limite_de_frecuencia(env):
    codigos = [registrar(env.c).status_code for _ in range(22)]
    assert codigos[:20] == [201] * 20 and codigos[20:] == [400, 400]
    env.offset = 3601                                                    # pasa la hora: se puede registrar de nuevo
    assert registrar(env.c).status_code == 201


def test_las_solicitudes_de_autorizacion_en_curso_tienen_tope(hash_pw, servicio, monkeypatch):
    import climanchu.agent.oauth.store as st
    monkeypatch.setattr(st, "MAX_PENDIENTES", 2)
    e = Entorno(hash_pw, servicio)
    try:
        cid = registrar(e.c).json()["client_id"]
        _, ch = pkce()
        resp = [autorizar(e.c, cid, ch) for _ in range(3)]
        assert [("/oauth/consent" in r.headers["location"]) for r in resp] == [True, True, False]
        assert "temporarily_unavailable" in resp[2].headers["location"]
    finally:
        e.cerrar()


def test_el_registro_tiene_tope_de_clientes(hash_pw, servicio, monkeypatch):
    import climanchu.agent.oauth.store as st
    monkeypatch.setattr(st, "MAX_CLIENTES", 3)
    e = Entorno(hash_pw, servicio)
    try:
        assert [registrar(e.c).status_code for _ in range(4)] == [201, 201, 201, 400]
    finally:
        e.cerrar()


def test_authorize_rechaza_cliente_desconocido_redirect_no_registrada_y_pkce_ausente(env):
    _, ch = pkce()
    assert autorizar(env.c, "no-existe", ch).status_code == 400
    cid = registrar(env.c).json()["client_id"]
    assert autorizar(env.c, cid, ch, uri="https://atacante.example.com/cb").status_code == 400
    r = env.c.get("/authorize", params={"response_type": "code", "client_id": cid, "redirect_uri": CB})
    assert r.status_code in (302, 400) and "request=" not in r.headers.get("location", "")


def test_authorize_rechaza_recurso_ajeno_y_scope_ajeno(env):
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    for kw in ({"resource": "https://otro.example.com/mcp"}, {"scope": "admin"}):
        r = autorizar(env.c, cid, ch, **kw)
        assert r.status_code == 302 and "error=" in r.headers["location"] and "/oauth/consent" not in r.headers["location"]


# =========================================================================== login, sesión, CSRF
def test_login_incorrecto_no_da_sesion_y_se_bloquea_tras_5_fallos(env):
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    consent = autorizar(env.c, cid, ch).headers["location"].replace(PUB, "")
    pag = env.c.get(consent)
    sig, csrf = campo(pag.text, "next"), campo(pag.text, "csrf")
    for _ in range(5):
        r = login(env.c, sig, csrf, "contraseña equivocada")
        assert r.status_code == 401 and COOKIE_NAME not in r.headers.get("set-cookie", "")
    assert login(env.c, sig, csrf, CLAVE).status_code == 429          # bloqueado aunque ahora acierte
    env.prov.bloqueo._hasta = 0.0                                      # pasa el tiempo de bloqueo
    assert login(env.c, sig, csrf, CLAVE).status_code == 303


COOKIE_NAME = "climanchu_owner"


def test_la_cookie_de_sesion_es_httponly_secure_y_acotada(env):
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    consent = autorizar(env.c, cid, ch).headers["location"].replace(PUB, "")
    pag = env.c.get(consent)
    r = login(env.c, campo(pag.text, "next"), campo(pag.text, "csrf"))
    sc = r.headers["set-cookie"].lower()
    assert "httponly" in sc and "secure" in sc and "samesite=lax" in sc and "path=/oauth" in sc


def test_post_sin_csrf_o_con_origen_ajeno_se_rechaza(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    pag = env.c.get(consent)
    rid, csrf = campo(pag.text, "request"), campo(pag.text, "csrf")
    mal = [dict(csrf="falso"), dict(csrf=""), dict(request="x" * 30)]
    for cambio in mal:
        d = {"request": rid, "csrf": csrf, "decision": "approve", **cambio}
        assert env.c.post("/oauth/consent", data=d, headers=ORIGEN).status_code in (401, 403, 400)
    d = {"request": rid, "csrf": csrf, "decision": "approve"}
    assert env.c.post("/oauth/consent", data=d, headers={"Origin": "https://atacante.example.net"}).status_code == 400
    assert env.c.post("/oauth/consent", data=d).status_code == 400                    # sin Origin ni Referer
    assert env.c.post("/oauth/consent", data=d, headers={"Referer": PUB + "/oauth/consent"}).status_code == 303   # Referer válido


def test_origen_null_de_un_navegador_real_se_acepta_solo_si_es_del_mismo_origen(env):
    """Regresión: con Referrer-Policy no-referrer los navegadores envían 'Origin: null'. Debe aceptarse SOLO si el propio
    navegador declara Sec-Fetch-Site: same-origin; un iframe aislado de otro sitio también envía 'null' y no debe pasar."""
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    consent = autorizar(env.c, cid, ch).headers["location"].replace(PUB, "")
    pag = env.c.get(consent)
    d = {"next": campo(pag.text, "next"), "csrf": campo(pag.text, "csrf"), "password": CLAVE}
    assert env.c.post("/oauth/login", data=d, headers={"Origin": "null", "Sec-Fetch-Site": "cross-site"}).status_code == 400
    assert env.c.post("/oauth/login", data=d, headers={"Origin": "null"}).status_code == 400                      # sin otra señal
    assert env.c.post("/oauth/login", data=d, headers={"Origin": "null", "Referer": "https://atacante.example.net/x"}).status_code == 400
    assert env.c.post("/oauth/login", data=d, headers={"Sec-Fetch-Site": "same-site"}).status_code == 400
    assert env.c.post("/oauth/login", data=d, headers={"Origin": "null", "Sec-Fetch-Site": "same-origin"}).status_code == 303
    assert env.c.post("/oauth/login", data={**d, "password": "mal"}, headers={"Origin": "https://atacante.example.net", "Sec-Fetch-Site": "same-origin"}).status_code == 400


def test_un_token_csrf_de_otra_solicitud_no_sirve(env):
    cid, v, c1 = flujo_hasta_consentimiento(env)
    _, ch = pkce()
    c2 = autorizar(env.c, cid, ch).headers["location"].replace(PUB, "")
    p1, p2 = env.c.get(c1), env.c.get(c2)
    d = {"request": campo(p2.text, "request"), "csrf": campo(p1.text, "csrf"), "decision": "approve"}
    assert env.c.post("/oauth/consent", data=d, headers=ORIGEN).status_code == 403


def test_sin_sesion_no_se_puede_aprobar(env):
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    consent = autorizar(env.c, cid, ch).headers["location"].replace(PUB, "")
    rid = parse_qs(urlparse(consent).query)["request"][0]
    r = env.c.post("/oauth/consent", data={"request": rid, "csrf": "x", "decision": "approve"}, headers=ORIGEN)
    assert r.status_code == 401


def test_rechazar_devuelve_access_denied_y_no_emite_codigo(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    loc = aprobar(env, consent, "deny").headers["location"]
    q = parse_qs(urlparse(loc).query)
    assert q["error"] == ["access_denied"] and q["state"] == ["est"] and "code" not in q
    assert env.almacen.contar_tokens() == 0


def test_una_solicitud_se_consume_y_vence(env):
    cid, v, consent = flujo_hasta_consentimiento(env)
    assert aprobar(env, consent).status_code == 303
    assert env.c.get(consent).status_code == 400                       # ya consumida
    cid2 = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    c2 = autorizar(env.c, cid2, ch).headers["location"].replace(PUB, "")
    env.offset = 601
    assert env.c.get(c2).status_code == 400


def test_la_sesion_vence_y_cambiar_la_contrasena_la_invalida(hash_pw):
    t = [1000.0]
    s = Sesiones(b"k" * 32, hash_pw, lambda: t[0])
    valor, sid = s.nueva()
    assert s.leer(valor) == sid and s.leer(valor + "x") is None and s.leer(None) is None and s.leer("a.b.c") is None
    t[0] += 12 * 3600 + 1
    assert s.leer(valor) is None
    t[0] = 1000.0
    otra = Sesiones(b"k" * 32, passwords.hash_password("otra contraseña distinta", n=2**10), lambda: t[0])
    assert otra.leer(valor) is None


def test_bloqueo_de_login_unidad():
    t = [0.0]
    b = BloqueoLogin(max_fallos=3, bloqueo_s=60, reloj=lambda: t[0])
    assert b.bloqueado() == 0
    for _ in range(3):
        b.fallo()
    assert b.bloqueado() > 0
    t[0] = 61
    assert b.bloqueado() == 0
    b.fallo(); b.exito(); b.fallo(); b.fallo()
    assert b.bloqueado() == 0                                           # un acierto reinicia la cuenta


# =========================================================================== escape, cabeceras, XSS
def test_el_nombre_del_cliente_no_permite_inyectar_html(env):
    cid, v, consent = flujo_hasta_consentimiento(env, nombre='<script>alert(1)</script><img src=x onerror=alert(2)>')
    html = env.c.get(consent).text
    assert "<script>alert(1)" not in html and "<img src=x" not in html and "&lt;script&gt;" in html


def test_las_paginas_llevan_cabeceras_anti_clickjacking_y_sin_cache(env):
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    r = env.c.get(autorizar(env.c, cid, ch).headers["location"].replace(PUB, ""))
    h = {k.lower(): v for k, v in r.headers.items()}
    assert h["x-frame-options"] == "DENY" and "frame-ancestors 'none'" in h["content-security-policy"]
    assert "no-store" in h["cache-control"] and h["referrer-policy"] == "same-origin"
    assert "script-src" not in h["content-security-policy"] and "default-src 'none'" in h["content-security-policy"]


def test_las_paginas_no_usan_javascript_ni_recursos_externos():
    for html in (pages.pagina_login(siguiente="/oauth/apps", csrf="c"), pages.pagina_consentimiento(rid="r" * 30, csrf="c", nombre="n", redirect_uri="https://a/b", redirect_host="a", scopes=["x"]),
                 pages.pagina_apps(apps=[], csrf="c"), pages.pagina_error("t", "d")):
        assert "<script" not in html.lower() and "http://" not in html and "https://" not in html.replace("https://a/b", "")
        assert 'href="http' not in html and 'src="http' not in html


def test_contrato_de_campos_de_los_formularios():
    c = pages.pagina_consentimiento(rid="r" * 30, csrf="TOK", nombre="n", redirect_uri="https://a/b", redirect_host="a", scopes=["x"])
    for frag in ('method="post"', 'action="/oauth/consent"', 'name="request"', 'name="csrf" value="TOK"', 'name="decision" value="approve"', 'name="decision" value="deny"'):
        assert frag in c
    lg = pages.pagina_login(siguiente="/oauth/apps", csrf="TOK")
    for frag in ('action="/oauth/login"', 'name="password"', 'type="password"', 'name="next"', 'name="csrf" value="TOK"', 'autocomplete="current-password"'):
        assert frag in lg
    ap = pages.pagina_apps(apps=[{"client_id": "cid1", "nombre": "N", "ultimo": 1700000000}], csrf="TOK")
    for frag in ('action="/oauth/apps/revoke"', 'name="client_id" value="cid1"', 'name="all" value="1"', 'action="/oauth/logout"'):
        assert frag in ap


def test_next_solo_permite_rutas_internas(env):
    cid = registrar(env.c).json()["client_id"]
    _, ch = pkce()
    consent = autorizar(env.c, cid, ch).headers["location"].replace(PUB, "")
    pag = env.c.get(consent)
    for malo in ("https://atacante.example.com/", "//atacante.example.com/", "/otra/ruta", "/oauth/\\evil"):
        from climanchu.agent.oauth.routes import _next_valido
        assert _next_valido(malo) == "/oauth/apps"
    r = login(env.c, "https://atacante.example.com/", env.prov.sesiones.csrf("login", "/oauth/apps"))
    assert r.status_code == 303 and r.headers["location"] == "/oauth/apps"


# =========================================================================== aplicaciones conectadas
def test_pagina_de_aplicaciones_lista_y_revoca(env):
    cid, code, v, t = obtener_tokens(env)
    pag = env.c.get("/oauth/apps")
    assert pag.status_code == 200 and "Claude" in pag.text and f'value="{cid}"' in pag.text
    r = env.c.post("/oauth/apps/revoke", data={"csrf": campo(pag.text, "csrf"), "client_id": cid}, headers=ORIGEN)
    assert r.status_code == 303 and mcp(env.c, t["access_token"]).status_code == 401
    assert "No hay aplicaciones conectadas" in env.c.get("/oauth/apps").text


def test_revocar_todas_y_cerrar_sesion(env):
    cid, code, v, t = obtener_tokens(env)
    pag = env.c.get("/oauth/apps")
    csrf = campo(pag.text, "csrf")
    assert env.c.post("/oauth/apps/revoke", data={"csrf": csrf, "all": "1"}, headers=ORIGEN).status_code == 303
    assert mcp(env.c, t["access_token"]).status_code == 401
    assert env.c.post("/oauth/logout", data={"csrf": csrf}, headers=ORIGEN).status_code == 303
    assert 'action="/oauth/login"' in env.c.get("/oauth/apps").text         # sin sesión vuelve al login


def test_apps_sin_sesion_pide_login_y_revocar_sin_csrf_falla(env):
    assert 'action="/oauth/login"' in env.c.get("/oauth/apps").text
    assert env.c.post("/oauth/apps/revoke", data={"all": "1", "csrf": "x"}, headers=ORIGEN).status_code == 403


# =========================================================================== lo que NO debe aceptar el /mcp
def test_el_acceso_a_mcp_exige_token_valido_y_del_recurso_correcto(env):
    assert mcp(env.c, "cmo_inventado").status_code == 401
    cid, code, v, t = obtener_tokens(env)
    assert mcp(env.c, t["refresh_token"]).status_code == 401              # un token de refresco no abre /mcp


def test_un_token_de_otro_recurso_no_se_acepta(env):
    cid, code, v, t = obtener_tokens(env)
    env.almacen._x("UPDATE tokens SET resource=? WHERE tipo='access'", "https://otro.example.com/mcp")
    assert mcp(env.c, t["access_token"]).status_code == 401


# =========================================================================== contraseña, configuración y fábrica
def test_hash_de_contrasena_verifica_y_rechaza_manipulaciones(hash_pw):
    assert passwords.verify_password(CLAVE, hash_pw) and not passwords.verify_password(CLAVE + "x", hash_pw)
    assert not passwords.verify_password("", hash_pw) and not passwords.verify_password("x" * 1000, hash_pw)
    for malo in ("", "scrypt", "md5:1:2:3:a:b", "scrypt:33554432:8:1:AAAAAAAAAAAAAAAA:AAAAAAAAAAAAAAAAAAAAAAAA",   # costo desmedido
                 "scrypt:1000:8:1:AAAAAAAAAAAAAAAA:AAAAAAAAAAAAAAAAAAAAAAAA", "scrypt:1024:8:1:!!!!:AAAA",
                 "scrypt$1024$8$1$AAAAAAAAAAAAAAAA$AAAAAAAAAAAAAAAAAAAAAAAA"):                                  # formato antiguo con '$'
        assert passwords.verify_password(CLAVE, malo) is False
        with pytest.raises(AuthConfigError):
            passwords.parse_hash(malo)


@pytest.mark.parametrize("pw", ["", "corta", "x" * 129, None, 123])
def test_la_contrasena_debe_tener_12_a_128_caracteres(pw):
    with pytest.raises(AuthConfigError):
        passwords.hash_password(pw)


def test_el_hash_sobrevive_a_archivos_env_y_compose(hash_pw):
    """Sin '$' (Compose lo interpreta como variable y corrompería el hash) ni comillas, espacios o saltos de línea."""
    assert not any(c in hash_pw for c in "$'\" \n\r\\`+/=#")
    assert passwords.verify_password(CLAVE, hash_pw)


def test_dos_hashes_de_la_misma_contrasena_son_distintos(hash_pw):
    assert passwords.hash_password(CLAVE, n=2**10) != hash_pw


def test_el_proveedor_falla_cerrado_con_configuracion_insegura(hash_pw):
    base = dict(public_url=PUB, resource_url=AUD, almacen=Almacen(":memory:"), password_hash=hash_pw, session_secret=b"s" * 32)
    OwnerOAuthProvider("o", **base)
    for cambio in (dict(public_url="http://mcp.example.com"), dict(password_hash="no-es-un-hash"), dict(session_secret=b"corto"),
                   dict(public_url=""), dict(resource_url="")):
        with pytest.raises(AuthConfigError):
            OwnerOAuthProvider("o", **{**base, **cambio})
    OwnerOAuthProvider("o", **{**base, "public_url": "http://localhost:8765", "resource_url": "http://localhost:8765/mcp"})


def test_build_providers_crea_el_servidor_desde_el_entorno(hash_pw, tmp_path):
    env = {"CLIMANCHU_AUTH_PROVIDERS": "dueno", "CLIMANCHU_AUTH_DUENO_KIND": "oauth_server", "CLIMANCHU_AUTH_DUENO_PASSWORD_HASH": hash_pw,
           "CLIMANCHU_AUTH_DUENO_SESSION_SECRET": "x" * 32, "CLIMANCHU_AUTH_DUENO_DB": str(tmp_path / "o.db")}
    ps = build_providers(env, AUD)
    assert ps[0].kind == "oauth_server" and ps[0].issuer.rstrip("/") == PUB and (tmp_path / "o.db").exists()
    assert oct((tmp_path / "o.db").stat().st_mode & 0o777) == "0o600"
    with pytest.raises(AuthConfigError, match="PASSWORD_HASH"):
        build_providers({**env, "CLIMANCHU_AUTH_DUENO_PASSWORD_HASH": ""}, AUD)
    with pytest.raises(AuthConfigError, match="CLIMANCHU_PUBLIC_URL"):
        build_providers(env, None)


def test_utilidades_de_validacion():
    assert redirect_permitido(CB) and redirect_permitido("http://localhost:1/cb") and not redirect_permitido("http://evil.com/cb")
    assert limpiar_nombre("A‮B\x00C") == "ABC" and limpiar_nombre("") == "Aplicación sin nombre" and len(limpiar_nombre("x" * 500)) == 80


def test_contrasena_en_claro_solo_como_atajo_de_demo(tmp_path):
    from climanchu.agent.oauth.passwords import verify_password
    env = {"CLIMANCHU_AUTH_PROVIDERS": "dueno", "CLIMANCHU_AUTH_DUENO_KIND": "oauth_server", "CLIMANCHU_AUTH_DUENO_PASSWORD": "demo-clave-larga-123",
           "CLIMANCHU_AUTH_DUENO_SESSION_SECRET": "x" * 32, "CLIMANCHU_AUTH_DUENO_DB": str(tmp_path / "o.db")}
    p = build_providers(env, AUD)[0]
    assert p.password_hash.startswith("scrypt:") and "demo-clave-larga-123" not in p.password_hash
    assert verify_password("demo-clave-larga-123", p.password_hash) and not verify_password("otra-clave-larga-1", p.password_hash)
    with pytest.raises(AuthConfigError):                                     # demasiado corta: falla cerrado
        build_providers({**env, "CLIMANCHU_AUTH_DUENO_PASSWORD": "corta"}, AUD)
    with pytest.raises(AuthConfigError, match="PASSWORD"):                   # sin ninguna de las dos
        build_providers({k: v for k, v in env.items() if k != "CLIMANCHU_AUTH_DUENO_PASSWORD"}, AUD)
