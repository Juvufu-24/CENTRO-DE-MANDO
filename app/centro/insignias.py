"""La foto insignia de cada marca: la que enseña su artículo en la web de la colección (PLAN/06, paso 6).

La web de la colección es la dueña del dato (`insignias` en su `biblioteca.db`). El Centro la **lee** de sus archivos, en
solo lectura, y para cambiarla manda la orden al puente: el token de la web lo tiene n8n, no el Centro.

- Un cambio no se da por hecho porque el puente lo acepte, sino cuando la base de la web lo enseña.
- `coleccion.db` se sustituye entera en cada sincronización: se abre una conexión nueva en cada lectura.
"""
from __future__ import annotations

import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

import requests
from flask import Blueprint, current_app, g, jsonify, request, send_file

from . import acceso, db, lanzar
from .marcas import CODIGO

bp = Blueprint("insignias", __name__)
FOTOS = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}

ESQUEMA = """
-- foto vacía: volver a la foto del propio artículo
CREATE TABLE IF NOT EXISTS insignias_cambios (
    id TEXT PRIMARY KEY, articulo TEXT NOT NULL, marca TEXT NOT NULL, foto TEXT NOT NULL, usuario TEXT NOT NULL,
    en TEXT NOT NULL, estado TEXT NOT NULL, motivo TEXT, acabo_en TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS insignias_una_en_vuelo ON insignias_cambios (articulo) WHERE estado = 'enviada';
"""


class SinColeccion(Exception):
    """No se pueden leer los archivos de la web de la colección."""


def cargar(cfg_marcas: dict) -> dict:
    d = dict(cfg_marcas["insignia"])
    if ejemplo := os.environ.get("CENTRO_COLECCION_EJEMPLO"):
        d.update(biblioteca=f"{ejemplo}/biblioteca.db", coleccion=f"{ejemplo}/coleccion.db", fotos=f"{ejemplo}/fotos")
    return d


def clave(marca: str | None) -> str:
    """La misma con la que la web compara marcas: distingue tildes, no mayúsculas."""
    return (marca or "").strip().casefold()


def _consulta(ruta: str, sql: str, valores=()) -> list[sqlite3.Row]:
    try:
        with closing(sqlite3.connect(f"{Path(ruta).absolute().as_uri()}?mode=ro", uri=True, timeout=3)) as c:
            c.row_factory = sqlite3.Row
            return c.execute(sql, valores).fetchall()
    except sqlite3.Error as ex:
        raise SinColeccion("no puedo leer la web de la colección ahora mismo") from ex


def _piezas(cfg: dict, codigos) -> dict[str, dict]:
    codigos = sorted(set(codigos))
    filas = _consulta(cfg["coleccion"], "SELECT codigo, nombre, marca, ruta_foto FROM items "
                      f"WHERE codigo IN ({','.join('?' * len(codigos))})", codigos)
    return {f["codigo"]: dict(f) for f in filas}


def _archivo(cfg: dict, pieza: dict | None) -> Path | None:
    """El archivo de la foto de una pieza. `ruta_foto` es solo un nombre: si no lo es, no vale."""
    nombre = (pieza or {}).get("ruta_foto") or ""
    if not nombre or Path(nombre).name != nombre or Path(nombre).suffix.lower() not in FOTOS:
        return None
    ruta = Path(cfg["fotos"]) / nombre
    return ruta if ruta.is_file() else None


def leer(cfg: dict) -> list[dict]:
    """Los artículos de la web, cada uno con la foto que enseña: la elegida, y si no hay o no tiene archivo, la suya."""
    arts = _consulta(cfg["biblioteca"], "SELECT code_item, marca FROM articulos ORDER BY marca COLLATE NOCASE")
    # La web crea la tabla al elegir la primera foto: sin ella, no hay ninguna elegida
    hay = _consulta(cfg["biblioteca"], "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'insignias'")
    elegidas = {f["marca"]: f["code_item"] for f in
                (_consulta(cfg["biblioteca"], "SELECT marca, code_item FROM insignias") if hay else [])}
    piezas = _piezas(cfg, [a["code_item"] for a in arts] + list(elegidas.values()))
    salen = []
    for a in arts:
        elegida = elegidas.get(clave(a["marca"]), "")
        foto = elegida if elegida and _archivo(cfg, piezas.get(elegida)) else a["code_item"]
        suya = (piezas.get(a["code_item"]) or {}).get("marca")
        # El catálogo de la web filtra por la marca exacta de las piezas, con sus mayúsculas
        salen.append({"articulo": a["code_item"], "marca": a["marca"],
                      "marca_web": suya if clave(suya) == clave(a["marca"]) else a["marca"], "elegida": elegida, "foto": foto,
                      "tiene_foto": _archivo(cfg, piezas.get(foto)) is not None})
    return salen


