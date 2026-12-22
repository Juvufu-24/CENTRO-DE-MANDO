"""Avisos (§ A9, C-AV-PEST, C-AV-N8N, C-AV-REGLAS): la tabla, su generación y la pestaña.

Se generan desde lo que ya existe: los eventos (fallido, parcial, sin_senal…), las sondas de salud,
el acceso (§ A20.6) y las rutinas. Reglas:
- Un reenvío del mismo evento no crea otro aviso (se procesa por cursor sobre `eventos.n`).
- Los repetidos del mismo proceso y tipo en 30 min se agrupan en uno («3 errores de FOTOS WEB»).
- Un error o un «Sin señal» se resuelve solo cuando el mismo proceso termina bien después.
  Una revisión, nunca sola (§ A11.5). El resto se resuelve a mano.
- Qué suena lo decide la regla de su tipo (Preferencias). De 23:00 a 08:00 solo suena lo grave.
- De MONEYS no se guarda detalle (P15): el texto del aviso no lleva resumen.
Pendiente: el push al móvil (C-ARM-PWA). «Suena» hoy solo se guarda y se enseña.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, g, jsonify, request

from . import db
from .acceso import requiere_sesion

bp = Blueprint("avisos", __name__)
MAD = ZoneInfo("Europe/Madrid")
AGRUPAR = timedelta(minutes=30)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS avisos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, tipo TEXT NOT NULL, regla TEXT NOT NULL,
    proyecto TEXT, proceso TEXT, grave INTEGER NOT NULL, suena INTEGER NOT NULL,
    estado TEXT NOT NULL, titulo TEXT NOT NULL, detalle TEXT, n INTEGER NOT NULL DEFAULT 1,
    creado TEXT NOT NULL, actualizado TEXT NOT NULL, resuelto_en TEXT, resuelto_como TEXT,
    boton TEXT, clave TEXT UNIQUE
);
CREATE INDEX IF NOT EXISTS avisos_estado ON avisos (estado, actualizado);
CREATE TABLE IF NOT EXISTS cursores (nombre TEXT PRIMARY KEY, valor INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS ajustes_avisos (regla TEXT PRIMARY KEY, valor TEXT NOT NULL);
"""

# Reglas de Preferencias (de la maqueta v2). `acceso` no se puede silenciar (§ A20.6).
REGLAS = [
    {"k": "err", "n": "Error de n8n", "def": "suena", "grave": True},
    {"k": "sin", "n": "Sin señal", "def": "suena", "grave": True},
    {"k": "salud", "n": "Salud de un motor", "def": "suena", "grave": True},
    {"k": "cl", "n": "Tarea de Claude fallida", "def": "suena", "grave": True},
    {"k": "rev", "n": "Revisión pendiente", "def": "suena", "grave": False},
    {"k": "rut", "n": "Fin de una rutina", "def": "suena", "grave": False},
    {"k": "tra", "n": "Transcripción rechazada", "def": "suena", "grave": False},
    {"k": "lan", "n": "Lanzado desde el Centro", "def": "registro", "grave": False},
    {"k": "rech", "n": "Orden rechazada por su flujo", "def": "suena", "grave": False},
    {"k": "marc", "n": "Marcas: te esperan o no han llegado", "def": "suena", "grave": False},
    {"k": "prot", "n": "Código nuevo en protocolo", "def": "silencio", "grave": False},
]
VALORES = {"suena", "silencio", "registro"}
FIJAS = {"acceso"}  # siempre suenan


def _regla(c, k: str) -> str:
    if k in FIJAS:
        return "suena"
    f = c.execute("SELECT valor FROM ajustes_avisos WHERE regla = ?", (k,)).fetchone()
    if f:
        return f["valor"]
    return next((r["def"] for r in REGLAS if r["k"] == k), "suena")


def _silencio_nocturno(c) -> bool:
    f = c.execute("SELECT valor FROM ajustes_avisos WHERE regla = 'silencio_nocturno'").fetchone()
    return (f["valor"] if f else "si") == "si"


def _suena(c, regla: str, grave: bool, ahora: datetime) -> bool:
    if _regla(c, regla) != "suena":
        return False
    hora = ahora.astimezone(MAD).hour
    if regla not in FIJAS and _silencio_nocturno(c) and (hora >= 23 or hora < 8) and not grave:
        return False
    return True


def _hhmm(dt) -> str:
    return dt.astimezone(MAD).strftime("%H:%M")


