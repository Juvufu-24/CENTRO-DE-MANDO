"""Cliente de centro-n8n para centro-web y centro-tareas (§ A6, § A20.2). No conoce la clave de n8n."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

import requests

from . import db
from .eventos import guardar

# Estados de ejecución de n8n -> estados del contrato (§ A4). Hipótesis: lista de n8n 2.x.
TERMINADOS = {"success": "completado", "error": "fallido", "crashed": "fallido", "canceled": "fallido"}
ESPERA_EVENTO = timedelta(minutes=2)  # se da tiempo a que llegue el evento de 10. antes del mínimo


class ClienteN8n:
    def __init__(self, base: str, token: str, transporte=None, timeout: float = 15):
        self.base, self.token, self.timeout = base.rstrip("/"), token, timeout
        self._t = transporte

    def _pedir(self, metodo, ruta, params=None, json=None):
        if self._t is not None:
            return self._t(metodo, ruta, params=params, json=json)
        r = requests.request(metodo, self.base + ruta, params=params, json=json, timeout=self.timeout,
                             headers={"X-Centro-Interno": self.token})
        return r.status_code, r.json()

    def _ok(self, metodo, ruta, **k):
        codigo, cuerpo = self._pedir(metodo, ruta, **k)
        if codigo >= 400:
            raise RuntimeError(f"centro-n8n {codigo}: {cuerpo}")
        return cuerpo

    def flujos(self):
        return self._ok("GET", "/flujos")["datos"]

    def encender(self, wf, aceptar_borrador=False, protocolo=False):
        return self._pedir("POST", f"/flujos/{wf}/encender",
                           json={"aceptar_borrador": aceptar_borrador, "protocolo": protocolo})

    def apagar(self, wf):
        return self._pedir("POST", f"/flujos/{wf}/apagar")

    def ejecuciones(self, desde: int):
        return self._ok("GET", "/ejecuciones", params={"desde": str(desde)})["datos"]

    def parar(self, eid):
        return self._pedir("POST", f"/ejecuciones/{eid}/parar")

    def sincronizar(self, c: sqlite3.Connection, registro, ahora: datetime) -> None:
        """Lectura de cada minuto (§ A6.4): estado publicado, ejecuciones nuevas y red de seguridad (§ A4.3)."""
        leido = db.iso(ahora)
        flujos = self.flujos()
        for f in flujos:
            c.execute("INSERT INTO flujos (workflow_id, publicado, borrador_distinto, leido_en) VALUES (?,?,?,?) "
                      "ON CONFLICT(workflow_id) DO UPDATE SET publicado=excluded.publicado, "
                      "borrador_distinto=excluded.borrador_distinto, leido_en=excluded.leido_en",
                      (f["workflow_id"], int(f["publicado"]),
                       None if f["borrador_distinto"] is None else int(f["borrador_distinto"]), leido))
        if flujos:  # lo que n8n ya no tiene (borrado, o fuera del registro) deja de tener estado
            c.execute("DELETE FROM flujos WHERE workflow_id NOT IN (%s)" % ",".join("?" * len(flujos)),
                      [f["workflow_id"] for f in flujos])
        # Desde la última vista, salvo que alguna siga en curso: entonces desde ella, para releer su final.
        f = c.execute("SELECT MAX(CAST(id AS INTEGER)) AS m, "
                      "MIN(CASE WHEN estado IN ('running','new','waiting') THEN CAST(id AS INTEGER) END) AS r "
                      "FROM ejecuciones").fetchone()
        desde = (f["r"] - 1) if f["r"] is not None else (f["m"] or 0)
        vistas = set()
        for e in self.ejecuciones(desde):
            vistas.add(str(e["id"]))
            c.execute("INSERT INTO ejecuciones (id, workflow_id, estado, empezo_en, acabo_en, leido_en) VALUES (?,?,?,?,?,?) "
                      "ON CONFLICT(id) DO UPDATE SET estado=excluded.estado, acabo_en=excluded.acabo_en, leido_en=excluded.leido_en",
                      (e["id"], e["workflowId"], e["status"], _iso_o_none(e.get("startedAt")),
                       _iso_o_none(e.get("stoppedAt")), leido))
        # Una ejecución «en curso» que n8n ya no devuelve se ha borrado (p. ej. a los 14 días, M-14):
        # no puede quedarse «en curso» para siempre. Se marca y no genera evento (no se sabe cómo acabó).
        for f in c.execute("SELECT id FROM ejecuciones WHERE estado IN ('running','new','waiting')").fetchall():
            if f["id"] not in vistas:
                c.execute("UPDATE ejecuciones SET estado = 'desaparecida', leido_en = ? WHERE id = ?", (leido, f["id"]))
        self._red_de_seguridad(c, registro, ahora)

    @staticmethod
    def _red_de_seguridad(c, registro, ahora):
        """Una ejecución terminada sin su evento genera uno mínimo, sin detalle (§ A4.3, § A19.4)."""
        from .revisiones import padre_de
        limite = db.iso(ahora - ESPERA_EVENTO)
        for e in c.execute("SELECT * FROM ejecuciones WHERE acabo_en IS NOT NULL AND acabo_en <= ?", (limite,)).fetchall():
            estado = TERMINADOS.get(e["estado"])
            p = registro.por_workflow(e["workflow_id"])
            if estado is None or p is None:
                continue
            ya = c.execute("SELECT 1 FROM eventos WHERE proceso = ? AND (ejecucion_id = ? OR id_evento LIKE ?) LIMIT 1",
                           (p.id, e["id"], f"{e['id']}:%")).fetchone()
            if ya or _la_conto_el_puente(c, p.id, e):
                continue
            padre = padre_de(c, registro, p, e["id"])
            if padre is not None and not padre["acabo_en"]:
                continue  # corre dentro de otra que aún no ha acabado: se espera a su final
            # La que sale mal dentro de otra se apunta al mes de esa otra (§ A28): es la única forma de saberlo
            lid = _lanzamiento_de(c, (p.get("n8n") or {}).get("dentro_de"), padre) if padre and estado != "completado" else None
            guardar(c, "centro", {
                "id_evento": f"ejecucion:{e['id']}", "proceso": p.id, "proyecto": p.proyecto, "estado": estado,
                "ocurrido_en": e["acabo_en"], "recibido_en": db.iso(ahora), "origen": "lectura de ejecuciones",
                "resumen": None if estado == "completado" else "Sin detalle: ver la ejecución en n8n",
                "ejecucion_id": e["id"], "lanzamiento_id": lid,
            })


def _lanzamiento_de(c, proceso: str, e) -> str | None:
    """El lanzamiento del Centro dentro del que cayó esa ejecución, si lo hubo."""
    f = c.execute("SELECT l.id FROM eventos v JOIN lanzamientos l ON l.id = v.lanzamiento_id "
                  "WHERE v.proceso = ? AND v.estado NOT IN ('iniciado', 'esperando') "
                  "AND l.creado <= ? AND v.ocurrido_en >= ? ORDER BY v.n LIMIT 1",
                  (proceso, e["empezo_en"] or e["acabo_en"], e["acabo_en"])).fetchone()
    return f["id"] if f else None


def _la_conto_el_puente(c, proceso: str, e) -> bool:
    """El puente avisa con SU id de ejecución, no con el del flujo al que llama. Si esta ejecución cae dentro de
    un lanzamiento del Centro que ya tuvo su final, es la misma: un segundo evento reabriría su revisión."""
    return _lanzamiento_de(c, proceso, e) is not None


def _iso_o_none(v):
    return db.iso(db.leer_iso(v)) if v else None
