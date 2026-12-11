"""Rutinas (§ A8, § A19.11, § A20.14, C-RUT, C-RUT-PLAYA, C-RUT-PLAYA-FALLOS).

Una cadena de pasos de `config/rutinas/<id>.yaml`. `centro-tareas` la avanza en cada vuelta (y la web,
tras empezarla, para que el primer paso salga sin esperar). El estado vive en la base:
- `curso`: lanzando o esperando el evento de confirmación del paso (por su `lanzamiento_id`).
- `parada`: un paso falló o no se confirmó en su `tiempo_max_min`. «Reintentar desde este paso».
- `fin`: todos los pasos confirmados (si alguno fue `parcial`, «terminada con avisos»).
- `cancelada`: no lanza el paso siguiente; lo que ya corre termina solo.
Reglas: huella una vez (al empezar y al reintentar); el protocolo manda sobre los interruptores (P17, § A29):
enciende lo que cada paso necesite y, en cuanto nadie lo usa, lo deja apagado como estaba; un paso cuyo
proceso ya está en curso espera a que termine y, si acaba bien, cuenta como el paso (§ A20.14). El fin
suena aunque salga bien (§ A19.11). Lo que enseña cada paso es la suma de `procesados` (§ A21).
"""
from __future__ import annotations

import json
import logging
import secrets
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db
from .lanzar import crear_lanzamiento, en_curso, entrada, sin_conectar, validar_parametros

