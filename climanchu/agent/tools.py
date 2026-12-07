"""Herramientas para agentes: lógica de cada herramienta, SIN depender de MCP ni de la autenticación.

Todas son de SOLO LECTURA (no guardan nada ni cambian estado) y devuelven diccionarios JSON con la misma cabecera:
fuente de datos, ventana, avisos y "decisión final de la autoridad". Las respuestas conservan la semántica de las
reglas: lo pendiente se dice "pendiente de verificación" (nunca "sin riesgo") y la prioridad es una sugerencia de
REVISIÓN, no una orden.
"""
from __future__ import annotations

import unicodedata
from dataclasses import asdict
from typing import Literal

from pydantic import BaseModel, Field

from climanchu.application.forecast_service import ForecastService, Snapshot
from climanchu.application.geo import lima_label, rumbo, wind_dir_deg, wind_speed_kmh
from climanchu.application.prioridad import VENTANA_MAX_H, VENTANA_MIN_H, evaluar_prioridad, validar_ventana
from climanchu.domain import exposure as ex
from climanchu.domain import recursos as rc
from climanchu.report import AVISO_PIE, AVISO_PRIORIDAD, AVISO_RECURSOS

from .context import current_principal
from .ratelimit import RateLimiter

DECISION = "La decisión final es de la autoridad competente y de la inspección en campo; esto no es una orden."
Bien = Literal["frazada", "cama", "colchon", "carpa"]
Alojamiento = Literal["sin_dato", "protegido", "basico", "limitado", "danado"]
MAX_COMUNIDADES = 100


# --------------------------------------------------------------------------- entradas tipadas (esquema para los agentes)
class FichaEntrada(BaseModel):
    """Cifras AGREGADAS de una comunidad. Omitir un dato significa 'no registrado' (pendiente de verificación), NO cero."""
    nombre: str = Field(min_length=1, max_length=80)
    afectadas: int | None = Field(default=None, ge=0, le=10_000_000, description="Personas afectadas (cifra agregada)")
    damnificadas: int | None = Field(default=None, ge=0, le=10_000_000, description="Personas damnificadas (cifra agregada)")
    alojamiento: Alojamiento = Field(default="sin_dato", description="Estado del alojamiento")
    zona_fria: bool = Field(default=False, description="Criterio del evaluador; no se deduce del pronóstico")


class InventarioEntrada(BaseModel):
    disponible: dict[Bien, int] = Field(default_factory=dict, description="Bienes disponibles por tipo")
    comprometido: dict[Bien, int] = Field(default_factory=dict, description="Bienes ya comprometidos por tipo")


def _normalizar(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower().strip()) if unicodedata.category(c) != "Mn")


