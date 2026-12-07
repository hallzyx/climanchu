"""Seguridad de la autenticación del servidor para agentes: claves de API y OAuth/OIDC (JWT)."""
import asyncio
import json
import sys
import time
from pathlib import Path

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec, rsa

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from climanchu.agent.auth import (  # noqa: E402
    AuthConfigError, CompositeVerifier, JWTProvider, StaticKeyProvider, build_providers, nueva_clave,
)

ISS, AUD = "https://idp.example.com/realms/climanchu", "https://mcp.example.com/mcp"


def run(coro):
    return asyncio.run(coro)


@pytest.fixture(scope="module")
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture(scope="module")
def otra_rsa():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jwks_de(*claves_y_kid):
    keys = []
    for key, kid in claves_y_kid:
        d = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        d.update(kid=kid, use="sig", alg="RS256")
        keys.append(d)
    return {"keys": keys}


def token(key, kid="k1", *, alg="RS256", iss=ISS, aud=AUD, exp_en=3600, extra=None, quitar=()):
    c = {"iss": iss, "aud": aud, "sub": "usuario-1", "azp": "claude-cliente", "scope": "climanchu:read otro",
         "exp": int(time.time()) + exp_en, "iat": int(time.time())}
    c.update(extra or {})
    for k in quitar:
        c.pop(k, None)
    return jwt.encode(c, key, algorithm=alg, headers={"kid": kid})


def proveedor(rsa_key, **kw):
    async def fetch():
        return jwks_de((rsa_key, "k1"))
    return JWTProvider("claude", ISS, AUD, jwks_fetcher=fetch, **kw)


# --------------------------------------------------------------------------- JWT: lo que debe aceptar
def test_acepta_un_token_valido_y_extrae_la_identidad(rsa_key):
    r = run(proveedor(rsa_key).verify(token(rsa_key)))
    assert r is not None
    assert r.subject == "usuario-1" and r.client_id == "claude-cliente" and r.resource == AUD
    assert r.scopes == ["climanchu:read", "otro"] and r.claims["iss"] == ISS and r.token == ""   # no guarda el token


def test_scope_como_lista_y_client_id_alternativos(rsa_key):
    t = token(rsa_key, extra={"scope": None, "scp": ["a", "b"], "azp": None, "client_id": "cid-9"})
    r = run(proveedor(rsa_key).verify(t))
    assert r.scopes == ["a", "b"] and r.client_id == "cid-9"


# --------------------------------------------------------------------------- JWT: lo que debe rechazar
@pytest.mark.parametrize("cambio", [dict(iss="https://malo.example.com"), dict(aud="https://otro-recurso.example.com/mcp"),
                                    dict(exp_en=-3600), dict(quitar=("exp",)), dict(quitar=("aud",)), dict(quitar=("iss",))])
def test_rechaza_emisor_audiencia_o_expiracion_invalidos(rsa_key, cambio):
    assert run(proveedor(rsa_key).verify(token(rsa_key, **cambio))) is None


def test_rechaza_nbf_futuro(rsa_key):
    assert run(proveedor(rsa_key).verify(token(rsa_key, extra={"nbf": int(time.time()) + 3600}))) is None


def test_rechaza_firma_de_otra_clave(rsa_key, otra_rsa):
    assert run(proveedor(rsa_key).verify(token(otra_rsa))) is None


def test_rechaza_kid_desconocido(rsa_key):
    assert run(proveedor(rsa_key).verify(token(rsa_key, kid="no-existe"))) is None


def test_rechaza_alg_none(rsa_key):
    c = {"iss": ISS, "aud": AUD, "exp": int(time.time()) + 600}
    import base64
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()   # noqa: E731
    t = f"{b({'alg': 'none', 'kid': 'k1'})}.{b(c)}."
    assert run(proveedor(rsa_key).verify(t)) is None


