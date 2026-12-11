"""centro-n8n: el único proceso que tiene la clave de la API de n8n (§ A20.2).

Lista cerrada de lo que hace, y nada más:
- leer el estado de los flujos **del registro** (no devuelve nada de los demás);
- publicar o despublicar esos ids, nunca los que tienen candado (`interruptor: siempre`) ni los que
  no tienen interruptor (salvo encenderlos, y solo para un protocolo: P17, § A29); al publicar pasa el `versionId` publicado (M-18), para no subir un borrador;
- leer ejecuciones **siempre sin `includeData`** (P15) de los flujos del registro;
- parar una ejecución de un flujo del registro (M-19).

Escucha en un socket local en el servidor; en local, en 127.0.0.1:8021. Quien le habla (centro-web,
centro-tareas) se identifica con un token interno, que no es la clave de n8n.
"""
from __future__ import annotations

import hmac
import os

import requests
from flask import Flask, jsonify, request

CAMPOS_EJECUCION = ("id", "workflowId", "status", "startedAt", "stoppedAt")


class Transporte:
    """HTTP hacia n8n (en el servidor, http://127.0.0.1:5678). Se sustituye en las pruebas."""

    def __init__(self, base: str, api_key: str, timeout: float = 10):
        self.base, self.api_key, self.timeout = base.rstrip("/"), api_key, timeout

    def __call__(self, metodo: str, ruta: str, params=None, json=None):
        r = requests.request(metodo, self.base + ruta, params=params, json=json, timeout=self.timeout,
                             headers={"X-N8N-API-KEY": self.api_key, "Accept": "application/json"})
        try:
            cuerpo = r.json()
        except ValueError:
            cuerpo = None
        return r.status_code, cuerpo


class ErrorN8n(Exception):
    def __init__(self, codigo):
        super().__init__(f"n8n respondió {codigo}")
        self.codigo = codigo


