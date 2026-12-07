"""Servidor MCP completo en memoria: autenticación, metadatos OAuth, herramientas y límites."""
import json
import sys
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from climanchu.agent.auth import AuthConfigError, CompositeVerifier, JWTProvider, StaticKeyProvider, nueva_clave  # noqa: E402
from climanchu.agent.config import Settings  # noqa: E402
from climanchu.agent.http import build_http_app  # noqa: E402
from climanchu.agent.ratelimit import RateLimiter, RateLimitExceeded  # noqa: E402
from climanchu.agent.tools import AgentTools  # noqa: E402
from climanchu.application.forecast_service import ForecastService  # noqa: E402

PUB = "https://mcp.example.com"
ISS, AUD = "https://idp.example.com/realms/climanchu", PUB + "/mcp"
HEAD = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


@pytest.fixture(scope="module")
def llave():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(scope="module")
def servicio():
    s = ForecastService("demo")
    s.snapshot()                                   # una sola vez (el modelo tarda unos segundos)
    return s


def jwks(llave):
    d = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(llave.public_key())); d.update(kid="k1")
    return {"keys": [d]}


def tok(llave, *, aud=AUD, iss=ISS, scope="climanchu:read", exp=3600):
    return jwt.encode({"iss": iss, "aud": aud, "sub": "u1", "azp": "claude", "scope": scope, "exp": int(time.time()) + exp},
                      llave, algorithm="RS256", headers={"kid": "k1"})


@pytest.fixture(scope="module")
def clave_api():
    return nueva_clave("agente")


@pytest.fixture(scope="module")
def cliente(llave, servicio, clave_api):
    async def fetch():
        return jwks(llave)
    ver = CompositeVerifier([JWTProvider("claude", ISS, AUD, jwks_fetcher=fetch), StaticKeyProvider("apikey", [clave_api[1]])])
    s = Settings(public_url=PUB, port=8765, rate_limit_per_min=1000)
    app = build_http_app(s, AgentTools(servicio, RateLimiter(1000)), ver)
    with TestClient(app, base_url=PUB) as c:
        yield c


def rpc(c, token, metodo, params=None, id_=1):
    h = dict(HEAD)
    if token:
        h["Authorization"] = f"Bearer {token}"
    return c.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": id_, "method": metodo, "params": params or {}})


INIT = {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}


# --------------------------------------------------------------------------- acceso
def test_sin_credenciales_es_401_con_metadatos_para_iniciar_oauth(cliente):
    r = rpc(cliente, None, "initialize", INIT)
    assert r.status_code == 401
    wa = r.headers["www-authenticate"]
    assert wa.startswith("Bearer") and 'error="invalid_token"' in wa
    assert f'resource_metadata="{PUB}/.well-known/oauth-protected-resource/mcp"' in wa
    assert r.headers["cache-control"] == "no-store"


def test_los_metadatos_de_recurso_listan_los_emisores_y_no_requieren_login(cliente):
    r = cliente.get("/.well-known/oauth-protected-resource/mcp")
    assert r.status_code == 200
    m = r.json()
    assert m["resource"].rstrip("/") == AUD and [x.rstrip("/") for x in m["authorization_servers"]] == [ISS]
    assert m["scopes_supported"] == ["climanchu:read"] and m["bearer_methods_supported"] == ["header"]


def test_health_es_publico_y_no_expone_datos(cliente):
    r = cliente.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


@pytest.mark.parametrize("encabezado", ["Basic abc", "Bearer", "Bearer ", "bearer", "Token abc", ""])
def test_encabezados_de_autorizacion_malformados(cliente, encabezado):
    h = dict(HEAD); h["Authorization"] = encabezado
    r = cliente.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": INIT})
    assert r.status_code == 401


def test_token_con_audiencia_o_emisor_incorrectos_es_401(cliente, llave):
    assert rpc(cliente, tok(llave, aud="https://otro.example.com/mcp"), "initialize", INIT).status_code == 401
    assert rpc(cliente, tok(llave, iss="https://malo.example.com"), "initialize", INIT).status_code == 401
    assert rpc(cliente, tok(llave, exp=-10), "initialize", INIT).status_code == 401


def test_token_sin_el_scope_requerido_es_403(cliente, llave):
    r = rpc(cliente, tok(llave, scope="otro"), "initialize", INIT)
    assert r.status_code == 403 and 'error="insufficient_scope"' in r.headers["www-authenticate"]


def test_host_no_permitido_se_rechaza(cliente, llave):
    h = dict(HEAD); h["Authorization"] = f"Bearer {tok(llave)}"; h["Host"] = "atacante.example.net"
    r = cliente.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": INIT})
    assert r.status_code in (400, 403, 421)


