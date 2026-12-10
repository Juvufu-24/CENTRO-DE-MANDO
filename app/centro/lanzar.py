"""Lanzar un proceso (§ A6.1, § A7.2, § A19.9, § A20.4, § A20.14, C-LAN-N8N, C-CMD).

Una sola ruta, `POST /api/procesos/<id>/lanzar` con `{parametros}`. Comprueba, por este orden: que el
proceso tiene entrada invocable, los parámetros contra el registro (listas y rangos cerrados, nunca
texto libre, § A20.10), la huella si el proceso la pide (§ A20.7), el bloqueo de la guía (§ A11.3) y que
no esté ya en curso. Después crea un lanzamiento y lo entrega a su motor:

- **n8n**: al puente `CM · PUENTE`. El puente, antes de ejecutar nada, pregunta
  `GET /api/lanzamientos/<id>/verificar` con su token y la acción y parámetros que recibió: el Centro solo
  dice «válido» una vez, y solo para lo que él creó. Sin verificación en 60 s, error (§ A5.5).
- **claude-nube**: a la rutina de Claude en la nube, por su disparador (medido en H2, M-31; en local, simulado).
- **claude-portatil**: a la cola que recoge el agente del portátil (§ A19.9). Caduca a las 24 h.

Las rutinas lanzan sus pasos con `crear_lanzamiento` y la huella que se dio al empezar la rutina.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import timedelta

import requests
from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, ciclo, db
from .estados import calcular, situaciones

bp = Blueprint("lanzar", __name__)
CADUCIDAD = timedelta(minutes=2)       # lo que tiene el puente para verificar
COLA_DURA = timedelta(hours=24)        # lo que espera una tarea del portátil (§ A19.9)
ACTIVOS = ("enviado", "verificado", "aceptado", "en_cola", "recogido", "en_curso")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS lanzamientos (
    id TEXT PRIMARY KEY, proceso TEXT NOT NULL, accion TEXT NOT NULL, parametros TEXT NOT NULL,
    usuario TEXT NOT NULL, creado TEXT NOT NULL, caduca TEXT NOT NULL,
    verificado INTEGER NOT NULL DEFAULT 0, estado TEXT NOT NULL, motor TEXT, rutina TEXT, sesion_url TEXT
);
"""