def test_rechaza_confusion_de_algoritmo_hs256_con_la_clave_publica(rsa_key):
    """Ataque clásico: firmar con HS256 usando la clave pública (PEM) como secreto HMAC.

    PyJWT se niega a construir este token, así que se arma a mano para comprobar que el servidor lo rechaza.
    """
    import base64
    import hashlib
    import hmac

    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    pem = rsa_key.public_key().public_bytes(Encoding.PEM, PublicFormat.SubjectPublicKeyInfo)
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d, separators=(",", ":")).encode()).rstrip(b"=")   # noqa: E731
    cuerpo = b({"alg": "HS256", "typ": "JWT", "kid": "k1"}) + b"." + b({"iss": ISS, "aud": AUD, "sub": "atacante",
                                                                       "exp": int(time.time()) + 600})
    firma = base64.urlsafe_b64encode(hmac.new(pem, cuerpo, hashlib.sha256).digest()).rstrip(b"=")
    falso = (cuerpo + b"." + firma).decode()
    assert run(proveedor(rsa_key).verify(falso)) is None
    # y se rechaza también si el operador (por error) pidiera HS256: la configuración ni siquiera lo permite
    with pytest.raises(AuthConfigError):
        JWTProvider("x", ISS, AUD, algorithms=("HS256",))


def test_rechaza_algoritmo_fuera_de_la_lista_blanca(rsa_key):
    t = token(rsa_key, alg="RS512")
    assert run(proveedor(rsa_key, algorithms=("RS256",)).verify(t)) is None
    assert run(proveedor(rsa_key, algorithms=("RS256", "RS512")).verify(t)) is not None


@pytest.mark.parametrize("basura", ["", "abc", "a.b", "a.b.c", "x" * 5000, "Bearer abc", "...", "a.b.c.d"])
def test_basura_no_lanza_y_se_rechaza(rsa_key, basura):
    assert run(proveedor(rsa_key).verify(basura)) is None


def test_jwks_con_clave_simetrica_se_ignora(rsa_key):
    async def fetch():
        return {"keys": [{"kty": "oct", "kid": "k1", "k": "c2VjcmV0"}]}
    p = JWTProvider("x", ISS, AUD, jwks_fetcher=fetch)
    assert run(p.verify(token(rsa_key))) is None


def test_un_token_falso_no_provoca_descargas_en_bucle(rsa_key):
    n = []

    async def fetch():
        n.append(1)
        return jwks_de((rsa_key, "k1"))
    p = JWTProvider("x", ISS, AUD, jwks_fetcher=fetch, min_refetch_s=60)
    for _ in range(20):
        run(p.verify(token(rsa_key, kid="falso")))
    assert len(n) == 1                                   # límite de recarga del JWKS


def test_rota_la_clave_sin_reiniciar(rsa_key, otra_rsa):
    estado = {"jwks": jwks_de((rsa_key, "k1"))}

    async def fetch():
        return estado["jwks"]
    p = JWTProvider("x", ISS, AUD, jwks_fetcher=fetch, min_refetch_s=0)
    assert run(p.verify(token(rsa_key))) is not None
    estado["jwks"] = jwks_de((rsa_key, "k1"), (otra_rsa, "k2"))                # el emisor publica una clave nueva
    assert run(p.verify(token(otra_rsa, kid="k2"))) is not None


def test_acepta_curvas_elipticas():
    k = ec.generate_private_key(ec.SECP256R1())
    d = json.loads(jwt.algorithms.ECAlgorithm.to_jwk(k.public_key())); d.update(kid="e1")

    async def fetch():
        return {"keys": [d]}
    p = JWTProvider("x", ISS, AUD, jwks_fetcher=fetch)
    assert run(p.verify(token(k, kid="e1", alg="ES256"))) is not None


def test_el_jwks_inalcanzable_rechaza_en_lugar_de_abrir(rsa_key):
    async def fetch():
        raise ConnectionError("caído")
    assert run(JWTProvider("x", ISS, AUD, jwks_fetcher=fetch).verify(token(rsa_key))) is None


# --------------------------------------------------------------------------- configuración insegura
def test_exige_https_salvo_localhost():
    with pytest.raises(AuthConfigError, match="https"):
        JWTProvider("x", "http://idp.example.com", AUD)
    JWTProvider("x", "http://localhost:8080/realms/x", AUD)


@pytest.mark.parametrize("algs", [("HS256",), ("none",), ("RS256", "HS512"), ()])
def test_no_permite_algoritmos_simetricos_ni_none(algs):
    with pytest.raises(AuthConfigError):
        JWTProvider("x", ISS, AUD, algorithms=algs)


def test_exige_emisor_y_audiencia():
    with pytest.raises(AuthConfigError):
        JWTProvider("x", "", AUD)
    with pytest.raises(AuthConfigError):
        JWTProvider("x", ISS, "")


