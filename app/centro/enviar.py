"""Enviar a la cola de Transcripciones (§ A14, P3, C-TRA-ENVIO, M-10).

Reenvía exactamente lo que manda el formulario de /entrada/: `entrada` y `forzar_whisper`, por POST JSON
al webhook `cola-transcripcion` del flujo de la cola. Sin huella (C-TRA-ENVIO): solo crea una fila en la
cola. Avisa si el flujo está apagado y si el mismo link se envió en las últimas 24 h.
"""
from __future__ import annotations

import os
import re
from datetime import timedelta

import requests
from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db

bp = Blueprint("enviar", __name__)
MAX = 2048
REPETIDO = timedelta(hours=24)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS envios (
    n INTEGER PRIMARY KEY AUTOINCREMENT, entrada TEXT NOT NULL, origen TEXT, forzar_whisper INTEGER NOT NULL,
    en TEXT NOT NULL, resultado TEXT NOT NULL, motivo TEXT
);
"""


def origen(entrada: str) -> str | None:
    """La misma clasificación que el flujo (`Clasificar origen`): YouTube, X, archivo local u otro link."""
    t = entrada.strip()
    if re.search(r"(^|//|\.)(youtube\.com|youtu\.be)/", t, re.I):
        return "YouTube"
    if re.search(r"(^|//)(www\.)?(x|twitter)\.com/", t, re.I):
        return "X"
    if re.match(r"^[a-zA-Z]:\\", t) or t.startswith("/") or t.startswith("\\\\"):
        return "Archivo local"
    if re.match(r"^https?://", t, re.I):
        return "Otro link"
    return None


class ColaHttp:
    def __init__(self, url: str):
        self.url = url

    def __call__(self, cuerpo: dict):
        r = requests.post(self.url, json=cuerpo, timeout=20)
        try:
            return r.status_code, r.json()
        except ValueError:
            return r.status_code, None


def cola_por_defecto():
    url = os.environ.get("CENTRO_COLA_WEBHOOK", "")
    return ColaHttp(url) if url else None


@bp.post("/api/enviar")
@acceso.requiere_sesion
def enviar():
    app = current_app
    cuerpo = request.get_json(silent=True) or {}
    entrada = cuerpo.get("entrada")
    if not isinstance(entrada, str) or not entrada.strip():
        return jsonify(error="pega un link o una ruta"), 400
    entrada = entrada.strip()
    if len(entrada.encode()) > MAX:
        return jsonify(error="demasiado largo (2 KB como mucho)"), 400
    forzar = cuerpo.get("forzar_whisper") is True
    ahora = app.config["RELOJ"]()
    c = db.conectar(app.config["CENTRO"].db)
    try:
        p = app.config["REGISTRO"].get("transcripciones.cola")
        f = c.execute("SELECT publicado FROM flujos WHERE workflow_id = ?", (p.workflow_id,)).fetchone()
        if f is not None and not f["publicado"]:
            return jsonify(error="apagado", detalle="El flujo de la cola está apagado: no recibirá nada hasta que lo enciendas."), 409
        if not cuerpo.get("repetir"):
            prev = c.execute("SELECT en FROM envios WHERE entrada = ? AND resultado = 'aceptado' AND en >= ? "
                             "ORDER BY n DESC LIMIT 1", (entrada, db.iso(ahora - REPETIDO))).fetchone()
            if prev:
                return jsonify(error="repetido", enviado_en=prev["en"]), 409
        cola = app.config.get("COLA")
        if cola is None:
            return jsonify(error="el webhook de la cola no está configurado"), 503
        try:
            codigo, r = cola({"entrada": entrada, "forzar_whisper": forzar})
        except requests.RequestException:
            codigo, r = 0, None
        if codigo != 200 or not isinstance(r, dict):
            c.execute("INSERT INTO envios (entrada, origen, forzar_whisper, en, resultado, motivo) VALUES (?,?,?,?,?,?)",
                      (entrada, origen(entrada), int(forzar), db.iso(ahora), "fallo", f"código {codigo}"))
            return jsonify(error="la cola no respondió: no se ha creado ninguna fila", codigo=codigo), 502
        aceptado = bool(r.get("ok"))
        motivo = None if aceptado else str(r.get("motivo") or "entrada no reconocida")[:300]
        c.execute("INSERT INTO envios (entrada, origen, forzar_whisper, en, resultado, motivo) VALUES (?,?,?,?,?,?)",
                  (entrada, r.get("origen") or origen(entrada), int(forzar), db.iso(ahora),
                   "aceptado" if aceptado else "rechazado", motivo))
        from .interruptores import anotar
        anotar(c, g.usuario, "enviar", {"origen": origen(entrada)}, {"aceptado": aceptado}, ahora)
    finally:
        c.close()
    if not aceptado:
        return jsonify(ok=False, motivo=motivo), 422
    return jsonify(ok=True, origen=r.get("origen") or origen(entrada), estado=r.get("estado", "Pendiente"))


@bp.get("/api/enviar/ultimos")
@acceso.requiere_sesion
def ultimos():
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        filas = [dict(f) for f in c.execute("SELECT entrada, origen, en, resultado, motivo FROM envios ORDER BY n DESC LIMIT 10")]
    finally:
        c.close()
    return jsonify(datos=filas)