def _canon(d) -> str:
    return json.dumps(d or {}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def validar_parametros(p, recibidos) -> dict:
    if recibidos is None:
        recibidos = {}
    if not isinstance(recibidos, dict):
        raise ValueError("parametros debe ser un objeto")
    declarados = {x["nombre"]: x for x in p["lanzar"]["parametros"]}
    sobran = set(recibidos) - set(declarados)
    if sobran:
        raise ValueError(f"parámetros no declarados: {sorted(sobran)}")
    out = {}
    for nombre, d in declarados.items():
        if nombre not in recibidos:
            raise ValueError(f"falta el parámetro «{nombre}»")
        v = recibidos[nombre]
        if d["tipo"] == "lista":
            if v not in d["valores"]:
                raise ValueError(f"«{nombre}» no es uno de {d['valores']}")
        elif d["tipo"] == "entero":
            if isinstance(v, bool) or not isinstance(v, int) or not (d.get("min", v) <= v <= d.get("max", v)):
                raise ValueError(f"«{nombre}» fuera de rango")
        elif d["tipo"] == "archivo":
            v = _archivo(nombre, d, v)
        out[nombre] = v
    return out


NOMBRE_ARCHIVO = re.compile(r"^[^/\\\x00-\x1f]{1,120}$")


def _archivo(nombre: str, d: dict, v) -> dict:
    """Un archivo adjunto (el CSV de Trade Republic, § A25.4). Vuelve SOLO sus datos (nombre, sha256 del
    base64, tamaño); el contenido viaja aparte, en `ADJUNTO`, y nunca entra en la base ni en el registro."""
    if not isinstance(v, dict) or not isinstance(v.get("nombre"), str) or not isinstance(v.get("contenido"), str):
        raise ValueError(f"«{nombre}» debe traer nombre y contenido")
    n, b64 = v["nombre"].strip(), v["contenido"]
    if not NOMBRE_ARCHIVO.match(n) or not n.lower().endswith(d["extension"].lower()):
        raise ValueError(f"«{nombre}» tiene que ser un archivo {d['extension']}")
    try:
        crudo = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError(f"«{nombre}» no llega bien codificado")
    if not crudo:
        raise ValueError(f"«{nombre}» está vacío")
    if len(crudo) > d["max_bytes"]:
        raise ValueError(f"«{nombre}» pasa de {d['max_bytes'] // 1024} KB")
    datos = {"nombre": n, "sha256": hashlib.sha256(b64.encode()).hexdigest(), "tamano": len(crudo)}
    g.setdefault("adjuntos", {})[datos["sha256"]] = b64
    return datos


def adjunto(params: dict) -> str | None:
    """El contenido del archivo de este lanzamiento, si lo tiene (solo en memoria, en esta petición)."""
    for v in params.values():
        if isinstance(v, dict) and "sha256" in v:
            return (g.get("adjuntos") or {}).get(v["sha256"])
    return None


def entrada(p) -> tuple[str | None, str | None]:
    """(acción, motivo si no se puede lanzar)."""
    if p.motor == "n8n":
        a = (p.get("n8n") or {}).get("accion_puente")
        return (a, None) if a else (None, "sale solo, con su propio disparador: no se lanza desde aquí")
    if p.motor in ("claude-nube", "claude-portatil"):
        return (f"claude.{p['claude']['tarea']}", None)
    return (None, "este motor no se lanza desde el Centro")


def apagado(c, p) -> str | None:
    """M-43: un flujo publicado no puede llamar a uno sin publicar («Workflow is not active»). Si el Centro
    ya sabe que el flujo al que llama el puente está apagado, no manda una orden que va a fallar. `n8n.via`
    es ese flujo cuando no es el del proceso (las fases de MONEYS van por su Lanzador v2). Sin lectura, deja
    pasar: el puente dirá el fallo. P10: el Centro no lo enciende por su cuenta."""
    if p.motor != "n8n":
        return None
    n = p.get("n8n") or {}
    fila = c.execute("SELECT publicado FROM flujos WHERE workflow_id=?", (n.get("via") or n["workflow_id"],)).fetchone()
    if fila is not None and not fila[0]:
        return "está apagado en n8n: enciéndelo con su interruptor y vuelve a lanzarlo"
    return None


def bloqueo_guia(p) -> str | None:
    """Las fases II y III no se lanzan sueltas: van dentro de ACTUALIZAR (Q-M13), que sí comprueba la guía."""
    if p.get("ciclo"):
        return "no se lanza suelta: va dentro de ACTUALIZAR, desde la guía de MONEYS"
    return None


class PuenteHttp:
    """Llamada al webhook del puente (en n8n). URL y token, en el .env; aquí solo sus nombres."""

    def __init__(self, url: str, token: str):
        self.url, self.token = url, token

    def __call__(self, cuerpo: dict):
        r = requests.post(self.url, json=cuerpo, timeout=15, headers={"Authorization": f"Bearer {self.token}"})
        return r.status_code


class ClaudeNube:
    """Disparador de las rutinas de Claude en la nube (§ A7.2, medido en M-31). Cada rutina tiene su URL
    (termina en `/fire`) y su token. Al lanzarla se le pasa un texto: el `lanzamiento_id`, que devuelve en su
    evento final, y los parámetros, si los hay. Responde 200 con la URL de la sesión que ha abierto."""

    BETA = "experimental-cc-routine-2026-04-01"

    def __init__(self, rutinas: dict[str, tuple[str, str]]):
        self.rutinas = rutinas

    def tiene(self, tarea: str) -> bool:
        return tarea in self.rutinas

    def __call__(self, tarea: str, cuerpo: dict) -> tuple[int, str | None]:
        url, token = self.rutinas[tarea]
        texto = [f"lanzamiento_id={cuerpo['lanzamiento_id']}"]
        texto += [f"{k}={v}" for k, v in sorted((cuerpo.get("parametros") or {}).items())]
        r = requests.post(url, json={"text": "\n".join(texto)}, timeout=20, headers={
            "Authorization": f"Bearer {token}", "anthropic-version": "2023-06-01", "anthropic-beta": self.BETA})
        try:
            sesion = r.json().get("claude_code_session_url") if r.status_code == 200 else None
        except (ValueError, AttributeError):
            sesion = None
        return r.status_code, sesion if isinstance(sesion, str) and sesion.startswith("https://claude.ai/") else None


def puente_por_defecto():
    url, token = os.environ.get("CENTRO_PUENTE_URL", ""), os.environ.get("CENTRO_PUENTE_TOKEN", "")
    return PuenteHttp(url, token) if url and token else None


def nube_por_defecto(registro):
    """Las rutinas conectadas: `CENTRO_RUTINA_<TAREA>_URL` y `_TOKEN`, de /etc/centro/rutinas.env."""
    rutinas = {}
    for p in registro:
        if p.motor == "claude-nube":
            tarea = p["claude"]["tarea"]
            n = "CENTRO_RUTINA_" + tarea.upper().replace("-", "_")
            url, token = os.environ.get(n + "_URL", ""), os.environ.get(n + "_TOKEN", "")
            if url and token:
                rutinas[tarea] = (url, token)
    return ClaudeNube(rutinas)


def sin_conectar(app, p) -> str | None:
    """Una rutina de la nube sin su URL y su token no se puede lanzar: se dice antes de empezar nada."""
    nube = app.config.get("CLAUDE_NUBE")
    if p.motor == "claude-nube" and not (nube and nube.tiene(p["claude"]["tarea"])):
        return "su rutina de Claude todavía no está conectada"
    return None


def en_curso(c, registro, p, ahora, rutina: str | None = None) -> bool:
    """¿Está ya en curso? Con `rutina`, no cuentan los lanzamientos de esa misma rutina: su evento final
    puede llegar un instante antes de que el lanzamiento quede marcado como terminado."""
    if calcular(p, situaciones(c, registro)[p.id], ahora) == "en_curso":
        return True
    tmax = timedelta(minutes=p["confirma"]["tiempo_max_min"])
    marcas = ",".join("?" * len(ACTIVOS))
    f = c.execute(f"SELECT 1 FROM lanzamientos WHERE proceso = ? AND estado IN ({marcas}) AND creado > ? "
                  f"AND (estado != 'en_cola' OR caduca > ?) AND (rutina IS NULL OR rutina != ?)",
                  (p.id, *ACTIVOS, db.iso(ahora - tmax), db.iso(ahora), rutina or "")).fetchone()
    return f is not None


def crear_lanzamiento(c, app, p, params: dict, usuario: str, ahora, rutina: str | None = None,
                      mes: str | None = None) -> tuple[int, dict]:
    """Crea el lanzamiento y lo entrega a su motor. La huella ya se ha comprobado antes."""
    accion, motivo = entrada(p)
    if accion is None:
        return 409, {"error": motivo}
    if (m := bloqueo_guia(p)) and rutina is None:
        return 409, {"error": m}
    b, permisos = ciclo.paso_libre(c, app.config["CICLO"], app.config["REGISTRO"], p.id, mes, usuario, ahora)
    if b:  # § A11.3: la misma comprobación que pinta la guía, otra vez y ahora
        return 409, {"error": b["motivo"], "bloqueo": b}
    if m := apagado(c, p):
        return 409, {"error": m}
    if m := sin_conectar(app, p):
        return 503, {"error": m}
    if en_curso(c, app.config["REGISTRO"], p, ahora, rutina=rutina):
        return 409, {"error": "ya está en curso: el Centro no lanza dos veces lo mismo"}
    lid = secrets.token_urlsafe(16)  # 128 bits
    if not ciclo.gastar(c, permisos, lid):
        return 409, {"error": "ese desbloqueo ya se ha usado"}
    if mes:
        c.execute("INSERT INTO ciclo_lanzamientos (lanzamiento_id, mes) VALUES (?,?)", (lid, mes))
    if p.motor == "claude-portatil":
        c.execute("INSERT INTO lanzamientos (id, proceso, accion, parametros, usuario, creado, caduca, estado, motor, rutina) "
                  "VALUES (?,?,?,?,?,?,?, 'en_cola', ?, ?)",
                  (lid, p.id, accion, _canon(params), usuario, db.iso(ahora), db.iso(ahora + COLA_DURA), p.motor, rutina))
        return 202, {"ok": True, "lanzamiento_id": lid, "estado": "en_cola"}
    c.execute("INSERT INTO lanzamientos (id, proceso, accion, parametros, usuario, creado, caduca, estado, motor, rutina) "
              "VALUES (?,?,?,?,?,?,?, 'enviado', ?, ?)",
              (lid, p.id, accion, _canon(params), usuario, db.iso(ahora), db.iso(ahora + CADUCIDAD), p.motor, rutina))
    try:
        if p.motor == "n8n":
            destino = app.config.get("PUENTE")
            if destino is None:
                c.execute("UPDATE lanzamientos SET estado = 'sin_puente' WHERE id = ?", (lid,))
                ciclo.devolver(c, lid)
                return 503, {"error": "el puente no está configurado"}
            cuerpo = {"accion": accion, "parametros": params, "lanzamiento_id": lid}
            if (b64 := adjunto(params)) is not None:
                cuerpo["archivo"] = b64  # fuera de `parametros`: no se guarda ni se verifica por la URL
            codigo = destino(cuerpo)
        else:
            codigo, sesion = app.config["CLAUDE_NUBE"](p["claude"]["tarea"], {"parametros": params, "lanzamiento_id": lid})
            c.execute("UPDATE lanzamientos SET sesion_url = ? WHERE id = ?", (sesion, lid))
    except requests.RequestException:
        codigo = 0
    if codigo != (202 if p.motor == "n8n" else 200):
        c.execute("UPDATE lanzamientos SET estado = 'rechazado' WHERE id = ?", (lid,))
        ciclo.devolver(c, lid)
        return 502, {"error": "el motor no aceptó el lanzamiento", "codigo": codigo}
    if p.motor != "n8n":  # la rutina de la nube no verifica: su 200 es el acuse
        c.execute("UPDATE lanzamientos SET estado = 'aceptado' WHERE id = ?", (lid,))
    return 202, {"ok": True, "lanzamiento_id": lid, "estado": "enviado" if p.motor == "n8n" else "aceptado"}


@bp.post("/api/procesos/<proceso_id>/lanzar")
@acceso.requiere_sesion
def lanzar(proceso_id):
    app = current_app
    p = app.config["REGISTRO"].get(proceso_id)
    if p is None:
        return jsonify(error="proceso desconocido"), 404
    accion, motivo = entrada(p)
    if accion is None:
        return jsonify(error=motivo), 409
    if m := bloqueo_guia(p):
        return jsonify(error=m), 409
    cuerpo = request.get_json(silent=True) or {}
    try:
        params = validar_parametros(p, cuerpo.get("parametros"))
    except ValueError as ex:
        return jsonify(error=str(ex)), 400
    ahora = app.config["RELOJ"]()
    que = {"id": proceso_id, **params}
    c = db.conectar(app.config["CENTRO"].db)
    try:
        mes = None
        if ciclo.fase_de(app.config["CICLO"], proceso_id):
            mes = ciclo.mes_de_parametros(params)
            if mes is None:  # el CSV no dice de qué mes es: lo dice Nieto, y solo lo sabe el Centro
                mes = que["ciclo_mes"] = cuerpo.get("ciclo_mes")
                if not isinstance(mes, str) or mes not in ciclo.abiertos(c, app.config["CICLO"], ahora):
                    return jsonify(error="di de qué mes abierto es el CSV"), 400
            # Antes de pedir la huella: si está bloqueado, no se gasta en nada
            b, _ = ciclo.paso_libre(c, app.config["CICLO"], app.config["REGISTRO"], proceso_id, mes, g.usuario, ahora)
            if b:
                return jsonify(error=b["motivo"], bloqueo=b), 409
        if p.pide_huella and not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario,
                                                         "lanzar", que, ahora):
            return jsonify(error="hace falta la huella", accion="lanzar", parametros=que), 403
        codigo, r = crear_lanzamiento(c, app, p, params, g.usuario, ahora, mes=mes)
        if codigo == 202:
            from .interruptores import anotar
            anotar(c, g.usuario, "lanzamiento", que, {"estado": r["estado"]}, ahora)
    finally:
        c.close()
    return jsonify(r), codigo


