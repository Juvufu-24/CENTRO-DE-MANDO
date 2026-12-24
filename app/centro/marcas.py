"""Marcas desde el Centro: la semana por fases, los candidatos y contestarlos con un solo gesto.

`centro-tareas` lee de Notion el LOG DE MARCAS y la BIBLIOTECA CERVEZA cada 10 minutos (`config/marcas.yaml`); la web
solo lee la base. El Centro no escribe en Notion: manda la respuesta al puente, y n8n cambia **las dos** bases.

- Una respuesta no se da por hecha porque el puente la acepte, sino cuando la siguiente lectura la enseña escrita en
  las dos. Si en `espera_min` no aparece, avisa.
- Una lectura que falla, o que trae menos de la mitad de filas que la anterior, no toca nada: vale la última buena.
- El comentario de Nieto es el único texto libre que viaja al puente. Va dentro de `parametros`, así que el puente lo
  verifica, y su único destino es una propiedad de texto de Notion.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import yaml
from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db, lanzar
from .sheets import ErrorLectura

bp = Blueprint("marcas", __name__)
MOTOR = "notion_marcas"
NOMBRE_MOTOR = "Notion, marcas"
FALLOS = 5
PEDIR_CADA = timedelta(seconds=30)
MAD = ZoneInfo("Europe/Madrid")
CANDIDATO = "Candidato artículo"
RESPUESTAS = {"subir": "Subir ya", "aceptar": "Aceptar", "mas_adelante": "Más adelante", "rechazar": "Rechazar"}
MAX_COMENTARIO = 300  # va en la URL con la que el puente verifica: gunicorn corta la línea en 4.094
CODIGO = re.compile(r"^[A-Z]{2}-\d{5}$")

ESQUEMA = """
-- Una sola fila: la última lectura buena, entera, y el último intento.
CREATE TABLE IF NOT EXISTS marcas_lectura (
    id INTEGER PRIMARY KEY CHECK (id = 1), leido_en TEXT, datos TEXT, intentado_en TEXT, error TEXT, pedido_en TEXT
);
-- Cuándo se vio publicado cada artículo: Notion no lo guarda. Los de la primera lectura no entran.
CREATE TABLE IF NOT EXISTS marcas_publicados (codigo TEXT PRIMARY KEY, visto_en TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS marcas_respuestas (
    id TEXT PRIMARY KEY, codigo TEXT NOT NULL, respuesta TEXT NOT NULL, comentario TEXT NOT NULL, usuario TEXT NOT NULL,
    en TEXT NOT NULL, estado TEXT NOT NULL, motivo TEXT, acabo_en TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS marcas_una_en_vuelo ON marcas_respuestas (codigo) WHERE estado = 'enviada';
"""


def cargar(ruta: str | Path, registro) -> dict:
    d = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    for k in ("proceso_publicar", "proceso_proponer"):
        if registro.get(d[k]) is None:
            raise ValueError(f"marcas.yaml: {k} «{d[k]}» no está en el registro")
    if os.environ.get("CENTRO_MODO_LOCAL") == "1":
        d["conectado"] = True
    return d


def _lectura(c):
    c.execute("INSERT OR IGNORE INTO marcas_lectura (id) VALUES (1)")
    return c.execute("SELECT * FROM marcas_lectura WHERE id = 1").fetchone()


def _datos(lec) -> dict:
    return json.loads(lec["datos"]) if lec["datos"] else {"log": [], "biblioteca": []}


def _viejo(cfg, lec, ahora) -> bool:
    return bool(lec["error"]) or ahora - db.leer_iso(lec["leido_en"]) > timedelta(minutes=3 * cfg["cada_min"])


def toca(c, cfg: dict, ahora: datetime) -> bool:
    f = _lectura(c)
    if f["intentado_en"] is None:
        return True
    intento = db.leer_iso(f["intentado_en"])
    if f["pedido_en"] and db.leer_iso(f["pedido_en"]) > intento:
        return True
    # Claude acaba de proponer: se lee ya, sin esperar a la siguiente vuelta
    propuso = c.execute("SELECT MAX(recibido_en) FROM eventos WHERE proceso = ? AND estado IN ('completado', 'parcial')",
                        (cfg["proceso_proponer"],)).fetchone()[0]
    if propuso and db.leer_iso(propuso) > intento:
        return True
    # Con una respuesta en camino se mira cada minuto, para enseñarla hecha cuanto antes
    en_vuelo = c.execute("SELECT 1 FROM marcas_respuestas WHERE estado = 'enviada'").fetchone()
    espera = timedelta(minutes=1) if f["error"] or en_vuelo else timedelta(minutes=cfg["cada_min"])
    return ahora - intento >= espera


# ───────── Lo que se deduce de las dos bases ─────────

def _marca(b: dict) -> str:
    return " ".join((b.get("marca") or "").casefold().split())


def _del_log(datos: dict) -> dict[str, dict]:
    """La fila del LOG que manda para cada código: la pendiente, y si no hay, la última."""
    out: dict[str, dict] = {}
    for f in datos["log"]:
        if f["tipo"] == CANDIDATO and f["codigo"]:
            a = out.get(f["codigo"])
            if a is None or (f["estado"] == "Pendiente", f["fecha"] or "") > (a["estado"] == "Pendiente", a["fecha"] or ""):
                out[f["codigo"]] = f
    return out


def _articulo(cod: str, l: dict | None, b: dict | None, bib: list[dict]) -> dict:
    """Un artículo con lo que dicen las dos bases, en qué grupo cae y qué le impide salir."""
    estado = l["estado"] if l else None
    if (b and b["publicado"]) or (not b and estado == "Publicado"):
        grupo = "publicado"
    elif b and b["marcado"]:
        grupo = "listo"
    else:
        grupo = {"Pendiente": "decidir", "Aceptado": "decidir", "Más adelante": "mas_adelante",
                 "Rechazado": "rechazado"}.get(estado, "libre")
    otro = b and _marca(b) and next((x for x in bib if x["codigo"] != cod and _marca(x) == _marca(b)
                                     and (x["publicado"] or x["marcado"])), None)
    fijo = ("Ya está en la web" if grupo == "publicado" else "No está en la Biblioteca de Notion" if not b
            else f"{b['marca']} ya tiene {'artículo en la web' if otro['publicado'] else 'otro artículo marcado'}: "
                 f"{otro['codigo']}. La web admite uno por marca" if otro else None)
    pulir = "Todavía no está pulido: se pule los martes de madrugada" if b and not b["pulido"] else None
    url = (b or {}).get("url") or (l or {}).get("enlace")
    return {"codigo": cod, "grupo": grupo, "estado": estado, "marca": (b or {}).get("marca") or None,
            "nombre": (b or {}).get("nombre") or (l or {}).get("titulo") or None,
            "motivo": (l or {}).get("motivo") or None, "alternativa": (l or {}).get("alternativa") or None,
            "piezas": (l or {}).get("piezas"), "fecha": (l or {}).get("fecha") or None,
            "comentario": (l or {}).get("comentario") or None,
            "url": url if (url or "").startswith("https://") else None,
            "sin_marcar": grupo == "decidir" and estado == "Aceptado",
            "no_subir": fijo or pulir, "no_aceptar": fijo, "sin_pulir": bool(pulir)}


def articulos(datos: dict) -> dict[str, dict]:
    bib = [b for b in datos["biblioteca"] if b["codigo"]]
    por = {b["codigo"]: b for b in bib}
    log = _del_log(datos)
    return {cod: _articulo(cod, log.get(cod), por.get(cod), bib) for cod in {**por, **log}}


def _escrita(datos: dict, codigo: str, respuesta: str) -> bool:
    """¿Enseña Notion esa respuesta, en las dos bases?"""
    b = next((x for x in datos["biblioteca"] if x["codigo"] == codigo), None)
    l = _del_log(datos).get(codigo)
    if respuesta in ("subir", "aceptar"):
        return bool(b and b["marcado"] and (respuesta == "aceptar" or b["publicado"])
                    and (l is None or l["estado"] in ("Aceptado", "Publicado")))
    quiere = {"mas_adelante": "Más adelante", "rechazar": "Rechazado"}[respuesta]
    return bool(l and l["estado"] == quiere and not (b and b["marcado"]))


# ───────── La vuelta de centro-tareas ─────────

def aplicar(c, cfg: dict, log: list[dict], biblioteca: list[dict], ahora: datetime) -> list[str]:
    """Guarda una lectura buena. Devuelve los candidatos nuevos que esperan respuesta."""
    lec, t = _lectura(c), db.iso(ahora)
    antes, datos = _datos(lec), {"log": log, "biblioteca": biblioteca}
    for k in datos:
        if not datos[k] or len(datos[k]) < len(antes[k]) / 2:
            raise ErrorLectura(f"la lectura trae {len(datos[k])} filas y la anterior {len(antes[k])}: no me fío")
    primera = lec["leido_en"] is None
    viejos, ahora_es = articulos(antes), articulos(datos)
    c.execute("BEGIN IMMEDIATE")
    try:
        c.execute("UPDATE marcas_lectura SET leido_en=?, datos=?, intentado_en=?, error=NULL WHERE id=1",
                  (t, json.dumps(datos, ensure_ascii=False), t))
        if not primera:
            c.executemany("INSERT OR IGNORE INTO marcas_publicados (codigo, visto_en) VALUES (?,?)", [
                (k, t) for k, a in ahora_es.items()
                if a["grupo"] == "publicado" and viejos.get(k, {}).get("grupo") != "publicado"])
        for r in c.execute("SELECT id, codigo, respuesta FROM marcas_respuestas WHERE estado = 'enviada'").fetchall():
            if _escrita(datos, r["codigo"], r["respuesta"]):
                c.execute("UPDATE marcas_respuestas SET estado = 'hecha', acabo_en = ? WHERE id = ?", (t, r["id"]))
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    return [] if primera else sorted(k for k, a in ahora_es.items() if a["grupo"] == "decidir"
                                     and viejos.get(k, {}).get("grupo") != "decidir")


def _vencidas(c, cfg: dict, ahora: datetime) -> None:
    """Las respuestas que no han llegado: el puente no las recogió, o Notion no las enseña a tiempo."""
    from . import avisos
    for r in c.execute("SELECT r.*, l.estado AS lanz FROM marcas_respuestas r LEFT JOIN lanzamientos l ON l.id = r.id "
                       "WHERE r.estado = 'enviada'").fetchall():
        if r["lanz"] == "sin_acuse":
            motivo = "El puente no la recogió: no ha cambiado nada"
        elif ahora - db.leer_iso(r["en"]) > timedelta(minutes=cfg["espera_min"]):
            motivo = f"En {cfg['espera_min']} minutos no se ha visto completa en Notion: míralo allí"
        else:
            continue
        c.execute("UPDATE marcas_respuestas SET estado = 'fallida', motivo = ?, acabo_en = ? WHERE id = ?",
                  (motivo, db.iso(ahora), r["id"]))
        avisos.crear(c, tipo="Marcas", regla="marc", proyecto="cerveza", ahora=ahora, boton="marcas",
                     titulo=f"«{RESPUESTAS[r['respuesta']]}» de {r['codigo']} no ha llegado", detalle=motivo,
                     clave=f"marcas:{r['id']}")


def pasada(c, cfg: dict, lector, ahora: datetime) -> list[str] | None:
    """Una vuelta de centro-tareas. None si no tocaba leer (o no hay lector)."""
    from . import avisos, salud
    if lector is None:
        return None
    nuevos = None
    if toca(c, cfg, ahora):
        antes = c.execute("SELECT estado FROM salud WHERE motor = ?", (MOTOR,)).fetchone()
        try:
            nuevos, ok = aplicar(c, cfg, lector.filas(cfg["log"]), lector.filas(cfg["biblioteca"]), ahora), True
        except ErrorLectura as ex:
            c.execute("UPDATE marcas_lectura SET intentado_en=?, error=? WHERE id=1", (db.iso(ahora), str(ex)))
            nuevos, ok = [], False
        estado = salud.registrar(c, MOTOR, FALLOS, ok, ahora)
        avisos.salud_cambio(c, MOTOR, NOMBRE_MOTOR, antes["estado"] if antes else None, estado, ahora,
                            detalle=f"{FALLOS} lecturas seguidas sin éxito. Marcas enseña la última buena.")
        if nuevos:
            n = len(nuevos)
            avisos.crear(c, tipo="Marcas", regla="marc", proyecto="cerveza", ahora=ahora, boton="marcas",
                         titulo=f"{n} {'artículos esperan' if n > 1 else 'artículo espera'} tu respuesta",
                         detalle=", ".join(nuevos[:12]), clave=f"marcas:{db.iso(ahora)}")
    _vencidas(c, cfg, ahora)  # después de leer: lo que acaba de aparecer ya no está vencido
    return nuevos


# ───────── La web ─────────

def _con_respuesta(c, arts: list[dict]) -> list[dict]:
    ult = {r["codigo"]: r for r in c.execute("SELECT * FROM marcas_respuestas ORDER BY en")}
    for a in arts:
        r = ult.get(a["codigo"])
        a["respuesta"] = {k: r[k] for k in ("respuesta", "estado", "motivo", "en")} if r and r["estado"] != "hecha" else None
    return arts


@bp.get("/api/marcas")
@acceso.requiere_sesion
def ver():
    cfg, ahora = current_app.config["MARCAS"], current_app.config["RELOJ"]()
    local = ahora.astimezone(MAD)
    lunes = (local - timedelta(days=local.weekday())).date().isoformat()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        lec = _lectura(c)
        datos = _datos(lec)
        arts = _con_respuesta(c, [a for a in articulos(datos).values() if a["grupo"] not in ("libre", "publicado")])
        vistos = {f["codigo"]: f["visto_en"] for f in c.execute("SELECT * FROM marcas_publicados")}
    finally:
        c.close()
    arts.sort(key=lambda a: a["codigo"])
    arts.sort(key=lambda a: a["fecha"] or "", reverse=True)
    grupos = {k: [a for a in arts if a["grupo"] == k] for k in ("decidir", "listo", "mas_adelante", "rechazado")}
    todos = articulos(datos)
    publicados = sorted(({**todos[k], "visto_en": v} for k, v in vistos.items() if k in todos
                         and todos[k]["grupo"] == "publicado"), key=lambda a: a["visto_en"], reverse=True)
    sueltas = [{"titulo": f["titulo"], "tipo": f["tipo"], "motivo": f["motivo"], "fecha": f["fecha"] or None,
                "url": f["url"] if (f["url"] or "").startswith("https://") else None}
               for f in datos["log"] if f["estado"] == "Pendiente" and (f["tipo"] != CANDIDATO or not f["codigo"])]
    fechas = [f["fecha"][:10] for f in datos["log"] if f["fecha"]]
    return jsonify(
        datos={**grupos, "propuestas": sueltas, "publicados": publicados[:20],
               "en_web": sum(a["grupo"] == "publicado" for a in todos.values()),
               "semana": {"desde": lunes, "propuesta_en": max(fechas, default=None),
                          "propuesto": max(fechas, default="") >= lunes,
                          "publicados": sum(db.leer_iso(a["visto_en"]).astimezone(MAD).date().isoformat() >= lunes
                                            for a in publicados)},
               "conectado": bool(cfg["conectado"]), "error": lec["error"], "max_comentario": MAX_COMENTARIO,
               "pedido": bool(lec["pedido_en"] and (not lec["intentado_en"] or lec["pedido_en"] > lec["intentado_en"]))},
        leido_en=lec["leido_en"],
        fuente_estado="sin_dato" if lec["leido_en"] is None else "viejo" if _viejo(cfg, lec, ahora) else "fresco")


@bp.get("/api/marcas/buscar")
@acceso.requiere_sesion
def buscar():
    """Los artículos de la Biblioteca por código, marca o nombre: para subir uno que nadie ha propuesto."""
    q = request.args.get("q", "").casefold().split()
    if not q or len(" ".join(q)) < 2:
        return jsonify(datos=[])
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        todos = articulos(_datos(_lectura(c))).values()
        van = [a for a in todos if all(p in f"{a['codigo']} {a['marca']} {a['nombre']}".casefold() for p in q)]
        van.sort(key=lambda a: (a["no_subir"] is not None, a["codigo"]))
        return jsonify(datos=_con_respuesta(c, van[:12]), total=len(van))
    finally:
        c.close()


@bp.post("/api/marcas/leer")
@acceso.requiere_sesion
def leer_ya():
    """«Leer Notion ahora»: la clave solo la tiene centro-tareas, así que se le pide a él."""
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        f = _lectura(c)
        if f["pedido_en"] is None or ahora - db.leer_iso(f["pedido_en"]) >= PEDIR_CADA:
            c.execute("UPDATE marcas_lectura SET pedido_en = ? WHERE id = 1", (db.iso(ahora),))
    finally:
        c.close()
    return jsonify(ok=True), 202


def _no_se_puede(c, app, cfg, a: dict | None, respuesta: str, ahora) -> str | None:
    """Por qué no vale esa respuesta para ese artículo, o None."""
    if a is None:
        return "Ese código no está en la Biblioteca de Notion ni en el LOG"
    if respuesta in ("mas_adelante", "rechazar"):
        if a["grupo"] == "publicado":
            return "Ya está en la web"
        return None if a["estado"] else "Nadie lo ha propuesto: no hay nada que rechazar ni que dejar para más adelante"
    if m := a["no_subir" if respuesta == "subir" else "no_aceptar"]:
        return m
    if respuesta == "subir":
        p = app.config["REGISTRO"].get(cfg["proceso_publicar"])
        if m := lanzar.apagado(c, p):
            return f"«{p.textos['corto']}» {m}"
        if lanzar.en_curso(c, app.config["REGISTRO"], p, ahora):
            return f"«{p.textos['corto']}» ya está en curso: espera a que acabe"
        if c.execute("SELECT 1 FROM marcas_respuestas WHERE estado = 'enviada' AND respuesta = 'subir'").fetchone():
            return "Hay otro artículo subiéndose: espera a que llegue"
    return None


@bp.post("/api/marcas/responder")
@acceso.requiere_sesion
def responder():
    """La respuesta de Nieto, una sola vez: n8n la escribe en el LOG y en la BIBLIOTECA, y si es «subir», publica."""
    app, cuerpo = current_app, request.get_json(silent=True) or {}
    cfg, ahora = app.config["MARCAS"], app.config["RELOJ"]()
    codigo, respuesta, comentario = cuerpo.get("codigo"), cuerpo.get("respuesta"), cuerpo.get("comentario", "")
    if not isinstance(codigo, str) or not CODIGO.match(codigo) or respuesta not in RESPUESTAS:
        return jsonify(error="di el código y la respuesta"), 400
    if not isinstance(comentario, str) or len(comentario) > MAX_COMENTARIO:
        return jsonify(error=f"el comentario, hasta {MAX_COMENTARIO} letras"), 400
    comentario = " ".join(comentario.split())
    if not comentario.isprintable():
        return jsonify(error="el comentario lleva caracteres que no valen"), 400
    if not cfg["conectado"] or app.config.get("PUENTE") is None:
        return jsonify(error="contestar desde aquí todavía no está conectado con n8n: hazlo en Notion"), 503
    que = {"codigo": codigo, "respuesta": respuesta, "comentario": comentario}
    c = db.conectar(app.config["CENTRO"].db)
    try:
        lec = _lectura(c)
        if lec["leido_en"] is None or _viejo(cfg, lec, ahora):
            return jsonify(error="no hay una lectura reciente de Notion: no se contesta a ciegas"), 409
        datos = _datos(lec)
        if m := _no_se_puede(c, app, cfg, articulos(datos).get(codigo), respuesta, ahora):
            return jsonify(error=m), 409
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "marcas.responder", que, ahora):
            return jsonify(error="hace falta la huella", accion="marcas.responder", parametros=que), 403
        l = _del_log(datos).get(codigo)
        b = next((x for x in datos["biblioteca"] if x["codigo"] == codigo), None)
        params = {**que, "pagina_log": l["pagina"] if l else "", "pagina_biblioteca": b["pagina"] if b else ""}
        lid = secrets.token_urlsafe(16)
        try:
            c.execute("INSERT INTO marcas_respuestas (id, codigo, respuesta, comentario, usuario, en, estado) "
                      "VALUES (?,?,?,?,?,?, 'enviada')", (lid, codigo, respuesta, comentario, g.usuario, db.iso(ahora)))
        except sqlite3.IntegrityError:
            return jsonify(error="ya hay una respuesta en camino para ese artículo"), 409
        # Se verifica como cualquier lanzamiento (§ A20.4). No es un proceso: no cuenta como una salida del flujo 8.
        c.execute("INSERT INTO lanzamientos (id, proceso, accion, parametros, usuario, creado, caduca, estado, motor) "
                  "VALUES (?, 'marcas.respuesta', ?,?,?,?,?, 'enviado', 'n8n')",
                  (lid, cfg["accion_puente"], lanzar._canon(params), g.usuario, db.iso(ahora),
                   db.iso(ahora + lanzar.CADUCIDAD)))
        try:
            http = app.config["PUENTE"]({"accion": cfg["accion_puente"], "parametros": params, "lanzamiento_id": lid})
        except requests.RequestException:
            http = 0
        if http != 202:
            c.execute("UPDATE lanzamientos SET estado = 'rechazado' WHERE id = ?", (lid,))
            c.execute("UPDATE marcas_respuestas SET estado = 'fallida', motivo = ?, acabo_en = ? WHERE id = ?",
                      ("El puente no la aceptó: no ha cambiado nada", db.iso(ahora), lid))
            return jsonify(error="el puente no aceptó la respuesta: no ha cambiado nada", codigo=http), 502
        from .interruptores import anotar
        anotar(c, g.usuario, "marcas.responder", {"artículo": codigo, "respuesta": RESPUESTAS[respuesta]}, {"estado": "enviada"}, ahora)
    finally:
        c.close()
    return jsonify(ok=True, id=lid), 202