class AgentTools:
    def __init__(self, service: ForecastService, limiter: RateLimiter | None = None) -> None:
        self.service, self.limiter = service, limiter

    # ------------------------------------------------------------------ utilidades
    def _limite(self) -> None:
        if self.limiter is not None:
            p = current_principal.get()
            self.limiter.check(p.clave if p else "local")

    def _meta(self, snap: Snapshot, a: int | None = None, b: int | None = None) -> dict:
        f = snap.forecast
        meta = {
            "fuente": f.source, "es_demostracion": f.source == "demo",
            "modelo": "Climanchu (exp08, 5 semillas): de GFS 27 km a mapas de 3 km",
            "pronostico_desde_lima": lima_label(f.times[0]), "pronostico_hasta_lima": lima_label(f.times[-1]),
            "horas_pronosticadas": int(len(f.times)),
        }
        if f.source == "demo":
            meta["aviso_demostracion"] = "DATOS DE DEMOSTRACIÓN: GFS real del reto de julio de 2024; no es el clima de hoy."
        if a is not None:
            meta["ventana"] = {"desde_lima": lima_label(f.times[a]), "hasta_lima": lima_label(f.times[b - 1]), "horas": b - a,
                               "recortada_al_final_del_pronostico": False}
        return meta

    def _avisos(self) -> list[str]:
        return [AVISO_PRIORIDAD, DECISION, AVISO_PIE]

    def _comunidad(self, snap: Snapshot, nombre: str) -> int:
        nombres = snap.series["nombres"]
        n = _normalizar(nombre)
        for i, x in enumerate(nombres):
            if _normalizar(x) == n:
                return i
        raise ValueError(f"Comunidad desconocida: {nombre!r}. Disponibles: {', '.join(nombres)}")

    # ------------------------------------------------------------------ herramientas
    def listar_comunidades(self) -> dict:
        self._limite()
        snap = self.service.snapshot()
        items = []
        for c, (r, col) in zip(snap.comunidades, snap.series["celdas"]):
            items.append({"nombre": c.nombre, "latitud": c.lat, "longitud": c.lon, "celda_3km": {"fila_sur": int(r), "columna_oeste": int(col)}})
        return {"meta": self._meta(snap), "comunidades": items,
                "nota": "Coordenadas aproximadas de la plaza principal. Fila 0 de la celda de 3 km = sur."}

    def prioridad_de_revision(self, horas_ventana: int = 24, desde_hora: int = 0) -> dict:
        self._limite()
        snap = self.service.snapshot()
        r = evaluar_prioridad(snap.series, snap.forecast.times, desde_hora, horas_ventana)
        glob = {e.nombre: e for e in r.evaluaciones_global}
        cambios = {c["nombre"]: c for c in r.cambios}
        comunidades = []
        for it in r.ordenadas:
            e = it["evaluacion"]
            peor = None
            if e.peor_pos is not None:
                peor = lima_label(snap.forecast.times[r.inicio + e.peor_pos])
            comunidades.append({
                "puesto": it["posicion"], "comunidad": e.nombre, "nivel": e.nivel, "motivo": e.motivo,
                "temperatura_minima_c": _r(e.t_min_c), "hora_temperatura_minima_lima": _h(e.t_min_hora),
                "sensacion_minima_c": _r(e.sensacion_min_c), "viento_maximo_kmh": _r(e.viento_max_kmh),
                "hora_viento_maximo_lima": _h(e.viento_max_hora), "peor_momento_lima": peor, "de_noche": e.de_noche,
                "cerca_del_umbral": e.incierta, "empate_tecnico_con_siguiente": it["empate_con_siguiente"],
                "nivel_con_pronostico_global_27km": glob[e.nombre].nivel,
                "cambia_nivel_vs_global": cambios[e.nombre]["cambia_nivel"], "avisos": list(e.avisos),
            })
        cuenta = {k: sum(1 for e in r.evaluaciones if e.nivel == k) for k in (ex.ROJO, ex.AMBAR, ex.VERDE, ex.PENDIENTE)}
        meta = self._meta(snap, r.inicio, r.fin)
        meta["ventana"]["recortada_al_final_del_pronostico"] = (r.fin - r.inicio) < int(horas_ventana)
        return {
            "meta": meta,
            "resumen": {"cantidad_por_nivel": cuenta, "primera_en_revisar": comunidades[0]["comunidad"] if comunidades else None,
                        "comunidades_que_cambian_vs_global": sum(1 for c in r.cambios if c["cambia_nivel"] or c["cambia_posicion"])},
            "comunidades": comunidades,
            "margen_de_error_del_modelo": {"temperatura_c": ex.SIGMA_T_C, "viento_kmh": ex.SIGMA_VIENTO_KMH},
            "avisos": self._avisos(),
        }

    def comparar_con_global(self, horas_ventana: int = 24, desde_hora: int = 0) -> dict:
        self._limite()
        snap = self.service.snapshot()
        r = evaluar_prioridad(snap.series, snap.forecast.times, desde_hora, horas_ventana)
        return {"meta": self._meta(snap, r.inicio, r.fin),
                "comparacion": [dict(c) for c in r.cambios],
                "lectura": "Compara el nivel y el puesto de cada comunidad con el pronóstico global de 27 km frente al modelo de 3 km.",
                "avisos": self._avisos()}

    def pronostico_comunidad(self, comunidad: str, horas: int = 24, desde_hora: int = 0) -> dict:
        self._limite()
        snap = self.service.snapshot()
        i = self._comunidad(snap, comunidad)
        n = len(snap.forecast.times)
        desde_hora, horas = validar_ventana(horas, desde_hora, n)
        a, b = desde_hora, min(n, desde_hora + horas)
        r, c = snap.series["celdas"][i]
        gr, gc = snap.series["gfs"][i]
        Y = snap.forecast.Y[a:b, r, c, :].astype("float64")
        G = snap.X_alineado[a:b, gr, gc, :].astype("float64")
        t_c = Y[:, 1] - 273.15
        w = wind_speed_kmh(Y[:, 2], Y[:, 3])
        wc = ex.wind_chill_c(t_c, w)
        d = wind_dir_deg(Y[:, 2], Y[:, 3])
        filas = []
        for k in range(b - a):
            filas.append({"hora_lima": lima_label(snap.forecast.times[a + k]),
                          "temperatura_c": _r(t_c[k]), "sensacion_termica_c": _r(wc[k]), "humedad_relativa_pct": _r(Y[k, 0], 0),
                          "viento_kmh": _r(w[k]), "viento_direccion": rumbo(d[k]),
                          "global_27km": {"temperatura_c": _r(G[k, 1] - 273.15), "viento_kmh": _r(float(wind_speed_kmh(G[k, 2], G[k, 3])))}})
        return {"meta": self._meta(snap, a, b), "comunidad": snap.series["nombres"][i],
                "celda_3km": {"fila_sur": int(r), "columna_oeste": int(c)}, "horas": filas,
                "nota": "Estimación de una celda de ~3 km; no representa una vivienda o albergue concretos.",
                "avisos": self._avisos()}

    def calcular_requerimiento_abrigo(self, comunidades: list[FichaEntrada], inventario: InventarioEntrada | None = None,
                                      cantidad_por_persona: dict[Bien, float] | None = None) -> dict:
        """Calculadora SIN estado: no guarda nada, no usa datos de personas y no asigna bienes."""
        self._limite()
        if not comunidades:
            raise ValueError("Indica al menos una comunidad")
        if len(comunidades) > MAX_COMUNIDADES:
            raise ValueError(f"Máximo {MAX_COMUNIDADES} comunidades por consulta")
        for k, v in (cantidad_por_persona or {}).items():
            if not 0 <= v <= 20:
                raise ValueError(f"cantidad_por_persona[{k}] debe estar entre 0 y 20")
        reqs, errores = [], {}
        for f in comunidades:
            ficha = rc.Ficha(f.nombre, f.afectadas, f.damnificadas, f.alojamiento, zona_fria=f.zona_fria)
            try:
                reqs.append(rc.requerimiento_comunidad(ficha, dict(cantidad_por_persona or {})))
            except rc.DatoInvalido as e:
                errores[f.nombre] = str(e)
                reqs.append(rc.Requerimiento(f.nombre, "pendiente", None, {b: None for b in rc.BIENES}, ["dato inválido"], []))
        inv = inventario or InventarioEntrada()
        try:
            falt = {b: asdict(v) for b, v in rc.calcular_faltantes(reqs, dict(inv.disponible), dict(inv.comprometido)).items()}
            error_inv = None
        except rc.DatoInvalido as e:
            falt, error_inv = None, str(e)
        return {
            "requerimientos": [{"comunidad": r.nombre, "estado": r.estado, "personas": r.personas, "requerido": r.requerido,
                                "pendientes_de_verificacion": r.pendientes, "avisos": r.avisos} for r in reqs],
            "faltantes": falt, "errores_de_datos": errores, "error_inventario": error_inv,
            "referencias": {b: {k: v for k, v in rc.REFERENCIAS[b].items()} for b in rc.BIENES},
            "avisos": [AVISO_RECURSOS, "Los datos fueron suministrados por quien llama y NO están verificados.", DECISION],
        }