# --------------------------------------------------------------------------- protocolo y herramientas
def test_oauth_inicializa_y_lista_las_herramientas_de_solo_lectura(cliente, llave):
    t = tok(llave)
    r = rpc(cliente, t, "initialize", INIT)
    assert r.status_code == 200 and r.json()["result"]["serverInfo"]["name"] == "climanchu"
    assert "REVISIÓN" in r.json()["result"]["instructions"]
    lst = rpc(cliente, t, "tools/list", id_=2).json()["result"]["tools"]
    nombres = {x["name"] for x in lst}
    assert nombres == {"listar_comunidades", "prioridad_de_revision", "comparar_con_global", "pronostico_comunidad",
                       "calcular_requerimiento_abrigo"}
    for x in lst:
        assert x["annotations"]["readOnlyHint"] is True and x["annotations"]["destructiveHint"] is False


def test_la_clave_de_api_tambien_funciona(cliente, clave_api):
    r = rpc(cliente, clave_api[0], "tools/call", {"name": "listar_comunidades", "arguments": {}})
    assert r.status_code == 200
    datos = r.json()["result"]["structuredContent"]
    assert {c["nombre"] for c in datos["comunidades"]} >= {"Huaraz", "Chavín de Huántar"} and datos["meta"]["es_demostracion"] is True


def test_prioridad_de_revision_conserva_las_reglas_y_los_avisos(cliente, llave):
    r = rpc(cliente, tok(llave), "tools/call", {"name": "prioridad_de_revision", "arguments": {"horas_ventana": 24, "desde_hora": 0}})
    d = r.json()["result"]["structuredContent"]
    assert d["comunidades"][0]["puesto"] == 1 and d["comunidades"][0]["nivel"] in ("rojo", "ambar", "verde", "pendiente")
    assert d["meta"]["aviso_demostracion"].startswith("DATOS DE DEMOSTRACIÓN")
    assert any("decisión final" in a.lower() for a in d["avisos"])
    assert d["margen_de_error_del_modelo"]["temperatura_c"] == 0.8
    texto = json.dumps(d, ensure_ascii=False).lower()
    assert "sin riesgo" not in texto and "debe evacuar" not in texto
    assert sum(d["resumen"]["cantidad_por_nivel"].values()) == len(d["comunidades"]) == 6


def test_el_resultado_coincide_con_el_de_la_interfaz(cliente, llave, servicio):
    """Misma función de dominio que usa la app: el agente y la persona ven lo mismo."""
    from climanchu.application.prioridad import evaluar_prioridad
    snap = servicio.snapshot()
    esperado = [d["evaluacion"].nombre for d in evaluar_prioridad(snap.series, snap.forecast.times, 0, 24).ordenadas]
    r = rpc(cliente, tok(llave), "tools/call", {"name": "prioridad_de_revision", "arguments": {}})
    assert [c["comunidad"] for c in r.json()["result"]["structuredContent"]["comunidades"]] == esperado


def test_errores_de_entrada_se_devuelven_como_error_de_herramienta(cliente, llave):
    for args in ({"horas_ventana": 2}, {"horas_ventana": 24, "desde_hora": 9999}, {"horas_ventana": "mucho"}):
        r = rpc(cliente, tok(llave), "tools/call", {"name": "prioridad_de_revision", "arguments": args}).json()
        assert "error" in r or r["result"].get("isError") is True
    r = rpc(cliente, tok(llave), "tools/call", {"name": "pronostico_comunidad", "arguments": {"comunidad": "Narnia"}}).json()
    assert r["result"]["isError"] is True and "Disponibles" in json.dumps(r, ensure_ascii=False)


def test_calculadora_de_abrigo_respeta_pendientes_y_el_ejemplo_de_la_propuesta(cliente, llave):
    args = {"comunidades": [{"nombre": n, "afectadas": 50, "damnificadas": 0, "alojamiento": "basico"} for n in "ABC"],
            "inventario": {"disponible": {"frazada": 100}}}
    d = rpc(cliente, tok(llave), "tools/call", {"name": "calcular_requerimiento_abrigo", "arguments": args}).json()["result"]["structuredContent"]
    assert d["faltantes"]["frazada"]["requerido"] == 150 and d["faltantes"]["frazada"]["faltante"] == 50
    args["comunidades"].append({"nombre": "D", "afectadas": 40})          # damnificadas omitidas = no registrado
    d2 = rpc(cliente, tok(llave), "tools/call", {"name": "calcular_requerimiento_abrigo", "arguments": args}).json()["result"]["structuredContent"]
    assert d2["faltantes"]["frazada"]["incompleto"] is True and "D" in d2["faltantes"]["frazada"]["comunidades_pendientes"]
    malo = {"comunidades": [{"nombre": "A", "afectadas": -5}]}
    r = rpc(cliente, tok(llave), "tools/call", {"name": "calcular_requerimiento_abrigo", "arguments": malo}).json()
    assert "error" in r or r["result"].get("isError") is True             # el esquema rechaza negativos


