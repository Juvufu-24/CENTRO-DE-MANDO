"""Revisiones de Nieto (P16, § A11.5, C-REV): «una ejecución que Nieto tiene que mirar».

De momento solo las abre ACTUALIZAR de MONEYS (Q-M13, respuesta (a) del 09/12/2026): una sola
«Revisión actualizar · <mes> <año>» al terminar (bien, a medias o mal), que hay que cerrar antes del
siguiente ACTUALIZAR o de subir el CSV del mes siguiente (fase I). Un «rechazado» del Lanzador no abre
nada: no se ejecutó nada.

- Se abre desde `avisos.procesar`, con el evento final del proceso (cursor por `eventos.n`: un reenvío no
  abre otra). Relanzar con una abierta la marca «sustituida» y abre la nueva.
- Nunca se cierra sola (§ A9). «Dar por buena» o «Rechazar» con nota; las dos quedan en el registro.
- Ningún dato de Splitwise (P15): la tarjeta dice dónde mirar, no lo que hay.
"""
from __future__ import annotations

import json
from datetime import datetime

from flask import Blueprint, current_app, g, jsonify, request

from . import db
from .acceso import requiere_sesion

bp = Blueprint("revisiones", __name__)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS revisiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT, proceso TEXT NOT NULL, titulo TEXT NOT NULL,
    mes INTEGER, anio INTEGER, motivo TEXT NOT NULL, evento_n INTEGER UNIQUE, lanzamiento_id TEXT,
    execution_url TEXT, abierta_en TEXT NOT NULL, estado TEXT NOT NULL, nota TEXT,
    cerrada_en TEXT, cerrada_por TEXT, aviso_id INTEGER
);
CREATE INDEX IF NOT EXISTS revisiones_estado ON revisiones (estado, proceso);
"""

ABIERTAS = ("abierta", "vista")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

# Qué procesos abren revisión, qué bloquea mientras está abierta y dónde mirar (§ A11.1, `revisar`).
ABREN = {
    "moneys.actualizar": {
        "nombre": "Revisión actualizar",
        "bloquea": ("moneys.actualizar", "moneys.fase1"),
        "mirar": ["Los gastos del mes en los grupos de Splitwise (fase II)",
                  "Las filas del mes en el Sheet de MONEYS (fase III)"],
    },
}


def _periodo(c, ev) -> tuple[int | None, int | None]:
    """El mes y el año salen del lanzamiento del Centro; un ACTUALIZAR de Telegram no los trae."""
    if not ev["lanzamiento_id"]:
        return None, None
    f = c.execute("SELECT parametros FROM lanzamientos WHERE id = ?", (ev["lanzamiento_id"],)).fetchone()
    try:
        p = json.loads(f["parametros"]) if f else {}
    except ValueError:
        p = {}
    mes, anio = p.get("mes"), p.get("anio")
    return (mes, anio) if isinstance(mes, int) and isinstance(anio, int) else (None, None)


def abrir_si_toca(c, p, ev, cuando: datetime, crear_aviso) -> int | None:
    """Con el evento final de un proceso que abre revisión. Devuelve el id de la revisión, o None."""
    d = ABREN.get(p.id)
    c_ = p["confirma"]
    finales = (c_.get("ok") or []) + (c_.get("parcial") or []) + (c_.get("fallo") or [])
    if d is None or ev["estado"] not in finales:
        return None
    if c.execute("SELECT 1 FROM revisiones WHERE evento_n = ?", (ev["n"],)).fetchone():
        return None
    mes, anio = _periodo(c, ev)
    fallo = ev["estado"] in (c_.get("fallo") or [])
    titulo = (d["nombre"] if not fallo else "Revisión del fallo de actualizar") + \
        (f" · {MESES[mes - 1]} {anio}" if mes else "")
    c.execute("UPDATE revisiones SET estado = 'sustituida', cerrada_en = ? WHERE proceso = ? AND estado IN (?, ?)",
              (db.iso(cuando), p.id, *ABIERTAS))
    cur = c.execute("INSERT INTO revisiones (proceso, titulo, mes, anio, motivo, evento_n, lanzamiento_id, "
                    "execution_url, abierta_en, estado) VALUES (?,?,?,?,?,?,?,?,?, 'abierta')",
                    (p.id, titulo, mes, anio, "fallo" if fallo else "ok", ev["n"], ev["lanzamiento_id"],
                     ev["execution_url"], db.iso(cuando)))
    rid = cur.lastrowid
    aviso = crear_aviso(c, tipo="Revisión", regla="rev", titulo=titulo, ahora=cuando, proyecto=p.proyecto,
                        proceso=p.id, grave=False, boton="revision", clave=f"revision:{rid}",
                        detalle="Hay que mirarla y cerrarla antes del siguiente ACTUALIZAR o de subir el CSV.")
    c.execute("UPDATE revisiones SET aviso_id = ? WHERE id = ?", (aviso, rid))
    return rid


def bloqueo(c, proceso_id: str) -> str | None:
    """Q-M13: con una revisión abierta, ni otro ACTUALIZAR ni la fase I."""
    for origen, d in ABREN.items():
        if proceso_id in d["bloquea"]:
            f = c.execute("SELECT titulo FROM revisiones WHERE proceso = ? AND estado IN (?, ?) ORDER BY id DESC",
                          (origen, *ABIERTAS)).fetchone()
            if f:
                return f"antes hay que cerrar «{f['titulo']}» (Avisos)"
    return None


def abierta_de(c, proceso_id: str) -> bool:
    return c.execute("SELECT 1 FROM revisiones WHERE proceso = ? AND estado IN (?, ?)",
                     (proceso_id, *ABIERTAS)).fetchone() is not None


def _fila(f) -> dict:
    d = dict(f)
    d["mirar"] = ABREN.get(d["proceso"], {}).get("mirar", [])
    return d


@bp.get("/api/revisiones")
@requiere_sesion
def lista():
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        filas = c.execute("SELECT * FROM revisiones ORDER BY id DESC LIMIT 50").fetchall()
    finally:
        c.close()
    return jsonify(revisiones=[_fila(f) for f in filas])


@bp.post("/api/revisiones/<int:rid>/cerrar")
@requiere_sesion
def cerrar(rid: int):
    """Cerrar no lanza nada: no pide huella (C-REV). Queda en el registro."""
    cuerpo = request.get_json(silent=True) or {}
    resultado, nota = cuerpo.get("resultado"), cuerpo.get("nota")
    if resultado not in ("buena", "rechazada"):
        return jsonify(error="resultado: «buena» o «rechazada»"), 400
    if nota is not None and (not isinstance(nota, str) or len(nota) > 500):
        return jsonify(error="la nota es un texto de 500 caracteres como mucho"), 400
    nota = (nota or "").strip() or None
    if resultado == "rechazada" and not nota:
        return jsonify(error="para rechazarla hace falta una nota"), 400
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        c.execute("BEGIN IMMEDIATE")
        f = c.execute("SELECT * FROM revisiones WHERE id = ?", (rid,)).fetchone()
        if f is None:
            c.execute("ROLLBACK")
            return jsonify(error="no existe"), 404
        if f["estado"] not in ABIERTAS:
            c.execute("ROLLBACK")
            return jsonify(error=f"ya está {f['estado']}"), 409
        c.execute("UPDATE revisiones SET estado = ?, nota = ?, cerrada_en = ?, cerrada_por = ? WHERE id = ?",
                  (resultado, nota, db.iso(ahora), g.usuario, rid))
        if f["aviso_id"]:
            c.execute("UPDATE avisos SET estado = 'resuelto', resuelto_en = ?, resuelto_como = ? WHERE id = ?",
                      (db.iso(ahora), "dada por buena" if resultado == "buena" else "rechazada", f["aviso_id"]))
        from .interruptores import anotar
        anotar(c, g.usuario, "revision", {"id": rid, "titulo": f["titulo"]},
               {"resultado": resultado, "nota": nota}, ahora)
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    finally:
        c.close()
    return jsonify(ok=True, estado=resultado)
