"""Revisiones de Nieto (P16, § A11.5, C-REV): «una ejecución que Nieto tiene que mirar».

Las abren las tres fases del ciclo de MONEYS al terminar (bien, a medias o mal): «Revisión fase I · <mes>», la de
la II y la de la III. ACTUALIZAR, que hace la II y la III seguidas, abre las dos a la vez (§ A28, 11/12/2026;
antes, una sola: Q-M13 (a)). Mientras haya una abierta no se lanza ninguna fase, salvo saltando el bloqueo (P14,
`ciclo.py`). Un «rechazado» del Lanzador no abre nada: no se ejecutó nada.

Una fase que corre dentro de ACTUALIZAR deja también su propia ejecución en n8n (`padre_de`): si salió bien no abre
otra; si falló, la suya pasa a ser la del fallo.

- Se abre desde `avisos.procesar`, con el evento final del proceso (cursor por `eventos.n`: un reenvío no
  abre otra). Relanzar con una abierta la marca «sustituida» y abre la nueva.
- Nunca se cierra sola (§ A9). «Dar por buena» o «Rechazar» con nota; las dos quedan en el registro.
- Ningún dato de Splitwise (P15): la tarjeta dice dónde mirar, no lo que hay.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from flask import Blueprint, current_app, g, jsonify, request

from . import db
from .acceso import requiere_sesion

bp = Blueprint("revisiones", __name__)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS revisiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT, proceso TEXT NOT NULL, titulo TEXT NOT NULL,
    mes INTEGER, anio INTEGER, motivo TEXT NOT NULL, evento_n INTEGER, lanzamiento_id TEXT,
    execution_url TEXT, abierta_en TEXT NOT NULL, estado TEXT NOT NULL, nota TEXT,
    cerrada_en TEXT, cerrada_por TEXT, aviso_id INTEGER, UNIQUE (evento_n, proceso)
);
CREATE INDEX IF NOT EXISTS revisiones_estado ON revisiones (estado, proceso);
"""

ABIERTAS = ("abierta", "vista")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]

# Qué procesos abren revisión y dónde mirar (§ A11.1, `revisar`). `abre`: las de las fases que hace por dentro.
# Cualquiera abierta bloquea todo lo del ciclo (P16).
ABREN = {
    "moneys.fase1": {
        "nombre": "Revisión fase I",
        "fallo": "Revisión del fallo de la fase I",
        "mirar": ["Los gastos de Trade Republic en «Mismamente Yo Mismo» (Splitwise): corrige ahí lo que haga falta",
                  "Los posibles duplicados que diga el resumen, en Telegram"],
    },
    "moneys.fase2": {
        "nombre": "Revisión fase II",
        "fallo": "Revisión del fallo de la fase II",
        "mirar": ["Tu parte de los gastos del mes, en «Mismamente Yo Mismo» (Splitwise)"],
    },
    "moneys.fase3": {
        "nombre": "Revisión fase III",
        "fallo": "Revisión del fallo de la fase III",
        "mirar": ["Las filas del mes en el Sheet de MONEYS"],
    },
    "moneys.actualizar": {
        "abre": ("moneys.fase2", "moneys.fase3"),
        "mirar": ["Los gastos del mes en los grupos de Splitwise (fase II)",
                  "Las filas del mes en el Sheet de MONEYS (fase III)"],
    },
}


def migrar(c) -> None:
    """Bases de antes del 11/12/2026: un evento solo podía abrir una revisión. Se rehace la tabla con sus filas."""
    def vieja():
        f = c.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'revisiones'").fetchone()
        return f is not None and "evento_n INTEGER UNIQUE" in f["sql"]
    if not vieja():
        return
    c.execute("BEGIN IMMEDIATE")
    try:
        if vieja():  # otro proceso del Centro pudo adelantarse
            c.execute("ALTER TABLE revisiones RENAME TO revisiones_vieja")
            c.execute("DROP INDEX IF EXISTS revisiones_estado")
            for orden in ESQUEMA.split(";"):
                if orden.strip():
                    c.execute(orden)
            c.execute("INSERT INTO revisiones SELECT * FROM revisiones_vieja")
            c.execute("DROP TABLE revisiones_vieja")
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise


def padre_de(c, registro, p, ejecucion_id):
    """La ejecución de otro flujo que llevaba dentro a esta (`n8n.dentro_de`), o None."""
    padre = registro.get((p.get("n8n") or {}).get("dentro_de") or "")
    if padre is None or not ejecucion_id:
        return None
    e = c.execute("SELECT * FROM ejecuciones WHERE id = ? AND workflow_id = ?",
                  (str(ejecucion_id), p.workflow_id)).fetchone()
    if e is None or not e["empezo_en"]:
        return None
    # Una que se quedó colgada no puede tragarse las de después
    desde = db.iso(db.leer_iso(e["empezo_en"]) - timedelta(minutes=padre["confirma"]["tiempo_max_min"]))
    return c.execute("SELECT * FROM ejecuciones WHERE workflow_id = ? AND empezo_en <= ? AND empezo_en >= ? "
                     "AND (acabo_en >= ? OR (acabo_en IS NULL AND estado IN ('running', 'new', 'waiting'))) "
                     "ORDER BY empezo_en DESC LIMIT 1",
                     (padre.workflow_id, e["empezo_en"], desde, e["acabo_en"] or e["empezo_en"])).fetchone()


def _periodo(c, ev) -> tuple[int | None, int | None]:
    """El mes y el año salen del lanzamiento del Centro; lo lanzado por Telegram no los trae."""
    from .ciclo import mes_de_lanzamiento
    m = mes_de_lanzamiento(c, ev["lanzamiento_id"])
    return (int(m[5:]), int(m[:4])) if m else (None, None)


def abrir_si_toca(c, registro, p, ev, cuando: datetime, crear_aviso) -> list[int]:
    """Con el evento final de un proceso que abre revisión. Devuelve los ids de las que abre."""
    d = ABREN.get(p.id)
    c_ = p["confirma"]
    finales = (c_.get("ok") or []) + (c_.get("parcial") or []) + (c_.get("fallo") or [])
    if d is None or ev["estado"] not in finales:
        return []
    fallo = ev["estado"] in (c_.get("fallo") or [])
    if not fallo and padre_de(c, registro, p, ev["ejecucion_id"]):
        return []  # salió bien dentro de ACTUALIZAR: su revisión la abre él
    return [r for q in d.get("abre", (p.id,))
            if (r := _abrir(c, p.proyecto, q, ev, fallo, cuando, crear_aviso)) is not None]


def _abrir(c, proyecto: str, proceso: str, ev, fallo: bool, cuando: datetime, crear_aviso) -> int | None:
    if c.execute("SELECT 1 FROM revisiones WHERE evento_n = ? AND proceso = ?", (ev["n"], proceso)).fetchone():
        return None
    d = ABREN[proceso]
    mes, anio = _periodo(c, ev)
    titulo = (d["nombre"] if not fallo else d["fallo"]) + \
        (f" · {MESES[mes - 1]} {anio}" if mes else "")
    # Las de antes del 11/12/2026 eran de ACTUALIZAR entero: cualquiera de sus fases las sustituye
    suyas = (proceso, "moneys.actualizar" if proceso in ABREN["moneys.actualizar"]["abre"] else proceso)
    c.execute("UPDATE avisos SET estado = 'resuelto', resuelto_en = ?, resuelto_como = 'sustituida' WHERE estado != 'resuelto' "
              "AND id IN (SELECT aviso_id FROM revisiones WHERE proceso IN (?, ?) AND estado IN (?, ?))",
              (db.iso(cuando), *suyas, *ABIERTAS))
    c.execute("UPDATE revisiones SET estado = 'sustituida', cerrada_en = ? WHERE proceso IN (?, ?) AND estado IN (?, ?)",
              (db.iso(cuando), *suyas, *ABIERTAS))
    cur = c.execute("INSERT INTO revisiones (proceso, titulo, mes, anio, motivo, evento_n, lanzamiento_id, "
                    "execution_url, abierta_en, estado) VALUES (?,?,?,?,?,?,?,?,?, 'abierta')",
                    (proceso, titulo, mes, anio, "fallo" if fallo else "ok", ev["n"], ev["lanzamiento_id"],
                     ev["execution_url"], db.iso(cuando)))
    rid = cur.lastrowid
    aviso = crear_aviso(c, tipo="Revisión", regla="rev", titulo=titulo, ahora=cuando, proyecto=proyecto,
                        proceso=proceso, grave=False, boton="revision", clave=f"revision:{rid}",
                        detalle="Hay que mirarla y cerrarla antes de lanzar lo siguiente de MONEYS.")
    c.execute("UPDATE revisiones SET aviso_id = ? WHERE id = ?", (aviso, rid))
    return rid


def abiertas(c) -> list:
    """Las que no dejan lanzar nada del ciclo, la más antigua primero."""
    return c.execute("SELECT id, titulo FROM revisiones WHERE estado IN (?, ?) ORDER BY id", ABIERTAS).fetchall()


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