def _r(x, dec: int = 1):
    return None if x is None else round(float(x), dec)


def _h(h):
    return None if h is None else f"{int(h):02d}:00"


def metodologia() -> str:
    """Texto de referencia (recurso MCP): cómo se calculan los niveles y sus límites."""
    return (
        "# Climanchu · metodología de la prioridad de revisión\n\n"
        "Niveles por hora (se toma la peor hora de la ventana):\n"
        f"- ROJO: helada (T <= {ex.HELADA_C} °C), o sensación térmica <= {ex.SENSACION_CRITICA_C} °C con viento >= {ex.VIENTO_FUERTE_KMH:.0f} km/h.\n"
        f"- ÁMBAR: T <= {ex.FRIO_ALERTA_C} °C, o viento >= {ex.VIENTO_FUERTE_KMH:.0f} km/h.\n"
        "- VERDE: sin exposición destacada (no significa 'sin riesgo').\n"
        "- PENDIENTE: datos insuficientes; hay que verificar. Nunca se interpreta como ausencia de riesgo.\n\n"
        f"Margen de error del modelo (1 RMSE en validación): ±{ex.SIGMA_T_C} °C y ±{ex.SIGMA_VIENTO_KMH / 3.6:.1f} m/s en viento. "
        "Si el nivel cambia dentro de ese margen, la comunidad se marca 'cerca del umbral'.\n\n"
        "Los umbrales son criterios propuestos por el equipo, NO una norma oficial. "
        f"La prioridad mide solo la exposición exterior prevista (no vulnerabilidad ni alojamiento). {DECISION}\n"
    )


__all__ = ["AgentTools", "FichaEntrada", "InventarioEntrada", "metodologia", "VENTANA_MIN_H", "VENTANA_MAX_H"]
