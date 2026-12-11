"""Interruptores de n8n: uno por flujo (C-SW-FLUJO) y el de «todos» (C-SW-TODOS, § A6.3).

- Todo cambio pide un permiso de reconfirmación (huella) atado a la acción y a sus parámetros (§ A20.7).
- Nunca se aplica nada solo (P10): ni reintentos automáticos ni deshacer a medias. La única excepción son los
  protocolos, que encienden lo que necesitan y lo devuelven (P17, `rutinas.py`).
- El estado que se enseña es el que se relee de n8n, no lo último que se pulsó.
- En el encendido en bloque, un flujo con borrador distinto del publicado queda fuera (§ A6.2, Q-N1).
"""
from __future__ import annotations

import json
import time

from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db, rutinas

bp = Blueprint("interruptores", __name__)
AMBITOS = {"cerveza", "moneys", "transcripciones", "global"}

ESQUEMA = """
CREATE TABLE IF NOT EXISTS acciones (
    n INTEGER PRIMARY KEY AUTOINCREMENT, en TEXT NOT NULL, usuario TEXT NOT NULL,
    accion TEXT NOT NULL, parametros TEXT NOT NULL, resultado TEXT NOT NULL
);
"""


def anotar(c, usuario, accion, parametros, resultado, ahora):
    """Lo que hace Nieto queda en el registro (§ A19.4): interruptores, lanzamientos, avisos, ajustes."""
    c.execute("INSERT INTO acciones (en, usuario, accion, parametros, resultado) VALUES (?,?,?,?,?)",
              (db.iso(ahora), usuario, accion,
               json.dumps(parametros, ensure_ascii=False), json.dumps(resultado, ensure_ascii=False)))


def _anotar(c, accion, parametros, resultado):
    anotar(c, g.usuario, accion, parametros, resultado, current_app.config["RELOJ"]())


def _permiso(c, accion, parametros) -> bool:
    return acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, accion, parametros,
                                   current_app.config["RELOJ"]())


def _grupo(ambito):
    r = current_app.config["REGISTRO"]
    return r.en_todos(None if ambito == "global" else ambito)


def _lectura():
    """Relee n8n y guarda lo leído: el estado que enseñan las pantallas es el real (§ A6.3)."""
    leido = {f["workflow_id"]: f for f in current_app.config["N8N"].flujos()}
    guardar_lectura(leido.values(), current_app.config["RELOJ"]())
    return leido


def guardar_lectura(flujos, ahora):
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        for f in flujos:
            c.execute("INSERT INTO flujos (workflow_id, publicado, borrador_distinto, leido_en) VALUES (?,?,?,?) "
                      "ON CONFLICT(workflow_id) DO UPDATE SET publicado=excluded.publicado, "
                      "borrador_distinto=excluded.borrador_distinto, leido_en=excluded.leido_en",
                      (f["workflow_id"], int(bool(f["publicado"])),
                       None if f.get("borrador_distinto") is None else int(f["borrador_distinto"]), db.iso(ahora)))
    finally:
        c.close()


def estado_maestro(grupo, leido) -> dict:
    publicados = [p.id for p in grupo if leido.get(p.workflow_id, {}).get("publicado")]
    n, k = len(grupo), len(publicados)
    estado = "encendido" if k == n else "apagado" if k == 0 else "mixto"
    texto = {"encendido": f"encendidos los {n}", "apagado": f"apagados los {n}"}.get(estado, f"mixto: {k} de {n}")
    return {"estado": estado, "texto": texto, "publicados": k, "total": n}


@bp.get("/api/todos/<ambito>")
@acceso.requiere_sesion
def ver_todos(ambito):
    if ambito not in AMBITOS:
        return jsonify(error="ámbito desconocido"), 404
    grupo = _grupo(ambito)
    try:
        leido = _lectura()
    except Exception:
        return jsonify(datos=None, leido_en=None, fuente_estado="sin_respuesta"), 200
    flujos = [{"id": p.id, "nombre": p["nombre"], "publicado": leido.get(p.workflow_id, {}).get("publicado"),
               "borrador_distinto": leido.get(p.workflow_id, {}).get("borrador_distinto")} for p in grupo]
    return jsonify(datos={"maestro": estado_maestro(grupo, leido), "flujos": flujos},
                   leido_en=db.iso(current_app.config["RELOJ"]()), fuente_estado="fresco")