# --------------------------------------------------------------------------- claves de API
def test_clave_de_api_valida_y_se_guarda_solo_el_hash():
    clave, entrada = nueva_clave("agente-uno")
    assert clave.startswith("clm_") and entrada.startswith("agente-uno:") and clave not in entrada
    r = run(StaticKeyProvider("apikey", [entrada]).verify(clave))
    assert r is not None and r.client_id == "agente-uno" and r.scopes == ["climanchu:read"] and r.expires_at is None


def test_clave_de_api_incorrecta_o_con_otro_formato():
    clave, entrada = nueva_clave("a")
    p = StaticKeyProvider("apikey", [entrada])
    for malo in ("", "clm_otra", clave + "x", clave.upper(), "Bearer " + clave, "sk-123"):
        assert run(p.verify(malo)) is None


def test_varias_claves_y_validacion_de_entradas():
    c1, e1 = nueva_clave("uno"); c2, e2 = nueva_clave("dos")
    p = StaticKeyProvider("k", [e1, e2])
    assert run(p.verify(c2)).client_id == "dos" and run(p.verify(c1)).client_id == "uno"
    for malo in (["sin-hash"], ["x:abc"], ["x:" + "g" * 64], [], ["mal etiqueta:" + "a" * 64]):
        with pytest.raises(AuthConfigError):
            StaticKeyProvider("k", malo)
    with pytest.raises(AuthConfigError):
        nueva_clave("etiqueta inválida con espacios")


# --------------------------------------------------------------------------- registro y composición
def test_build_providers_desde_el_entorno(rsa_key):
    _, entrada = nueva_clave("cli")
    env = {"CLIMANCHU_AUTH_PROVIDERS": "claude, apikey",
           "CLIMANCHU_AUTH_CLAUDE_KIND": "jwt", "CLIMANCHU_AUTH_CLAUDE_ISSUER": ISS,
           "CLIMANCHU_AUTH_APIKEY_KIND": "api_key", "CLIMANCHU_AUTH_APIKEY_KEYS": entrada}
    ps = build_providers(env, AUD)
    assert [p.name for p in ps] == ["claude", "apikey"] and ps[0].issuer == ISS and ps[1].issuer is None
    assert CompositeVerifier(ps).issuers == [ISS]


def test_se_pueden_activar_dos_emisores_oauth():
    env = {"CLIMANCHU_AUTH_PROVIDERS": "claude,openai",
           "CLIMANCHU_AUTH_CLAUDE_ISSUER": "https://a.example.com", "CLIMANCHU_AUTH_OPENAI_ISSUER": "https://b.example.com"}
    assert CompositeVerifier(build_providers(env, AUD)).issuers == ["https://a.example.com", "https://b.example.com"]


@pytest.mark.parametrize("env", [
    {"CLIMANCHU_AUTH_PROVIDERS": "x", "CLIMANCHU_AUTH_X_KIND": "magia"},
    {"CLIMANCHU_AUTH_PROVIDERS": "a,a"},
    {"CLIMANCHU_AUTH_PROVIDERS": "Mal Nombre!"},
    {"CLIMANCHU_AUTH_PROVIDERS": "x"},                                       # jwt sin ISSUER
    {"CLIMANCHU_AUTH_PROVIDERS": "x", "CLIMANCHU_AUTH_X_KIND": "api_key"},    # api_key sin claves
])
def test_configuracion_invalida_falla_en_lugar_de_abrir(env):
    with pytest.raises(AuthConfigError):
        build_providers(env, AUD)


def test_sin_proveedores_la_lista_queda_vacia():
    assert build_providers({}, AUD) == []


def test_compuesto_acepta_si_algun_proveedor_valida(rsa_key):
    c, e = nueva_clave("cli")
    comp = CompositeVerifier([proveedor(rsa_key), StaticKeyProvider("apikey", [e])])
    assert run(comp.verify_token(token(rsa_key))).subject == "usuario-1"
    assert run(comp.verify_token(c)).client_id == "cli"
    assert run(comp.verify_token("nada")) is None


def test_se_puede_registrar_un_tipo_nuevo_sin_tocar_el_servidor():
    from climanchu.agent.auth import KINDS, AuthProvider, register_kind

    class Falso(AuthProvider):
        kind = "falso"

        async def verify(self, token):
            return None

    @register_kind("falso")
    def _f(name, get, recurso):
        p = Falso(); p.name = name
        return p
    try:
        ps = build_providers({"CLIMANCHU_AUTH_PROVIDERS": "z", "CLIMANCHU_AUTH_Z_KIND": "falso"}, AUD)
        assert ps[0].kind == "falso"
    finally:
        KINDS.pop("falso", None)
