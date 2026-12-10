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
# § A23.4 (decisión de Nieto, 25/11/2026): el Centro no se ocupa de nada anterior al 01/11/2026.
INICIO_CENTRO = datetime(2026, 11, 1, tzinfo=MAD)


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


ACUSE = timedelta(seconds=60)


def sin_acuse(c: sqlite3.Connection, registro: Registro, ahora: datetime) -> list[str]:
    """§ A5.5: lo lanzado desde el Centro que el puente no ha verificado en 60 s es un error de lanzamiento."""
    try:
        filas = c.execute("SELECT id, proceso, creado FROM lanzamientos WHERE estado = 'enviado' AND creado <= ?",
                          (db.iso(ahora - ACUSE),)).fetchall()
    except sqlite3.OperationalError:  # la tabla la crea centro-web; sin ella no hay lanzamientos
        return []
    fallidos = []
    for f in filas:
        p = registro.get(f["proceso"])
        c.execute("UPDATE lanzamientos SET estado = 'sin_acuse' WHERE id = ? AND estado = 'enviado'", (f["id"],))
        if p is None:
            continue
        if guardar(c, "centro", {
            "id_evento": f"lanzamiento:{f['id']}:sin_acuse", "proceso": p.id, "proyecto": p.proyecto,
            "estado": "fallido", "ocurrido_en": db.iso(ahora), "recibido_en": db.iso(ahora), "origen": "vigilante",
            "resumen": f"El puente no confirmó el lanzamiento de las {_hhmm(db.leer_iso(f['creado']))}",
            "lanzamiento_id": f["id"],
        }):
            fallidos.append(p.id)
    return fallidos


def nube_callada(c: sqlite3.Connection, registro: Registro, ahora: datetime) -> list[str]:
    """Una rutina de Claude lanzada que no ha avisado en su tiempo máximo: «Sin señal». Dentro de una rutina
    del Centro no: ahí ya se para el paso y suena su aviso."""
    nuevos = []
    for f in c.execute("SELECT id, proceso, creado FROM lanzamientos WHERE motor = 'claude-nube' AND rutina IS NULL "
                       "AND estado IN ('aceptado', 'en_curso')").fetchall():
        p = registro.get(f["proceso"])
        creado = db.leer_iso(f["creado"])
        if p is None or ahora - creado <= timedelta(minutes=p["confirma"]["tiempo_max_min"]):
            continue
        c.execute("UPDATE lanzamientos SET estado = 'sin_aviso' WHERE id = ?", (f["id"],))
        if _sin_senal(c, p, f"lanzamiento:{f['id']}", ahora,
                      f"Se lanzó a las {_hhmm(creado)} y no ha avisado de que terminara"):
            nuevos.append(p.id)
    return nuevos


def revisar(c: sqlite3.Connection, registro: Registro, ahora: datetime) -> list[str]:
    """Una pasada. Devuelve los ids de proceso que acaban de quedar «Sin señal»."""
    sin_acuse(c, registro, ahora)
    from .lanzar import caducar_cola
    caducar_cola(c, registro, ahora)
    nuevos: list[str] = nube_callada(c, registro, ahora)
    for p in registro:
        # Solo n8n. Los de Claude, por su lanzamiento (nube_callada): su horario lo lleva el Centro.
        if p.motor != "n8n":
            continue
        pub = publicado(c, p)
        if pub is False:
            continue  # § A5.4: «Apagado: no correrá». Gris, no suena.

        # 1-2. Debió empezar y no hay señal. Una hora anterior a encenderlo no cuenta: entonces estaba apagado
        enc = c.execute("SELECT desde FROM flujos_encendidos WHERE workflow_id = ?", (p.workflow_id,)).fetchone()
        for cron in p.crons:
            t = cron.anterior(ahora)
            if t is None or ahora <= t + timedelta(minutes=p["margen_min"]):
                continue
            if enc and t < db.leer_iso(enc["desde"]):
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
                if inicio < INICIO_CENTRO:
                    continue  # p. ej. una espera de n8n del 06/09/2026: es de antes del Centro
                if ahora - inicio > tmax:
                    if _sin_senal(c, p, f"ejecucion:{ej['id']}", ahora,
                                  f"Empezó a las {_hhmm(inicio)} y no ha terminado"):
                        nuevos.append(p.id)
    return nuevos