def crear(c, *, tipo, regla, titulo, ahora, proyecto=None, proceso=None, grave=False, detalle=None,
          boton=None, clave=None, agrupar=False) -> int | None:
    """Crea un aviso (o suma uno al grupo abierto del mismo proceso y tipo en 30 min). Devuelve su id."""
    if _regla(c, regla) == "registro":
        return None  # «Solo registro»: no entra en la pestaña
    if agrupar and proceso:
        f = c.execute("SELECT id, n FROM avisos WHERE proceso = ? AND tipo = ? AND estado != 'resuelto' "
                      "AND actualizado >= ? ORDER BY id DESC LIMIT 1",
                      (proceso, tipo, db.iso(ahora - AGRUPAR))).fetchone()
        if f:
            n = f["n"] + 1
            c.execute("UPDATE avisos SET n = ?, actualizado = ?, estado = 'nuevo', detalle = COALESCE(?, detalle) "
                      "WHERE id = ?", (n, db.iso(ahora), detalle, f["id"]))
            return f["id"]
    cur = c.execute(
        "INSERT OR IGNORE INTO avisos (tipo, regla, proyecto, proceso, grave, suena, estado, titulo, detalle, "
        "creado, actualizado, boton, clave) VALUES (?,?,?,?,?,?, 'nuevo', ?,?,?,?,?,?)",
        (tipo, regla, proyecto, proceso, int(grave), int(_suena(c, regla, grave, ahora)), titulo, detalle,
         db.iso(ahora), db.iso(ahora), boton, clave))
    return cur.lastrowid if cur.rowcount else None


def resolver_solos(c, proceso: str, cuando: datetime, tipos=("Error de n8n", "Error de Claude", "Sin señal")) -> int:
    marcas = ",".join("?" * len(tipos))
    cur = c.execute(f"UPDATE avisos SET estado = 'resuelto', resuelto_en = ?, resuelto_como = ? "
                    f"WHERE proceso = ? AND estado != 'resuelto' AND creado <= ? AND tipo IN ({marcas})",
                    (db.iso(cuando), f"resuelto solo a las {_hhmm(cuando)}", proceso, db.iso(cuando), *tipos))
    return cur.rowcount


def procesar(c: sqlite3.Connection, registro, ahora: datetime) -> int:
    """Convierte los eventos nuevos en avisos. Idempotente: un cursor por `eventos.n`."""
    c.execute("BEGIN IMMEDIATE")
    try:
        f = c.execute("SELECT valor FROM cursores WHERE nombre = 'avisos'").fetchone()
        desde = f["valor"] if f else 0
        filas = c.execute("SELECT * FROM eventos WHERE n > ? ORDER BY n", (desde,)).fetchall()
        hechos = 0
        for e in filas:
            p = registro.get(e["proceso"])
            if p is None:
                continue
            cuando = db.leer_iso(e["ocurrido_en"])
            nombre = p["nombre"]
            detalle = None if p.sin_detalle else e["resumen"]
            claude = p.motor.startswith("claude")
            from .revisiones import ABREN, abrir_si_toca
            abrir_si_toca(c, registro, p, e, cuando, crear)
            if e["estado"] == "rechazado":
                crear(c, tipo="Rechazado", regla="rech", titulo=f"Rechazado: {nombre}", ahora=cuando,
                      proyecto=p.proyecto, proceso=p.id, grave=False, detalle=e["resumen"] or "Sin motivo",
                      clave=f"evento:{e['n']}")
                hechos += 1
            elif e["estado"] in (p["confirma"].get("fallo") or []):
                tipo, regla = ("Error de Claude", "cl") if claude else ("Error de n8n", "err")
                id_ = crear(c, tipo=tipo, regla=regla, titulo=f"Error: {nombre}", ahora=cuando, proyecto=p.proyecto,
                            proceso=p.id, grave=True, detalle=detalle or "Sin detalle: ver la ejecución",
                            boton="reintentar", agrupar=True)
                if id_:
                    n = c.execute("SELECT n FROM avisos WHERE id = ?", (id_,)).fetchone()["n"]
                    if n > 1:
                        c.execute("UPDATE avisos SET titulo = ? WHERE id = ?", (f"{n} errores de {nombre}", id_))
                hechos += 1
            elif e["estado"] == "sin_senal":
                crear(c, tipo="Sin señal", regla="sin", titulo=f"Sin señal: {nombre}", ahora=cuando,
                      proyecto=p.proyecto, proceso=p.id, grave=True, detalle=e["resumen"], boton="interruptor",
                      agrupar=True)
                hechos += 1
            elif e["estado"] in (p["confirma"].get("parcial") or []) and p.id not in ABREN:
                crear(c, tipo="Revisión", regla="rev", titulo=f"Revisión: {nombre}", ahora=cuando,
                      proyecto=p.proyecto, proceso=p.id, grave=False,
                      detalle=detalle or "Terminó a medias: hay que mirarlo", clave=f"evento:{e['n']}")
                hechos += 1
            elif e["estado"] in (p["confirma"].get("ok") or []) or e["estado"] in (p["confirma"].get("parcial") or []):
                resolver_solos(c, p.id, cuando)
            elif e["estado"] in ("iniciado", "esperando"):
                resolver_solos(c, p.id, cuando, tipos=("Sin señal",))
            desde = e["n"]
        c.execute("INSERT INTO cursores (nombre, valor) VALUES ('avisos', ?) "
                  "ON CONFLICT(nombre) DO UPDATE SET valor = excluded.valor", (desde,))
        c.execute("COMMIT")
        return hechos
    except Exception:
        c.execute("ROLLBACK")
        raise


