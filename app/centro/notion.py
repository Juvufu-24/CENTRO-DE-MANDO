"""Lectura de una base de Notion, por propiedades y solo en lectura.

La integración la crea Nieto con permiso de lectura y nada más: aunque el código quisiera, Notion rechazaría una
escritura. Su clave solo la lee `centro-tareas` (systemd se la entrega con LoadCredential, como la del Sheet).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import requests

from .sheets import ErrorLectura

API = "https://api.notion.com/v1/data_sources"
VERSION = "2026-12-01"  # desde esta, solo llegan las propiedades que se piden
MAX_PAGINAS = 50        # 5.000 filas


def _valor(p: dict):
    t = p.get("type")
    v = p.get(t)
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in v or []).strip()
    if t in ("select", "status"):
        return (v or {}).get("name", "")
    if t == "date":
        return (v or {}).get("start", "")
    if t == "checkbox":
        return bool(v)
    if t in ("number", "url"):
        return v
    raise ErrorLectura(f"no sé leer una propiedad de tipo «{t}»")


class LectorNotion:
    def __init__(self, clave: str, sesion=None, timeout: float = 20):
        self.clave, self.timeout, self._sesion = clave, timeout, sesion or requests.Session()

    def filas(self, base: dict) -> list[dict]:
        """Todas las filas con esas propiedades, más `pagina` (su id) y `url`."""
        try:
            clave = Path(self.clave).read_text(encoding="utf-8").strip()
        except (OSError, ValueError) as ex:
            raise ErrorLectura(f"no se pudo usar la clave de Notion ({type(ex).__name__})") from None
        props = base["propiedades"]
        salen, cuerpo = [], {"page_size": 100}
        for _ in range(MAX_PAGINAS):
            try:
                r = self._sesion.post(f"{API}/{base['id']}/query", timeout=self.timeout, json=cuerpo,
                                      params=[("filter_properties", n) for n in props.values()],
                                      headers={"Authorization": f"Bearer {clave}", "Notion-Version": VERSION})
            except Exception as ex:  # nunca la clave en el mensaje
                raise ErrorLectura(f"Notion no responde ({type(ex).__name__})") from None
            if r.status_code != 200:
                raise ErrorLectura(f"Notion respondió {r.status_code}")
            try:
                d = r.json()
                for f in d["results"]:
                    faltan = [n for n in props.values() if n not in f["properties"]]
                    if faltan:
                        raise ErrorLectura("faltan propiedades en Notion: " + ", ".join(faltan))
                    salen.append({"pagina": f["id"], "url": f.get("url"),
                                  **{k: _valor(f["properties"][n]) for k, n in props.items()}})
                if not d.get("has_more"):
                    return salen
                cuerpo["start_cursor"] = d["next_cursor"]
            except (KeyError, TypeError, ValueError, AttributeError):
                raise ErrorLectura("respuesta incompleta de Notion") from None
        raise ErrorLectura("la base de Notion tiene más filas de las previstas")


class LectorArchivo:
    """En local: las dos bases de ejemplo de un JSON, que el puente simulado cambia al contestar."""

    def __init__(self, ruta: str, cfg: dict):
        self.ruta, self.nombre = ruta, {cfg[k]["id"]: k for k in ("log", "biblioteca")}

    def filas(self, base: dict) -> list[dict]:
        try:
            return json.loads(Path(self.ruta).read_text(encoding="utf-8"))[self.nombre[base["id"]]]
        except (OSError, ValueError, KeyError) as ex:
            raise ErrorLectura(f"no se pudo leer el ejemplo de Notion ({type(ex).__name__})") from None


def lector_por_defecto(cfg: dict):
    """El lector de este proceso, o None si no hay ninguno configurado."""
    if os.environ.get("CENTRO_MODO_LOCAL") == "1" and os.environ.get("CENTRO_NOTION_EJEMPLO"):
        return LectorArchivo(os.environ["CENTRO_NOTION_EJEMPLO"], cfg)
    ruta = os.environ.get("CENTRO_NOTION_CLAVE", "")
    if not ruta and os.environ.get("CREDENTIALS_DIRECTORY"):
        ruta = str(Path(os.environ["CREDENTIALS_DIRECTORY"]) / "notion")
    return LectorNotion(ruta) if ruta and Path(ruta).is_file() else None