def resolver(c, cfg: dict, arts: list[dict] | None, ahora: datetime) -> None:
    """Da por hechos los cambios que la web ya enseña, y avisa de los que no han llegado."""
    from . import avisos
    elegidas = {a["articulo"]: a["elegida"] for a in arts or []}
    for r in c.execute("SELECT i.*, l.estado AS lanz FROM insignias_cambios i LEFT JOIN lanzamientos l ON l.id = i.id "
                       "WHERE i.estado = 'enviada'").fetchall():
        if elegidas.get(r["articulo"]) == r["foto"]:
            c.execute("UPDATE insignias_cambios SET estado = 'hecha', acabo_en = ? WHERE id = ?", (db.iso(ahora), r["id"]))
            continue
        if r["lanz"] == "sin_acuse":
            motivo = "El puente no lo recogió: no ha cambiado nada"
        elif ahora - db.leer_iso(r["en"]) > timedelta(minutes=cfg["espera_min"]):
            motivo = f"En {cfg['espera_min']} minutos no se ha visto en la web de la colección"
        else:
            continue
        n = c.execute("UPDATE insignias_cambios SET estado = 'fallida', motivo = ?, acabo_en = ? "
                      "WHERE id = ? AND estado = 'enviada'", (motivo, db.iso(ahora), r["id"])).rowcount
        if n:  # la web y centro-tareas pueden llegar a la vez: avisa solo uno
            avisos.crear(c, tipo="Marcas", regla="marc", proyecto="cerveza", ahora=ahora, boton="marcas",
                         titulo=f"La foto de {r['marca']} no ha cambiado", detalle=motivo, clave=f"insignia:{r['id']}")


def pasada(c, cfg: dict, ahora: datetime) -> None:
    """Una vuelta de centro-tareas: solo mira la web si hay un cambio en camino."""
    if not c.execute("SELECT 1 FROM insignias_cambios WHERE estado = 'enviada'").fetchone():
        return
    try:
        arts = leer(cfg)
    except SinColeccion:
        arts = None  # sin verla no se da por hecho; si vence, avisa
    resolver(c, cfg, arts, ahora)


@bp.get("/api/insignias")
@acceso.requiere_sesion
def ver():
    app = current_app
    cfg, ahora = app.config["INSIGNIAS"], app.config["RELOJ"]()
    try:
        arts = leer(cfg)
    except SinColeccion as ex:
        return jsonify(error=str(ex)), 503
    c = db.conectar(app.config["CENTRO"].db)
    try:
        resolver(c, cfg, arts, ahora)
        ult = {r["articulo"]: r for r in c.execute("SELECT * FROM insignias_cambios ORDER BY en")}
    finally:
        c.close()
    for a in arts:
        r = ult.get(a["articulo"])
        a["cambio"] = {k: r[k] for k in ("foto", "estado", "motivo", "en")} if r and r["estado"] != "hecha" else None
    return jsonify(datos=arts, conectado=bool(cfg["conectado"]) and app.config.get("PUENTE") is not None)


@bp.get("/api/insignias/pieza/<codigo>")
@acceso.requiere_sesion
def pieza(codigo):
    if not CODIGO.match(codigo):
        return jsonify(error="un código es como ET-00015"), 400
    cfg = current_app.config["INSIGNIAS"]
    try:
        p = _piezas(cfg, [codigo]).get(codigo)
    except SinColeccion as ex:
        return jsonify(error=str(ex)), 503
    if p is None:
        return jsonify(error="esa pieza no está en la web de la colección"), 404
    return jsonify(datos={"codigo": codigo, "nombre": p["nombre"], "marca": p["marca"],
                          "tiene_foto": _archivo(cfg, p) is not None})


@bp.get("/api/insignias/foto/<codigo>")
@acceso.requiere_sesion
def foto(codigo):
    cfg = current_app.config["INSIGNIAS"]
    try:
        ruta = _archivo(cfg, _piezas(cfg, [codigo]).get(codigo)) if CODIGO.match(codigo) else None
    except SinColeccion as ex:
        return jsonify(error=str(ex)), 503
    if ruta is None:
        return jsonify(error="esa pieza no tiene foto en la web"), 404
    r = send_file(ruta, mimetype=FOTOS[ruta.suffix.lower()], conditional=True, max_age=300)
    r.cache_control.private, r.cache_control.public = True, None
    return r


