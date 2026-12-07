"""Páginas HTML del servidor de autorización (login, consentimiento, aplicaciones conectadas, errores).

CONTRATO (lo verifican las pruebas; el diseño visual puede cambiar, esto no):
  - todo texto dinámico pasa por `esc()`;
  - los formularios usan POST y estos nombres de campo:
        login:         password, next, csrf                 -> POST /oauth/login
        consentimiento: request, csrf, decision=approve|deny -> POST /oauth/consent
        revocar:        csrf, client_id | all=1              -> POST /oauth/apps/revoke
        salir:          csrf                                 -> POST /oauth/logout
  - nada de JavaScript ni recursos externos (la CSP los bloquea): solo HTML y CSS inline.

Estilo "cubitos" de Climanchu: bloques con bisel (borde claro arriba/izquierda, oscuro abajo/derecha), sombras
duras, esquinas rectas y paleta de bloques (tierra, piedra, hielo, pasto, nieve). Las fuentes son solo pilas del
sistema (la CSP no permite descargar fuentes) y el logotipo es SVG inline sin referencias externas.
"""
from __future__ import annotations

import html
from datetime import datetime, timezone


def esc(valor) -> str:
    return html.escape("" if valor is None else str(valor), quote=True)


# --------------------------------------------------------------------------- logotipo (cubos isométricos, SVG inline)
_PALETA = {"tierra": "#7a5230", "piedra": "#6b7280", "hielo": "#8fd3ff", "pasto": "#5fa83a", "nieve": "#eef4fa"}


def _sombra(color: str, f: float) -> str:
    h = color.lstrip("#")
    return "#" + "".join(f"{max(0, min(255, int(int(h[i:i + 2], 16) * f))):02x}" for i in (0, 2, 4))


def _cubo(x: int, y: int, s: int, arriba: str, lado: str) -> str:
    m = s // 2
    return (f'<polygon points="{x},{y} {x + s},{y + m} {x},{y + s} {x - s},{y + m}" fill="{arriba}"/>'
            f'<polygon points="{x - s},{y + m} {x},{y + s} {x},{y + 2 * s} {x - s},{y + s + m}" fill="{_sombra(lado, .72)}"/>'
            f'<polygon points="{x},{y + s} {x + s},{y + m} {x + s},{y + s + m} {x},{y + 2 * s}" fill="{_sombra(lado, .5)}"/>')


def _logo() -> str:
    p = _PALETA
    cubos = [(32, 4, p["nieve"], p["hielo"]), (23, 13, p["piedra"], p["piedra"]), (41, 13, p["hielo"], p["piedra"]),
             (14, 22, p["pasto"], p["tierra"]), (32, 22, p["piedra"], p["piedra"]), (50, 22, p["pasto"], p["tierra"]),
             (23, 31, p["pasto"], p["tierra"]), (41, 31, p["pasto"], p["tierra"])]
    cuerpo = "".join(_cubo(x, y, 9, a, b) for x, y, a, b in cubos)
    # Sin atributo xmlns: en HTML no hace falta y así la página no contiene ninguna URL.
    return f'<svg class="logo" viewBox="0 0 64 58" width="40" height="36" shape-rendering="crispEdges" aria-hidden="true" focusable="false">{cuerpo}</svg>'


_LOGO = _logo()

