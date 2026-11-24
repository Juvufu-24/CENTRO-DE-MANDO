"""n8n simulado: imita las rutas de la API pública que midió MEDICIONES.md (M-17 a M-20).

Solo para pruebas y arranque local. Nada aquí habla con el n8n real.
- GET  /api/v1/workflows, GET /api/v1/workflows/{id}
- POST /api/v1/workflows/{id}/activate  {versionId?}  -> publica (M-18: sin versionId, la última)
- POST /api/v1/workflows/{id}/deactivate
- GET  /api/v1/executions  (includeData, workflowId, limit, cursor), GET /api/v1/executions/{id}
- POST /api/v1/executions/{id}/stop  (M-19)
No hay ruta para ejecutar un flujo (M-17).

Hipótesis (H0-d): el nombre del campo de la versión publicada (`activeVersionId`) y que se vacíe al
despublicar. Se confirma leyendo /api/v1/docs de la instancia.
"""
from __future__ import annotations

import copy
import hmac
import os
import time
from datetime import datetime, timezone

from flask import Flask, abort, jsonify, request


class EstadoN8n:
    def __init__(self):
        self.flujos: dict[str, dict] = {}
        self.ejecuciones: list[dict] = []
        self.peticiones: list[tuple[str, str, dict]] = []
        # Ids crecientes entre arranques: el Centro lee «desde el último visto» y su base sobrevive
        self._sig = int(time.time())
        self.fines: dict[str, tuple[float, str]] = {}  # id -> (cuándo termina, cómo)

    def terminar_pendientes(self):
        """Las ejecuciones simuladas «en curso» terminan solas a su hora."""
        ahora = time.time()
        for e in self.ejecuciones:
            fin = self.fines.get(e["id"])
            if fin and fin[0] <= ahora and e["status"] == "running":
                e["status"], e["stoppedAt"], e["finished"] = fin[1], _ahora(), fin[1] == "success"
                del self.fines[e["id"]]

    def flujo(self, wf, nombre, publicado=True, borrador_distinto=False):
        v_pub = f"{wf}-v1"
        v_bor = f"{wf}-v2" if borrador_distinto else v_pub
        self.flujos[wf] = {"id": wf, "name": nombre, "active": publicado, "versionId": v_bor,
                           "activeVersionId": v_pub if publicado else None,
                           "versiones": sorted({v_pub, v_bor})}
        return self.flujos[wf]

    def ejecucion(self, wf, status="success", startedAt=None, stoppedAt=None):
        self._sig += 1
        e = {"id": str(self._sig), "workflowId": wf, "status": status, "mode": "trigger",
             "finished": status == "success", "startedAt": startedAt or _ahora(), "stoppedAt": stoppedAt,
             "data": {"resultData": {"runData": {"Splitwise": [{"json": {"importe": "34,20", "descripcion": "Mercadona"}}]}}}}
        self.ejecuciones.append(e)
        return e


def _ahora():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _publica(f):
    return {k: v for k, v in f.items() if k != "versiones"}


