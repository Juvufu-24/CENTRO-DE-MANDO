"""Vigilante de «Sin señal» (§ A5). Corre en centro-tareas cada minuto.

Escribe eventos `sin_senal` con emisor `centro` e id determinista, así que repetir la pasada
no duplica nada. No cambia ningún interruptor (P10): un flujo despublicado es «Apagado».
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import db
from .eventos import guardar
from .registro import Proceso, Registro

MAD = ZoneInfo("Europe/Madrid")
EN_CURSO = ("iniciado", "esperando")
TOLERANCIA = timedelta(minutes=1)  # una ejecución que empieza un pelo antes de su hora cuenta


def _hhmm(dt: datetime) -> str:
    return dt.astimezone(MAD).strftime("%H:%M")


def publicado(c: sqlite3.Connection, p: Proceso) -> bool | None:
    """Lo último que leyó centro-n8n. None si nunca se ha leído."""
    f = c.execute("SELECT publicado FROM flujos WHERE workflow_id = ?", (p.workflow_id,)).fetchone()
    return None if f is None else bool(f["publicado"])


def _hay_senal(c: sqlite3.Connection, p: Proceso, desde: datetime) -> bool:
    ev = c.execute("SELECT 1 FROM eventos WHERE proceso = ? AND estado != 'sin_senal' AND ocurrido_en >= ? LIMIT 1",
                   (p.id, db.iso(desde - TOLERANCIA))).fetchone()
    if ev:
        return True
    if p.workflow_id:
        ej = c.execute("SELECT 1 FROM ejecuciones WHERE workflow_id = ? AND empezo_en >= ? LIMIT 1",
                       (p.workflow_id, db.iso(desde - TOLERANCIA))).fetchone()
        if ej:
            return True
    return False


def _sin_senal(c, p: Proceso, clave: str, ahora: datetime, texto: str) -> bool:
    return guardar(c, "centro", {
        "id_evento": f"sin_senal:{p.id}:{clave}", "proceso": p.id, "proyecto": p.proyecto,
        "estado": "sin_senal", "ocurrido_en": db.iso(ahora), "recibido_en": db.iso(ahora),
        "origen": "vigilante", "resumen": texto,
    })


def revisar(c: sqlite3.Connection, registro: Registro, ahora: datetime) -> list[str]:
    """Una pasada. Devuelve los ids de proceso que acaban de quedar «Sin señal»."""
    nuevos: list[str] = []
    for p in registro:
        # v1: solo n8n. Los procesos de Claude se vigilan cuando exista su adaptador (§ A7):
        # hoy sus tareas están enabled:false y saldrían todas «Sin señal».
        if p.motor != "n8n":
            continue
        pub = publicado(c, p)
        if pub is False:
            continue  # § A5.4: «Apagado: no correrá». Gris, no suena.

        # 1-2. Debió empezar y no hay señal
        for cron in p.crons:
            t = cron.anterior(ahora)
            if t is None or ahora <= t + timedelta(minutes=p["margen_min"]):
                continue
            if not _hay_senal(c, p, t):
                if _sin_senal(c, p, db.iso(t), ahora, f"Debía empezar a las {_hhmm(t)} y no hay ni evento ni ejecución"):
                    nuevos.append(p.id)

        # 3. En curso más allá de su tiempo máximo
        tmax = timedelta(minutes=p["confirma"]["tiempo_max_min"])
        ult = c.execute("SELECT id_evento, estado, ocurrido_en FROM eventos WHERE proceso = ? AND estado != 'sin_senal' "
                        "ORDER BY ocurrido_en DESC, n DESC LIMIT 1", (p.id,)).fetchone()
        if ult and ult["estado"] in EN_CURSO:
            inicio = db.leer_iso(ult["ocurrido_en"])
            if ahora - inicio > tmax:
                if _sin_senal(c, p, f"curso:{ult['id_evento']}", ahora,
                              f"Empezó a las {_hhmm(inicio)} y no ha terminado"):
                    nuevos.append(p.id)
        if p.workflow_id:
            for ej in c.execute("SELECT id, empezo_en FROM ejecuciones WHERE workflow_id = ? AND estado IN ('running','new','waiting') "
                                "AND empezo_en IS NOT NULL", (p.workflow_id,)).fetchall():
                inicio = db.leer_iso(ej["empezo_en"])
                if ahora - inicio > tmax:
                    if _sin_senal(c, p, f"ejecucion:{ej['id']}", ahora,
                                  f"Empezó a las {_hhmm(inicio)} y no ha terminado"):
                        nuevos.append(p.id)
    return nuevos
