"""Pruebas del rediseño visual de las páginas OAuth: el estilo no debe romper el contrato de seguridad."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from climanchu.agent.oauth import pages  # noqa: E402

MALO = '<b>x</b>"\'><img src=x onerror=alert(1)>'


def _todas():
    apps = [{"client_id": MALO, "nombre": MALO, "ultimo": 1700000000}, {"client_id": "c2", "nombre": "N", "ultimo": None}]
    return [pages.pagina_login(siguiente=MALO, csrf=MALO, error=MALO), pages.pagina_login(siguiente="/oauth/apps", csrf="c", bloqueo_s=900),
            pages.pagina_consentimiento(rid=MALO, csrf=MALO, nombre=MALO, redirect_uri=MALO, redirect_host=MALO, scopes=[MALO]),
            pages.pagina_apps(apps=apps, csrf=MALO, mensaje=MALO), pages.pagina_apps(apps=[], csrf="c"), pages.pagina_error(MALO, MALO)]


def test_ningun_valor_dinamico_sale_sin_escapar():
    for h in _todas():
        assert "<img" not in h and "<b>x" not in h and '"\'>' not in h
    assert all("&lt;b&gt;x&lt;/b&gt;" in h for i, h in enumerate(_todas()) if i not in (1, 4))


def test_sin_javascript_ni_urls_ni_atributos_de_evento():
    for h in _todas():
        assert "<script" not in h.lower() and "http://" not in h and "https://" not in h
        sin_valores = re.sub(r'"[^"]*"', '""', h)  # los valores escapados van entre comillas y no son atributos
        assert not re.search(r"<[^>]+\son\w+=", sin_valores)  # ningún manejador de eventos en etiquetas reales
        assert "url(" not in h and "@import" not in h and "<link" not in h


def test_consentimiento_destaca_destino_y_solo_lectura_y_botones_distintos():
    h = pages.pagina_consentimiento(rid="r" * 30, csrf="c", nombre="App", redirect_uri="https://a.example/cb", redirect_host="a.example", scopes=["s"])
    assert '<p class="host">a.example</p>' in h and "Solo lectura" in h and "No verificado" in h and "revocar" in h
    deny, approve = h.index('value="deny"'), h.index('value="approve"')
    assert deny < approve  # orden de foco = orden visual (Rechazar, luego Aprobar)
    assert 'class="btn rechazar"' in h and 'class="btn aprobar"' in h and ":focus-visible" in h


def test_bloqueo_se_muestra_legible():
    assert "Espera 15 min" in pages.pagina_login(siguiente="/", csrf="c", bloqueo_s=900)
    assert "Espera 42 s" in pages.pagina_login(siguiente="/", csrf="c", bloqueo_s=42)


def test_revocar_todas_solo_si_hay_aplicaciones():
    assert 'name="all"' not in pages.pagina_apps(apps=[], csrf="c")
    assert 'name="all" value="1"' in pages.pagina_apps(apps=[{"client_id": "a", "nombre": "A", "ultimo": None}], csrf="c")
