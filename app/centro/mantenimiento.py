"""Retención (§ A4: 90 días) y copia diaria de la base (§ A20.12: `.backup`, 14 días). Corre en centro-tareas.

Lo que nunca se borra por viejo: el último evento de cada proceso (de él sale su estado) y, cuando haya
pestaña de avisos, los avisos sin resolver. La copia semanal fuera de la VM es trabajo del despliegue.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from . import db

RETENCION = timedelta(days=90)
COPIAS = 14


def podar(c: sqlite3.Connection, ahora: datetime) -> int:
    limite = db.iso(ahora - RETENCION)
    cur = c.execute("DELETE FROM eventos WHERE ocurrido_en < ? AND n NOT IN "
                    "(SELECT MAX(n) FROM eventos GROUP BY proceso, estado = 'sin_senal')", (limite,))
    borrados = cur.rowcount
    c.execute("DELETE FROM ejecuciones WHERE empezo_en < ?", (limite,))
    for tabla, campo in (("intentos", "en"), ("permisos_reauth", "caduca"), ("sesiones", "caduca")):
        try:
            c.execute(f"DELETE FROM {tabla} WHERE {campo} < ?", (db.iso(ahora - timedelta(days=2)),))
        except sqlite3.OperationalError:
            pass  # tabla de centro-web aún no creada
    return borrados


def copiar(ruta_db: str, carpeta: str | Path, ahora: datetime) -> Path | None:
    """Una copia por día (`centro.db.AAAA-MM-DD`), con la API de backup de SQLite; guarda las 14 últimas."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"centro.db.{ahora.date().isoformat()}"
    if destino.exists():
        return None
    origen = db.conectar(ruta_db)
    try:
        copia = sqlite3.connect(destino)
        try:
            origen.backup(copia)
        finally:
            copia.close()
    finally:
        origen.close()
    for vieja in sorted(carpeta.glob("centro.db.????-??-??"))[:-COPIAS]:
        vieja.unlink()
    return destino
