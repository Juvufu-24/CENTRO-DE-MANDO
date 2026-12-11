"""El día entero y los últimos siete días (INTERFAZ_V3.md § 5, A-1 y A-2). Solo lectura de lo ya guardado.

Una «salida» es una ejecución con su hora de inicio, su fin y cómo acabó. Sale de tres tablas y se cuenta una vez:
- `ejecuciones`: lo que n8n dice de cada flujo, con inicio y fin;
- `eventos`: cómo acabó (a medias, rechazado, el resumen) y lo que no pasa por n8n (Claude en la nube);
- `lanzamientos`: lo que se lanzó desde el Centro, para saber cuándo empezó.

En el día van solo los procesos con hora, lo lanzado desde el Centro y las órdenes de la guía de MONEYS (también
las de Telegram). Los que se disparan solos, como el correo o los bots, están en el Registro.
De MONEYS, sin resumen ni recuento (P15).
"""
from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta, timezone

from flask import Blueprint, current_app, jsonify, request

from . import ciclo, db
from .acceso import requiere_sesion
from .estados import EN_CURSO, MAD, calcular, fuente_estado, hora_debida, situaciones
from .revisiones import padre_de

bp = Blueprint("dia", __name__)
PRIMER_DIA = date(2026, 11, 1)  # el Centro no se ocupa de nada anterior (Nieto, 25/11/2026)
COMO = {"success": "ok", "error": "fallo", "crashed": "fallo", "canceled": "fallo",
        "running": "en_curso", "new": "en_curso", "waiting": "en_curso"}
HORIZONTE = timedelta(hours=24)
TOLERANCIA = timedelta(minutes=2)


def limites(dia: date) -> tuple[datetime, datetime]:
    """Medianoche a medianoche en Madrid: con el cambio de hora, 23 o 25 horas."""
    def medianoche(d):
        return datetime.combine(d, time(), tzinfo=MAD).astimezone(timezone.utc)
    return medianoche(dia), medianoche(dia + timedelta(days=1))


def _como(p, estado: str) -> str:
    c = p["confirma"]
    if estado == "rechazado":
        return "rechazado"
    for grupo, sale in (("fallo", "fallo"), ("parcial", "parcial"), ("ok", "ok")):
        if estado in (c.get(grupo) or []):
            return sale
    return "ok"


def _salida(p, inicio: datetime, fin: datetime | None, estado: str, **mas) -> dict:
    return {"proceso": p.id, "proyecto": p.proyecto, "inicio": inicio, "fin": fin, "estado": estado,
            "resumen": None, "procesados": None, "execution_url": None, "lanzado": False, "resuelta": False,
            "revision": None, **mas}


def salidas(c, p, desde: datetime, hasta: datetime, registro=None) -> list[dict]:
    """Todas las de un proceso que empezaron entre esas dos horas, en orden. Con `registro`, sin las que salieron
    bien dentro de otra (la fase II dentro de ACTUALIZAR): ya está la otra."""
    dentro = set()
    a, b = db.iso(desde), db.iso(hasta)
    out, por_id = [], {}
    if p.workflow_id:
        for e in c.execute("SELECT * FROM ejecuciones WHERE workflow_id = ? AND empezo_en >= ? AND empezo_en < ? "
                           "ORDER BY empezo_en", (p.workflow_id, a, b)):
            if e["estado"] not in COMO:
                continue
            if registro is not None and COMO[e["estado"]] != "fallo" and padre_de(c, registro, p, e["id"]):
                dentro.add(str(e["id"]))
                continue
            s = _salida(p, db.leer_iso(e["empezo_en"]), db.leer_iso(e["acabo_en"]) if e["acabo_en"] else None,
                        COMO[e["estado"]])
            por_id[str(e["id"])] = s
            out.append(s)
    # Un final puede llegar pasada la medianoche: se mira un poco más allá y se queda lo que empezó dentro
    for e in c.execute("SELECT v.*, l.creado AS lanzado_en FROM eventos v LEFT JOIN lanzamientos l "
                       "ON l.id = v.lanzamiento_id WHERE v.proceso = ? AND v.ocurrido_en >= ? AND v.ocurrido_en < ? "
                       "AND v.estado NOT IN ('iniciado', 'esperando') ORDER BY v.ocurrido_en, v.n",
                       (p.id, a, db.iso(hasta + timedelta(hours=6)))).fetchall():
        if str(e["ejecucion_id"] or "") in dentro:
            continue
        fin = db.leer_iso(e["ocurrido_en"])
        if e["estado"] == "sin_senal":
            debia = hora_debida(e) or fin
            if desde <= debia < hasta:
                out.append(_salida(p, debia, None, "sin_senal", resumen=e["resumen"]))
            continue
        lanzado = db.leer_iso(e["lanzado_en"]) if e["lanzado_en"] else None
        s = por_id.get(str(e["ejecucion_id"] or "")) or por_id.get(e["id_evento"].split(":", 1)[0])
        if s is None and lanzado:  # el puente avisa con su ejecución, no con la del flujo al que llama
            s = next((x for x in out if x["estado"] != "sin_senal" and not x["lanzado"]
                      and lanzado - TOLERANCIA <= x["inicio"] <= fin), None)
        if s is None:
            inicio = lanzado or fin - timedelta(seconds=e["duracion_segundos"] or 0)
            if not desde <= inicio < hasta:
                continue
            s = _salida(p, inicio, fin, "ok")
            out.append(s)
        s.update(fin=fin, estado=_como(p, e["estado"]), execution_url=e["execution_url"], evento=e["n"],
                 lanzado=lanzado is not None)
        if not p.sin_detalle:
            s.update(resumen=e["resumen"], procesados=e["procesados"])
    out.sort(key=lambda s: s["inicio"])
    for i, s in enumerate(out):  # un fallo deja de contar cuando después sale bien
        s["resuelta"] = s["estado"] in ("fallo", "sin_senal") and any(
            x["estado"] in ("ok", "parcial") for x in out[i + 1:])
    return out


