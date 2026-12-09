"""Almacén de eventos y su entrada `POST /api/eventos` (§ A4, § A19.4, § A20.5, § A20.10)."""
from __future__ import annotations

import hashlib
import hmac
import sqlite3
from pathlib import Path

import yaml
from flask import Blueprint, current_app, jsonify, request

from . import db
from .registro import ESTADOS, Registro

bp = Blueprint("eventos", __name__)

# Estados que solo escribe el propio Centro, nunca un emisor de fuera.
ESTADOS_INTERNOS = {"sin_senal"}
MAX_TEXTO = 2048  # § A20.8: textos de 2 KB como máximo
PREFIJO_URL = "https://juvufu.duckdns.org/"  # § A20.10


def cargar_emisores(ruta: str, registro: Registro) -> dict[str, set[str]]:
    """Cada emisor, con la lista cerrada de procesos que puede declarar (§ A20.5)."""
    d = yaml.safe_load(Path(ruta).read_text(encoding="utf-8")) or {}
    emisores: dict[str, set[str]] = {}
    for nombre, regla in (d.get("emisores") or {}).items():
        permitidos: set[str] = set()
        for m in regla.get("motores") or []:
            permitidos |= {p.id for p in registro if p.motor == m}
        for pid in regla.get("procesos") or []:
            if registro.get(pid) is None:
                raise ValueError(f"emisores.yaml: {nombre} declara un proceso que no existe: {pid}")
            permitidos.add(pid)
        emisores[nombre] = permitidos
    return emisores


def _emisor_del_token() -> str | None:
    cab = request.headers.get("Authorization", "")
    if not cab.startswith("Bearer "):
        return None
    h = hashlib.sha256(cab[7:].strip().encode()).hexdigest()
    for emisor, esperado in current_app.config["TOKENS"].items():
        if hmac.compare_digest(h, esperado):
            return emisor
    return None


def _texto(v, campo):
    if v is None:
        return None
    if not isinstance(v, str):
        raise ValueError(f"{campo} debe ser texto")
    if len(v.encode()) > MAX_TEXTO:
        raise ValueError(f"{campo} pasa de 2 KB")
    return v


def _entero(v, campo):
    if v is None:
        return None
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise ValueError(f"{campo} debe ser un entero >= 0")
    return v


def guardar(c: sqlite3.Connection, emisor: str, ev: dict) -> bool:
    """Inserta un evento ya validado. Devuelve False si ya estaba (idempotencia por emisor e id)."""
    cur = c.execute(
        "INSERT OR IGNORE INTO eventos (emisor, id_evento, proceso, proyecto, estado, ocurrido_en, recibido_en, "
        "origen, resumen, procesados, duracion_segundos, execution_url, ejecucion_id, lanzamiento_id) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (emisor, ev["id_evento"], ev["proceso"], ev["proyecto"], ev["estado"], ev["ocurrido_en"],
         ev.get("recibido_en") or db.iso(db.ahora()), ev.get("origen"), ev.get("resumen"), ev.get("procesados"),
         ev.get("duracion_segundos"), ev.get("execution_url"), ev.get("ejecucion_id"), ev.get("lanzamiento_id")))
    return cur.rowcount == 1


def marcar_lanzamiento(c, ev: dict) -> None:
    """El evento de un proceso lanzado desde el Centro mueve su lanzamiento (en curso o terminado)."""
    nuevo = "en_curso" if ev["estado"] in ("iniciado", "esperando") else "terminado"
    c.execute("UPDATE lanzamientos SET estado = ? WHERE id = ? AND proceso = ? AND estado != 'terminado'",
              (nuevo, ev["lanzamiento_id"], ev["proceso"]))


def validar(cuerpo, registro: Registro, permitidos: set[str]) -> dict:
    if not isinstance(cuerpo, dict):
        raise ValueError("el cuerpo debe ser un objeto JSON")
    for k in ("proceso", "proyecto", "estado", "id_evento", "ocurrido_en"):
        if not isinstance(cuerpo.get(k), str) or not cuerpo[k]:
            raise ValueError(f"falta «{k}»")
    p = registro.get(cuerpo["proceso"])
    if p is None:
        raise ValueError("proceso desconocido")
    if cuerpo["proceso"] not in permitidos:
        raise PermissionError("este emisor no puede declarar ese proceso")
    if cuerpo["proyecto"] != p.proyecto:
        raise ValueError("el proyecto no es el del proceso")
    if cuerpo["estado"] not in ESTADOS:
        raise ValueError(f"estado desconocido (vale uno de {sorted(ESTADOS)})")
    if len(cuerpo["id_evento"]) > 200:
        raise ValueError("id_evento demasiado largo")
    ocurrido = db.leer_iso(cuerpo["ocurrido_en"])
    ev = {
        "proceso": p.id, "proyecto": p.proyecto, "estado": cuerpo["estado"],
        "id_evento": cuerpo["id_evento"], "ocurrido_en": db.iso(ocurrido),
        "origen": _texto(cuerpo.get("origen"), "origen"),
        "resumen": _texto(cuerpo.get("resumen"), "resumen"),
        "procesados": _entero(cuerpo.get("procesados"), "procesados"),
        "duracion_segundos": _entero(cuerpo.get("duracion_segundos"), "duracion_segundos"),
        "ejecucion_id": _texto(cuerpo.get("ejecucion_id"), "ejecucion_id"),
        "lanzamiento_id": _texto(cuerpo.get("lanzamiento_id"), "lanzamiento_id"),
        "execution_url": None,
    }
    url = cuerpo.get("execution_url")
    if isinstance(url, str) and url.startswith(PREFIJO_URL) and len(url) <= 500:
        ev["execution_url"] = url
    if p.sin_detalle:  # P15 / Q-M5: nada de Splitwise entra en la base
        # El motivo de un rechazo (mes cerrado, orden en marcha) lo escribe el Lanzador, no viene de Splitwise
        ev["resumen"] = ev["resumen"] if ev["estado"] == "rechazado" else None
        ev["procesados"] = None
    return ev


@bp.post("/api/eventos")
def recibir():
    emisor = _emisor_del_token()
    if emisor is None:
        return jsonify(error="token no válido"), 401
    cuerpo = request.get_json(silent=True)
    try:
        ev = validar(cuerpo, current_app.config["REGISTRO"], current_app.config["EMISORES"].get(emisor, set()))
    except PermissionError as ex:
        return jsonify(error=str(ex)), 403
    except ValueError as ex:
        return jsonify(error=str(ex)), 400
    ev["recibido_en"] = db.iso(current_app.config["RELOJ"]())
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        nuevo = guardar(c, emisor, ev)
        if nuevo and ev.get("lanzamiento_id"):
            marcar_lanzamiento(c, ev)
    finally:
        c.close()
    if not nuevo:
        return jsonify(ok=True, duplicado=True), 200
    return jsonify(ok=True, duplicado=False), 201
