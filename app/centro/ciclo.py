"""La guía del ciclo mensual (C-MON-GUIA, C-MON-BLOQ, C-MON-DESBLOQ; § A11, § A25): siempre dice el siguiente
paso, bloquea lo que no toca y deja saltarse un bloqueo, con su riesgo, una sola vez.

De dónde sale el estado de cada fase y mes:
- **por aviso**: el último evento final de un lanzamiento del Centro para ese mes;
- **confirmado**: lo que diga Nieto («está hecha» / «no está hecha»). Gana, hasta que una ejecución
  posterior, que él mismo habrá lanzado, diga otra cosa.
No mira Splitwise ni el Sheet: fuera del alcance (Nieto, 10/12/2026, § A27). Lo lanzado por Telegram se ve,
pero sin mes: n8n no lo cuenta y aquí no se inventa.

Hay una orden que hace dos fases seguidas (ACTUALIZAR: la II y la III). Va en `juntas`: su final cuenta para las
dos, y cada una tiene su revisión (§ A28).

Los bloqueos se evalúan con la misma función al pintar y justo antes de lanzar (§ A11.3), en
`lanzar.crear_lanzamiento`: da igual que se lance desde la guía o desde Mandos.

Los meses cerrados de antes de la guía no los bloquea el Centro: los rechaza el Lanzador v2, que es quien
manda (§ A24.2). Los que Nieto cierre en la guía, sí.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from flask import Blueprint, current_app, g, jsonify, request

from . import acceso, db
from .acceso import requiere_sesion
from .revisiones import ABIERTAS, MESES, abiertas, padre_de

bp = Blueprint("ciclo", __name__)
MADRID = ZoneInfo("Europe/Madrid")
DURA_PERMISO = timedelta(minutes=10)
REGLAS = ("ya_hecha", "mes_anterior", "falta_antes")  # además de «revision» y «mes_cerrado», que son de todos
FORMA_MES = re.compile(r"^20\d\d-(0[1-9]|1[0-2])$")

ESQUEMA = """
-- De qué mes es un lanzamiento cuyos parámetros no lo dicen (el CSV)
CREATE TABLE IF NOT EXISTS ciclo_lanzamientos (lanzamiento_id TEXT PRIMARY KEY, mes TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ciclo_confirmado (
    mes TEXT NOT NULL, fase TEXT NOT NULL, valor TEXT NOT NULL, usuario TEXT NOT NULL, en TEXT NOT NULL,
    PRIMARY KEY (mes, fase)
);
CREATE TABLE IF NOT EXISTS ciclo_cerrados (mes TEXT PRIMARY KEY, usuario TEXT NOT NULL, en TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS permisos_ciclo (
    id INTEGER PRIMARY KEY AUTOINCREMENT, regla TEXT NOT NULL, proceso TEXT NOT NULL, mes TEXT NOT NULL,
    usuario TEXT NOT NULL, creado TEXT NOT NULL, caduca TEXT NOT NULL, usado_por TEXT
);
"""


# ───────── Configuración ─────────

def cargar(ruta, registro) -> dict:
    """Si la configuración está mal, la app no arranca (como el registro)."""
    cfg = yaml.safe_load(Path(ruta).read_text(encoding="utf-8"))
    if not FORMA_MES.match(str(cfg.get("ultimo_cerrado", ""))):
        raise ValueError("ciclo: ultimo_cerrado debe ser «AAAA-MM»")
    ids = [f["id"] for f in cfg["fases"]]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("ciclo: hacen falta fases con ids distintos")
    juntas = cfg.setdefault("juntas", None)
    if juntas and (len(juntas["fases"]) < 2 or not set(juntas["fases"]) <= set(ids) or juntas["id"] in ids):
        raise ValueError("ciclo: «juntas» necesita un id propio y dos o más fases que existan")
    for f in cfg["fases"] + ([juntas] if juntas else []):
        if registro.get(f["proceso"]) is None:
            raise ValueError(f"ciclo: proceso desconocido {f['proceso']}")
        if f.get("repetir_tras") and f["repetir_tras"] not in ids:
            raise ValueError(f"ciclo: repetir_tras de {f['id']} no es una fase")
        for r in f.setdefault("reglas", []):
            if r["regla"] not in REGLAS or not r.get("motivo") or not r.get("riesgo"):
                raise ValueError(f"ciclo: regla mal escrita en {f['id']}")
            if r["regla"] != "ya_hecha" and (not r.get("fases") or not set(r["fases"]) <= set(ids)):
                raise ValueError(f"ciclo: {r['regla']} de {f['id']} pide fases que no existen")
    return cfg


def lanzables(cfg: dict) -> list[dict]:
    """Todo lo que se lanza en el ciclo: las fases y, si la hay, la orden que hace varias seguidas."""
    return cfg["fases"] + ([cfg["juntas"]] if cfg["juntas"] else [])


def fase_de(cfg: dict, proceso: str) -> dict | None:
    return next((f for f in lanzables(cfg) if f["proceso"] == proceso), None)


def _procesos_de(cfg, registro, f: dict) -> list:
    """Los procesos cuyo final cuenta para esa fase: el suyo y el de la orden que la lleva dentro."""
    j = cfg["juntas"]
    return [registro.get(f["proceso"])] + ([registro.get(j["proceso"])] if j and f["id"] in j["fases"] else [])


def texto_registro(cfg: dict, par: dict, res: dict) -> str:
    """Una acción sobre el ciclo, en una línea del Registro."""
    f = next((f["nombre"] for f in lanzables(cfg) if par.get("fase") == f["id"] or par.get("proceso") == f["proceso"]), None)
    trozos = [f, en_texto(par["mes"]) if par.get("mes") else None, par.get("motivo")]
    if "valor" in res:
        trozos.append({"hecha": "está hecha", "no_hecha": "no está hecha"}.get(res["valor"], "quitado lo que habías dicho"))
    if res.get("riesgo_aceptado"):
        trozos.append("riesgo aceptado")
    return " · ".join(t for t in trozos if t)


# ───────── Meses ─────────

def mueve(mes: str, n: int) -> str:
    a, m = int(mes[:4]), int(mes[5:]) - 1 + n
    return f"{a + m // 12}-{m % 12 + 1:02d}"


def en_texto(mes: str) -> str:
    return f"{MESES[int(mes[5:]) - 1]} {mes[:4]}"


def mayuscula(t: str) -> str:
    return t[:1].upper() + t[1:]


def mes_de(ahora: datetime) -> str:
    return ahora.astimezone(MADRID).strftime("%Y-%m")


def fin_de(mes: str) -> datetime:
    s = mueve(mes, 1)
    return datetime(int(s[:4]), int(s[5:]), 1, tzinfo=MADRID).astimezone(timezone.utc)


def cerrados(c, cfg) -> set[str]:
    return {f["mes"] for f in c.execute("SELECT mes FROM ciclo_cerrados")}


def ultimo_cerrado(c, cfg) -> str:
    u, cer = cfg["ultimo_cerrado"], cerrados(c, cfg)
    while mueve(u, 1) in cer:
        u = mueve(u, 1)
    return u


def abiertos(c, cfg, ahora) -> list[str]:
    out, m = [], mueve(ultimo_cerrado(c, cfg), 1)
    while m <= mes_de(ahora):
        out.append(m)
        m = mueve(m, 1)
    return out


def mes_de_parametros(params: dict) -> str | None:
    mes, anio = params.get("mes"), params.get("anio")
    return f"{anio}-{mes:02d}" if isinstance(mes, int) and isinstance(anio, int) else None


def mes_de_lanzamiento(c, lid: str | None) -> str | None:
    if not lid:
        return None
    f = c.execute("SELECT mes FROM ciclo_lanzamientos WHERE lanzamiento_id = ?", (lid,)).fetchone()
    if f:
        return f["mes"]
    f = c.execute("SELECT parametros FROM lanzamientos WHERE id = ?", (lid,)).fetchone()
    try:
        return mes_de_parametros(json.loads(f["parametros"])) if f else None
    except ValueError:
        return None


# ───────── El estado de una fase en un mes ─────────

def _finales(p) -> dict[str, str]:
    c_ = p["confirma"]
    return {e: k for k in ("fallo", "parcial", "ok") for e in (c_.get(k) or [])}


def _ultimo(c, ps: list, mes: str):
    """(último evento final de esa fase y mes, qué fue). Un «rechazado» no ejecutó nada: no cuenta."""
    fin = {p.id: _finales(p) for p in ps}
    for e in c.execute(f"SELECT * FROM eventos WHERE proceso IN ({','.join('?' * len(ps))}) "
                       "AND lanzamiento_id IS NOT NULL ORDER BY n DESC", list(fin)):
        como = fin[e["proceso"]].get(e["estado"])
        if como and e["estado"] != "rechazado" and mes_de_lanzamiento(c, e["lanzamiento_id"]) == mes:
            return e, como
    return None, None


def _lanzandose(c, p, mes: str, ahora) -> bool:
    from .lanzar import ACTIVOS
    desde = db.iso(ahora - timedelta(minutes=p["confirma"]["tiempo_max_min"]))
    filas = c.execute(f"SELECT id FROM lanzamientos WHERE proceso = ? AND creado > ? AND estado IN "
                      f"({','.join('?' * len(ACTIVOS))})", (p.id, desde, *ACTIVOS)).fetchall()
    return any(mes_de_lanzamiento(c, f["id"]) == mes for f in filas)


def estado_fase(c, cfg, registro, f: dict, mes: str, ahora) -> dict:
    """estado: pendiente | en_curso | por_revisar | revisada | rehacer. `hecha_en`: la última vez que salió bien."""
    ps = _procesos_de(cfg, registro, f)
    ev, como = _ultimo(c, ps, mes)
    conf = c.execute("SELECT * FROM ciclo_confirmado WHERE mes = ? AND fase = ?", (mes, f["id"])).fetchone()
    d = {"estado": "pendiente", "fuente": None, "en": None, "nota": None, "revision": None, "hecha_en": None,
         "ejecutada_en": None,  # la última ejecución buena que vio el Centro, diga lo que diga Nieto después
         "confirmado": conf["valor"] if conf else None, "execution_url": ev["execution_url"] if ev else None}
    if ev is not None:
        # La suya; o la de ACTUALIZAR entero, en lo de antes del 11/12/2026
        rv = c.execute("SELECT * FROM revisiones WHERE evento_n = ? AND proceso IN (?, ?) ORDER BY proceso = ? DESC",
                       (ev["n"], f["proceso"], ev["proceso"], f["proceso"])).fetchone()
        d.update(fuente="aviso", en=ev["ocurrido_en"])
        if rv is not None and rv["estado"] in ABIERTAS:
            d.update(estado="por_revisar", revision=rv["id"], nota="La última ejecución falló" if como == "fallo" else None)
        elif como == "fallo":
            d.update(estado="rehacer", nota="La última ejecución falló")
        elif rv is not None and rv["estado"] == "rechazada":
            d.update(estado="rehacer", nota=rv["nota"])
        elif rv is None:  # aún no procesado por los avisos (segundos): no se da por revisado
            d.update(estado="por_revisar")
        else:
            d.update(estado="revisada")
        if como != "fallo" and d["estado"] != "rehacer":
            d["hecha_en"] = d["ejecutada_en"] = ev["ocurrido_en"]
    if conf is not None and (ev is None or conf["en"] > ev["ocurrido_en"]):
        discrepa = ev is not None and (d["hecha_en"] is not None) != (conf["valor"] == "hecha")
        hecha = conf["valor"] == "hecha"
        d.update(estado="revisada" if hecha else "pendiente", fuente="confirmado", en=conf["en"],
                 hecha_en=conf["en"] if hecha else None, nota=None, revision=None)
        if discrepa:
            d["nota"] = (f"El aviso decía que {'no ' if hecha else ''}había salido bien; vale lo que has dicho tú")
    if any(_lanzandose(c, p, mes, ahora) for p in ps):
        d["estado"] = "en_curso"
    return d


def estado_mes(c, cfg, registro, mes: str, ahora) -> dict[str, dict]:
    """Las fases del mes, con lo que hace que una ya revisada haya que repetirla."""
    out = {f["id"]: estado_fase(c, cfg, registro, f, mes, ahora) for f in cfg["fases"]}
    fin = db.iso(fin_de(mes))
    for f in cfg["fases"]:
        d = out[f["id"]]
        if d["estado"] != "revisada" or d["fuente"] == "confirmado":
            continue
        tras = out.get(f.get("repetir_tras") or "", {})
        # «Está hecha» no es un CSV nuevo: su hora es la del toque, no la de la importación
        antes = [out[x]["estado"] for r in f["reglas"] if r["regla"] == "falta_antes" for x in r["fases"]]
        if any(e in ("pendiente", "rehacer") for e in antes):
            d.update(estado="pendiente", nota="Hay que repetirla después de la anterior")
        elif tras.get("hecha_en") and (tras["ejecutada_en"] or "") > d["hecha_en"]:
            d.update(estado="pendiente", nota=f["repetir_nota"])
        elif f.get("repetir_tras") and f.get("al_acabar_el_mes") and d["hecha_en"] < fin <= db.iso(ahora):
            d.update(estado="pendiente", nota="La última vez fue antes de acabar el mes")
    return out


# ───────── Bloqueos ─────────

def bloqueos(c, cfg, registro, proceso: str, mes: str | None, ahora) -> list[dict]:
    """Todo lo que impide lanzar esa fase en ese mes: [{regla, motivo, riesgo, saltable}]."""
    f = fase_de(cfg, proceso)
    if f is None:
        return []
    out = []
    if mes and mes in cerrados(c, cfg):
        out.append({"regla": "mes_cerrado", "motivo": f"{mayuscula(en_texto(mes))} está cerrado",
                    "riesgo": "Un mes cerrado no se toca. Si hace falta, reábrelo en la guía.", "saltable": False})
    if rvs := abiertas(c):  # P16: cualquiera abierta para todo el ciclo. Pueden ser dos: las de ACTUALIZAR
        cuales = " y ".join(f"«{rv['titulo']}»" for rv in rvs)
        out.append({"regla": "revision", "motivo": f"Antes hay que cerrar {cuales} (Avisos)",
                    "riesgo": cfg["riesgo_revision"], "saltable": True, "revision": rvs[0]["id"]})
    if mes is None:
        return out
    est = estado_mes(c, cfg, registro, mes, ahora)
    textos = {"mes": en_texto(mes), "mes_anterior": mayuscula(en_texto(mueve(mes, -1)))}
    for r in f["reglas"]:
        salta = False
        if r["regla"] == "ya_hecha":
            salta = est[f["id"]]["hecha_en"] is not None
        elif r["regla"] == "mes_anterior":
            ant = mueve(mes, -1)
            if ant > ultimo_cerrado(c, cfg):
                de_antes = estado_mes(c, cfg, registro, ant, ahora)
                salta = any(de_antes[x]["estado"] != "revisada" for x in r["fases"])
        elif r["regla"] == "falta_antes":
            salta = any(est[x]["estado"] in ("pendiente", "rehacer") for x in r["fases"])
        if salta:
            out.append({"regla": r["regla"], "motivo": r["motivo"].format(**textos), "riesgo": r["riesgo"],
                        "saltable": r.get("saltable", True)})
    return out


def otra_en_marcha(c, cfg, registro, proceso: str, ahora) -> str | None:
    """Las fases van de una en una: el Lanzador v2 rechazaría la segunda; aquí se dice antes de mandarla."""
    from .lanzar import en_curso
    if fase_de(cfg, proceso) is None:
        return None
    return next((f["nombre"] for f in lanzables(cfg)
                 if f["proceso"] != proceso and en_curso(c, registro, registro.get(f["proceso"]), ahora)), None)


def permiso_vivo(c, proceso: str, mes: str, regla: str, usuario: str, ahora):
    return c.execute("SELECT * FROM permisos_ciclo WHERE proceso = ? AND mes = ? AND regla = ? AND usuario = ? "
                     "AND usado_por IS NULL AND caduca > ? ORDER BY id DESC",
                     (proceso, mes, regla, usuario, db.iso(ahora))).fetchone()


def paso_libre(c, cfg, registro, proceso: str, mes: str | None, usuario: str, ahora) -> tuple[dict | None, list[int]]:
    """Justo antes de lanzar (§ A11.3). (el bloqueo que manda, permisos que hay que gastar)."""
    ids = []
    for b in bloqueos(c, cfg, registro, proceso, mes, ahora):
        p = permiso_vivo(c, proceso, mes, b["regla"], usuario, ahora) if b["saltable"] and mes else None
        if p is None:
            return b, []
        ids.append(p["id"])
    return None, ids


def gastar(c, ids: list[int], lanzamiento_id: str) -> bool:
    """De un solo uso: si otro lanzamiento se adelantó, no vale ninguno."""
    hechos = [i for i in ids if c.execute("UPDATE permisos_ciclo SET usado_por = ? WHERE id = ? AND usado_por IS NULL",
                                          (lanzamiento_id, i)).rowcount == 1]
    if len(hechos) == len(ids):
        return True
    devolver(c, lanzamiento_id)
    return False


def devolver(c, lanzamiento_id: str) -> None:
    """El motor no aceptó la orden: no se lanzó nada, el permiso sigue valiendo hasta que caduque."""
    c.execute("UPDATE permisos_ciclo SET usado_por = NULL WHERE usado_por = ?", (lanzamiento_id,))


# ───────── La frase ─────────

def _que_toca(cfg, quedan: list[dict], van: dict) -> str:
    """Lo primero que queda, en llano; si esa y las suyas están sin hacer, la orden que las hace seguidas."""
    if not quedan:
        return "cerrar el mes"
    j = cfg["juntas"]
    if j and quedan[0]["id"] == j["fases"][0] and all(van[x] in ("pendiente", "rehacer") for x in j["fases"]):
        return j["corto"]
    return quedan[0]["corto"]


def siguiente(cfg, meses: list[dict], ultimo: str) -> dict:
    """{texto, mes, fase, tipo}: el primer mes abierto con algo por hacer, y su primera fase."""
    juntas = cfg["juntas"]
    for m in meses:
        n = mayuscula(m["nombre"])
        van = {f["id"]: d["estado"] for f, d in zip(cfg["fases"], m["fases"])}
        por_revisar = [f["nombre"] for f in cfg["fases"] if van[f["id"]] == "por_revisar"]
        # Lo que corre y lo que espera revisión van por delante: mientras, no deja lanzar nada más
        for i in sorted(range(len(cfg["fases"])), key=lambda i: {"en_curso": 0, "por_revisar": 1}.get(m["fases"][i]["estado"], 2)):
            f, d = cfg["fases"][i], m["fases"][i]
            base = {"mes": m["mes"], "fase": f["id"]}
            resto = _que_toca(cfg, [x for x in cfg["fases"][i + 1:] if van[x["id"]] in ("pendiente", "rehacer")], van)
            if d["estado"] == "en_curso":
                que = juntas if juntas and all(van[x] == "en_curso" for x in juntas["fases"]) else f
                return {**base, "tipo": "en_curso", "texto": f"{n}: en marcha «{que['nombre']}»."}
            if d["estado"] == "por_revisar":
                sig = f["corto"] if d["nota"] else resto
                tras = (f"Próximo paso: {sig} (se desbloquea al cerrar la revisión)." if m["acabado"]
                        else "Hasta que la cierres, no se puede lanzar nada más.")
                cuales = " y ".join(f"«{x}»" for x in por_revisar)
                return {**base, "tipo": "revisar",
                        "texto": f"{n}: {cuales} pendiente{'s' if len(por_revisar) > 1 else ''} de revisión. {tras}"}
            if d["estado"] == "rehacer":
                return {**base, "tipo": "rehacer", "texto": f"{n}: hay que rehacer «{f['nombre']}»."}
            if d["estado"] == "pendiente" and not (f.get("al_acabar_el_mes") and not m["acabado"]):
                return {**base, "tipo": "lanzar", "texto": f"{n}. Próximo paso: {_que_toca(cfg, [f], van)}."}
        if m["acabado"]:
            return {"mes": m["mes"], "fase": None, "tipo": "cerrar", "texto": f"{n} está completo. Próximo paso: cerrar el mes."}
        return {"mes": m["mes"], "fase": None, "tipo": "esperar",
                "texto": f"{n} está en marcha: puedes actualizarlo cuando quieras. El CSV, al acabar el mes."}
    return {"mes": None, "fase": None, "tipo": "esperar", "texto": f"Todo cerrado hasta {en_texto(ultimo)}."}


def _sin_mes(c, cfg, registro, primero: str) -> list[dict]:
    """Ejecuciones que el Centro no lanzó (Telegram): se enseñan, sin adivinar de qué mes son."""
    desde = db.iso(datetime(int(primero[:4]), int(primero[5:]), 1, tzinfo=MADRID).astimezone(timezone.utc))
    out = []
    for f in lanzables(cfg):
        p = registro.get(f["proceso"])
        fin = _finales(p)
        for e in c.execute("SELECT * FROM eventos WHERE proceso = ? AND lanzamiento_id IS NULL AND ocurrido_en >= ? "
                           "ORDER BY n DESC LIMIT 5", (p.id, desde)):
            if e["estado"] in fin and e["estado"] != "rechazado" and not padre_de(c, registro, p, e["ejecucion_id"]):
                out.append({"fase": f["nombre"], "en": e["ocurrido_en"], "estado": e["estado"]})
    return sorted(out, key=lambda x: x["en"], reverse=True)


@bp.get("/api/ciclo")
@requiere_sesion
def ver():
    cfg, registro = current_app.config["CICLO"], current_app.config["REGISTRO"]
    ahora = current_app.config["RELOJ"]()
    from .avisos import procesar
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        procesar(c, registro, ahora)  # que un evento recién llegado ya tenga su revisión
        meses, juntas = [], cfg["juntas"]
        ab = abiertos(c, cfg, ahora)

        def con_permisos(proceso, mes):
            bl = bloqueos(c, cfg, registro, proceso, mes, ahora)
            for b in bl:
                pv = permiso_vivo(c, proceso, mes, b["regla"], g.usuario, ahora) if b["saltable"] else None
                b["saltado_hasta"] = pv["caduca"] if pv else None
            return bl
        for mes in ab:
            est, fases = estado_mes(c, cfg, registro, mes, ahora), []
            for f in cfg["fases"]:
                fases.append({"id": f["id"], "nombre": f["nombre"], "proceso": f["proceso"], **est[f["id"]],
                              "bloqueos": con_permisos(f["proceso"], mes)})
            meses.append({"mes": mes, "nombre": en_texto(mes), "acabado": fin_de(mes) <= ahora, "fases": fases,
                          "completo": all(x["estado"] == "revisada" for x in fases),
                          "juntas": {"id": juntas["id"], "nombre": juntas["nombre"], "proceso": juntas["proceso"],
                                     "fases": juntas["fases"], "bloqueos": con_permisos(juntas["proceso"], mes),
                                     "en_curso": _lanzandose(c, registro.get(juntas["proceso"]), mes, ahora)} if juntas else None})
        u = ultimo_cerrado(c, cfg)
        sig = siguiente(cfg, meses, u)
        suelta = c.execute("SELECT id, titulo FROM revisiones WHERE mes IS NULL AND estado IN (?, ?) ORDER BY id",
                           ABIERTAS).fetchone()
        datos = {"siguiente": sig, "meses": meses, "ultimo_cerrado": {"mes": u, "nombre": en_texto(u),
                                                                       "reabrible": u > cfg["ultimo_cerrado"]},
                 "sin_mes": _sin_mes(c, cfg, registro, ab[0]) if ab else [],
                 "revision_sin_mes": dict(suelta) if suelta else None, "cierre": cfg["cierre"]["texto"]}
    finally:
        c.close()
    return jsonify(datos=datos, leido_en=db.iso(ahora), fuente_estado="fresco")


def _mes_abierto(c, cfg, mes, ahora) -> bool:
    return isinstance(mes, str) and mes in abiertos(c, cfg, ahora)


@bp.post("/api/ciclo/confirmar")
@requiere_sesion
def confirmar():
    """Lo que dice Nieto de una fase: «hecha», «no_hecha», o null para quitar lo dicho. No lanza nada."""
    cfg, ahora = current_app.config["CICLO"], current_app.config["RELOJ"]()
    x = request.get_json(silent=True) or {}
    mes, fase, valor = x.get("mes"), x.get("fase"), x.get("valor")
    if fase not in [f["id"] for f in cfg["fases"]] or valor not in ("hecha", "no_hecha", None):
        return jsonify(error="fase o valor no válidos"), 400
    from .interruptores import anotar
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if not _mes_abierto(c, cfg, mes, ahora):
            return jsonify(error="ese mes no está abierto"), 409
        if valor is None:
            c.execute("DELETE FROM ciclo_confirmado WHERE mes = ? AND fase = ?", (mes, fase))
        else:
            c.execute("INSERT INTO ciclo_confirmado (mes, fase, valor, usuario, en) VALUES (?,?,?,?,?) "
                      "ON CONFLICT(mes, fase) DO UPDATE SET valor = excluded.valor, usuario = excluded.usuario, "
                      "en = excluded.en", (mes, fase, valor, g.usuario, db.iso(ahora)))
        anotar(c, g.usuario, "ciclo.confirmar", {"mes": mes, "fase": fase}, {"valor": valor}, ahora)
    finally:
        c.close()
    return jsonify(ok=True)


@bp.post("/api/ciclo/cerrar-mes")
@requiere_sesion
def cerrar_mes():
    """Apunta que un mes está cerrado (o lo reabre). Solo en orden; las dos marcas de MONEYS las pone Nieto."""
    cfg, registro, ahora = current_app.config["CICLO"], current_app.config["REGISTRO"], current_app.config["RELOJ"]()
    x = request.get_json(silent=True) or {}
    mes, cerrado = x.get("mes"), x.get("cerrado")
    if not isinstance(mes, str) or not isinstance(cerrado, bool):
        return jsonify(error="faltan el mes y «cerrado»"), 400
    from .interruptores import anotar
    c = db.conectar(current_app.config["CENTRO"].db)
    try:
        if cerrado:
            ab = abiertos(c, cfg, ahora)
            if not ab or mes != ab[0]:
                return jsonify(error="los meses se cierran en orden"), 409
            if fin_de(mes) > ahora:
                return jsonify(error=f"{en_texto(mes)} todavía no ha acabado"), 409
            if any(d["estado"] != "revisada" for d in estado_mes(c, cfg, registro, mes, ahora).values()):
                return jsonify(error="quedan fases sin terminar o sin revisar"), 409
            c.execute("INSERT INTO ciclo_cerrados (mes, usuario, en) VALUES (?,?,?)", (mes, g.usuario, db.iso(ahora)))
        else:
            if mes != ultimo_cerrado(c, cfg) or mes <= cfg["ultimo_cerrado"]:
                return jsonify(error="solo se reabre el último mes cerrado desde la guía"), 409
            c.execute("DELETE FROM ciclo_cerrados WHERE mes = ?", (mes,))
        anotar(c, g.usuario, "ciclo.cerrar" if cerrado else "ciclo.reabrir", {"mes": mes}, {"ok": True}, ahora)
    finally:
        c.close()
    return jsonify(ok=True)


@bp.post("/api/ciclo/saltar")
@requiere_sesion
def saltar():
    """Desbloqueo confirmado (P14, § A11.4): con la huella, un permiso de un uso y 10 minutos para UNA regla."""
    app, cfg, ahora = current_app, current_app.config["CICLO"], current_app.config["RELOJ"]()
    x = request.get_json(silent=True) or {}
    proceso, mes, regla = x.get("proceso"), x.get("mes"), x.get("regla")
    if not isinstance(proceso, str) or fase_de(cfg, proceso) is None or not isinstance(regla, str):
        return jsonify(error="fase o regla no válidas"), 400
    que = {"proceso": proceso, "mes": mes, "regla": regla}
    from .interruptores import anotar
    c = db.conectar(app.config["CENTRO"].db)
    try:
        if not _mes_abierto(c, cfg, mes, ahora):
            return jsonify(error="ese mes no está abierto"), 409
        b = next((b for b in bloqueos(c, cfg, app.config["REGISTRO"], proceso, mes, ahora) if b["regla"] == regla), None)
        if b is None:
            return jsonify(error="ese bloqueo ya no está: puedes lanzar"), 409
        if not b["saltable"]:
            return jsonify(error="este bloqueo no se puede saltar"), 409
        if not acceso.consumir_permiso(c, request.headers.get("X-Permiso"), g.usuario, "saltar_bloqueo", que, ahora):
            return jsonify(error="hace falta la huella", accion="saltar_bloqueo", parametros=que), 403
        caduca = db.iso(ahora + DURA_PERMISO)
        c.execute("INSERT INTO permisos_ciclo (regla, proceso, mes, usuario, creado, caduca) VALUES (?,?,?,?,?,?)",
                  (regla, proceso, mes, g.usuario, db.iso(ahora), caduca))
        anotar(c, g.usuario, "desbloqueo", {**que, "motivo": b["motivo"]}, {"riesgo_aceptado": b["riesgo"], "hasta": caduca}, ahora)
    finally:
        c.close()
    return jsonify(ok=True, hasta=caduca)