bp = Blueprint("rutinas", __name__)
log = logging.getLogger("centro-rutinas")
MAD = ZoneInfo("Europe/Madrid")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS rutinas_ejecuciones (
    id TEXT PRIMARY KEY, rutina TEXT NOT NULL, parametros TEXT NOT NULL, usuario TEXT NOT NULL,
    estado TEXT NOT NULL, paso INTEGER NOT NULL, tanda INTEGER NOT NULL DEFAULT 0,
    lanzamiento_id TEXT, lanzando INTEGER NOT NULL DEFAULT 0, esperando_ajeno INTEGER NOT NULL DEFAULT 0,
    textos TEXT NOT NULL, sumas TEXT NOT NULL, parciales TEXT NOT NULL, desde TEXT NOT NULL,
    actualizado TEXT NOT NULL, paso_desde TEXT, motivo TEXT
);
-- Lo que un protocolo ha encendido y tiene que volver a apagar (§ A29). Se apunta antes de encender.
CREATE TABLE IF NOT EXISTS rutinas_encendidos (
    workflow_id TEXT PRIMARY KEY, proceso TEXT NOT NULL, ejecucion TEXT NOT NULL, rutina TEXT NOT NULL,
    usuario TEXT NOT NULL, en TEXT NOT NULL, fallos INTEGER NOT NULL DEFAULT 0
);
"""


class RutinaInvalida(ValueError):
    pass


def cargar(carpeta, registro) -> dict[str, dict]:
    rutinas = {}
    for ruta in sorted(Path(carpeta).glob("*.yaml")):
        d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        if d.get("id") != ruta.stem:
            raise RutinaInvalida(f"{ruta.name}: el id debe ser {ruta.stem}")
        if not d.get("reconfirmar"):
            raise RutinaInvalida(f"{ruta.name}: una rutina siempre pide huella (§ A20.7)")
        for i, paso in enumerate(d.get("pasos") or []):
            if registro.get(paso.get("proceso")) is None:
                raise RutinaInvalida(f"{ruta.name}: el paso {i + 1} usa un proceso que no existe: {paso.get('proceso')}")
            for x in paso.get("necesita") or []:
                if registro.get(x) is None:
                    raise RutinaInvalida(f"{ruta.name}: el paso {i + 1} necesita un proceso que no existe: {x}")
        if not d.get("pasos"):
            raise RutinaInvalida(f"{ruta.name}: sin pasos")
        rutinas[d["id"]] = d
    return rutinas


def _hhmm(dt) -> str:
    return dt.astimezone(MAD).strftime("%H:%M")


def _params_paso(paso, params) -> dict:
    return {k: (str(v).format(**params) if isinstance(v, str) else v) for k, v in (paso.get("con") or {}).items()}


def _texto(paso, tanda, suma) -> str:
    return (paso.get("texto") or paso["nombre"]).format(tanda=tanda, suma=suma)


def _usa(registro, paso) -> list:
    """Los flujos de n8n que un paso necesita encendidos: el suyo y los que él llama (`necesita`)."""
    return [q for q in (registro.get(paso["proceso"]), *(registro.get(x) for x in paso.get("necesita") or []))
            if q.workflow_id]


def _leer_flujo(c, wf):
    return c.execute("SELECT publicado, borrador_distinto FROM flujos WHERE workflow_id = ?", (wf,)).fetchone()


def _apuntar_estado(c, r, ahora) -> None:
    """Lo que devuelve n8n tras el cambio, sin esperar a la lectura de cada minuto."""
    if r and "workflow_id" in r:
        c.execute("UPDATE flujos SET publicado = ?, borrador_distinto = ?, leido_en = ? WHERE workflow_id = ?",
                  (int(bool(r["publicado"])), None if r.get("borrador_distinto") is None else int(r["borrador_distinto"]),
                   db.iso(ahora), r["workflow_id"]))


def _encender_para(c, app, e, paso, ahora) -> str | None:
    """P17: el protocolo manda sobre el interruptor. Enciende lo apagado que este paso necesita, también con
    cambios sin publicar o con candado. Devuelve el motivo si n8n no lo aplica."""
    from .interruptores import anotar
    for q in _usa(app.config["REGISTRO"], paso):
        f = _leer_flujo(c, q.workflow_id)
        if f is None or f["publicado"]:
            continue  # encendido, o sin lectura: el puente dirá si falla
        normal = q.interruptor == "normal"  # lo de candado debería estar siempre encendido: no se vuelve a apagar
        if normal:
            c.execute("INSERT OR IGNORE INTO rutinas_encendidos (workflow_id, proceso, ejecucion, rutina, usuario, en) "
                      "VALUES (?,?,?,?,?,?)", (q.workflow_id, q.id, e["id"], e["rutina"], e["usuario"], db.iso(ahora)))
        try:
            codigo, r = app.config["N8N"].encender(q.workflow_id, aceptar_borrador=True, protocolo=True)
        except Exception as ex:
            codigo, r = 0, {"error": type(ex).__name__}
        ok = codigo == 200 and bool((r or {}).get("publicado"))
        anotar(c, e["usuario"], "protocolo.encender", {"id": q.id, "ejecucion": e["id"]}, {"codigo": codigo, "ok": ok}, ahora)
        if not ok:
            # Si n8n no contestó (codigo 0 o 5xx) pudo encenderse igual: se deja apuntado y `devolver` lo apaga
            if normal and 400 <= codigo < 500:
                olvidar(c, [q.workflow_id])
            return f"No se pudo encender {q['nombre']}: n8n no aplicó el cambio"
        _apuntar_estado(c, r, ahora)
    return None


def olvidar(c, workflow_ids) -> None:
    """Nieto ha tocado ese interruptor: queda como lo acaba de dejar, y el protocolo ya no lo cambia al acabar."""
    c.executemany("DELETE FROM rutinas_encendidos WHERE workflow_id = ?", [(w,) for w in workflow_ids])


def devolver(c, app, ahora) -> None:
    """Apaga lo que encendió un protocolo cuando ya nadie lo necesita: ni un paso de los que quedan en una
    rutina en curso, ni algo que siga corriendo (un flujo apagado a medias dejaría sin hacer lo que le llaman)."""
    filas = c.execute("SELECT * FROM rutinas_encendidos").fetchall()
    if not filas:
        return
    from .interruptores import anotar
    registro, rutinas = app.config["REGISTRO"], app.config["RUTINAS"]
    quedan = set()
    for f in c.execute("SELECT rutina, paso FROM rutinas_ejecuciones WHERE estado = 'curso'"):
        for paso in (rutinas.get(f["rutina"]) or {"pasos": []})["pasos"][f["paso"]:]:
            quedan |= {q.workflow_id for q in _usa(registro, paso)}
    for f in filas:
        wf, p = f["workflow_id"], registro.get(f["proceso"])
        if wf in quedan or p is None:
            continue
        usan = {p.id} | {paso["proceso"] for r in rutinas.values() for paso in r["pasos"]
                         if wf in {q.workflow_id for q in _usa(registro, paso)}}
        if any(en_curso(c, registro, registro.get(x), ahora) for x in usan):
            continue
        try:
            codigo, r = app.config["N8N"].apagar(wf)
        except Exception as ex:
            codigo, r = 0, {"error": type(ex).__name__}
        if codigo == 200:
            olvidar(c, [wf])
            _apuntar_estado(c, r, ahora)
            anotar(c, f["usuario"], "protocolo.apagar", {"id": p.id, "ejecucion": f["ejecucion"]}, {"codigo": codigo}, ahora)
            continue
        log.warning("no se pudo volver a apagar %s: %s", p.id, codigo)  # se reintenta en la vuelta siguiente
        c.execute("UPDATE rutinas_encendidos SET fallos = fallos + 1 WHERE workflow_id = ?", (wf,))
        if f["fallos"] + 1 == 5:
            from .avisos import crear
            crear(c, tipo="Rutina", regla="rut", titulo=f"Sigue encendido: {p['nombre']}", ahora=ahora, proyecto=p.proyecto,
                  proceso=p.id, grave=True, boton="interruptor", clave=f"encendido:{wf}:{f['en']}",
                  detalle="Lo encendió un protocolo y n8n no deja volver a apagarlo. El Centro lo sigue intentando.")


def comprobar(rutina: dict, params: dict, app, c, ahora) -> list[dict]:
    """Comprobación previa (§ A19.11). `bloquea: true` impide empezar."""
    registro = app.config["REGISTRO"]
    out, dichos = [], set()
    for i, paso in enumerate(rutina["pasos"]):
        p = registro.get(paso["proceso"])
        accion, motivo = entrada(p)
        if accion is None:
            out.append({"paso": i + 1, "nivel": "ko", "bloquea": True, "titulo": paso["nombre"],
                        "texto": f"{p['nombre']}: {motivo}"})
            continue
        if p.motor == "n8n" and app.config.get("PUENTE") is None:
            out.append({"paso": i + 1, "nivel": "ko", "bloquea": True, "titulo": paso["nombre"],
                        "texto": "el puente no está configurado"})
            continue
        if m := sin_conectar(app, p):
            out.append({"paso": i + 1, "nivel": "ko", "bloquea": True, "titulo": paso["nombre"], "texto": m})
            continue
        texto = {"n8n": "listo", "claude-nube": "listo, con Claude en la nube"}.get(p.motor, "listo")
        nivel = "ok"
        if en_curso(c, registro, p, ahora):
            texto = "ahora está en curso: el paso esperará a que termine"
            nivel = "av"
        out.append({"paso": i + 1, "nivel": nivel, "bloquea": False, "titulo": paso["nombre"], "texto": texto})
        # M-43: un flujo apagado no se puede ejecutar. P17: no bloquea; el protocolo lo enciende y lo dice aquí
        for q in _usa(registro, paso):
            f = _leer_flujo(c, q.workflow_id)
            if f is None or f["publicado"] or q.workflow_id in dichos:
                continue
            dichos.add(q.workflow_id)
            texto = ("se enciende para usarlo y después vuelve a quedar apagado" if q.interruptor == "normal"
                     else "se enciende y se queda encendido: siempre debería estarlo")
            if f["borrador_distinto"] is None:
                texto += ". No se sabe qué versión estaba en marcha: se usará la guardada en n8n"
            elif f["borrador_distinto"]:
                texto += ". Tiene cambios sin publicar en n8n: se usará esa versión"
            out.append({"paso": i + 1, "nivel": "av", "bloquea": False, "titulo": f"{q['nombre']} está apagado",
                        "texto": texto})
        if "anthropic_api" in (p["gasta"] or []):
            out.append({"paso": i + 1, "nivel": "av", "bloquea": False, "titulo": f"{paso['nombre']} gasta la API de pago",
                        "texto": "la misma que ya usa por su cuenta: no es un gasto nuevo"})
    return out


def _guardar(c, e: dict, ahora) -> None:
    c.execute("UPDATE rutinas_ejecuciones SET estado=?, paso=?, tanda=?, lanzamiento_id=?, lanzando=?, esperando_ajeno=?, "
              "textos=?, sumas=?, parciales=?, actualizado=?, paso_desde=?, motivo=? WHERE id=?",
              (e["estado"], e["paso"], e["tanda"], e["lanzamiento_id"], e["lanzando"], e["esperando_ajeno"],
               json.dumps(e["textos"], ensure_ascii=False), json.dumps(e["sumas"]), json.dumps(e["parciales"]),
               db.iso(ahora), e["paso_desde"], e["motivo"], e["id"]))


def _cargar_e(f) -> dict:
    e = dict(f)
    for k in ("textos", "sumas", "parciales", "parametros"):
        e[k] = json.loads(e[k])
    return e


def _aviso(c, rutina, e, ahora, grave, titulo, detalle):
    from .avisos import crear
    crear(c, tipo="Rutina", regla="rut", titulo=titulo, ahora=ahora, proyecto=rutina.get("proyecto"),
          proceso=f"rutina.{rutina['id']}", grave=grave, detalle=detalle, boton="rutina",
          clave=f"rutina:{e['id']}:{e['estado']}:{e['paso']}")


def _parar(c, rutina, e, ahora, motivo):
    e.update(estado="parada", lanzando=0, motivo=motivo)
    paso = rutina["pasos"][e["paso"]]
    e["textos"][e["paso"]] = motivo
    _guardar(c, e, ahora)
    _aviso(c, rutina, e, ahora, True, f"La rutina se ha parado en el paso {e['paso'] + 1}: {paso['nombre']}",
           f"{motivo}. Lo hecho no se deshace. Se reintenta desde Mandos.")


def avanzar(c, app, ahora, _vuelta: int = 0) -> None:
    """Avanza todas las rutinas en curso. Si un paso termina, el siguiente se lanza en la misma llamada."""
    if _avanzar(c, app, ahora) and _vuelta < 10:
        return avanzar(c, app, ahora, _vuelta + 1)
    devolver(c, app, ahora)


def _avanzar(c, app, ahora) -> bool:
    progreso = False
    rutinas = app.config["RUTINAS"]
    registro = app.config["REGISTRO"]
    for f in c.execute("SELECT * FROM rutinas_ejecuciones WHERE estado = 'curso'").fetchall():
        e = _cargar_e(f)
        rutina = rutinas.get(e["rutina"])
        if rutina is None:
            continue
        paso = rutina["pasos"][e["paso"]]
        p = registro.get(paso["proceso"])
        tmax = timedelta(minutes=p["confirma"]["tiempo_max_min"])
        if e["lanzamiento_id"] is None:
            # § A20.14: si el proceso ya está en curso (no por nosotros), se espera a que termine
            if en_curso(c, registro, p, ahora, rutina=e["id"]):
                if not e["esperando_ajeno"]:
                    e.update(esperando_ajeno=1, paso_desde=db.iso(ahora))
                    e["textos"][e["paso"]] = f"Esperando a que termine la ejecución en curso de {p['nombre']}"
                    _guardar(c, e, ahora)
                elif ahora - db.leer_iso(e["paso_desde"]) > tmax:
                    _parar(c, rutina, e, ahora, f"{p['nombre']} sigue en curso pasado su tiempo máximo")
                continue
            if e["esperando_ajeno"]:
                # Terminó la ajena: si acabó bien, cuenta como el paso
                ult = c.execute("SELECT estado FROM eventos WHERE proceso = ? AND estado != 'sin_senal' "
                                "ORDER BY ocurrido_en DESC, n DESC LIMIT 1", (p.id,)).fetchone()
                e["esperando_ajeno"] = 0
                if ult and ult["estado"] in (p["confirma"].get("ok") or []) and not paso.get("repetir_hasta"):
                    e["textos"][e["paso"]] = "Hecho por la ejecución que ya estaba en curso"
                    _siguiente(c, rutina, e, ahora)
                    progreso = True
                    continue
            # Reclamar el lanzamiento (web y tareas pueden avanzar a la vez)
            cur = c.execute("UPDATE rutinas_ejecuciones SET lanzando = 1 WHERE id = ? AND lanzando = 0 "
                            "AND lanzamiento_id IS NULL AND estado = 'curso'", (e["id"],))
            if not cur.rowcount:
                continue
            if m := _encender_para(c, app, e, paso, ahora):
                _parar(c, rutina, e, ahora, m)
                continue
            params = _params_paso(paso, e["parametros"])
            codigo, r = crear_lanzamiento(c, app, p, params, e["usuario"], ahora, rutina=e["id"])
            if codigo != 202:
                _parar(c, rutina, e, ahora, r.get("error") or "no se pudo lanzar")
                continue
            e.update(lanzamiento_id=r["lanzamiento_id"], lanzando=0, paso_desde=db.iso(ahora), tanda=e["tanda"] + 1)
            e["textos"][e["paso"]] = _texto(paso, e["tanda"], e["sumas"][e["paso"]]) + " · lanzado"
            _guardar(c, e, ahora)
            continue
        # Esperando la confirmación de nuestro lanzamiento
        ev = c.execute("SELECT * FROM eventos WHERE lanzamiento_id = ? ORDER BY n DESC LIMIT 1",
                       (e["lanzamiento_id"],)).fetchone()
        lz = c.execute("SELECT estado FROM lanzamientos WHERE id = ?", (e["lanzamiento_id"],)).fetchone()
        if ev is None or ev["estado"] in ("iniciado", "esperando"):
            if lz and lz["estado"] in ("sin_acuse", "rechazado", "caducado"):
                _parar(c, rutina, e, ahora, f"Sin confirmación: {p['nombre']} no respondió")
            elif ahora - db.leer_iso(e["paso_desde"]) > tmax:
                _parar(c, rutina, e, ahora, f"Sin confirmación: {p['nombre']} no terminó en {p['confirma']['tiempo_max_min']} min")
            elif ev is not None and not e["textos"][e["paso"]].endswith("en curso"):
                e["textos"][e["paso"]] = _texto(paso, e["tanda"], e["sumas"][e["paso"]]) + " · en curso"
                _guardar(c, e, ahora)
            continue
        confirma = p["confirma"]
        estado = ev["estado"]
        if estado in (confirma.get("fallo") or []):
            _parar(c, rutina, e, ahora, ev["resumen"] or f"{p['nombre']} falló")
            continue
        e["sumas"][e["paso"]] += ev["procesados"] or 0
        if estado in (confirma.get("parcial") or []):
            e["parciales"][e["paso"]] = (ev["resumen"] or "terminó a medias")
        hasta = paso.get("repetir_hasta")
        if hasta and estado != hasta and e["tanda"] < int(paso.get("max_repeticiones", 1)):
            e.update(lanzamiento_id=None)
            e["textos"][e["paso"]] = _texto(paso, e["tanda"], e["sumas"][e["paso"]])
            _guardar(c, e, ahora)
            progreso = True
            continue
        # Paso hecho
        resumen = ev["resumen"]
        txt = f"Hecho · {e['sumas'][e['paso']]} procesados" if e["sumas"][e["paso"]] else "Hecho"
        if e["tanda"] > 1:
            txt += f" en {e['tanda']} tandas"
        if e["parciales"][e["paso"]]:
            txt = f"Parcial · {e['sumas'][e['paso']]} procesados · última tanda: {e['parciales'][e['paso']]}"
        elif resumen and not hasta:
            txt += f" · {resumen}"
        e["textos"][e["paso"]] = txt
        if estado == "sin_pendientes" and paso.get("si_nada_salta_el_siguiente") and e["paso"] + 1 < len(rutina["pasos"]):
            e["paso"] += 1
            e["textos"][e["paso"]] = "No hacía falta: no había nada pendiente"
        _siguiente(c, rutina, e, ahora)
        progreso = True
    return progreso


def _siguiente(c, rutina, e, ahora):
    e.update(lanzamiento_id=None, lanzando=0, tanda=0, paso_desde=None, esperando_ajeno=0)
    if e["paso"] + 1 >= len(rutina["pasos"]):
        e["estado"] = "fin"
        _guardar(c, e, ahora)
        parciales = [x for x in e["parciales"] if x]
        sumas = e["sumas"]
        titulo = "Listo: " + rutina["nombre"].lower() + (" · con avisos" if parciales else "")
        col = e["parametros"].get("coleccion")
        detalle = (f"{col}: " if col else "") + " · ".join(
            f"{p['nombre']} {s}" for p, s in zip(rutina["pasos"], sumas) if s)
        _aviso(c, rutina, e, ahora, False, titulo, detalle)  # el fin suena aunque salga bien (§ A19.11)
        return
    e["paso"] += 1
    _guardar(c, e, ahora)


def _comparte_pasos(c, rutinas, rutina) -> str | None:
    """Otra rutina en curso con pasos en común: a la vez, cada una daría por suyos los pasos de la otra."""
    mios = {x["proceso"] for x in rutina["pasos"]}
    for f in c.execute("SELECT DISTINCT rutina FROM rutinas_ejecuciones WHERE estado = 'curso' AND rutina != ?",
                       (rutina["id"],)).fetchall():
        r = rutinas.get(f["rutina"])
        if r and mios & {x["proceso"] for x in r["pasos"]}:
            return r["nombre"]
    return None


def nueva(c, rutina, params, usuario, ahora) -> str:
    eid = secrets.token_urlsafe(9)
    n = len(rutina["pasos"])
    c.execute("INSERT INTO rutinas_ejecuciones (id, rutina, parametros, usuario, estado, paso, textos, sumas, parciales, "
              "desde, actualizado) VALUES (?,?,?,?, 'curso', 0, ?,?,?,?,?)",
              (eid, rutina["id"], json.dumps(params, ensure_ascii=False), usuario, json.dumps([""] * n),
               json.dumps([0] * n), json.dumps([None] * n), db.iso(ahora), db.iso(ahora)))
    return eid


MOTORES = {"n8n": "por el puente", "claude-nube": "Claude en la nube", "claude-portatil": "Claude en el portátil"}


def _vista(rutina, f, registro) -> dict:
    def detalle(paso):
        p = registro.get(paso["proceso"])
        return f"{p['nombre']} · {MOTORES.get(p.motor, p.motor)}"
    d = {"id": rutina["id"], "nombre": rutina["nombre"], "descripcion": rutina.get("descripcion"),
         "proyecto": rutina.get("proyecto"), "parametros": rutina.get("parametros") or [],
         "pasos": [{"nombre": p["nombre"], "proceso": p["proceso"], "detalle": detalle(p),
                    "corto": p.get("corto") or p["nombre"], "icono": p.get("icono")} for p in rutina["pasos"]],
         "ejecucion": None}
    if f is not None:
        e = _cargar_e(f)
        d["ejecucion"] = {k: e[k] for k in ("id", "estado", "paso", "tanda", "textos", "sumas", "parciales",
                                             "desde", "actualizado", "motivo", "parametros")}
    return d


@bp.get("/api/rutinas")
@acceso.requiere_sesion
def listar():
    app = current_app
    c = db.conectar(app.config["CENTRO"].db)
    try:
        avanzar(c, app, app.config["RELOJ"]())
        out = []
        for rid, r in app.config["RUTINAS"].items():
            f = c.execute("SELECT * FROM rutinas_ejecuciones WHERE rutina = ? ORDER BY desde DESC LIMIT 1", (rid,)).fetchone()
            out.append(_vista(r, f, app.config["REGISTRO"]))
    finally:
        c.close()
    return jsonify(datos=out, leido_en=db.iso(app.config["RELOJ"]()), fuente_estado="fresco")


def _rutina(rid):
    r = current_app.config["RUTINAS"].get(rid)
    if r is None:
        return None, (jsonify(error="rutina desconocida"), 404)
    return r, None


def _params(rutina, recibidos):
    class _P:  # validar_parametros espera un proceso con lanzar.parametros
        def __getitem__(self, k):
            return {"parametros": rutina.get("parametros") or []}
    return validar_parametros(_P(), recibidos)


@bp.post("/api/rutinas/<rid>/comprobar")
@acceso.requiere_sesion
def api_comprobar(rid):
    rutina, err = _rutina(rid)
    if err:
        return err
    try:
        params = _params(rutina, (request.get_json(silent=True) or {}).get("parametros"))
    except ValueError as ex:
        return jsonify(error=str(ex)), 400
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        lista = comprobar(rutina, params, current_app, c, current_app.config["RELOJ"]())
    finally:
        c.close()
    return jsonify(datos={"comprobaciones": lista, "puede_empezar": not any(x["bloquea"] for x in lista)})


@bp.post("/api/rutinas/<rid>/empezar")
@acceso.requiere_sesion
def empezar(rid):
    app = current_app
    rutina, err = _rutina(rid)
    if err:
        return err
    try:
        params = _params(rutina, (request.get_json(silent=True) or {}).get("parametros"))
    except ValueError as ex:
        return jsonify(error=str(ex)), 400
    ahora = app.config["RELOJ"]()
    c = db.conectar(app.config["CENTRO"].db)
    try:
        abierta = c.execute("SELECT 1 FROM rutinas_ejecuciones WHERE rutina = ? AND estado = 'curso'", (rid,)).fetchone()
        if abierta:
            return jsonify(error="esta rutina ya está en curso"), 409
        if otra := _comparte_pasos(c, app.config["RUTINAS"], rutina):
            return jsonify(error=f"«{otra}» está en curso y usa los mismos pasos: espera a que termine"), 409
        if any(x["bloquea"] for x in comprobar(rutina, params, app, c, ahora)):
            return jsonify(error="la comprobación previa no pasa"), 409
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "rutina", {"id": rid, **params}, ahora):
            return jsonify(error="hace falta la huella", accion="rutina", parametros={"id": rid, **params}), 403
        eid = nueva(c, rutina, params, g.usuario, ahora)
        from .interruptores import anotar
        anotar(c, g.usuario, "rutina.empezada", {"id": rid, **params}, {"ejecucion": eid}, ahora)
        avanzar(c, app, ahora)
    finally:
        c.close()
    return jsonify(ok=True, ejecucion=eid), 202


@bp.post("/api/rutinas/ejecuciones/<eid>/cancelar")
@acceso.requiere_sesion
def cancelar(eid):
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        cur = c.execute("UPDATE rutinas_ejecuciones SET estado = 'cancelada', actualizado = ? WHERE id = ? AND estado = 'curso'",
                        (db.iso(current_app.config["RELOJ"]()), eid))
        if not cur.rowcount:
            return jsonify(error="no está en curso"), 409
        from .interruptores import anotar
        anotar(c, g.usuario, "rutina.cancelada", {"ejecucion": eid}, {}, current_app.config["RELOJ"]())
    finally:
        c.close()
    return jsonify(ok=True)


@bp.post("/api/rutinas/ejecuciones/<eid>/reintentar")
@acceso.requiere_sesion
def reintentar(eid):
    """«Reintentar desde este paso»: vuelve a lanzar el paso parado, con huella."""
    app = current_app
    ahora = app.config["RELOJ"]()
    c = db.conectar(app.config["CENTRO"].db)
    try:
        f = c.execute("SELECT * FROM rutinas_ejecuciones WHERE id = ? AND estado = 'parada'", (eid,)).fetchone()
        if f is None:
            return jsonify(error="no está parada"), 409
        rutina = app.config["RUTINAS"].get(f["rutina"])
        if rutina and (otra := _comparte_pasos(c, app.config["RUTINAS"], rutina)):
            return jsonify(error=f"«{otra}» está en curso y usa los mismos pasos: espera a que termine"), 409
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "rutina.reintentar",
                                       {"ejecucion": eid}, ahora):
            return jsonify(error="hace falta la huella", accion="rutina.reintentar", parametros={"ejecucion": eid}), 403
        e = _cargar_e(f)
        e.update(estado="curso", lanzamiento_id=None, lanzando=0, tanda=0, motivo=None, esperando_ajeno=0)
        e["sumas"][e["paso"]] = 0
        e["parciales"][e["paso"]] = None
        e["textos"][e["paso"]] = "Reintentando"
        _guardar(c, e, ahora)
        avanzar(c, app, ahora)
    finally:
        c.close()
    return jsonify(ok=True), 202
