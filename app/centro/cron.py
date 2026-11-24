"""Cron de cinco campos, en una zona horaria (§ A3, § A5).

Solo lo que hace falta: `*`, listas, rangos y pasos. Calcula la última hora de arranque
anterior o igual a un instante, y la siguiente. Los instantes que entran y salen son UTC
(conscientes de zona); el cálculo se hace en hora local, así que el cambio de hora sale bien.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

_LIMITES = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 7)]


class CronInvalido(ValueError):
    pass


def _campo(texto: str, lo: int, hi: int) -> set[int]:
    valores: set[int] = set()
    for parte in texto.split(","):
        paso = 1
        if "/" in parte:
            parte, p = parte.split("/", 1)
            if not p.isdigit() or int(p) == 0:
                raise CronInvalido(texto)
            paso = int(p)
        if parte == "*":
            a, b = lo, hi
        elif "-" in parte:
            x, y = parte.split("-", 1)
            if not (x.isdigit() and y.isdigit()):
                raise CronInvalido(texto)
            a, b = int(x), int(y)
        elif parte.isdigit():
            a = int(parte)
            b = hi if paso > 1 else a
        else:
            raise CronInvalido(texto)
        if a < lo or b > hi or a > b:
            raise CronInvalido(texto)
        valores.update(range(a, b + 1, paso))
    return valores


class Cron:
    def __init__(self, expr: str, zona: str = "Europe/Madrid"):
        partes = expr.split()
        if len(partes) != 5:
            raise CronInvalido(expr)
        self.expr = expr
        self.zona = ZoneInfo(zona)
        self.min, self.hora, self.dia, self.mes, dow = (
            _campo(p, *lim) for p, lim in zip(partes, _LIMITES)
        )
        self.dow = {d % 7 for d in dow}
        self._dia_libre = partes[2] == "*"
        self._dow_libre = partes[4] == "*"

    def _dia_vale(self, d: datetime) -> bool:
        if d.month not in self.mes:
            return False
        dow = (d.weekday() + 1) % 7  # cron: 0 = domingo
        en_dia, en_dow = d.day in self.dia, dow in self.dow
        if self._dia_libre or self._dow_libre:
            return en_dia and en_dow
        return en_dia or en_dow  # regla clásica de cron: cualquiera de los dos

    def _candidatos(self, dia: datetime):
        for h in sorted(self.hora):
            for m in sorted(self.min):
                local = dia.replace(hour=h, minute=m, second=0, microsecond=0)
                # Una hora que no existe (salto de marzo) se descarta; una repetida (octubre), la primera.
                utc = local.replace(tzinfo=self.zona).astimezone(timezone.utc)
                if utc.astimezone(self.zona).replace(tzinfo=None) != local:
                    continue
                yield utc

    def anterior(self, ahora: datetime, dias: int = 40) -> datetime | None:
        """Último arranque <= ahora (UTC)."""
        local = ahora.astimezone(self.zona).replace(tzinfo=None)
        dia = local.replace(hour=0, minute=0, second=0, microsecond=0)
        for _ in range(dias):
            if self._dia_vale(dia):
                previos = [c for c in self._candidatos(dia) if c <= ahora]
                if previos:
                    return max(previos)
            dia -= timedelta(days=1)
        return None

    def siguiente(self, ahora: datetime, dias: int = 40) -> datetime | None:
        """Primer arranque > ahora (UTC)."""
        local = ahora.astimezone(self.zona).replace(tzinfo=None)
        dia = local.replace(hour=0, minute=0, second=0, microsecond=0)
        for _ in range(dias):
            if self._dia_vale(dia):
                futuros = [c for c in self._candidatos(dia) if c > ahora]
                if futuros:
                    return min(futuros)
            dia += timedelta(days=1)
        return None


DIAS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"]


def describir(expr: str) -> str:
    """«0 3,14 * * *» → «cada día a las 03:00 y 14:00» (C-SW-FLUJO). Lo que no reconoce, tal cual."""
    try:
        m, h, dia, mes, dow = expr.split()
    except ValueError:
        return expr
    if dia != "*" or mes != "*" or not m.isdigit():
        return expr
    if h.startswith("*/") and h[2:].isdigit() and dow == "*":
        return f"cada {int(h[2:])} h"
    horas = h.split(",")
    if not all(x.isdigit() for x in horas):
        return expr
    lista = [f"{int(x):02d}:{int(m):02d}" for x in horas]
    cuando = lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " y " + lista[-1]
    if dow == "*":
        return f"cada día a las {cuando}"
    if dow.isdigit() and int(dow) <= 7:
        return f"los {DIAS[int(dow) % 7]} a las {cuando}"
    return expr
