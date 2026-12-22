"""Salud de los motores (§ A12, C-ARM-PIE) con el umbral único de § A20.9, y `GET /api/salud` para el pie.

Verde: la última sonda fue bien. Ámbar: falló, pero menos veces seguidas que el umbral. Rojo (suena):
`fallos_para_rojo` fallos seguidos. Vuelve a verde sola en cuanto una sonda va bien.
Pendiente: servidor (carga, memoria, disco, proceso > 90 % de CPU), certificados, Notion, Claude, portátil.
"""
from __future__ import annotations

import os
import socket
from datetime import datetime, timedelta
from pathlib import Path

import requests
import yaml
from flask import Blueprint, current_app, jsonify

from . import db
from .acceso import requiere_sesion

bp = Blueprint("salud", __name__)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS salud (
    motor TEXT PRIMARY KEY, estado TEXT NOT NULL, fallos_seguidos INTEGER NOT NULL,
    ultimo_ok TEXT, comprobado_en TEXT NOT NULL
);
"""
LATIDO_MAX = timedelta(minutes=3)


def cargar_config(ruta: str | Path) -> dict:
    d = yaml.safe_load(Path(ruta).read_text(encoding="utf-8")) or {}
    umbral = int(d.get("fallos_para_rojo", 2))
    sondas = {}
    for clave, s in (d.get("sondas") or {}).items():
        s = {k: os.path.expandvars(v) if isinstance(v, str) else v for k, v in s.items()}  # p. ej. ${N8N_FALSO_PUERTO}
        if s.get("tipo") not in ("http", "tcp"):
            raise ValueError(f"salud.yaml: sonda {clave} con tipo desconocido")
        sondas[clave] = {**s, "umbral": int(s.get("fallos_para_rojo", umbral))}
    return sondas


def sondear(s: dict, timeout: float = 3) -> bool:
    """Solo códigos o conexión: nunca se guarda ni se enseña el cuerpo de una respuesta."""
    try:
        if s["tipo"] == "http":
            return requests.get(s["url"], timeout=timeout, allow_redirects=False).status_code == 200
        with socket.create_connection((s["host"], int(s["puerto"])), timeout=timeout):
            return True
    except (requests.RequestException, OSError):
        return False


def registrar(c, motor: str, umbral: int, ok: bool, ahora: datetime) -> str:
    f = c.execute("SELECT fallos_seguidos FROM salud WHERE motor = ?", (motor,)).fetchone()
    fallos = 0 if ok else (f["fallos_seguidos"] if f else 0) + 1
    estado = "verde" if ok else ("rojo" if fallos >= umbral else "ambar")
    c.execute("INSERT INTO salud (motor, estado, fallos_seguidos, ultimo_ok, comprobado_en) VALUES (?,?,?,?,?) "
              "ON CONFLICT(motor) DO UPDATE SET estado=excluded.estado, fallos_seguidos=excluded.fallos_seguidos, "
              "ultimo_ok=COALESCE(excluded.ultimo_ok, salud.ultimo_ok), comprobado_en=excluded.comprobado_en",
              (motor, estado, fallos, db.iso(ahora) if ok else None, db.iso(ahora)))
    return estado


def pasada(c, sondas: dict, ahora: datetime, sonda=sondear) -> dict[str, str]:
    from .avisos import salud_cambio
    out = {}
    for m, s in sondas.items():
        f = c.execute("SELECT estado FROM salud WHERE motor = ?", (m,)).fetchone()
        out[m] = registrar(c, m, s["umbral"], sonda(s), ahora)
        salud_cambio(c, m, s["nombre"], f["estado"] if f else None, out[m], ahora)
    return out


@bp.get("/api/salud")
@requiere_sesion
def api_salud():
    ahora = current_app.config["RELOJ"]()
    sondas = current_app.config["SONDAS"]
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        c.executescript(ESQUEMA)
        filas = {f["motor"]: dict(f) for f in c.execute("SELECT * FROM salud")}
        latido = db.ultimo_latido(c, "centro-tareas")
        lectura = c.execute("SELECT MAX(leido_en) AS m FROM flujos").fetchone()["m"]
        # A-5: «Claude en línea» no se puede saber; cuándo avisó por última vez, sí
        nube = [p.id for p in current_app.config["REGISTRO"] if p.motor == "claude-nube"]
        claude = c.execute("SELECT MAX(ocurrido_en) AS m FROM eventos WHERE emisor != 'centro' AND proceso IN (%s)"
                           % ",".join("?" * len(nube)), nube).fetchone()["m"] if nube else None
    finally:
        c.close()
    motores = []
    for m, s in sondas.items():
        f = filas.get(m)
        motores.append({"motor": m, "nombre": s["nombre"], "estado": f["estado"] if f else "sin_dato",
                        "ultimo_ok": f["ultimo_ok"] if f else None, "comprobado_en": f["comprobado_en"] if f else None})
    from . import marcas, protocolo
    for m in (protocolo, marcas):  # solo si centro-tareas los lee ya (poner_sheets.sh y la clave de Notion)
        if f := filas.get(m.MOTOR):
            motores.append({"motor": m.MOTOR, "nombre": m.NOMBRE_MOTOR, "estado": f["estado"],
                            "ultimo_ok": f["ultimo_ok"], "comprobado_en": f["comprobado_en"]})
    vigilante_vivo = latido is not None and ahora - latido <= LATIDO_MAX
    peor = "rojo" if not vigilante_vivo or any(x["estado"] == "rojo" for x in motores) else \
        "ambar" if any(x["estado"] in ("ambar", "sin_dato") for x in motores) else "verde"
    return jsonify(datos={"motores": motores, "vigilante_vivo": vigilante_vivo,
                          "aviso_vigilante": None if vigilante_vivo else "el vigilante no responde",
                          "ultima_lectura_n8n": lectura, "ultimo_claude": claude, "peor": peor},
                   leido_en=db.iso(ahora), fuente_estado="fresco" if vigilante_vivo else "viejo")