def salud_cambio(c, motor: str, nombre: str, antes: str | None, ahora_estado: str, ahora: datetime,
                 detalle: str = "Dos fallos seguidos de su sonda.") -> None:
    """Una sonda que se pone roja crea un aviso grave; al volver a verde, se resuelve sola."""
    if ahora_estado == "rojo" and antes != "rojo":
        crear(c, tipo="Salud", regla="salud", titulo=f"{nombre} no responde", ahora=ahora, grave=True,
              detalle=detalle, proceso=f"salud.{motor}", boton="salud")
    elif ahora_estado == "verde" and antes in ("rojo", "ambar"):
        resolver_solos(c, f"salud.{motor}", ahora, tipos=("Salud",))


def _fila(f) -> dict:
    d = dict(f)
    d["grave"], d["suena"] = bool(d["grave"]), bool(d["suena"])
    d.pop("clave", None)
    return d


@bp.get("/api/avisos")
@requiere_sesion
def listar():
    ver = request.args.get("ver", "sin")
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        procesar(c, current_app.config["REGISTRO"], current_app.config["RELOJ"]())
        q = "SELECT * FROM avisos" + ("" if ver == "todos" else " WHERE estado != 'resuelto'")
        filas = [_fila(f) for f in c.execute(q + " ORDER BY estado = 'resuelto', grave DESC, actualizado DESC LIMIT 300")]
        nuevos = {}
        for f in c.execute("SELECT COALESCE(proyecto, 'centro') AS p, COUNT(*) AS n, SUM(grave) AS g "
                           "FROM avisos WHERE estado = 'nuevo' GROUP BY p"):
            nuevos[f["p"]] = {"nuevos": f["n"], "graves": f["g"] or 0}
        graves_abiertos = {f["p"]: f["n"] for f in c.execute(
            "SELECT COALESCE(proyecto, 'centro') AS p, COUNT(*) AS n FROM avisos "
            "WHERE estado != 'resuelto' AND grave = 1 GROUP BY p")}
    finally:
        c.close()
    return jsonify(datos={"avisos": filas, "nuevos": nuevos, "graves_abiertos": graves_abiertos},
                   leido_en=db.iso(current_app.config["RELOJ"]()), fuente_estado="fresco")


@bp.post("/api/avisos/<int:aid>")
@requiere_sesion
def cambiar(aid):
    """Marcar visto, resolver a mano o reabrir. Cada cambio queda en el registro con la hora."""
    estado = (request.get_json(silent=True) or {}).get("estado")
    if estado not in ("visto", "resuelto", "nuevo"):
        return jsonify(error="estado debe ser visto, resuelto o nuevo"), 400
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        f = c.execute("SELECT * FROM avisos WHERE id = ?", (aid,)).fetchone()
        if f is None:
            return jsonify(error="aviso desconocido"), 404
        if estado == "resuelto":
            c.execute("UPDATE avisos SET estado = 'resuelto', resuelto_en = ?, resuelto_como = ? WHERE id = ?",
                      (db.iso(ahora), f"resuelto a mano a las {_hhmm(ahora)}", aid))
        elif estado == "nuevo":
            c.execute("UPDATE avisos SET estado = 'nuevo', resuelto_en = NULL, resuelto_como = NULL WHERE id = ?", (aid,))
        elif f["estado"] == "nuevo":
            c.execute("UPDATE avisos SET estado = 'visto' WHERE id = ?", (aid,))
        if estado != "visto":
            from .interruptores import anotar
            anotar(c, g.usuario, "aviso." + ("resuelto_a_mano" if estado == "resuelto" else "reabierto"),
                   {"id": aid}, {"titulo": f["titulo"]}, ahora)
    finally:
        c.close()
    return jsonify(ok=True)


@bp.get("/api/preferencias/avisos")
@requiere_sesion
def ver_reglas():
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        reglas = [{**r, "valor": _regla(c, r["k"])} for r in REGLAS]
        silencio = _silencio_nocturno(c)
    finally:
        c.close()
    return jsonify(datos={"reglas": reglas, "silencio_nocturno": silencio})


@bp.post("/api/preferencias/avisos")
@requiere_sesion
def cambiar_regla():
    cuerpo = request.get_json(silent=True) or {}
    k, v = cuerpo.get("regla"), cuerpo.get("valor")
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if k == "silencio_nocturno" and v in ("si", "no"):
            pass
        elif k in {r["k"] for r in REGLAS} and (v in VALORES or v is None):
            pass
        else:
            return jsonify(error="regla o valor no válidos"), 400
        if v is None:
            c.execute("DELETE FROM ajustes_avisos WHERE regla = ?", (k,))
        else:
            c.execute("INSERT INTO ajustes_avisos VALUES (?, ?) ON CONFLICT(regla) DO UPDATE SET valor = excluded.valor",
                      (k, v))
        from .interruptores import anotar
        anotar(c, g.usuario, "ajuste", {"regla": k}, {"valor": v}, ahora)  # § A19.4
    finally:
        c.close()
    return jsonify(ok=True)
