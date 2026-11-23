"""Lanzar un proceso (§ A6.1, § A20.4, § A20.14, C-LAN-N8N).

Una sola ruta, `POST /api/procesos/<id>/lanzar` con `{parametros}`. Comprueba, por este orden: que el
proceso se lanza por el puente, los parámetros contra el registro (listas y rangos cerrados, nunca texto
libre, § A20.10), la huella si el proceso la pide (§ A20.7), y que no esté ya en curso. Después crea un
lanzamiento y se lo pasa al puente `CM · PUENTE`.

El puente, antes de ejecutar nada, pregunta `GET /api/lanzamientos/<id>/verificar` con su token y la
acción y parámetros que recibió: el Centro solo dice «válido» una vez, y solo para lo que él creó.

Pendiente: el bloqueo de la guía de MONEYS (§ A11.3) y el acuse del puente en 60 s (§ A5.5).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import timedelta

import requests
from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db
from .estados import calcular, situaciones

bp = Blueprint("lanzar", __name__)
CADUCIDAD = timedelta(minutes=2)  # lo que tiene el puente para verificar

ESQUEMA = """
CREATE TABLE IF NOT EXISTS lanzamientos (
    id TEXT PRIMARY KEY, proceso TEXT NOT NULL, accion TEXT NOT NULL, parametros TEXT NOT NULL,
    usuario TEXT NOT NULL, creado TEXT NOT NULL, caduca TEXT NOT NULL,
    verificado INTEGER NOT NULL DEFAULT 0, estado TEXT NOT NULL
);
"""


def _canon(d) -> str:
    return json.dumps(d or {}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def validar_parametros(p, recibidos) -> dict:
    if recibidos is None:
        recibidos = {}
    if not isinstance(recibidos, dict):
        raise ValueError("parametros debe ser un objeto")
    declarados = {x["nombre"]: x for x in p["lanzar"]["parametros"]}
    sobran = set(recibidos) - set(declarados)
    if sobran:
        raise ValueError(f"parámetros no declarados: {sorted(sobran)}")
    out = {}
    for nombre, d in declarados.items():
        if nombre not in recibidos:
            raise ValueError(f"falta el parámetro «{nombre}»")
        v = recibidos[nombre]
        if d["tipo"] == "lista":
            if v not in d["valores"]:
                raise ValueError(f"«{nombre}» no es uno de {d['valores']}")
        elif d["tipo"] == "entero":
            if isinstance(v, bool) or not isinstance(v, int) or not (d.get("min", v) <= v <= d.get("max", v)):
                raise ValueError(f"«{nombre}» fuera de rango")
        out[nombre] = v
    return out


class PuenteHttp:
    """Llamada al webhook del puente (en n8n). URL y token, en el .env; aquí solo sus nombres."""

    def __init__(self, url: str, token: str):
        self.url, self.token = url, token

    def __call__(self, cuerpo: dict):
        r = requests.post(self.url, json=cuerpo, timeout=15, headers={"Authorization": f"Bearer {self.token}"})
        return r.status_code


def puente_por_defecto():
    url, token = os.environ.get("CENTRO_PUENTE_URL", ""), os.environ.get("CENTRO_PUENTE_TOKEN", "")
    return PuenteHttp(url, token) if url and token else None


@bp.post("/api/procesos/<proceso_id>/lanzar")
@acceso.requiere_sesion
def lanzar(proceso_id):
    registro = current_app.config["REGISTRO"]
    p = registro.get(proceso_id)
    if p is None:
        return jsonify(error="proceso desconocido"), 404
    accion = (p.get("n8n") or {}).get("accion_puente")
    if not accion:
        return jsonify(error="este proceso no se lanza desde el Centro (sin acción del puente)"), 409
    cuerpo = request.get_json(silent=True) or {}
    try:
        params = validar_parametros(p, cuerpo.get("parametros"))
    except ValueError as ex:
        return jsonify(error=str(ex)), 400
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if p.pide_huella and not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario,
                                                         "lanzar", {"id": proceso_id, **params}, ahora):
            return jsonify(error="hace falta la huella", accion="lanzar", parametros={"id": proceso_id, **params}), 403
        # Concurrencia: no se lanza lo que ya está en curso (11. no tiene bloqueo, § A6.1)
        if calcular(p, situaciones(c, registro)[p.id], ahora) == "en_curso":
            return jsonify(error="ya está en curso"), 409
        pendiente = c.execute("SELECT 1 FROM lanzamientos WHERE proceso = ? AND estado = 'enviado' AND caduca > ?",
                              (p.id, db.iso(ahora))).fetchone()
        if pendiente:
            return jsonify(error="ya hay un lanzamiento esperando al puente"), 409
        lid = secrets.token_urlsafe(16)  # 128 bits
        c.execute("INSERT INTO lanzamientos (id, proceso, accion, parametros, usuario, creado, caduca, estado) "
                  "VALUES (?,?,?,?,?,?,?, 'enviado')",
                  (lid, p.id, accion, _canon(params), g.usuario, db.iso(ahora), db.iso(ahora + CADUCIDAD)))
        puente = current_app.config.get("PUENTE")
        if puente is None:
            c.execute("UPDATE lanzamientos SET estado = 'sin_puente' WHERE id = ?", (lid,))
            return jsonify(error="el puente no está configurado"), 503
        try:
            codigo = puente({"accion": accion, "parametros": params, "lanzamiento_id": lid})
        except requests.RequestException:
            codigo = 0
        if codigo != 202:
            c.execute("UPDATE lanzamientos SET estado = 'rechazado' WHERE id = ?", (lid,))
            return jsonify(error="el puente no aceptó el lanzamiento", codigo=codigo), 502
    finally:
        c.close()
    return jsonify(ok=True, lanzamiento_id=lid), 202


@bp.get("/api/lanzamientos/<lid>/verificar")
def verificar(lid):
    """La pregunta del puente (§ A20.4). Token del puente, de un solo uso, para esa acción y esos parámetros."""
    esperado = current_app.config.get("PUENTE_TOKEN_SHA256") or ""
    cab = request.headers.get("Authorization", "")
    recibido = hashlib.sha256(cab[7:].strip().encode()).hexdigest() if cab.startswith("Bearer ") else ""
    if not esperado or not hmac.compare_digest(recibido, esperado):
        return jsonify(valido=False), 401
    accion = request.args.get("accion", "")
    try:
        params = json.loads(request.args.get("parametros", "{}"))
    except ValueError:
        return jsonify(valido=False), 400
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        cur = c.execute("UPDATE lanzamientos SET verificado = 1, estado = 'verificado' WHERE id = ? AND verificado = 0 "
                        "AND accion = ? AND parametros = ? AND caduca > ? AND estado = 'enviado'",
                        (lid, accion, _canon(params), db.iso(ahora)))
        ok = cur.rowcount == 1
    finally:
        c.close()
    return jsonify(valido=ok), 200 if ok else 403
