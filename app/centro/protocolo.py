"""Protocolo de Cerveza (C-CER-PROT): las piezas pendientes de identificar o de revisar, con su seguimiento.

`centro-tareas` lee seis columnas del Sheet maestro cada 10 minutos (`config/protocolo.yaml`) y compara
con lo anterior: qué código entra, cambia de estado, sale y a qué estado, y si reentra. La web solo lee la
base. El Centro no escribe en el Sheet: el estado lo cambia Nieto allí, o un flujo.

- La primera lectura entra como «desde antes del Centro», no como nueva (§ A23.4).
- Una lectura que falla, o que trae menos de la mitad de las filas de la anterior, no toca nada: se sigue
  enseñando la última buena, con su hora.
- El mismo número alimenta la cabecera de Cerveza («Por revisar»): no se cuenta dos veces (C-CAB-CER).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import yaml
from flask import Blueprint, current_app, jsonify, request

from . import db
from .acceso import requiere_sesion
from .sheets import ErrorLectura

bp = Blueprint("protocolo", __name__)
MOTOR = "sheet_cerveza"
NOMBRE_MOTOR = "Sheet de Cerveza"
FALLOS = 5  # se reintenta cada minuto: rojo a los cinco minutos, no por un tropiezo de Google
PEDIR_CADA = timedelta(seconds=30)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS proto_codigos (
    code_item TEXT PRIMARY KEY, grupo TEXT NOT NULL, estado TEXT NOT NULL, fila INTEGER,
    nombre TEXT, marca TEXT, coleccion TEXT, foto TEXT,
    entro_en TEXT NOT NULL, desde_antes INTEGER NOT NULL DEFAULT 0, nuevo INTEGER NOT NULL DEFAULT 0,
    salio_en TEXT, estado_salida TEXT, reentradas INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS proto_historial (
    n INTEGER PRIMARY KEY AUTOINCREMENT, code_item TEXT NOT NULL, en TEXT NOT NULL, estado TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS proto_historial_codigo ON proto_historial (code_item, n);
-- Una sola fila: la última lectura buena, el último intento y lo que se ha pedido a mano.
CREATE TABLE IF NOT EXISTS proto_lectura (
    id INTEGER PRIMARY KEY CHECK (id = 1), leido_en TEXT, piezas INTEGER, desconocidos TEXT,
    intentado_en TEXT, error TEXT, pedido_en TEXT
);
"""


def cargar(ruta: str | Path) -> dict:
    d = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    vistos: dict[str, str] = {}
    for k, gr in d["grupos"].items():
        for e in gr["estados"]:
            if e in vistos or e in d["conocidos"]:
                raise ValueError(f"protocolo.yaml: el estado «{e}» está dos veces")
            vistos[e] = k
    if set(d["erratas"]) - set(vistos):
        raise ValueError("protocolo.yaml: una errata no está en ningún grupo")
    d["grupo_de"] = vistos
    return d


def _lectura(c):
    c.execute("INSERT OR IGNORE INTO proto_lectura (id) VALUES (1)")
    return c.execute("SELECT * FROM proto_lectura WHERE id = 1").fetchone()


def toca(c, cfg: dict, ahora: datetime) -> bool:
    f = _lectura(c)
    if f["intentado_en"] is None:
        return True
    intento = db.leer_iso(f["intentado_en"])
    if f["pedido_en"] and db.leer_iso(f["pedido_en"]) > intento:
        return True
    # Un fallo se reintenta al minuto siguiente: con FALLOS seguidos, el motor se pone rojo
    espera = timedelta(minutes=1) if f["error"] else timedelta(minutes=cfg["cada_min"])
    return ahora - intento >= espera


def _piezas(cfg: dict, filas: list[dict]) -> tuple[int, dict, dict]:
    """(piezas con código, las que están en protocolo, estados desconocidos con su recuento)."""
    col = cfg["columnas"]
    total, dentro, raros = 0, {}, {}
    for f in filas:
        codigo, estado = f[col["codigo"]], f[col["estado"]]
        if not codigo and not estado and not f[col["nombre"]]:
            continue  # fila en blanco
        total += 1
        grupo = cfg["grupo_de"].get(estado)
        if grupo:
            clave = base = codigo or f"sin código · {f[col['nombre']] or '?'}"
            n = 1
            while clave in dentro:  # código repetido en el Sheet: se ven los dos
                n += 1
                clave = f"{base} (repetido {n})"
            dentro[clave] = {"grupo": grupo, "estado": estado, "fila": f["fila"], "nombre": f[col["nombre"]],
                             "marca": f[col["marca"]], "coleccion": f[col["coleccion"]], "foto": f[col["foto"]]}
        elif estado not in cfg["conocidos"]:
            raros[estado or "(vacío)"] = raros.get(estado or "(vacío)", 0) + 1
    return total, dentro, raros