def crear_app(api_key: str, estado: EstadoN8n | None = None) -> Flask:
    app = Flask(__name__)
    est = estado or EstadoN8n()
    app.config["ESTADO"] = est

    @app.before_request
    def clave():
        est.terminar_pendientes()
        est.peticiones.append((request.method, request.path, dict(request.args)))
        if request.path == "/healthz":
            return jsonify(status="ok")  # como el real: sin clave
        if not hmac.compare_digest(request.headers.get("X-N8N-API-KEY", ""), api_key):
            return jsonify(message="unauthorized"), 401

    def _flujo(wf):
        f = est.flujos.get(wf)
        if f is None:
            abort(404)
        return f

    @app.get("/api/v1/workflows")
    def listar():
        limite = int(request.args.get("limit", 100))
        cursor = int(request.args.get("cursor", 0))
        todos = list(est.flujos.values())
        trozo = todos[cursor:cursor + limite]
        sig = str(cursor + limite) if cursor + limite < len(todos) else None
        return jsonify(data=[_publica(f) for f in trozo], nextCursor=sig)

    @app.get("/api/v1/workflows/<wf>")
    def leer(wf):
        return jsonify(_publica(_flujo(wf)))

    @app.post("/api/v1/workflows/<wf>/activate")
    def activar(wf):
        f = _flujo(wf)
        v = (request.get_json(silent=True) or {}).get("versionId") or f["versionId"]
        if v not in f["versiones"]:
            return jsonify(message="version not found"), 400
        f["active"], f["activeVersionId"] = True, v
        return jsonify(_publica(f))

    @app.post("/api/v1/workflows/<wf>/deactivate")
    def desactivar(wf):
        f = _flujo(wf)
        f["active"], f["activeVersionId"] = False, None
        return jsonify(_publica(f))

    def _ej(e, con_datos):
        e = copy.deepcopy(e)
        if not con_datos:
            e.pop("data", None)
        return e

    @app.get("/api/v1/executions")
    def ejecuciones():
        con_datos = request.args.get("includeData", "false").lower() == "true"
        wf = request.args.get("workflowId")
        limite = int(request.args.get("limit", 100))
        lista = sorted((e for e in est.ejecuciones if not wf or e["workflowId"] == wf),
                       key=lambda e: int(e["id"]), reverse=True)
        cursor = request.args.get("cursor")
        if cursor:
            lista = [e for e in lista if int(e["id"]) < int(cursor)]
        trozo = lista[:limite]
        sig = trozo[-1]["id"] if len(lista) > limite else None
        return jsonify(data=[_ej(e, con_datos) for e in trozo], nextCursor=sig)

    @app.get("/api/v1/executions/<eid>")
    def ejecucion(eid):
        for e in est.ejecuciones:
            if e["id"] == eid:
                return jsonify(_ej(e, request.args.get("includeData", "false").lower() == "true"))
        abort(404)

    @app.post("/api/v1/executions/<eid>/stop")
    def parar(eid):
        for e in est.ejecuciones:
            if e["id"] == eid:
                e["status"], e["stoppedAt"] = "canceled", _ahora()
                return jsonify(_ej(e, False))
        abort(404)

    # --- Solo del simulado: lo que haría n8n por dentro (lo usa el puente falso) ---
    @app.post("/_simulado/ejecuciones")
    def simular_ejecucion():
        d = request.get_json(silent=True) or {}
        wf = d.get("workflowId")
        if wf not in est.flujos:
            abort(404)
        e = est.ejecucion(wf, "running")
        est.fines[e["id"]] = (time.time() + float(d.get("dura_s", 4)), d.get("final", "success"))
        return jsonify(_ej(e, False)), 201

    return app


def sembrar(registro, ejemplo: bool = False, ahora=None) -> EstadoN8n:
    """Estado de partida: todo publicado, con un borrador distinto en 6. SQL. Con `ejemplo=True` (el
    arranque local), además DATOS DE EJEMPLO para que la pantalla tenga vida:
    - todo publicado, salvo RAMA LOTE y 9B (apagados, como en la maqueta v2) y con un borrador en 6. SQL;
    - una ejecución correcta a la última hora de cada flujo con horario, salvo:
      5. FOTOS WEB, que falló (sale «Error» y su aviso), y 8. MARCAS, sin ejecución (sale «Sin señal»);
    - 4. BARRIDO en curso desde hace 4 minutos (termina solo a los 6).
    """
    from datetime import timedelta
    ahora = ahora or datetime.now(timezone.utc)
    est = EstadoN8n()
    apagados = {"cerveza.rama-lote", "cerveza.solicitar-formulario"} if ejemplo else set()
    for p in registro.de_n8n():
        est.flujo(p.workflow_id, p["nombre"], publicado=p.id not in apagados, borrador_distinto=(p.id == "cerveza.sql"))
    if not ejemplo:
        est.flujo("zzOTROFLUJOajeno1", "Un flujo que no está en el registro")
        return est
    iso = lambda dt: dt.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    for p in registro.de_n8n():
        if not p["horario"] or p.id in apagados or p.id in ("cerveza.marcas", "cerveza.barrido"):
            continue
        t = max(c.anterior(ahora) for c in p.crons)
        est.ejecucion(p.workflow_id, "error" if p.id == "cerveza.fotos-web" else "success",
                      iso(t + timedelta(seconds=5)), iso(t + timedelta(minutes=3)))
    b = registro.get("cerveza.barrido")
    e = est.ejecucion(b.workflow_id, "running", iso(ahora - timedelta(minutes=4)), None)
    est.fines[e["id"]] = (time.time() + 360, "success")
    est.flujo("zzOTROFLUJOajeno1", "Un flujo que no está en el registro")
    return est


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from centro import registro as reg
    from centro.config import Config
    clave = os.environ.get("N8N_API_KEY", "")
    if not clave:
        raise SystemExit("Falta N8N_API_KEY (en local, la que quieras: el simulado la compara)")
    est = sembrar(reg.cargar(Config().procesos), ejemplo=os.environ.get("N8N_FALSO_EJEMPLO", "1") == "1")
    crear_app(clave, est).run(host="127.0.0.1", port=int(os.environ.get("N8N_FALSO_PUERTO", "5679")))