_CSS = """
:root{--bg:#0b0f17;--panel:#182030;--panel2:#111827;--hi:#4c5a76;--lo:#05070b;--txt:#eef2f7;--suave:#b4bfd1;
--hielo:#8fd3ff;--pasto:#5fa83a;--oro:#ffcc33;--rojo:#ff9a6a;
--px:"Press Start 2P","Silkscreen",ui-monospace,"SF Mono","Cascadia Mono","DejaVu Sans Mono",Menlo,Consolas,"Courier New",monospace;
--sans:"Space Grotesk",system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans","Helvetica Neue",Arial,sans-serif;
--mono:ui-monospace,"SF Mono","Cascadia Mono","DejaVu Sans Mono",Menlo,Consolas,"Courier New",monospace;color-scheme:dark}
*{box-sizing:border-box}
html{background:var(--bg)}
body{margin:0;min-height:100vh;font-family:var(--sans);font-size:16px;line-height:1.5;color:var(--txt);
background-color:var(--bg);background-image:linear-gradient(#0f1520 2px,transparent 2px),linear-gradient(90deg,#0f1520 2px,transparent 2px);
background-size:32px 32px;padding:20px 16px 32px;display:flex;flex-direction:column;align-items:center}
.cab{width:100%;max-width:560px;display:flex;align-items:center;gap:12px;margin:0 0 16px}
.marca{font-family:var(--px);font-weight:700;font-size:18px;letter-spacing:.12em;text-transform:uppercase;color:var(--txt);
text-shadow:2px 2px 0 #000;line-height:1}
.marca span{color:var(--hielo)}
.sub{font-size:13px;color:var(--suave);margin-top:4px}
main{width:100%;max-width:560px;background:var(--panel);border:4px solid;border-color:var(--hi) var(--lo) var(--lo) var(--hi);
box-shadow:6px 6px 0 #000;padding:22px 22px 24px}
.eti{font-family:var(--px);font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:var(--suave);margin:0 0 6px}
h1{font-family:var(--px);font-size:20px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;line-height:1.35;margin:0 0 14px;
text-shadow:2px 2px 0 #000;overflow-wrap:anywhere}
p{margin:0 0 14px}
.lead{color:#d6deea}
strong{color:#fff}
.bloque{background:var(--panel2);border:3px solid;border-color:var(--lo) var(--hi) var(--hi) var(--lo);padding:12px 14px;margin:0 0 14px}
.bloque .eti{font-size:11px;margin-bottom:4px}
.nombre{font-size:22px;font-weight:700;line-height:1.3;color:#fff;overflow-wrap:anywhere;margin:0}
.nover{display:inline-block;margin-top:8px;font-size:13px;color:#fff3cc;background:#2a2410;border:2px solid #ffd970;padding:2px 8px}
.nover b{font-family:var(--px);font-size:11px;letter-spacing:.1em;color:var(--oro);margin-right:6px}
.destino{border-color:#c9ecff #1e4a66 #1e4a66 #c9ecff;background:#0d2234;box-shadow:4px 4px 0 #000;border-width:4px}
.destino .eti{color:var(--hielo)}
.host{font-family:var(--mono);font-size:24px;font-weight:700;line-height:1.25;color:#fff;overflow-wrap:anywhere;margin:2px 0 8px;
padding:6px 10px;background:#05121d;border-left:6px solid var(--hielo)}
.uri{font-family:var(--mono);font-size:13px;color:#cfe9ff;overflow-wrap:anywhere;margin:0}
.uri span{font-family:var(--sans);color:var(--suave);display:block;font-size:12px}
.pista{margin:8px 0 0;font-size:13px;color:#cfe9ff}
.pista em{font-style:normal;font-family:var(--mono);color:#fff}
.permiso{display:flex;gap:12px;align-items:flex-start}
.sello{flex:none;font-family:var(--px);font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:#fff;
background:#1f4d1a;border:3px solid;border-color:#8fd86a #10260b #10260b #8fd86a;box-shadow:2px 2px 0 #000;padding:6px 8px;white-space:nowrap}
.permiso p{margin:0;font-size:15px}
.permiso code{font-family:var(--mono);font-size:13px;color:#cfe9ff;overflow-wrap:anywhere}
.aviso{background:#2a2410;border:3px solid;border-color:#ffd970 #4a3a08 #4a3a08 #ffd970;padding:10px 12px;color:#fff3cc;font-size:15px;margin:0 0 18px}
.aviso b,.alerta b,.ok b{font-family:var(--px);font-size:12px;letter-spacing:.1em;text-transform:uppercase;margin-right:8px}
.aviso b{color:var(--oro)}
.alerta{background:#3a1410;border:3px solid;border-color:#ff9a6a #2a0d06 #2a0d06 #ff9a6a;padding:10px 12px;color:#ffe3d6;margin:0 0 16px}
.alerta b{color:#ffb38f}
.ok{background:#14301a;border:3px solid;border-color:#8fd86a #10260b #10260b #8fd86a;padding:10px 12px;color:#e3f7da;margin:0 0 16px}
.ok b{color:#b6f09a}
label{display:block;font-family:var(--px);font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;margin:0 0 6px}
input[type=password]{width:100%;font:inherit;font-size:17px;padding:12px;color:#fff;background:#05070b;border:3px solid;
border-color:var(--lo) var(--hi) var(--hi) var(--lo);border-radius:0;margin:0 0 16px}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:10px 18px;font-family:var(--px);font-size:14px;
font-weight:700;letter-spacing:.1em;text-transform:uppercase;line-height:1.2;cursor:pointer;border:3px solid;border-radius:0;
box-shadow:3px 3px 0 #000;text-align:center}
.btn:active{transform:translate(2px,2px);box-shadow:1px 1px 0 #000}
.btn i{font-style:normal;font-family:var(--sans);font-size:18px;line-height:1}
.aprobar{background:var(--pasto);color:#08110a;border-color:#a5e894 #2c5a18 #2c5a18 #a5e894}
.aprobar:hover{background:#6dbb45}
.rechazar{background:#7a2416;color:#fff;border-color:#ff9a6a #2a0d06 #2a0d06 #ff9a6a}
.rechazar:hover{background:#8f2c1b}
.sec{background:#2a3447;color:#fff;border-color:#6a7a99 #070a10 #070a10 #6a7a99}
.sec:hover{background:#34405a}
.ancho{width:100%}
.decision{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:0 0 16px}
.decision .btn{width:100%}
.pie{font-size:14px;color:var(--suave);margin:0;border-top:3px solid var(--lo);padding-top:12px}
.pie strong{color:var(--txt)}
:focus{outline:none}
:focus-visible{outline:3px solid var(--oro);outline-offset:3px}
input:focus-visible{outline-offset:2px}
ul.apps{list-style:none;margin:0 0 16px;padding:0;display:grid;gap:10px}
ul.apps li{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;background:var(--panel2);
border:3px solid;border-color:var(--lo) var(--hi) var(--hi) var(--lo);padding:10px 12px}
.app-n{font-weight:700;font-size:17px;color:#fff;overflow-wrap:anywhere;margin:0}
.app-f{font-size:13px;color:var(--suave);margin:0}
ul.apps form{margin:0}
.btn.peq{min-height:44px;font-size:12px;padding:8px 12px}
.vacio{background:var(--panel2);border:3px dashed var(--hi);padding:16px;color:var(--suave);text-align:center;margin:0 0 16px}
.acciones{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;border-top:3px solid var(--lo);padding-top:14px}
.acciones form{margin:0}
.legal{width:100%;max-width:560px;margin:14px 0 0;font-size:12.5px;color:#8f9bb0;text-align:center}
@media (max-width:480px){
body{padding:12px 12px 24px}
main{padding:16px 14px 18px;box-shadow:4px 4px 0 #000}
h1{font-size:17px}
.nombre{font-size:19px}
.host{font-size:19px}
.decision{grid-template-columns:1fr}
.permiso{flex-direction:column;gap:8px}
.marca{font-size:16px}
.acciones{flex-direction:column}
.acciones .btn{width:100%}
}
@media (prefers-reduced-motion:reduce){.btn:active{transform:none}}
@media (forced-colors:active){.btn,main,.bloque,.aviso,.alerta,.ok{border:2px solid CanvasText}}
"""