def _no_se_puede(cfg: dict, cod: str, nueva: str) -> tuple[dict | None, str | None]:
    a = next((x for x in leer(cfg) if x["articulo"] == cod), None)
    if a is None:
        return None, "Ese artículo no está en la web"
    if nueva == a["elegida"]:
        return a, "Esa ya es su foto"
    if nueva:
        p = _piezas(cfg, [nueva]).get(nueva)
        if p is None:
            return a, "Esa pieza no está en la web de la colección"
        if _archivo(cfg, p) is None:
            return a, "Esa pieza no tiene foto en la web"
        if clave(p["marca"]) != clave(a["marca"]):
            return a, f"Esa pieza es de {p['marca'] or 'otra marca'}, no de {a['marca']}"
    return a, None


@bp.post("/api/insignias/cambiar")
@acceso.requiere_sesion
def cambiar():
    app, cuerpo = current_app, request.get_json(silent=True) or {}
    cfg, ahora = app.config["INSIGNIAS"], app.config["RELOJ"]()
    cod, nueva = cuerpo.get("articulo"), cuerpo.get("foto")
    if (not isinstance(cod, str) or not CODIGO.match(cod) or not isinstance(nueva, str)
            or (nueva and not CODIGO.match(nueva))):
        return jsonify(error="di el artículo y el código de la foto"), 400
    if not cfg["conectado"] or app.config.get("PUENTE") is None:
        return jsonify(error="cambiar la foto desde aquí todavía no está conectado con n8n"), 503
    if nueva == cod:
        nueva = ""  # la del propio artículo no se guarda aparte
    try:
        a, motivo = _no_se_puede(cfg, cod, nueva)
    except SinColeccion as ex:
        return jsonify(error=str(ex)), 503
    if motivo:
        return jsonify(error=motivo), 409
    # La web y el puente admiten una pieza de otra marca si se confirma; el Centro no la deja (Nieto, 28/12/2026)
    que = {"articulo": cod, "foto": nueva, "otra_marca": "no"}
    c = db.conectar(app.config["CENTRO"].db)
    try:
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "marcas.insignia", que, ahora):
            return jsonify(error="hace falta la huella", accion="marcas.insignia", parametros=que), 403
        lid = secrets.token_urlsafe(16)
        try:
            c.execute("INSERT INTO insignias_cambios (id, articulo, marca, foto, usuario, en, estado) "
                      "VALUES (?,?,?,?,?,?, 'enviada')", (lid, cod, a["marca"], nueva, g.usuario, db.iso(ahora)))
        except sqlite3.IntegrityError:
            return jsonify(error="ya hay un cambio en camino para esa marca"), 409
        # Como la respuesta de marcas: se verifica igual que un lanzamiento (§ A20.4), pero no es un proceso
        c.execute("INSERT INTO lanzamientos (id, proceso, accion, parametros, usuario, creado, caduca, estado, motor) "
                  "VALUES (?, 'marcas.insignia', ?,?,?,?,?, 'enviado', 'n8n')",
                  (lid, cfg["accion_puente"], lanzar._canon(que), g.usuario, db.iso(ahora), db.iso(ahora + lanzar.CADUCIDAD)))
        try:
            http = app.config["PUENTE"]({"accion": cfg["accion_puente"], "parametros": que, "lanzamiento_id": lid})
        except requests.RequestException:
            http = 0
        if http != 202:
            c.execute("UPDATE lanzamientos SET estado = 'rechazado' WHERE id = ?", (lid,))
            c.execute("UPDATE insignias_cambios SET estado = 'fallida', motivo = ?, acabo_en = ? WHERE id = ?",
                      ("El puente no lo aceptó: no ha cambiado nada", db.iso(ahora), lid))
            return jsonify(error="el puente no aceptó el cambio: no ha cambiado nada", codigo=http), 502
        from .interruptores import anotar
        anotar(c, g.usuario, "marcas.insignia", {"marca": a["marca"], "foto": nueva or "la del artículo"},
               {"estado": "enviada"}, ahora)
    finally:
        c.close()
    return jsonify(ok=True, id=lid), 202