def crear_app(registro, transporte, token_interno: str, solo_lectura: bool = False, modo: str | None = None) -> Flask:
    if not token_interno:
        raise SystemExit("centro-n8n necesita CENTRO_N8N_TOKEN_INTERNO")
    modo = modo or ("lectura" if solo_lectura else "completo")
    app = Flask(__name__)
    flujos = {p.workflow_id: p for p in registro.de_n8n()}
    # Última versión publicada que se ha visto de cada flujo (hipótesis H0-d: si n8n vacía
    # activeVersionId al despublicar, hace falta recordarla para volver a encender esa y no el borrador).
    publicadas: dict[str, str] = {}

    def n8n(metodo, ruta, params=None, json=None):
        codigo, cuerpo = transporte(metodo, ruta, params=params, json=json)
        if codigo >= 400:
            raise ErrorN8n(codigo)
        return cuerpo

    @app.errorhandler(ErrorN8n)
    def _error(ex):
        return jsonify(error="n8n", codigo=ex.codigo), 502

    @app.errorhandler(requests.RequestException)
    def _caido(ex):
        return jsonify(error="n8n sin respuesta"), 504

    @app.before_request
    def autorizar():
        if not hmac.compare_digest(request.headers.get("X-Centro-Interno", ""), token_interno):
            return jsonify(error="no autorizado"), 401
        if request.method != "GET" and modo != "completo":
            # Segunda barrera tras centro-web. Hito 1: ninguna escritura llega a n8n. Hito 3a: solo
            # encender y apagar (parar una ejecución espera al modo completo).
            es_interruptor = request.path.startswith("/flujos/") and request.path.endswith(("/encender", "/apagar"))
            if modo == "lectura" or not es_interruptor:
                return jsonify(error="solo_lectura" if modo == "lectura" else "aun_no"), 403

    def _estado(f):
        wf = f["id"]
        if f.get("activeVersionId"):
            publicadas[wf] = f["activeVersionId"]
        ref = publicadas.get(wf)
        return {"workflow_id": wf, "proceso": flujos[wf].id, "publicado": bool(f.get("active")),
                "version_borrador": f.get("versionId"), "version_publicada": ref,
                "borrador_distinto": None if ref is None else f.get("versionId") != ref,
                "interruptor": flujos[wf].interruptor}

    @app.get("/flujos")
    def leer_flujos():
        out, cursor = [], None
        for _ in range(50):
            params = {"limit": 100}
            if cursor:
                params["cursor"] = cursor
            cuerpo = n8n("GET", "/api/v1/workflows", params=params)
            for f in cuerpo.get("data", []):
                if f.get("id") in flujos:  # los flujos ajenos al registro no salen de aquí
                    out.append(_estado(f))
            cursor = cuerpo.get("nextCursor")
            if not cursor:
                break
        return jsonify(datos=out)

    def _cambiable(wf):
        p = flujos.get(wf)
        if p is None:
            return jsonify(error="ese flujo no está en el registro"), 404
        if p.interruptor != "normal":
            return jsonify(error="ese flujo no tiene interruptor (candado o sin interruptor)"), 403
        return None

    @app.post("/flujos/<wf>/encender")
    def encender(wf):
        cuerpo = request.get_json(silent=True) or {}
        # P17: un protocolo enciende lo que necesita, también lo que no tiene interruptor. Nunca lo ajeno
        if (r := _cambiable(wf)) is not None and not (wf in flujos and cuerpo.get("protocolo") is True):
            return r
        f = n8n("GET", f"/api/v1/workflows/{wf}")
        estado = _estado(f)
        if estado["publicado"]:
            return jsonify(estado)
        version = estado["version_publicada"]
        aceptar = bool(cuerpo.get("aceptar_borrador"))
        if version is None or estado["borrador_distinto"]:
            # § A6.2 / Q-N1: encender publicaría cambios sin publicar. Solo con permiso expreso.
            if not aceptar:
                if version is None:  # hipótesis H0-b: al despublicar, n8n no dice cuál estaba publicada
                    return jsonify(error="borrador", motivo="sin_version",
                                   detalle="no se sabe qué versión estaba publicada: encenderlo publicará la versión "
                                           "guardada en n8n", **estado), 409
                return jsonify(error="borrador", motivo="borrador",
                               detalle="este flujo tiene cambios sin publicar: encenderlo los publicará", **estado), 409
            version = f.get("versionId")
        f = n8n("POST", f"/api/v1/workflows/{wf}/activate", json={"versionId": version})
        return jsonify(_estado(f))

    @app.post("/flujos/<wf>/apagar")
    def apagar(wf):
        if (r := _cambiable(wf)) is not None:
            return r
        f = n8n("GET", f"/api/v1/workflows/{wf}")
        _estado(f)  # recuerda su versión publicada antes de apagarlo
        f = n8n("POST", f"/api/v1/workflows/{wf}/deactivate")
        return jsonify(_estado(f))

    def _recorta(e):
        return {k: e.get(k) for k in CAMPOS_EJECUCION}

    @app.get("/ejecuciones")
    def ejecuciones():
        desde = int(request.args.get("desde", "0") or 0)
        out, cursor = [], None
        for _ in range(20):
            params = {"includeData": "false", "limit": 100}  # P15: nunca datos de los nodos
            if cursor:
                params["cursor"] = cursor
            cuerpo = n8n("GET", "/api/v1/executions", params=params)
            datos = cuerpo.get("data", [])
            for e in datos:
                if int(e["id"]) > desde and e.get("workflowId") in flujos:
                    out.append(_recorta(e))
            cursor = cuerpo.get("nextCursor")
            if not cursor or not datos or int(datos[-1]["id"]) <= desde:
                break
        return jsonify(datos=sorted(out, key=lambda e: int(e["id"])))

    @app.post("/ejecuciones/<eid>/parar")
    def parar(eid):
        if not eid.isdigit():
            return jsonify(error="id no válido"), 400
        e = n8n("GET", f"/api/v1/executions/{eid}", params={"includeData": "false"})
        if e.get("workflowId") not in flujos:
            return jsonify(error="esa ejecución no es de un flujo del registro"), 404
        e = n8n("POST", f"/api/v1/executions/{eid}/stop")
        return jsonify(_recorta(e))

    return app


def main():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from centro import registro as reg
    from centro.config import Config
    clave = os.environ.get("N8N_API_KEY", "")
    if not clave:
        raise SystemExit("centro-n8n necesita N8N_API_KEY (en su propio .env, § A20.2)")
    url = os.environ.get("N8N_URL", "http://127.0.0.1:5678")
    app = wsgi(url, clave)
    app.run(host="127.0.0.1", port=int(os.environ.get("CENTRO_N8N_PUERTO", "8021")))


def wsgi(url: str | None = None, clave: str | None = None):
    """Para gunicorn en el servidor: gunicorn 'centro_n8n.servicio:wsgi()'."""
    from centro import registro as reg
    from centro.config import Config, modo_desde_entorno
    clave = os.environ.get("N8N_API_KEY", "") if clave is None else clave
    if not clave:
        raise SystemExit("centro-n8n necesita N8N_API_KEY (en su propio .env, § A20.2)")
    url = url or os.environ.get("N8N_URL", "http://127.0.0.1:5678")
    return crear_app(reg.cargar(Config().procesos), Transporte(url, clave), os.environ.get("CENTRO_N8N_TOKEN_INTERNO", ""),
                     modo=modo_desde_entorno())


if __name__ == "__main__":
    main()
