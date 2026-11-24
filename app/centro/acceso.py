"""Acceso (§ A2, § A19.1, § A20.6): contraseña de respaldo, sesión de 30 días, frenos de intentos
y permisos de reconfirmación de un solo uso atados a la acción y a sus parámetros.

La llave de acceso WebAuthn vive en `llaves.py`: es la forma normal de entrar y la única que llama a
`emitir_permiso` (fuera de las pruebas).

Generar el hash de la contraseña (va en CENTRO_CLAVE_HASH del .env, nunca la contraseña):
    python -m centro.acceso hash
Reactivar la contraseña tras el tope diario (por SSH, § A20.6):
    python -m centro.acceso reactivar
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import timedelta
from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request

from . import db

bp = Blueprint("acceso", __name__)

COOKIE = "centro_sesion"
DURACION_SESION = timedelta(days=30)        # § A2.2 (Q-A3)
VENTANA_IP = timedelta(minutes=15)          # § A2.1: 10 intentos por IP cada 15 min
MAX_IP = 10
MAX_DIA = 50                                # § A20.6: 50 fallos al día bloquean la contraseña
DURACION_PERMISO = timedelta(minutes=5)     # § A2.3, § A19.1
LONGITUD_MINIMA = 20                        # § A20.6

ESQUEMA = """
CREATE TABLE IF NOT EXISTS sesiones (
    hash TEXT PRIMARY KEY, usuario TEXT NOT NULL, creada TEXT NOT NULL, caduca TEXT NOT NULL,
    via TEXT NOT NULL, revocada INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS intentos (n INTEGER PRIMARY KEY, ip TEXT NOT NULL, en TEXT NOT NULL, ok INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ajustes_acceso (clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS permisos_reauth (
    hash TEXT PRIMARY KEY, usuario TEXT NOT NULL, accion TEXT NOT NULL, parametros TEXT NOT NULL,
    caduca TEXT NOT NULL, usado INTEGER NOT NULL DEFAULT 0
);
"""


def iniciar(c: sqlite3.Connection) -> None:
    c.executescript(ESQUEMA)


# --- contraseña ---

def hash_clave(clave: str, sal: bytes | None = None) -> str:
    sal = sal or secrets.token_bytes(16)
    h = hashlib.scrypt(clave.encode(), salt=sal, n=2 ** 14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${sal.hex()}${h.hex()}"


def comprobar_clave(clave: str, guardado: str) -> bool:
    try:
        tipo, n, r, p, sal, h = guardado.split("$")
        if tipo != "scrypt":
            return False
        calc = hashlib.scrypt(clave.encode(), salt=bytes.fromhex(sal), n=int(n), r=int(r), p=int(p), dklen=len(h) // 2)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(calc.hex(), h)


def _sha(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def _bloqueada(c) -> bool:
    f = c.execute("SELECT valor FROM ajustes_acceso WHERE clave = 'contrasena_bloqueada'").fetchone()
    return bool(f and f["valor"] == "1")


def _ip() -> str:
    # Detrás de nginx: X-Real-IP lo pone nginx (nunca se fía de lo que mande el cliente sin proxy).
    return request.headers.get("X-Real-IP") if current_app.config.get("DETRAS_DE_NGINX") else (request.remote_addr or "?")


@bp.post("/api/acceso/contrasena")
def entrar_con_contrasena():
    ahora = current_app.config["RELOJ"]()
    guardado = current_app.config.get("CLAVE_HASH") or ""
    ip = _ip()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if _bloqueada(c):
            return jsonify(error="contraseña bloqueada: reactivar por SSH"), 423
        fallos_ip = c.execute("SELECT COUNT(*) FROM intentos WHERE ip = ? AND ok = 0 AND en >= ?",
                              (ip, db.iso(ahora - VENTANA_IP))).fetchone()[0]
        if fallos_ip >= MAX_IP:
            return jsonify(error="demasiados intentos: espera 15 minutos"), 429
        cuerpo = request.get_json(silent=True) or {}
        clave = cuerpo.get("contrasena")
        ok = isinstance(clave, str) and bool(guardado) and comprobar_clave(clave, guardado)
        c.execute("INSERT INTO intentos (ip, en, ok) VALUES (?,?,?)", (ip, db.iso(ahora), int(ok)))
        if not ok:
            dia = c.execute("SELECT COUNT(*) FROM intentos WHERE ok = 0 AND en >= ?",
                            (db.iso(ahora - timedelta(days=1)),)).fetchone()[0]
            if dia >= MAX_DIA:
                c.execute("INSERT OR REPLACE INTO ajustes_acceso VALUES ('contrasena_bloqueada', '1')")
            return jsonify(error="contraseña incorrecta"), 401
        token = abrir_sesion(c, "nieto", "contrasena", ahora)
        # § A20.6: cada entrada con contraseña avisa (el push y el chat del vigía, pendientes).
        from .avisos import crear
        crear(c, tipo="Acceso", regla="acceso", titulo="Entrada con la contraseña de respaldo", ahora=ahora,
              grave=False, detalle=f"Desde {ip}. Si no has sido tú, cambia la contraseña.")
    finally:
        c.close()
    r = jsonify(ok=True)
    poner_cookie(r, token)
    return r


def abrir_sesion(c, usuario: str, via: str, ahora) -> str:
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO sesiones (hash, usuario, creada, caduca, via) VALUES (?,?,?,?,?)",
              (_sha(token), usuario, db.iso(ahora), db.iso(ahora + DURACION_SESION), via))
    return token


def poner_cookie(r, token: str) -> None:
    r.set_cookie(COOKIE, token, max_age=int(DURACION_SESION.total_seconds()), httponly=True,
                 secure=True, samesite="Strict", path="/")


@bp.post("/api/acceso/salir")
def salir():
    token = request.cookies.get(COOKIE)
    if token:
        c = db.conectar(current_app.config["CENTRO"].db)
        try:
            c.execute("UPDATE sesiones SET revocada = 1 WHERE hash = ?", (_sha(token),))
        finally:
            c.close()
    r = jsonify(ok=True)
    r.delete_cookie(COOKIE, path="/")
    return r


def _sesion():
    token = request.cookies.get(COOKIE)
    if not token:
        return None
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        f = c.execute("SELECT usuario, caduca, revocada, via FROM sesiones WHERE hash = ?", (_sha(token),)).fetchone()
    finally:
        c.close()
    if not f or f["revocada"] or db.leer_iso(f["caduca"]) <= ahora:
        return None
    return f


def usuario_de_la_sesion() -> str | None:
    f = _sesion()
    return f["usuario"] if f else None


def via_de_la_sesion() -> str | None:
    """«contrasena» o «llave»: cómo se abrió la sesión de esta cookie."""
    f = _sesion()
    return f["via"] if f else None


def requiere_sesion(vista):
    @wraps(vista)
    def envoltura(*a, **k):
        u = usuario_de_la_sesion()
        if u is None:
            return jsonify(error="sin sesión"), 401
        g.usuario = u
        return vista(*a, **k)
    return envoltura


# --- permisos de reconfirmación (§ A19.1) ---

def _canon(parametros: dict) -> str:
    return json.dumps(parametros or {}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def emitir_permiso(c, usuario: str, accion: str, parametros: dict, ahora) -> str:
    """Lo emite la verificación de la huella (WebAuthn, pendiente). Devuelve el token, que no se guarda."""
    token = secrets.token_urlsafe(16)  # 128 bits
    c.execute("INSERT INTO permisos_reauth (hash, usuario, accion, parametros, caduca) VALUES (?,?,?,?,?)",
              (_sha(token), usuario, accion, _canon(parametros), db.iso(ahora + DURACION_PERMISO)))
    return token


def consumir_permiso(c, token: str | None, usuario: str, accion: str, parametros: dict, ahora) -> bool:
    """Un solo uso, 5 minutos, y solo para esa acción con esos parámetros."""
    if not token:
        return False
    cur = c.execute("UPDATE permisos_reauth SET usado = 1 WHERE hash = ? AND usado = 0 AND usuario = ? "
                    "AND accion = ? AND parametros = ? AND caduca > ?",
                    (_sha(token), usuario, accion, _canon(parametros), db.iso(ahora)))
    return cur.rowcount == 1


def _main():
    import getpass
    import sys
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "hash":
        clave = getpass.getpass("Contraseña (20 caracteres o más): ")
        if len(clave) < LONGITUD_MINIMA:
            raise SystemExit("Demasiado corta (§ A20.6)")
        print(hash_clave(clave))
    elif orden == "reactivar":
        from .config import Config
        c = db.conectar(Config().db)
        try:
            iniciar(c)
            c.execute("DELETE FROM ajustes_acceso WHERE clave = 'contrasena_bloqueada'")
        finally:
            c.close()
        print("Contraseña reactivada")
    else:
        raise SystemExit("uso: python -m centro.acceso hash|reactivar")


if __name__ == "__main__":
    _main()