def test_el_recurso_de_metodologia_declara_que_los_umbrales_no_son_oficiales(cliente, llave):
    r = rpc(cliente, tok(llave), "resources/read", {"uri": "climanchu://metodologia"}).json()
    texto = r["result"]["contents"][0]["text"]
    assert "NO una norma oficial" in texto and "pendiente" in texto.lower()


# --------------------------------------------------------------------------- configuración insegura y límites
def test_http_sin_autenticacion_se_niega_a_arrancar(servicio):
    with pytest.raises(AuthConfigError, match="sin proveedores"):
        build_http_app(Settings(), AgentTools(servicio), CompositeVerifier([]))
    with pytest.raises(AuthConfigError, match="solo se permite en 127.0.0.1"):
        build_http_app(Settings(host="0.0.0.0"), AgentTools(servicio), None, permitir_sin_autenticacion=True)
    build_http_app(Settings(), AgentTools(servicio), None, permitir_sin_autenticacion=True)    # localhost: permitido


def test_con_autenticacion_exige_url_publica(servicio, clave_api):
    ver = CompositeVerifier([StaticKeyProvider("apikey", [clave_api[1]])])
    with pytest.raises(AuthConfigError, match="CLIMANCHU_PUBLIC_URL"):
        build_http_app(Settings(), AgentTools(servicio), ver)


def test_solo_claves_de_api_no_publica_metadatos_oauth(servicio, clave_api):
    ver = CompositeVerifier([StaticKeyProvider("apikey", [clave_api[1]])])
    app = build_http_app(Settings(public_url=PUB), AgentTools(servicio), ver)
    with TestClient(app, base_url=PUB) as c:
        assert c.get("/.well-known/oauth-protected-resource/mcp").status_code == 404
        r = c.post("/mcp", headers=HEAD, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": INIT})
        assert r.status_code == 401 and "resource_metadata" not in r.headers["www-authenticate"]


def test_limite_de_uso_por_identidad(servicio, clave_api):
    ver = CompositeVerifier([StaticKeyProvider("apikey", [clave_api[1]])])
    app = build_http_app(Settings(public_url=PUB, rate_limit_per_min=2), AgentTools(servicio, RateLimiter(2)), ver)
    with TestClient(app, base_url=PUB) as c:
        h = dict(HEAD); h["Authorization"] = f"Bearer {clave_api[0]}"
        res = [c.post("/mcp", headers=h, json={"jsonrpc": "2.0", "id": i, "method": "tools/call",
                       "params": {"name": "listar_comunidades", "arguments": {}}}).json()["result"] for i in range(3)]
    assert res[0].get("isError") is not True and res[1].get("isError") is not True
    assert res[2]["isError"] is True and "Límite" in json.dumps(res[2], ensure_ascii=False)


def test_rate_limiter_ventana_deslizante():
    t = [0.0]
    rl = RateLimiter(2, ventana_s=60, reloj=lambda: t[0])
    rl.check("a"); rl.check("a")
    with pytest.raises(RateLimitExceeded):
        rl.check("a")
    rl.check("b")                                   # otra identidad no se ve afectada
    t[0] = 61.0
    rl.check("a")                                   # la ventana se desliza


def test_configuracion_desde_el_entorno_valida_los_valores():
    s = Settings.from_env({"CLIMANCHU_PUBLIC_URL": "https://mcp.example.com/", "CLIMANCHU_SOURCE": "LIVE"})
    assert s.resource_url == "https://mcp.example.com/mcp" and s.fuente == "live"
    for env in ({"CLIMANCHU_PUBLIC_URL": "http://mcp.example.com"}, {"CLIMANCHU_PUBLIC_URL": "https://x.com/ruta"},
                {"CLIMANCHU_SOURCE": "otro"}, {"CLIMANCHU_PORT": "abc"}, {"CLIMANCHU_PORT": "70000"},
                {"CLIMANCHU_RATE_LIMIT_PER_MIN": "0"}):
        with pytest.raises(AuthConfigError):
            Settings.from_env(env)
