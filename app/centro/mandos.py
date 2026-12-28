"""Lo que pintan Mandos y Registro (interfaz v2). Solo lectura de la base: el estado publicado es el que
leyó `centro-n8n` la última vez (cada minuto, y justo después de cada cambio de interruptor)."""
from __future__ import annotations

import json

from flask import Blueprint, current_app, jsonify

from . import acceso, ciclo, db
from .cron import describir
from .estados import calcular, cuando, fuente_estado, proxima, situaciones, NOMBRES
from .interruptores import AMBITOS, estado_maestro
from .lanzar import entrada, sin_conectar

bp = Blueprint("mandos", __name__)

ACCIONES = {
    "flujo.encender": "Encendiste", "flujo.apagar": "Apagaste", "todos.encender": "Encendiste todos",
    "todos.apagar": "Apagaste todos", "horario.encender": "Encendiste el horario de",
    "horario.apagar": "Apagaste el horario de", "lanzamiento": "Lanzaste", "rutina.empezada": "Empezaste la rutina",
    "protocolo.encender": "El protocolo encendió", "protocolo.apagar": "El protocolo volvió a apagar",
    "rutina.cancelada": "Cancelaste la rutina", "enviar": "Enviaste a la cola", "marcas.responder": "Contestaste en marcas", "marcas.insignia": "Cambiaste la foto de una marca", "llave.registrada": "Registraste una llave",
    "llave.revocada": "Revocaste una llave", "aviso.resuelto_a_mano": "Resolviste un aviso a mano",
    "aviso.reabierto": "Reabriste un aviso", "ajuste": "Cambiaste qué suena",
    "revision": "Cerraste una revisión", "desbloqueo": "Saltaste un bloqueo", "ciclo.confirmar": "Corregiste la guía",
    "ciclo.cerrar": "Cerraste un mes", "ciclo.reabrir": "Reabriste un mes", "reconfirmacion.contrasena": "Confirmaste con la contraseña",
}


def _horario(p) -> str:
    if p["horario"]:
        return " · ".join(describir(h["cron"]) for h in p["horario"])
    return {"cerveza.procesar-correo": "mira el correo cada minuto",
            "transcripciones.cola": "recibe links por webhook", "cerveza.consultas": "responde a la web y al bot",
            "cerveza.centro-mando-tg": "espera órdenes del bot", "moneys.lanzador": "espera órdenes del bot",
            "moneys.fase1": "espera el CSV"}.get(p.id, "sin hora (espera su disparo)")


def item(p, sit, leidos, ahora) -> dict:
    est = calcular(p, sit, ahora)
    accion, motivo = entrada(p)
    sig = proxima(p, ahora, sit)
    f = leidos.get(p.workflow_id) if p.workflow_id else None
    return {
        "id": p.id, "proyecto": p.proyecto, "nombre": p["nombre"], "motor": p.motor,
        "interruptor": p.interruptor, "en_todos": bool((p.get("n8n") or {}).get("en_todos")),
        "publicado": None if f is None else bool(f["publicado"]),
        "borrador_distinto": None if f is None or f["borrador_distinto"] is None else bool(f["borrador_distinto"]),
        "programado": sit.programado,
        "horario": _horario(p), "proxima": db.iso(sig) if sig else None,
        "estado": est, "estado_nombre": NOMBRES[est], "cuando": cuando(p, est, sit, ahora),
        "lanzable": accion is not None, "motivo_no": motivo,
        "parametros": p["lanzar"]["parametros"], "pide_huella": p.pide_huella,
        "gasta": p["gasta"], "escribe": p["escribe"], "nota": p.get("nota"), **p.textos,
    }


