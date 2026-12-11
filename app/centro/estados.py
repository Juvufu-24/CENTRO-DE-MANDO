"""Calculador de estado de cada proceso (C-PROC-LISTA, § A4, § A19.5) y `GET /api/procesos`.

Una función pura: último evento + hora + estado publicado -> un solo estado. El navegador no deduce
nada. Precedencia: Apagado > Sin señal > En curso > Error > Revisión > Confirmado > Programado.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Blueprint, current_app, jsonify

from . import db, programador
from .acceso import requiere_sesion
from .registro import Proceso

MAD = ZoneInfo("Europe/Madrid")
ORDEN = ["sin_senal", "error", "revision", "en_curso", "programado", "confirmado", "apagado"]  # orden en pantalla
NOMBRES = {"apagado": "Apagado", "sin_senal": "Sin señal", "en_curso": "En curso", "error": "Error",
           "revision": "Revisión", "confirmado": "Confirmado", "programado": "Programado"}
VENTANA_CONFIRMADO = timedelta(hours=24)
EN_CURSO = {"iniciado", "esperando"}
VIEJO = timedelta(minutes=3)  # § A19.2

bp = Blueprint("procesos", __name__)


@dataclass
class Situacion:
    """Lo que se sabe de un proceso en un instante."""
    ultimo: dict | None = None          # último evento que no es del vigilante
    sin_senal: dict | None = None       # último `sin_senal`
    publicado: bool | None = None       # None: n8n no leído o motor sin interruptor
    ejecucion_en_curso: dict | None = None
    programado: bool | None = None      # horario que lleva el Centro (programador.py); None: no tiene
    revision_abierta: int | None = None  # P16: el id de una revisión de Nieto sin cerrar (revisiones.py)


def calcular(p: Proceso, s: Situacion, ahora: datetime) -> str:
    if p.motor == "n8n" and s.publicado is False:
        return "apagado"
    if s.sin_senal and (s.ultimo is None or s.sin_senal["ocurrido_en"] >= s.ultimo["ocurrido_en"]):
        return "sin_senal"
    if s.ejecucion_en_curso or (s.ultimo and s.ultimo["estado"] in EN_CURSO):
        return "en_curso"
    if s.revision_abierta and not (s.ultimo and s.ultimo["estado"] in (p["confirma"].get("fallo") or [])):
        return "revision"
    if s.ultimo:
        c = p["confirma"]
        est = s.ultimo["estado"]
        if est in (c.get("fallo") or []):
            return "error"  # sigue en Error hasta que la siguiente termine bien (§ A9)
        from .revisiones import ABREN
        a_medias = est in (c.get("parcial") or [])
        if a_medias and p.id not in ABREN:  # las de MONEYS tienen revisión propia: cerrada, ya está mirada
            return "revision"
        if (a_medias or est in (c.get("ok") or [])) and ahora - db.leer_iso(s.ultimo["ocurrido_en"]) <= VENTANA_CONFIRMADO:
            return "confirmado"
    return "programado"


def _hora(dt: datetime) -> str:
    return dt.astimezone(MAD).strftime("%H:%M")


def _dia(dt: datetime, ahora: datetime) -> str:
    d, h = dt.astimezone(MAD).date(), ahora.astimezone(MAD).date()
    if d == h:
        return "hoy"
    if d == h - timedelta(days=1):
        return "ayer"
    if d == h + timedelta(days=1):
        return "mañana"
    return dt.astimezone(MAD).strftime("%d/%m")


def _min(td: timedelta) -> str:
    m = int(td.total_seconds() // 60)
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d} min"


def proxima(p: Proceso, ahora: datetime, s: Situacion | None = None) -> datetime | None:
    if s is not None and s.programado is False:
        return None  # su horario está apagado
    fechas = [x for x in (c.siguiente(ahora) for c in p.crons) if x]
    return min(fechas) if fechas else None


def cuando(p: Proceso, estado: str, s: Situacion, ahora: datetime) -> str:
    """«desde 03:00 (lleva 12 min)», «hoy 03:04 · 4 min», «en 8 h (14:00)»; en hora de Madrid."""
    if estado == "en_curso":
        ini = db.leer_iso(s.ultimo["ocurrido_en"]) if s.ultimo and s.ultimo["estado"] in EN_CURSO \
            else db.leer_iso(s.ejecucion_en_curso["empezo_en"])
        return f"desde {_hora(ini)} (lleva {_min(ahora - ini)})"
    if estado in ("confirmado", "error", "revision") and s.ultimo:
        t = db.leer_iso(s.ultimo["ocurrido_en"])
        txt = f"{_dia(t, ahora)} {_hora(t)}"
        if s.ultimo.get("duracion_segundos"):
            txt += f" · {_min(timedelta(seconds=s.ultimo['duracion_segundos'])) if s.ultimo['duracion_segundos'] >= 60 else '<1 min'}"
        return txt
    if estado == "sin_senal" and s.sin_senal:
        # Corto para la columna; la frase entera va en `motivo` (detalle de la fila)
        partes = (s.sin_senal.get("id_evento") or "").split(":", 2)
        if len(partes) == 3 and partes[2][:1].isdigit():
            try:
                return f"debía a las {_hora(db.leer_iso(partes[2]))}"
            except ValueError:
                pass
        return "sin terminar"
    if estado == "apagado":
        return "no correrá"
    sig = proxima(p, ahora, s)
    if s.programado is False:
        return "horario apagado: solo a mano"
    if sig is None:
        return "sin hora (espera su disparo)"
    falta = sig - ahora
    if falta < timedelta(hours=1):
        return f"en {_min(falta)} ({_hora(sig)})"
    if falta < timedelta(hours=24):
        return f"en {int(falta.total_seconds() // 3600)} h ({_hora(sig)})"
    return f"{_dia(sig, ahora)} {_hora(sig)}"


def hora_debida(sin_senal) -> datetime | None:
    """A qué hora tenía que haber salido: la lleva el id del «sin señal» cuando es por horario (vigilante.py)."""
    partes = sin_senal["id_evento"].split(":", 2)
    if len(partes) == 3 and partes[2][:1].isdigit():
        try:
            return db.leer_iso(partes[2])
        except ValueError:
            pass
    return None


def situaciones(c, registro) -> dict[str, Situacion]:
    out = {p.id: Situacion() for p in registro}
    # El último evento por hora de ocurrencia, no por llegada: un reenvío tardío no pisa al nuevo.
    for f in c.execute("SELECT * FROM eventos WHERE estado != 'sin_senal' ORDER BY ocurrido_en, n").fetchall():
        if f["proceso"] in out:
            out[f["proceso"]].ultimo = dict(f)
    for f in c.execute("SELECT * FROM eventos WHERE estado = 'sin_senal' ORDER BY ocurrido_en, n").fetchall():
        if f["proceso"] in out:
            out[f["proceso"]].sin_senal = dict(f)
    publicados = {f["workflow_id"]: bool(f["publicado"]) for f in c.execute("SELECT * FROM flujos")}
    en_curso = {f["workflow_id"]: dict(f) for f in c.execute(
        "SELECT * FROM ejecuciones WHERE estado IN ('running','new','waiting') AND empezo_en IS NOT NULL")}
    prog = programador.encendidos(c)
    for p in registro:
        if programador.programable(p):
            out[p.id].programado = prog.get(p.id, False)
        if p.workflow_id:
            out[p.id].publicado = publicados.get(p.workflow_id)
            out[p.id].ejecucion_en_curso = en_curso.get(p.workflow_id)
    for f in c.execute("SELECT id, proceso FROM revisiones WHERE estado IN ('abierta', 'vista') ORDER BY id"):
        if f["proceso"] in out:
            out[f["proceso"]].revision_abierta = f["id"]
    return out


def fila(p: Proceso, s: Situacion, ahora: datetime) -> dict:
    est = calcular(p, s, ahora)
    detalle = None
    if s.ultimo:
        detalle = {"estado": s.ultimo["estado"], "ocurrido_en": s.ultimo["ocurrido_en"],
                   "duracion_segundos": s.ultimo["duracion_segundos"], "execution_url": s.ultimo["execution_url"]}
        if not p.sin_detalle:  # P15: de MONEYS, ni resumen ni procesados, ni siquiera vacíos
            detalle["resumen"] = s.ultimo["resumen"]
            detalle["procesados"] = s.ultimo["procesados"]
    sig = proxima(p, ahora, s)
    debia = hora_debida(s.sin_senal) or db.leer_iso(s.sin_senal["ocurrido_en"]) if est == "sin_senal" else None
    return {"id": p.id, "proyecto": p.proyecto, "nombre": p["nombre"], "motor": p.motor,
            "estado": est, "estado_nombre": NOMBRES[est], "cuando": cuando(p, est, s, ahora),
            "motivo": s.sin_senal.get("resumen") if est == "sin_senal" and s.sin_senal else None,
            "proxima": db.iso(sig) if sig else None, "candado": p.interruptor == "siempre", "ultimo": detalle,
            "revision": s.revision_abierta, "debia": db.iso(debia) if debia else None, "corto": p.textos["corto"], "para_que": p.get("para_que")}


def ordenar(filas: list[dict]) -> list[dict]:
    def clave(f):
        reciente = -(db.leer_iso(f["ultimo"]["ocurrido_en"]).timestamp()) if f["ultimo"] else 0
        prox = db.leer_iso(f["proxima"]).timestamp() if f["proxima"] else float("inf")
        return (ORDEN.index(f["estado"]), prox if f["estado"] == "programado" else reciente, f["id"])
    return sorted(filas, key=clave)


def contadores(filas: list[dict]) -> dict[str, int]:
    c = {"todos": len(filas)} | {e: 0 for e in ORDEN}
    for f in filas:
        c[f["estado"]] += 1
    return c


def fuente_estado(c, ahora: datetime) -> tuple[str, str | None]:
    # La lectura es de todos a la vez: vale la más reciente. Con la más antigua, un flujo borrado de n8n
    # dejaba «n8n no responde» para siempre.
    f = c.execute("SELECT MAX(leido_en) AS m FROM flujos").fetchone()
    if not f or not f["m"]:
        return "sin_respuesta", None
    leido = db.leer_iso(f["m"])
    return ("viejo" if ahora - leido > VIEJO else "fresco"), f["m"]


@bp.get("/api/procesos")
@requiere_sesion
def api_procesos():
    registro = current_app.config["REGISTRO"]
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        sit = situaciones(c, registro)
        fuente, leido = fuente_estado(c, ahora)
    finally:
        c.close()
    filas = ordenar([fila(p, sit[p.id], ahora) for p in registro])
    return jsonify(datos={"procesos": filas, "contadores": contadores(filas)},
                   leido_en=leido or db.iso(ahora), fuente_estado=fuente)