def aplicar(c, cfg: dict, filas: list[dict], ahora: datetime) -> list[str]:
    """Compara una lectura buena con lo guardado. Devuelve los códigos nuevos. Todo o nada."""
    total, dentro, raros = _piezas(cfg, filas)
    col, t = cfg["columnas"], db.iso(ahora)
    c.execute("BEGIN IMMEDIATE")
    try:
        ant = _lectura(c)
        if total == 0 or (ant["piezas"] and total < ant["piezas"] / 2):
            raise ErrorLectura(f"la lectura trae {total} piezas y la anterior {ant['piezas'] or 0}: no me fío")
        primera = ant["leido_en"] is None
        guardados = {f["code_item"]: f for f in c.execute("SELECT * FROM proto_codigos")}
        nuevos = []
        for cod, p in dentro.items():
            g_ = guardados.get(cod)
            if g_ is None or g_["salio_en"]:
                c.execute("INSERT INTO proto_codigos (code_item, grupo, estado, fila, nombre, marca, coleccion, foto, "
                          "entro_en, desde_antes, nuevo) VALUES (?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(code_item) DO UPDATE SET "
                          "grupo=excluded.grupo, estado=excluded.estado, fila=excluded.fila, nombre=excluded.nombre, "
                          "marca=excluded.marca, coleccion=excluded.coleccion, foto=excluded.foto, "
                          "entro_en=excluded.entro_en, desde_antes=0, nuevo=1, salio_en=NULL, estado_salida=NULL, "
                          "reentradas=reentradas+1",
                          (cod, p["grupo"], p["estado"], p["fila"], p["nombre"], p["marca"], p["coleccion"], p["foto"],
                           t, int(primera), int(not primera)))
                if not primera:
                    nuevos.append(cod)
            else:
                c.execute("UPDATE proto_codigos SET grupo=?, estado=?, fila=?, nombre=?, marca=?, coleccion=?, foto=? "
                          "WHERE code_item=?", (p["grupo"], p["estado"], p["fila"], p["nombre"], p["marca"],
                                                p["coleccion"], p["foto"], cod))
            if g_ is None or g_["salio_en"] or g_["estado"] != p["estado"]:
                c.execute("INSERT INTO proto_historial (code_item, en, estado) VALUES (?,?,?)", (cod, t, p["estado"]))
        fuera = {cod for cod, g_ in guardados.items() if not g_["salio_en"] and cod not in dentro}
        if fuera:
            ahora_es = {f[col["codigo"]]: f[col["estado"]] or "(vacío)" for f in filas if f[col["codigo"]] in fuera}
            for cod in fuera:
                a = ahora_es.get(cod, "ya no está en el Sheet" if " (repetido " not in cod else "ya no está repetido")
                c.execute("UPDATE proto_codigos SET salio_en=?, estado_salida=?, nuevo=0 WHERE code_item=?", (t, a, cod))
                c.execute("INSERT INTO proto_historial (code_item, en, estado) VALUES (?,?,?)", (cod, t, a))
        c.execute("UPDATE proto_lectura SET leido_en=?, piezas=?, desconocidos=?, intentado_en=?, error=NULL WHERE id=1",
                  (t, total, json.dumps(raros, ensure_ascii=False), t))
        c.execute("COMMIT")
        return sorted(nuevos)
    except Exception:
        c.execute("ROLLBACK")
        raise


def pasada(c, cfg: dict, lector, ahora: datetime) -> list[str] | None:
    """Una vuelta de centro-tareas. None si no tocaba leer (o no hay lector)."""
    from . import avisos, salud
    if lector is None or not toca(c, cfg, ahora):
        return None
    antes = c.execute("SELECT estado FROM salud WHERE motor = ?", (MOTOR,)).fetchone()
    try:
        nuevos = aplicar(c, cfg, lector.columnas(cfg["hoja"], list(cfg["columnas"].values())), ahora)
        ok = True
    except ErrorLectura as ex:
        c.execute("UPDATE proto_lectura SET intentado_en=?, error=? WHERE id=1", (db.iso(ahora), str(ex)))
        nuevos, ok = [], False
    estado = salud.registrar(c, MOTOR, FALLOS, ok, ahora)
    avisos.salud_cambio(c, MOTOR, NOMBRE_MOTOR, antes["estado"] if antes else None, estado, ahora,
                        detalle=f"{FALLOS} lecturas seguidas sin éxito. Protocolo enseña la última buena.")
    if nuevos:
        n = len(nuevos)
        avisos.crear(c, tipo="Protocolo", regla="prot", proyecto="cerveza", ahora=ahora, boton="protocolo",
                     titulo=f"{n} {'códigos nuevos' if n > 1 else 'código nuevo'} en protocolo",
                     detalle=", ".join(nuevos[:12]) + (f" y {n - 12} más" if n > 12 else ""),
                     clave=f"protocolo:{db.iso(ahora)}")
    return nuevos


