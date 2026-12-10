"""Horario propio del Centro para las rutinas de Claude en la nube (Nieto, 10/12/2026; § A27.6).

Los flujos de n8n llevan su horario dentro; una rutina de Claude no, así que la lanza `centro-tareas` a la
hora de su `horario` en el registro. Reglas:
- Su interruptor es de Nieto (P10): nace apagado y nada más que él lo cambia. Apagado, se puede lanzar a mano.
- Una vez por hora programada, aunque centro-tareas se reinicie: se apunta antes de lanzar.
- Si el Centro estaba parado a esa hora, la recupera solo dentro de su `margen_min`. Encenderlo no lanza
  una hora que ya pasó.
- Si no se puede lanzar, se dice con un evento fallido (y su aviso). No se reintenta solo.
"""
from __future__ import annotations

from datetime import timedelta

from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db

bp = Blueprint("programador", __name__)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS programados (
    proceso TEXT PRIMARY KEY, encendido INTEGER NOT NULL, cambiado TEXT NOT NULL, ultima TEXT
);
"""


def programable(p) -> bool:
    return p.motor == "claude-nube" and bool(p["horario"]) and p["claude"].get("horario_centro") is True


def encendidos(c) -> dict[str, bool]:
    return {f["proceso"]: bool(f["encendido"]) for f in c.execute("SELECT proceso, encendido FROM programados")}


def pasada(c, app, ahora) -> list[str]:
    """Lanza lo que toca. Devuelve los procesos lanzados."""
    from .eventos import guardar
    from .lanzar import crear_lanzamiento, en_curso
    registro = app.config["REGISTRO"]
    lanzados = []
    for f in c.execute("SELECT * FROM programados WHERE encendido = 1").fetchall():
        p = registro.get(f["proceso"])
        if p is None or not programable(p):
            continue
        horas = [t for t in (cron.anterior(ahora) for cron in p.crons) if t]
        if not horas:
            continue
        t = max(horas)
        if t < db.leer_iso(f["cambiado"]) or ahora - t > timedelta(minutes=p["margen_min"]):
            continue
        cur = c.execute("UPDATE programados SET ultima = ? WHERE proceso = ? AND encendido = 1 "
                        "AND (ultima IS NULL OR ultima < ?)", (db.iso(t), p.id, db.iso(t)))
        if not cur.rowcount:
            continue
        if en_curso(c, registro, p, ahora):
            continue  # ya la lanzó Nieto o una rutina: esa vale
        codigo, r = crear_lanzamiento(c, app, p, {}, "horario", ahora)
        if codigo == 202:
            lanzados.append(p.id)
            continue
        guardar(c, "centro", {"id_evento": f"horario:{p.id}:{db.iso(t)}", "proceso": p.id, "proyecto": p.proyecto,
                              "estado": "fallido", "ocurrido_en": db.iso(ahora), "recibido_en": db.iso(ahora),
                              "origen": "horario", "resumen": f"No se pudo lanzar a su hora: {r.get('error') or codigo}"})
    return lanzados


@bp.post("/api/horarios/<proceso_id>/interruptor")
@acceso.requiere_sesion
def cambiar(proceso_id):
    p = current_app.config["REGISTRO"].get(proceso_id)
    if p is None or not programable(p):
        return jsonify(error="ese proceso no tiene un horario que lleve el Centro"), 404
    encender = (request.get_json(silent=True) or {}).get("encender")
    if not isinstance(encender, bool):
        return jsonify(error="falta «encender» (true o false)"), 400
    accion, params = ("horario.encender" if encender else "horario.apagar"), {"id": proceso_id}
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, accion, params, ahora):
            return jsonify(error="hace falta la huella", accion=accion, parametros=params), 403
        c.execute("INSERT INTO programados (proceso, encendido, cambiado) VALUES (?,?,?) ON CONFLICT(proceso) "
                  "DO UPDATE SET encendido = excluded.encendido, cambiado = excluded.cambiado",
                  (proceso_id, int(encender), db.iso(ahora)))
        from .interruptores import anotar
        anotar(c, g.usuario, accion, params, {"encendido": encender}, ahora)
    finally:
        c.close()
    return jsonify(ok=True, programado=encender)
