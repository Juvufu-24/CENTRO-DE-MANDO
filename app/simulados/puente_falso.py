"""Puente falso (solo local): hace lo que harán en n8n `CM · PUENTE`, el flujo de la cola y, por su cuenta,
el disparador de las rutinas de Claude en la nube. Nada de aquí habla con un sistema real.

- `POST /webhook/centro-mando` (token del puente): responde 202, **verifica el lanzamiento** con el Centro
  (§ A20.4) y, si vale, «ejecuta» el destino en el n8n simulado y manda sus eventos con `lanzamiento_id`.
- `POST /v1/claude_code/routines/<tarea>/fire` (token de la rutina): como el disparador real (M-31), con el
  `lanzamiento_id` en el texto; una rutina de Claude simulada manda sus eventos.
- `POST /webhook/cola-transcripcion`: clasifica la entrada como el flujo real (YouTube, X, archivo, link).
- `POST /_simulado/fallar` (token del puente): la próxima ejecución de esa acción falla (para ensayar).
Los recuentos (`procesados`) son DATOS DE EJEMPLO: 40 fotos por colección, 31 piezas que enriquecer.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import sqlite3
import sys
import threading
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import requests
from flask import Flask, jsonify, request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from centro.enviar import origen  # noqa: E402  la misma clasificación que el flujo

FOTOS = 40
PIEZAS = 31
RESPONDER = "cerveza.marcas-responder"  # config/marcas.yaml
INSIGNIA = "cerveza.marca-insignia"


def _iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Guion:
    """Qué devuelve cada acción simulada: (estado, procesados, resumen)."""

    def __init__(self):
        self.quedan = {}
        self.enriquecer = []
        self.fallar = set()
        self.cerrojo = threading.Lock()

    def resultado(self, accion: str, params: dict):
        with self.cerrojo:
            if accion in self.fallar:
                self.fallar.discard(accion)
                return "fallido", None, "Fallo de ensayo: el destino no respondió"
            if accion == "cerveza.importar":
                col = params.get("coleccion", "EDU")
                quedan = self.quedan.get(col, FOTOS)
                n = min(17 if col == "EDU" else 20, quedan)
                if n == 0:
                    self.quedan[col] = FOTOS  # para poder repetir el ensayo
                    return "sin_pendientes", 0, f"{col}: sin fotos pendientes"
                self.quedan[col] = quedan - n
                return "completado", n, f"{n} fotos de {col} movidas a PDT LISTAR"
            if accion == "cerveza.enriquecer":
                if not self.enriquecer:
                    self.enriquecer = [10, 10, 10, 1, 0]
                n = self.enriquecer.pop(0)
                if n == 0:
                    return "sin_pendientes", 0, "Sin borradores pendientes"
                if n == 1:
                    return "parcial", 1, "1 hecha · 3 a pendiente_revision"
                return "completado", n, f"{n} borradores enriquecidos"
            return {"cerveza.lote": ("completado", None, "Dadas de alta las fotos de PDT LISTAR (RAMA LOTE no da recuento)"),
                    "cerveza.sync": ("completado", PIEZAS, f"{PIEZAS} fotos subidas · web sincronizada"),
                    "cerveza.sql": ("completado", 12, "12 filas sincronizadas con la web"),
                    "cerveza.marcas": ("completado", 5, "5 artículos de marca publicados"),
                    "moneys.csv": ("completado", 14, "14 gastos de ejemplo"),
                    "moneys.consolida": ("completado", 9, "9 gastos de ejemplo"),
                    "moneys.exporta": ("completado", 9, "9 filas de ejemplo"),
                    "moneys.actualiza": ("completado", 9, "9 gastos de ejemplo")}.get(
                accion, ("completado", None, "Hecho"))


def crear_app(entorno: dict, registro) -> Flask:
    app = Flask(__name__)
    guion = Guion()
    centro = entorno["CENTRO_URL"].rstrip("/")
    n8n = entorno["N8N_URL"].rstrip("/")
    dura = float(entorno.get("PUENTE_DURACION_S", "4"))
    por_accion = {(p.get("n8n") or {}).get("accion_puente"): p for p in registro.de_n8n()
                  if (p.get("n8n") or {}).get("accion_puente")}
    por_tarea = {p["claude"]["tarea"]: p for p in registro if p.motor.startswith("claude")}
    tokens_rutina = json.loads(entorno.get("TOKENS_RUTINA", "{}"))  # tarea -> token de su emisor

    def token(cab: str, esperado: str) -> bool:
        return bool(esperado) and hmac.compare_digest(request.headers.get(cab, ""), f"Bearer {esperado}")

    def evento(tok, p, estado, id_evento, lanzamiento_id, procesados=None, resumen=None, duracion=None):
        requests.post(f"{centro}/api/eventos", timeout=10, headers={"Authorization": f"Bearer {tok}"}, json={
            "proceso": p.id, "proyecto": p.proyecto, "estado": estado, "id_evento": id_evento, "ocurrido_en": _iso(),
            "origen": "simulado", "resumen": resumen, "procesados": procesados, "duracion_segundos": duracion,
            "lanzamiento_id": lanzamiento_id})

    def ejecutar(accion, params, lid):
        # § A20.4: lo primero, preguntar al Centro si este lanzamiento lo emitió él
        r = requests.get(f"{centro}/api/lanzamientos/{lid}/verificar", timeout=10,
                         params={"accion": accion, "parametros": json.dumps(params)},
                         headers={"Authorization": f"Bearer {entorno['PUENTE_TOKEN']}"})
        if r.status_code != 200 or not r.json().get("valido"):
            app.logger.warning("lanzamiento no verificado: no se ejecuta nada")
            return
        if accion == RESPONDER:
            return contestar(params)
        if accion == INSIGNIA:
            return insignia(params)
        p = por_accion[accion]
        estado, procesados, resumen = guion.resultado(accion, params)
        final = "error" if estado == "fallido" else "success"
        e = requests.post(f"{n8n}/_simulado/ejecuciones", timeout=10, headers={"X-N8N-API-KEY": entorno["N8N_API_KEY"]},
                          json={"workflowId": p.workflow_id, "dura_s": dura, "final": final}).json()
        tok = entorno["EMISOR_N8N_TOKEN"]
        evento(tok, p, "iniciado", f"{e['id']}:iniciado", lid)
        time.sleep(dura)
        evento(tok, p, estado, f"{e['id']}:{estado}", lid, procesados, resumen, int(dura))

    def contestar(params):
        """Marcas: lo que hará n8n con una respuesta. La escribe en las DOS bases, y si es «subir», publica solo ese."""
        ruta = Path(entorno["CENTRO_NOTION_EJEMPLO"])

        def cambia(**bib):
            with guion.cerrojo:
                d = json.loads(ruta.read_text(encoding="utf-8"))
                for f in d["log"]:
                    if f["pagina"] == params["pagina_log"]:
                        f["estado"] = "Publicado" if bib.get("publicado") else {
                            "mas_adelante": "Más adelante", "rechazar": "Rechazado"}.get(params["respuesta"], "Aceptado")
                        f["comentario"] = params["comentario"] or f["comentario"]
                for f in d["biblioteca"]:
                    if f["pagina"] == params["pagina_biblioteca"]:
                        f.update(bib)
                nuevo = ruta.with_suffix(".tmp")
                nuevo.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
                nuevo.replace(ruta)

        time.sleep(dura)
        cambia(marcado=params["respuesta"] in ("subir", "aceptar"))
        if params["respuesta"] == "subir":
            time.sleep(dura)
            cambia(publicado=True)

    def insignia(params):
        """La foto de una marca: lo que hará n8n llamando a la web de la colección. Vacía: vuelve a la del artículo."""
        time.sleep(dura)
        with closing(sqlite3.connect(Path(entorno["CENTRO_COLECCION_EJEMPLO"]) / "biblioteca.db")) as c, c:
            marca = c.execute("SELECT marca FROM articulos WHERE code_item = ?", (params["articulo"],)).fetchone()[0]
            c.execute("DELETE FROM insignias WHERE marca = ?", (marca.strip().casefold(),))
            if params["foto"]:
                c.execute("INSERT INTO insignias VALUES (?,?,?)", (marca.strip().casefold(), params["foto"], _iso()))

    def proponer():
        """Marcas: lo que hará la rutina de Claude, una fila pendiente en el LOG por cada marca sin artículo."""
        ruta = Path(entorno["CENTRO_NOTION_EJEMPLO"])
        with guion.cerrojo:
            d = json.loads(ruta.read_text(encoding="utf-8"))
            usadas = {b["marca"] for b in d["biblioteca"] if b["marcado"] or b["publicado"]
                      or any(f["codigo"] == b["codigo"] for f in d["log"])}
            nuevos = [b for b in d["biblioteca"] if b["pulido"] and b["marca"] not in usadas][:5]
            for b in nuevos:
                d["log"].append({"pagina": f"log-{b['codigo']}", "url": b["url"], "titulo": f"{b['marca']}: artículo de {b['codigo']}",
                                 "tipo": "Candidato artículo", "estado": "Pendiente", "codigo": b["codigo"], "alternativa": "",
                                 "motivo": "12 piezas. Cuenta la historia de la casa.", "enlace": b["url"], "fecha": _iso()[:10],
                                 "piezas": 12, "comentario": ""})
            nuevo = ruta.with_suffix(".tmp")
            nuevo.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
            nuevo.replace(ruta)
        return len(nuevos)

    def rutina(tarea, params, lid):
        p = por_tarea[tarea]
        tok = tokens_rutina.get(tarea, "")
        evento(tok, p, "iniciado", f"{lid}:iniciado", lid)
        time.sleep(dura * 1.5)
        if tarea == "proponer-marcas":
            n = proponer()
            return evento(tok, p, "completado" if n else "sin_pendientes", f"{lid}:fin", lid, n, f"{n} candidatos nuevos", int(dura * 1.5))
        res = {"identificar-lote-cerveza": (FOTOS, "40 fotos · 6 sin identificar · 2 grupos repetidos"),
               "transcripciones": (2, "2 transcripciones con formato")}.get(tarea, (None, "Hecho"))
        evento(tok, p, "completado", f"{lid}:completado", lid, res[0], res[1], int(dura * 1.5))

    @app.post("/webhook/centro-mando")
    def webhook():
        if not token("Authorization", entorno["PUENTE_TOKEN"]):
            return jsonify(error="no autorizado"), 401
        d = request.get_json(silent=True) or {}
        accion, params, lid = d.get("accion"), d.get("parametros") or {}, d.get("lanzamiento_id")
        if accion not in {RESPONDER, INSIGNIA, *por_accion} or not isinstance(lid, str):
            return jsonify(error="acción fuera del catálogo"), 400  # catálogo cerrado, como el de 11.
        threading.Thread(target=ejecutar, args=(accion, params, lid), daemon=True).start()
        return jsonify(aceptado=True, accion=accion), 202

    @app.post("/v1/claude_code/routines/<tarea>/fire")
    def lanzar_rutina(tarea):
        if not token("Authorization", entorno["CLAUDE_NUBE_TOKEN"]):
            return jsonify(error="no autorizado"), 401
        if tarea not in por_tarea or por_tarea[tarea].motor != "claude-nube":
            return jsonify(error="rutina desconocida"), 404
        texto = (request.get_json(silent=True) or {}).get("text") or ""
        params = dict(x.split("=", 1) for x in texto.splitlines() if "=" in x)
        threading.Thread(target=rutina, args=(tarea, params, params.pop("lanzamiento_id", None)), daemon=True).start()
        return jsonify(type="routine_fire", claude_code_session_id="cse_simulada",
                       claude_code_session_url="https://claude.ai/code/cse_simulada")

    @app.post("/webhook/cola-transcripcion")
    def cola():
        d = request.get_json(silent=True) or {}
        entrada = str(d.get("entrada") or "")
        o = origen(entrada)
        if o is None:
            return jsonify(ok=False, estado="Rechazada", motivo="Entrada no reconocida: ni YouTube, ni X, ni un archivo, ni un link")
        if o == "Otro link" and not re.match(r"^https?://[^\s/]+\.[^\s/]+", entrada):
            return jsonify(ok=False, estado="Rechazada", motivo="El link no parece válido")
        return jsonify(ok=True, estado="Pendiente", origen=o)

    @app.post("/_simulado/fallar")
    def fallar():
        if not token("Authorization", entorno["PUENTE_TOKEN"]):
            return jsonify(error="no autorizado"), 401
        accion = (request.get_json(silent=True) or {}).get("accion")
        if accion not in por_accion:
            return jsonify(error="acción desconocida"), 404
        guion.fallar.add(accion)
        return jsonify(ok=True)

    return app


if __name__ == "__main__":
    from centro import registro as reg
    from centro.config import Config
    faltan = [k for k in ("CENTRO_URL", "N8N_URL", "N8N_API_KEY", "PUENTE_TOKEN", "EMISOR_N8N_TOKEN", "CLAUDE_NUBE_TOKEN")
              if not os.environ.get(k)]
    if faltan:
        raise SystemExit(f"Faltan variables: {faltan} (lo arranca app/arrancar_local.py)")
    crear_app(dict(os.environ), reg.cargar(Config().procesos)).run(
        host="127.0.0.1", port=int(os.environ.get("PUENTE_FALSO_PUERTO", "5680")), threaded=True)