def futuras(p, sit, ahora: datetime, hasta: datetime) -> list[datetime]:
    """Las horas a las que saldrá solo. Lo apagado no sale, y lo de Claude solo si el Centro lleva su horario."""
    if not (sit.publicado is not False if p.motor == "n8n" else sit.programado is True):
        return []
    out = set()
    for cron in p.crons:
        t = cron.siguiente(ahora)
        while t and t < hasta:
            out.add(t)
            t = cron.siguiente(t)
    return sorted(out)


def _json(s: dict) -> dict:
    d = {k: v for k, v in s.items() if k != "evento"}
    d["inicio"], d["fin"] = db.iso(s["inicio"]), db.iso(s["fin"]) if s["fin"] else None
    return d


@bp.get("/api/dia")
@requiere_sesion
def ver_dia():
    app = current_app
    ahora, registro = app.config["RELOJ"](), app.config["REGISTRO"]
    hoy = ahora.astimezone(MAD).date()
    pedida = request.args.get("fecha")
    if pedida and not re.fullmatch(r"\d{4}-\d\d-\d\d", pedida):
        return jsonify(error="fecha: AAAA-MM-DD"), 400
    try:
        dia = date.fromisoformat(pedida) if pedida else hoy
    except ValueError:
        return jsonify(error="esa fecha no existe"), 400
    if not PRIMER_DIA <= dia <= hoy:
        return jsonify(error="solo hay días desde el 01/11/2026 hasta hoy"), 400
    desde, hasta = limites(dia)
    c = db.conectar(app.config["CENTRO"].db)
    try:
        sit = situaciones(c, registro)
        fuente, leido = fuente_estado(c, ahora)
        # Un ACTUALIZAR deja dos: se enseña la primera sin cerrar
        abiertas = {f["evento_n"]: f["id"] for f in c.execute(
            "SELECT id, evento_n FROM revisiones WHERE estado IN ('abierta', 'vista') ORDER BY id DESC")}
        hechas, vienen = [], []
        for p in registro:
            suyas = salidas(c, p, desde, hasta, registro)
            if not p["horario"] and not ciclo.fase_de(app.config["CICLO"], p.id):
                suyas = [s for s in suyas if s["lanzado"]]
            s = sit[p.id]
            va_dentro = s.ejecucion_en_curso and padre_de(c, registro, p, s.ejecucion_en_curso["id"])
            if dia == hoy and calcular(p, s, ahora) == "en_curso" and not va_dentro and not any(x["estado"] == "en_curso" for x in suyas):
                ini = s.ultimo["ocurrido_en"] if s.ultimo and s.ultimo["estado"] in EN_CURSO \
                    else s.ejecucion_en_curso["empezo_en"]
                if p["horario"] or (s.ultimo or {}).get("lanzamiento_id") or ciclo.fase_de(app.config["CICLO"], p.id):
                    suyas.append(_salida(p, db.leer_iso(ini), None, "en_curso"))
            for x in suyas:
                x["revision"] = abiertas.get(x.get("evento"))
            hechas += suyas
            if dia == hoy:
                vienen += [{"proceso": p.id, "proyecto": p.proyecto, "en": t} for t in futuras(p, s, ahora, ahora + HORIZONTE)]
    finally:
        c.close()
    hechas.sort(key=lambda s: (s["inicio"], s["proceso"]))
    vienen.sort(key=lambda s: (s["en"], s["proceso"]))
    return jsonify(datos={"fecha": dia.isoformat(), "ahora": db.iso(ahora), "desde": db.iso(desde), "hasta": db.iso(hasta),
                          "hechas": [_json(s) for s in hechas], "futuras": [{**f, "en": db.iso(f["en"])} for f in vienen]},
                   leido_en=leido or db.iso(ahora), fuente_estado=fuente)


@bp.get("/api/procesos/<proceso_id>/dias")
@requiere_sesion
def ver_dias(proceso_id):
    """Los últimos siete días de un proceso, hoy el último: bien, fallo, sin_senal, en_curso o nada."""
    app = current_app
    p = app.config["REGISTRO"].get(proceso_id)
    if p is None:
        return jsonify(error="proceso desconocido"), 404
    ahora = app.config["RELOJ"]()
    hoy = ahora.astimezone(MAD).date()
    out = []
    c = db.conectar(app.config["CENTRO"].db)
    try:
        for n in range(6, -1, -1):
            dia = hoy - timedelta(days=n)
            l = salidas(c, p, *limites(dia)) if dia >= PRIMER_DIA else []
            malas = [s["estado"] for s in l if s["estado"] in ("fallo", "sin_senal") and not s["resuelta"]]
            estado = "fallo" if "fallo" in malas else "sin_senal" if malas else \
                "en_curso" if any(s["estado"] == "en_curso" for s in l) else \
                "bien" if any(s["estado"] in ("ok", "parcial") for s in l) else "nada"
            out.append({"fecha": dia.isoformat(), "estado": estado, "veces": len(l)})
    finally:
        c.close()
    return jsonify(datos=out, leido_en=db.iso(ahora), fuente_estado="fresco")