def _url_fila(cfg: dict, fila) -> str:
    h = cfg["hoja"]
    return f"https://docs.google.com/spreadsheets/d/{h['id']}/edit#gid={h['gid']}" + (f"&range=A{fila}" if fila else "")


@bp.get("/api/protocolo")
@requiere_sesion
def ver():
    cfg, ahora = current_app.config["PROTOCOLO"], current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        lec = _lectura(c)
        hist: dict[str, list] = {}
        for x in c.execute("SELECT code_item, en, estado FROM proto_historial ORDER BY n"):
            hist.setdefault(x["code_item"], []).append({"en": x["en"], "estado": x["estado"]})

        def fila(f):
            foto = f["foto"] if (f["foto"] or "").startswith("https://") else None
            return {**{k: f[k] for k in ("code_item", "grupo", "estado", "nombre", "marca", "coleccion", "entro_en",
                                         "salio_en", "estado_salida", "reentradas")},
                    "nuevo": bool(f["nuevo"]), "desde_antes": bool(f["desde_antes"]),
                    "dias": (ahora - db.leer_iso(f["entro_en"])).days, "errata": f["estado"] in cfg["erratas"],
                    "foto": foto, "url": _url_fila(cfg, f["fila"]), "historial": hist.get(f["code_item"], [])[-20:]}
        dentro = [fila(f) for f in c.execute("SELECT * FROM proto_codigos WHERE salio_en IS NULL "
                                             "ORDER BY nuevo DESC, entro_en, code_item")]
        salidos = [fila(f) for f in c.execute("SELECT * FROM proto_codigos WHERE salio_en >= ? ORDER BY salio_en DESC "
                                              "LIMIT 50", (db.iso(ahora - timedelta(days=30)),))]
        # «Último lote» (C-CAB-CER): solo la fecha; RAMA LOTE no dice cuántas piezas dio de alta
        lote = current_app.config["REGISTRO"].get("cerveza.rama-lote")
        ult = c.execute("SELECT MAX(acabo_en) AS m FROM ejecuciones WHERE workflow_id = ? AND estado = 'success'",
                        (lote.workflow_id,)).fetchone()["m"] if lote else None
    finally:
        c.close()
    viejo = lec["leido_en"] is not None and (
        bool(lec["error"]) or ahora - db.leer_iso(lec["leido_en"]) > timedelta(minutes=3 * cfg["cada_min"]))
    return jsonify(
        datos={"grupos": [{"k": k, "nombre": v["nombre"], "causa": v["causa"], "que_hacer": v["que_hacer"]}
                          for k, v in cfg["grupos"].items()],
               "codigos": dentro, "salidos": salidos, "piezas": lec["piezas"], "por_revisar": len(dentro),
               "nuevos": sum(x["nuevo"] for x in dentro), "ultimo_lote": ult,
               "desconocidos": json.loads(lec["desconocidos"] or "{}"), "url_hoja": _url_fila(cfg, None),
               "error": lec["error"], "pedido": bool(lec["pedido_en"] and (
                   not lec["intentado_en"] or lec["pedido_en"] > lec["intentado_en"]))},
        leido_en=lec["leido_en"], fuente_estado="sin_dato" if lec["leido_en"] is None else "viejo" if viejo else "fresco")


@bp.post("/api/protocolo/visto")
@requiere_sesion
def visto():
    """Los que Nieto acaba de ver dejan de ser «nuevos». Solo esos: uno que entre a la vez sigue marcado."""
    cods = (request.get_json(silent=True) or {}).get("codigos")
    if not isinstance(cods, list) or len(cods) > 500 or not all(isinstance(x, str) for x in cods):
        return jsonify(error="codigos: una lista de códigos"), 400
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        c.executemany("UPDATE proto_codigos SET nuevo = 0 WHERE code_item = ?", [(x,) for x in cods])
    finally:
        c.close()
    return jsonify(ok=True)


@bp.post("/api/protocolo/leer")
@requiere_sesion
def leer_ya():
    """«Actualizar ahora»: la clave del Sheet solo la tiene centro-tareas, así que se le pide a él."""
    ahora = current_app.config["RELOJ"]()
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        f = _lectura(c)
        if f["pedido_en"] is None or ahora - db.leer_iso(f["pedido_en"]) >= PEDIR_CADA:
            c.execute("UPDATE proto_lectura SET pedido_en = ? WHERE id = 1", (db.iso(ahora),))
    finally:
        c.close()
    return jsonify(ok=True), 202