def _base(titulo: str, cuerpo: str, *, sub: str = "Servidor de autorización") -> str:
    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><meta name="color-scheme" content="dark"><title>{esc(titulo)} · Climanchu</title>
<style>{_CSS}</style></head><body>
<header class="cab">{_LOGO}<div><div class="marca">Climan<span>chu</span></div><div class="sub">{esc(sub)}</div></div></header>
<main>{cuerpo}</main>
<p class="legal">Climanchu · acceso de agentes de IA a tu instalación</p>
</body></html>"""


def _duracion(segundos) -> str:
    try:
        s = max(0, int(segundos))
    except (TypeError, ValueError):
        return f"{segundos} s"
    return f"{s} s" if s < 90 else f"{-(-s // 60)} min"


def pagina_login(*, siguiente: str, csrf: str, error: str | None = None, bloqueo_s: int = 0) -> str:
    if bloqueo_s:
        aviso = (f'<p class="alerta" role="alert"><b>Bloqueado</b>Demasiados intentos. '
                 f'Espera {esc(_duracion(bloqueo_s))} e inténtalo de nuevo.</p>')
    elif error:
        aviso = f'<p class="alerta" role="alert"><b>Error</b>{esc(error)}</p>'
    else:
        aviso = ""
    return _base("Iniciar sesión", f"""<p class="eti">Acceso del dueño</p>
<h1>Iniciar sesión</h1>
<p class="lead">Solo el dueño de esta instalación puede aprobar conexiones.</p>{aviso}
<form method="post" action="/oauth/login">
<input type="hidden" name="next" value="{esc(siguiente)}"><input type="hidden" name="csrf" value="{esc(csrf)}">
<label for="password">Contraseña</label><input id="password" type="password" name="password" autocomplete="current-password" required maxlength="128" autofocus>
<button class="btn aprobar ancho" type="submit">Entrar</button></form>""")


def pagina_consentimiento(*, rid: str, csrf: str, nombre: str, redirect_uri: str, redirect_host: str, scopes: list[str]) -> str:
    permisos = " ".join(f"<code>{esc(s)}</code>" for s in scopes)
    return _base("Autorizar conexión", f"""<p class="eti">Solicitud de conexión</p>