@bp.post("/api/flujos/<proceso_id>/interruptor")
@acceso.requiere_sesion
def cambiar_uno(proceso_id):
    p = current_app.config["REGISTRO"].get(proceso_id)
    if p is None or p.motor != "n8n":
        return jsonify(error="ese proceso no es un flujo de n8n del registro"), 404
    if p.interruptor != "normal":
        return jsonify(error="este flujo tiene candado: no se apaga desde el Centro"), 403
    cuerpo = request.get_json(silent=True) or {}
    if not isinstance(cuerpo.get("encender"), bool):
        return jsonify(error="falta «encender» (true o false)"), 400
    encender = cuerpo["encender"]
    aceptar = cuerpo.get("aceptar_borrador") is True
    accion = "flujo.encender" if encender else "flujo.apagar"
    params = {"id": proceso_id, "aceptar_borrador": aceptar} if encender else {"id": proceso_id}
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if not _permiso(c, accion, params):
            return jsonify(error="hace falta la huella", accion=accion, parametros=params), 403
        n8n = current_app.config["N8N"]
        codigo, r = n8n.encender(p.workflow_id, aceptar) if encender else n8n.apagar(p.workflow_id)
        resultado = {"codigo": codigo, "publicado": (r or {}).get("publicado"), "error": (r or {}).get("error")}
        _anotar(c, accion, params, resultado)
        if codigo == 200 and r and "workflow_id" in r:
            guardar_lectura([r], current_app.config["RELOJ"]())
            rutinas.olvidar(c, [p.workflow_id])  # manda lo último que toca Nieto
    finally:
        c.close()
    if codigo == 409:
        return jsonify(error="borrador", motivo=r.get("motivo"), detalle=r.get("detalle")), 409
    if codigo >= 400:
        return jsonify(error="n8n no aplicó el cambio: el flujo queda como estaba", codigo=codigo), 502
    return jsonify(ok=True, publicado=r["publicado"])


@bp.post("/api/todos/<ambito>/interruptor")
@acceso.requiere_sesion
def cambiar_todos(ambito):
    if ambito not in AMBITOS:
        return jsonify(error="ámbito desconocido"), 404
    cuerpo = request.get_json(silent=True) or {}
    if not isinstance(cuerpo.get("encender"), bool):
        return jsonify(error="falta «encender» (true o false)"), 400
    encender = cuerpo["encender"]
    accion = "todos.encender" if encender else "todos.apagar"
    params = {"ambito": ambito}
    grupo = _grupo(ambito)
    # Al encender, en el orden del ciclo; al apagar, al revés: primero las entradas (§ A6.3)
    lista = grupo if encender else list(reversed(grupo))
    n8n = current_app.config["N8N"]
    pausa = current_app.config.get("PAUSA_INTERRUPTORES", 0.5)
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if not _permiso(c, accion, params):
            return jsonify(error="hace falta la huella", accion=accion, parametros=params), 403
        antes = _lectura()
        resultados = []
        for i, p in enumerate(lista):
            if i and pausa:
                time.sleep(pausa)  # una llamada cada medio segundo
            leido = antes.get(p.workflow_id, {})
            if encender and leido.get("borrador_distinto"):
                resultados.append({"id": p.id, "ok": False, "motivo": "tiene cambios sin publicar: excluido"})
                continue
            if encender and not leido.get("publicado") and leido.get("borrador_distinto") is None:
                resultados.append({"id": p.id, "ok": False,
                                   "motivo": "no se sabe qué versión estaba publicada: excluido, hazlo uno a uno"})
                continue
            try:
                codigo, r = n8n.encender(p.workflow_id) if encender else n8n.apagar(p.workflow_id)
            except Exception as ex:  # sigue con los demás, sin deshacer nada (P10)
                codigo, r = 0, {"error": type(ex).__name__}
            ok = codigo == 200
            if ok:
                rutinas.olvidar(c, [p.workflow_id])
            resultados.append({"id": p.id, "ok": ok, "motivo": None if ok else (r or {}).get("error") or f"código {codigo}"})
        maestro = estado_maestro(grupo, _lectura())  # se relee: el estado es el real
        _anotar(c, accion, params, {"maestro": maestro, "flujos": resultados})
    finally:
        c.close()
    fallidos = [x["id"] for x in resultados if not x["ok"]]
    return jsonify(ok=not fallidos, maestro=maestro, flujos=resultados, reintentar=fallidos)