@bp.get("/api/lanzamientos/<lid>/verificar")
def verificar(lid):
    """La pregunta del puente (§ A20.4). Token del puente, de un solo uso, para esa acción y esos parámetros."""
    esperado = current_app.config.get("PUENTE_TOKEN_SHA256") or ""
    cab = request.headers.get("Authorization", "")
    recibido = hashlib.sha256(cab[7:].strip().encode()).hexdigest() if cab.startswith("Bearer ") else ""
    if not esperado or not hmac.compare_digest(recibido, esperado):
        return jsonify(valido=False), 401
    accion = request.args.get("accion", "")
    try:
        params = json.loads(request.args.get("parametros", "{}"))
    except ValueError:
        return jsonify(valido=False), 400
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        cur = c.execute("UPDATE lanzamientos SET verificado = 1, estado = 'verificado' WHERE id = ? AND verificado = 0 "
                        "AND accion = ? AND parametros = ? AND caduca > ? AND estado = 'enviado'",
                        (lid, accion, _canon(params), db.iso(ahora)))
        ok = cur.rowcount == 1
    finally:
        c.close()
    return jsonify(valido=ok), 200 if ok else 403


@bp.get("/api/portatil/cola")
def cola_portatil():
    """El agente del portátil recoge sus tareas (§ A19.9). Token propio del emisor `portatil`."""
    from .eventos import _emisor_del_token
    if _emisor_del_token() != "portatil":
        return jsonify(error="token no válido"), 401
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        filas = c.execute("SELECT id, proceso, accion, parametros FROM lanzamientos "
                          "WHERE estado = 'en_cola' AND caduca > ? ORDER BY creado", (db.iso(ahora),)).fetchall()
        for f in filas:
            c.execute("UPDATE lanzamientos SET estado = 'recogido' WHERE id = ? AND estado = 'en_cola'", (f["id"],))
    finally:
        c.close()
    return jsonify(tareas=[{"lanzamiento_id": f["id"], "proceso": f["proceso"], "accion": f["accion"],
                            "parametros": json.loads(f["parametros"])} for f in filas])


def caducar_cola(c, registro, ahora) -> list[str]:
    """Una tarea del portátil que caduca avisa (§ A20.9): evento fallido sin repetirlo."""
    from .eventos import guardar
    out = []
    for f in c.execute("SELECT id, proceso, creado FROM lanzamientos WHERE estado = 'en_cola' AND caduca <= ?",
                       (db.iso(ahora),)).fetchall():
        c.execute("UPDATE lanzamientos SET estado = 'caducado' WHERE id = ?", (f["id"],))
        p = registro.get(f["proceso"])
        if p and guardar(c, "centro", {"id_evento": f"lanzamiento:{f['id']}:caducado", "proceso": p.id,
                                       "proyecto": p.proyecto, "estado": "fallido", "ocurrido_en": db.iso(ahora),
                                       "recibido_en": db.iso(ahora), "origen": "vigilante", "lanzamiento_id": f["id"],
                                       "resumen": "Caducada: el portátil no la recogió en 24 h. No se ejecutó."}):
            out.append(p.id)
    return out