<h1>¿Autorizar esta aplicación?</h1>
<section class="bloque" aria-labelledby="t-app"><p class="eti" id="t-app">Aplicación</p>
<p class="nombre">{esc(nombre)}</p>
<span class="nover"><b>No verificado</b>Nombre declarado por la propia aplicación.</span></section>
<section class="bloque destino" aria-labelledby="t-dest"><p class="eti" id="t-dest">Volverá a</p>
<p class="host">{esc(redirect_host)}</p>
<p class="uri"><span>Dirección completa de retorno</span>{esc(redirect_uri)}</p>
<p class="pista">Lee el dominio completo hasta el final: <em>ejemplo.com.otro-sitio.net</em> no es <em>ejemplo.com</em>.</p></section>
<section class="bloque permiso" aria-labelledby="t-perm"><span class="sello" id="t-perm">Solo lectura</span>
<p>Podrá <strong>consultar</strong> los datos de tu Climanchu; <strong>no podrá modificar nada</strong>. Permisos: {permisos}</p></section>
<p class="aviso"><b>Atención</b>Aprueba solo si tú iniciaste esta conexión desde una aplicación que reconoces y el destino de arriba es el que esperas.</p>
<form method="post" action="/oauth/consent"><input type="hidden" name="request" value="{esc(rid)}"><input type="hidden" name="csrf" value="{esc(csrf)}">
<div class="decision">
<button class="btn rechazar" type="submit" name="decision" value="deny"><i aria-hidden="true">✕</i>Rechazar</button>
<button class="btn aprobar" type="submit" name="decision" value="approve"><i aria-hidden="true">✓</i>Aprobar</button>
</div></form>
<p class="pie">Podrás <strong>revocar</strong> este acceso cuando quieras desde <strong>Aplicaciones conectadas</strong>.</p>""",
                 sub="Autorizar una conexión")


def _fecha(ts: float | None) -> str:
    return "—" if not ts else datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def pagina_apps(*, apps: list[dict], csrf: str, mensaje: str | None = None) -> str:
    filas = "".join(
        f'<li><div><p class="app-n">{esc(a["nombre"])}</p><p class="app-f">Última conexión: {esc(_fecha(a["ultimo"]))}</p></div>'
        f'<form method="post" action="/oauth/apps/revoke"><input type="hidden" name="csrf" value="{esc(csrf)}">'
        f'<input type="hidden" name="client_id" value="{esc(a["client_id"])}">'
        f'<button class="btn rechazar peq" type="submit" aria-label="Revocar {esc(a["nombre"])}">Revocar</button></form></li>'
        for a in apps)
    lista = f'<ul class="apps">{filas}</ul>' if apps else '<p class="vacio">No hay aplicaciones conectadas.</p>'
    msg = f'<p class="ok" role="status"><b>Listo</b>{esc(mensaje)}</p>' if mensaje else ""
    todas = ('<form method="post" action="/oauth/apps/revoke"><input type="hidden" name="csrf" value="' + esc(csrf) + '">'
             '<input type="hidden" name="all" value="1"><button class="btn rechazar" type="submit">Revocar todas</button></form>') if apps else ""
    return _base("Aplicaciones conectadas", f"""<p class="eti">Tu cuenta</p>
<h1>Aplicaciones conectadas</h1>{msg}
<p class="lead">{"Estas aplicaciones tienen acceso de solo lectura. Al revocar, dejan de poder consultar tus datos." if apps else "Aquí aparecerán las aplicaciones a las que des acceso de solo lectura."}</p>
{lista}
<div class="acciones">{todas}
<form method="post" action="/oauth/logout"><input type="hidden" name="csrf" value="{esc(csrf)}"><button class="btn sec" type="submit">Cerrar sesión</button></form></div>""")


def pagina_error(titulo: str, detalle: str) -> str:
    return _base(titulo, f"""<p class="eti">No se pudo continuar</p>
<h1>{esc(titulo)}</h1><p class="alerta" role="alert"><b>Error</b>{esc(detalle)}</p>
<p class="pie">Puedes cerrar esta pestaña y volver a iniciar la conexión desde la aplicación.</p>""")