@bp.get("/api/mandos")
@acceso.requiere_sesion
def mandos():
    app = current_app
    registro = app.config["REGISTRO"]
    ahora = app.config["RELOJ"]()
    c = db.conectar(app.config["CENTRO"].db)
    try:
        sit = situaciones(c, registro)
        leidos = {f["workflow_id"]: f for f in c.execute("SELECT * FROM flujos")}
        fuente, leido_en = fuente_estado(c, ahora)
    finally:
        c.close()
    proyectos = {}
    for p in registro:
        d = proyectos.setdefault(p.proyecto, {"flujos": [], "candados": [], "sub": [], "claude": []})
        it = item(p, sit[p.id], leidos, ahora)
        it["sin_conectar"] = sin_conectar(app, p)
        if p.motor == "n8n":
            grupo = {"normal": "flujos", "siempre": "candados", "ninguno": "sub"}[p.interruptor]
            d[grupo].append(it)
        else:
            d["claude"].append(it)
    for d in proyectos.values():
        d["flujos"].sort(key=lambda x: (not x["en_todos"], registro.get(x["id"])["n8n"].get("orden", 100), x["id"]))
    todos = {a: estado_maestro(registro.en_todos(None if a == "global" else a),
                               {k: {"publicado": bool(v["publicado"])} for k, v in leidos.items()}) for a in AMBITOS}
    return jsonify(datos={"proyectos": proyectos, "todos": todos}, leido_en=leido_en or db.iso(ahora),
                   fuente_estado=fuente)


@bp.get("/api/actividad")
@acceso.requiere_sesion
def actividad():
    """Registro (C-REG): eventos y acciones de Nieto, lo más reciente primero. De MONEYS, sin detalle."""
    app = current_app
    registro = app.config["REGISTRO"]
    c = db.conectar(app.config["CENTRO"].db)
    try:
        filas = []
        for e in c.execute("SELECT * FROM eventos ORDER BY ocurrido_en DESC, n DESC LIMIT 150"):
            p = registro.get(e["proceso"])
            filas.append({"en": e["ocurrido_en"], "tipo": "evento", "proyecto": e["proyecto"], "proceso": e["proceso"],
                          "titulo": p["nombre"] if p else e["proceso"], "estado": e["estado"],
                          "texto": None if (p and p.sin_detalle) else e["resumen"],
                          "procesados": None if (p and p.sin_detalle) else e["procesados"],
                          "origen": e["origen"] or e["emisor"], "execution_url": e["execution_url"]})
        for a in c.execute("SELECT * FROM acciones ORDER BY en DESC, n DESC LIMIT 100"):
            par = json.loads(a["parametros"] or "{}")
            p = registro.get(par.get("id", "")) if isinstance(par.get("id"), str) else None
            if a["accion"].startswith("todos."):
                par = {"de": {"global": "todos los proyectos"}.get(par.get("ambito"), par.get("ambito"))}
            rutina = app.config["RUTINAS"].get(par.get("id")) if a["accion"].startswith("rutina.") else None
            if rutina:
                par = {k: v for k, v in par.items() if k != "id"}
                par = {"rutina": rutina["nombre"], **par}
            texto = p["nombre"] if p else ", ".join(f"{k}: {v}" for k, v in par.items())
            if par.get("ciclo_mes"):
                texto += f" · {ciclo.en_texto(par['ciclo_mes'])}"
            if par.get("mes") and par.get("anio"):
                texto += f" · {ciclo.en_texto(ciclo.mes_de_parametros(par))}"
            if a["accion"] == "revision":
                res = json.loads(a["resultado"] or "{}")
                texto = " · ".join(t for t in (par.get("titulo"), {"buena": "dada por buena"}.get(res.get("resultado"), res.get("resultado")), res.get("nota")) if t)
            del_ciclo = a["accion"] == "desbloqueo" or a["accion"].startswith("ciclo.") or par.get("accion") == "saltar_bloqueo"
            if del_ciclo:
                texto = ciclo.texto_registro(app.config["CICLO"], par, json.loads(a["resultado"] or "{}"))
            filas.append({"en": a["en"], "tipo": "accion",
                          "proyecto": p.proyecto if p else app.config["CICLO"]["proyecto"] if del_ciclo else None,
                          "titulo": ACCIONES.get(a["accion"], a["accion"]), "estado": "accion",
                          "texto": texto,
                          "procesados": None, "origen": a["usuario"], "execution_url": None})
    finally:
        c.close()
    filas.sort(key=lambda x: x["en"], reverse=True)
    return jsonify(datos=filas[:200])
