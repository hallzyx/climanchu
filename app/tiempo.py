"""Fechas y horas en lenguaje de calle (español, hora de Lima): «miércoles 17 de julio», «7:00 a. m.».

Todo se calcula desde la hora real del dato (`'YYYYMMDDHH'` en UTC, como `times`); nada está escrito a mano.
Sin Streamlit: funciones puras.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from climanchu.application.geo import LIMA_UTC_OFFSET_H, utc_to_lima

DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")

TIP_VENTANA = ("Es el tramo de tiempo que se evalúa. Puedes cambiarlo a 48 horas en “Ruta de ayuda”.")


def hora_lima(d: datetime) -> str:
    """'7:00 a. m.' / '2:30 p. m.' (12 h, como se dice en voz alta)."""
    h12 = d.hour % 12 or 12
    return f"{h12}:{d.minute:02d} {'a. m.' if d.hour < 12 else 'p. m.'}"


def dia_largo(d: datetime) -> str:
    """'miércoles 17 de julio'."""
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def hoy_lima() -> date:
    return datetime.now(timezone(timedelta(hours=LIMA_UTC_OFFSET_H))).date()


def desde_texto(t: str, demo: bool, hoy: date | None = None) -> str:
    """'el miércoles 17 de julio a las 7:00 a. m.'; en vivo: 'hoy a las 2:00 p. m.' o 'mañana a las…'."""
    d = utc_to_lima(t)
    hora = hora_lima(d)
    pref = "la" if d.hour % 12 == 1 else "las"
    cuando = f"el {dia_largo(d)}"
    if not demo:
        diff = (d.date() - (hoy or hoy_lima())).days
        if diff == 0:
            cuando = "hoy"
        elif diff == 1:
            cuando = "mañana"
    return f"{cuando} a {pref} {hora}"


def rango_natural(times) -> str:
    """'del miércoles 17 de julio, 7:00 a. m., al viernes 19 de julio, 6:00 a. m. (hora de Lima)'."""
    a, b = utc_to_lima(times[0]), utc_to_lima(times[-1])
    return f"del {dia_largo(a)}, {hora_lima(a)}, al {dia_largo(b)}, {hora_lima(b)} (hora de Lima)"


def rango_corto(times) -> str:
    """'del 17 al 19 de julio de 2024' (si cruza de mes o año, lo dice completo)."""
    a, b = utc_to_lima(times[0]), utc_to_lima(times[-1])
    if (a.year, a.month) == (b.year, b.month):
        return f"del {a.day} al {b.day} de {MESES[b.month - 1]} de {b.year}"
    if a.year == b.year:
        return f"del {a.day} de {MESES[a.month - 1]} al {b.day} de {MESES[b.month - 1]} de {b.year}"
    return f"del {a.day} de {MESES[a.month - 1]} de {a.year} al {b.day} de {MESES[b.month - 1]} de {b.year}"
