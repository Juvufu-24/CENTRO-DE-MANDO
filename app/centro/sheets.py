"""Lectura de una hoja de Google Sheets, por columnas y solo en lectura (§ A16, § A23.7).

La cuenta de servicio que existe puede escribir, pero el token se pide con el ámbito
`spreadsheets.readonly`: aunque el código quisiera, Google rechazaría una escritura.
La clave solo la lee `centro-tareas` (systemd se la entrega con LoadCredential; `poner_sheets.sh`).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import quote

API = "https://sheets.googleapis.com/v4/spreadsheets"
AMBITO = "https://www.googleapis.com/auth/spreadsheets.readonly"


class ErrorLectura(Exception):
    """No se pudo leer, o lo leído no es de fiar. El texto se enseña: nunca lleva datos ni secretos."""


def _letra(n: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


class LectorGoogle:
    def __init__(self, clave: str, sesion=None, timeout: float = 20):
        self.clave, self.timeout, self._sesion = clave, timeout, sesion

    def _s(self):
        if self._sesion is None:
            try:
                from google.auth.transport.requests import AuthorizedSession
                from google.oauth2.service_account import Credentials
                self._sesion = AuthorizedSession(Credentials.from_service_account_file(self.clave, scopes=[AMBITO]))
            except Exception as ex:  # nunca el contenido de la clave en el mensaje
                raise ErrorLectura(f"no se pudo usar la cuenta de servicio ({type(ex).__name__})") from None
        return self._sesion

    def _get(self, ruta: str, params) -> dict:
        try:
            r = self._s().get(f"{API}/{ruta}", params=params, timeout=self.timeout)
        except ErrorLectura:
            raise
        except Exception as ex:
            raise ErrorLectura(f"Google no responde ({type(ex).__name__})") from None
        if r.status_code != 200:
            raise ErrorLectura(f"Google respondió {r.status_code}")
        return r.json()

    def columnas(self, hoja: dict, nombres: list[str]) -> list[dict]:
        """Las filas de datos con esas columnas, más `fila` (su número en la hoja)."""
        t = "'" + hoja["nombre"].replace("'", "''") + "'"
        cab = (self._get(f"{hoja['id']}/values/{quote(t + '!1:1', safe='')}", {}).get("values") or [[]])[0]
        cab = [str(x).strip() for x in cab]
        faltan = [n for n in nombres if n not in cab]
        if faltan:
            raise ErrorLectura("faltan columnas en la hoja: " + ", ".join(faltan))
        letras = [_letra(cab.index(n)) for n in nombres]
        d = self._get(f"{hoja['id']}/values:batchGet",
                      [("ranges", f"{t}!{x}2:{x}") for x in letras] + [("majorDimension", "COLUMNS")])
        cols = [(r.get("values") or [[]])[0] for r in d.get("valueRanges") or []]
        if len(cols) != len(nombres):
            raise ErrorLectura("respuesta incompleta de Google")
        largo = max((len(x) for x in cols), default=0)
        return [{"fila": i + 2, **{n: str(x[i]).strip() if i < len(x) else "" for n, x in zip(nombres, cols)}}
                for i in range(largo)]


class LectorArchivo:
    """En local: las filas de ejemplo de un JSON. Se relee cada vez, para poder cambiarlo a mano."""

    def __init__(self, ruta: str):
        self.ruta = ruta

    def columnas(self, hoja: dict, nombres: list[str]) -> list[dict]:
        try:
            filas = json.loads(Path(self.ruta).read_text(encoding="utf-8"))
        except (OSError, ValueError) as ex:
            raise ErrorLectura(f"no se pudo leer la hoja de ejemplo ({type(ex).__name__})") from None
        return [{"fila": i + 2, **{n: str(f.get(n, "")).strip() for n in nombres}} for i, f in enumerate(filas)]


def lector_por_defecto():
    """El lector de este proceso, o None si no hay ninguno configurado."""
    if os.environ.get("CENTRO_MODO_LOCAL") == "1" and os.environ.get("CENTRO_HOJA_EJEMPLO"):
        return LectorArchivo(os.environ["CENTRO_HOJA_EJEMPLO"])
    ruta = os.environ.get("CENTRO_SHEETS_CLAVE", "")
    if not ruta and os.environ.get("CREDENTIALS_DIRECTORY"):
        ruta = str(Path(os.environ["CREDENTIALS_DIRECTORY"]) / "sheets")
    return LectorGoogle(ruta) if ruta and Path(ruta).is_file() else None
