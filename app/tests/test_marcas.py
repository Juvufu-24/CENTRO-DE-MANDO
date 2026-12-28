"""Marcas: qué se deduce de Notion, la respuesta única y lo que nunca debe pasar."""
import json
import re
from datetime import timedelta

import pytest

from centro import acceso, db, marcas, vigilante
from centro.eventos import guardar
from centro.notion import VERSION, LectorNotion
from centro.sheets import ErrorLectura
from conftest import RAIZ_REPO
from test_lanzar import _verificar, puente  # noqa: F401 (fixture)


def log(cod, estado, fecha="2026-11-17", tipo="Candidato artículo", **mas):
    return {"pagina": f"log-{cod}-{fecha}", "url": f"https://notion.so/l{cod}", "titulo": f"candidato {cod}", "tipo": tipo,
            "estado": estado, "codigo": cod, "motivo": "m", "alternativa": "", "enlace": None, "fecha": fecha, "piezas": 9,
            "comentario": "", **mas}


def bib(cod, marca, pulido=True, marcado=False, publicado=False):
    return {"pagina": f"bib-{cod}", "url": f"https://notion.so/b{cod}", "codigo": cod, "nombre": f"cerveza {cod}",
            "marca": marca, "pulido": pulido, "marcado": marcado, "publicado": publicado}


class Notion:
    def __init__(self, cfg):
        self.error, self.lecturas, self.cfg = None, 0, cfg
        self.log = [log("ET-00001", "Pendiente"), log("CP-00002", "Aceptado"), log("ET-00003", "Más adelante"),
                    log("CP-00004", "Aceptado"), log("CP-00005", "Rechazado"), log("CP-00006", "Aceptado"),
                    log("CP-00020", "Pendiente", tipo="Conflicto")]
        self.bib = [bib("ET-00001", "Alba"), bib("CP-00002", "Brisa"), bib("ET-00003", "Cierzo"),
                    bib("CP-00004", "Duna", marcado=True), bib("CP-00005", "Erial"),
                    bib("CP-00006", "Faro", marcado=True, publicado=True), bib("ET-00007", " faro "),
                    bib("ET-00008", "Garúa", pulido=False), bib("ET-00009", "Halo")]

    def filas(self, base):
        self.lecturas += 1
        if self.error:
            raise ErrorLectura(self.error)
        return json.loads(json.dumps(self.log if base is self.cfg["log"] else self.bib))

    def de(self, cod):
        return next(b for b in self.bib if b["codigo"] == cod)


@pytest.fixture
def cfg(app):
    app.config["MARCAS"]["conectado"] = True
    return app.config["MARCAS"]


@pytest.fixture
def notion(cfg):
    return Notion(cfg)


@pytest.fixture
def pasa(app, config, cfg, notion, reloj):
    def _(minutos=10):
        reloj.dt += timedelta(minutes=minutos)
        c = db.conectar(config.db)
        try:
            vigilante.sin_acuse(c, app.config["REGISTRO"], reloj.dt)
            return marcas.pasada(c, cfg, notion, reloj.dt)
        finally:
            c.close()
    return _


@pytest.fixture
def responde(cliente, config, reloj):
    """Contesta como la pantalla: sin permiso, y si lo pide, con uno para lo que ha pedido."""
    def _(codigo, respuesta, comentario=""):
        cuerpo = {"codigo": codigo, "respuesta": respuesta, "comentario": comentario}
        r = cliente.post("/api/marcas/responder", json=cuerpo)
        if r.status_code != 403:
            return r
        j = r.get_json()
        c = db.conectar(config.db)
        permiso = acceso.emitir_permiso(c, "nieto", j["accion"], j["parametros"], reloj())
        c.close()
        return cliente.post("/api/marcas/responder", json=cuerpo, headers={"X-Permiso": permiso})
    return _


def ver(cliente):
    return cliente.get("/api/marcas").get_json()


def cods(j, grupo):
    return [a["codigo"] for a in j["datos"][grupo]]


def avisos(cliente):
    return [a for a in cliente.get("/api/avisos?ver=todos").get_json()["datos"]["avisos"] if a["tipo"] == "Marcas"]


def test_cada_articulo_en_su_grupo(cliente, pasa):
    assert ver(cliente)["fuente_estado"] == "sin_dato"
    assert pasa() == []
    j = ver(cliente)
    assert j["fuente_estado"] == "fresco"
    assert sorted(cods(j, "decidir")) == ["CP-00002", "ET-00001"]  # aceptado sin marcar: sigue esperando
    assert [a["codigo"] for a in j["datos"]["decidir"] if a["sin_marcar"]] == ["CP-00002"]
    assert (cods(j, "listo"), cods(j, "mas_adelante"), cods(j, "rechazado")) == (["CP-00004"], ["ET-00003"], ["CP-00005"])
    # Publicado manda sobre un LOG que se quedó en «Aceptado»; la primera lectura no lo da por nuevo
    assert (j["datos"]["en_web"], j["datos"]["publicados"]) == (1, [])
    assert [p["tipo"] for p in j["datos"]["propuestas"]] == ["Conflicto"]
    assert avisos(cliente) == []


def test_buscar_dice_por_que_no_se_puede(cliente, pasa):
    pasa()
    def b(q):
        return {a["codigo"]: a["no_subir"] for a in cliente.get("/api/marcas/buscar?q=" + q).get_json()["datos"]}
    faro = b("faro")
    assert faro["CP-00006"] == "Ya está en la web" and "ya tiene artículo en la web: CP-00006" in faro["ET-00007"]
    assert "pulido" in b("et-00008")["ET-00008"] and b("halo") == {"ET-00009": None}
    assert b("x") == {} and b("nada-de-nada") == {}


def test_una_respuesta_escribe_en_las_dos_y_solo_cuenta_al_verla(cliente, anonimo, pasa, puente, responde, notion):  # noqa: F811
    pasa()
    assert cliente.post("/api/marcas/responder", json={"codigo": "ET-00001", "respuesta": "aceptar"}).status_code == 403
    assert puente.recibido == []
    assert responde("ET-00001", "aceptar", "  me gusta\n mucho ").status_code == 202
    (o,) = puente.recibido
    assert o["accion"] == "cerveza.marcas-responder" and o["parametros"] == {
        "codigo": "ET-00001", "respuesta": "aceptar", "comentario": "me gusta mucho",
        "pagina_log": "log-ET-00001-2026-11-17", "pagina_biblioteca": "bib-ET-00001"}
    assert _verificar(anonimo, o["lanzamiento_id"], o["accion"], {**o["parametros"], "respuesta": "subir"}).status_code == 403
    assert _verificar(anonimo, o["lanzamiento_id"], o["accion"], o["parametros"]).get_json() == {"valido": True}
    assert responde("ET-00001", "rechazar").status_code == 409  # ya hay una en camino
    # Solo en el LOG: no basta (era el atasco)
    notion.log[0]["estado"] = "Aceptado"
    pasa(1)
    a = next(a for a in ver(cliente)["datos"]["decidir"] if a["codigo"] == "ET-00001")
    assert a["respuesta"]["estado"] == "enviada"
    notion.de("ET-00001")["marcado"] = True
    pasa(1)
    j = ver(cliente)
    a = next(a for a in j["datos"]["listo"] if a["codigo"] == "ET-00001")
    assert a["respuesta"] is None and avisos(cliente) == []


def test_subir_sin_que_nadie_lo_propusiera(cliente, anonimo, pasa, puente, responde, notion):  # noqa: F811
    pasa()
    assert responde("ET-00009", "rechazar").status_code == 409  # nadie lo propuso
    assert responde("ET-00009", "subir").status_code == 202
    o = puente.recibido[0]
    assert o["parametros"]["pagina_log"] == ""
    assert _verificar(anonimo, o["lanzamiento_id"], o["accion"], o["parametros"]).status_code == 200
    assert "Hay otro artículo subiéndose" in responde("ET-00001", "subir").get_json()["error"]
    notion.de("ET-00009").update(marcado=True, publicado=True)
    pasa(1)
    d = ver(cliente)["datos"]
    assert [a["codigo"] for a in d["publicados"]] == ["ET-00009"] and d["semana"]["publicados"] == 1


@pytest.mark.parametrize("codigo,respuesta,dice", [
    ("ET-00007", "subir", "ya tiene artículo"), ("ET-00007", "aceptar", "ya tiene artículo"),
    ("ET-00008", "subir", "pulido"), ("CP-00006", "subir", "Ya está en la web"), ("ET-09999", "subir", "no está")])
def test_lo_que_no_se_puede_no_llega_al_puente(pasa, puente, responde, codigo, respuesta, dice):  # noqa: F811
    pasa()
    r = responde(codigo, respuesta)
    assert r.status_code == 409 and dice in r.get_json()["error"] and puente.recibido == []


def test_sin_pulir_se_puede_aceptar_para_cuando_lo_este(pasa, puente, responde):  # noqa: F811
    pasa()
    assert responde("ET-00008", "aceptar").status_code == 202


def test_subir_con_el_flujo_apagado_no(pasa, puente, responde, config, app, reloj):  # noqa: F811
    pasa()
    wf = app.config["REGISTRO"].get("cerveza.marcas").workflow_id
    c = db.conectar(config.db)
    c.execute("INSERT INTO flujos (workflow_id, publicado, leido_en) VALUES (?, 0, ?)", (wf, db.iso(reloj())))
    c.close()
    assert "apagado" in responde("ET-00001", "subir").get_json()["error"]
    assert responde("ET-00001", "aceptar").status_code == 202  # aceptar no lo necesita


def test_sin_acuse_y_sin_llegar_avisan(cliente, anonimo, pasa, puente, responde):  # noqa: F811
    pasa()
    responde("ET-00001", "aceptar")
    pasa(2)  # el puente no preguntó
    a = next(a for a in ver(cliente)["datos"]["decidir"] if a["codigo"] == "ET-00001")
    assert a["respuesta"]["estado"] == "fallida" and "no la recogió" in a["respuesta"]["motivo"]
    responde("ET-00001", "aceptar")
    o = puente.recibido[-1]
    _verificar(anonimo, o["lanzamiento_id"], o["accion"], o["parametros"])
    pasa(20)
    assert len(avisos(cliente)) == 1
    pasa(11)  # verificada, pero Notion no la enseña en 30 minutos
    assert len(avisos(cliente)) == 2
    procesos = cliente.get("/api/procesos").get_json()["datos"]["procesos"]
    assert next(p for p in procesos if p["id"] == "cerveza.marcas")["estado"] != "error"  # el flujo 8 no ha fallado


def test_puente_que_rechaza(cliente, pasa, puente, responde):  # noqa: F811
    pasa()
    puente.codigo = 400
    assert responde("ET-00001", "aceptar").status_code == 502
    puente.codigo = 202
    assert responde("ET-00001", "aceptar").status_code == 202  # no se queda trabado


def test_sin_conectar_o_a_ciegas_no_se_contesta(app, cliente, pasa, puente, responde, notion, reloj):  # noqa: F811
    assert responde("ET-00001", "aceptar").status_code == 409  # sin leer Notion nunca
    pasa()
    app.config["MARCAS"]["conectado"] = False
    assert responde("ET-00001", "aceptar").status_code == 503 and ver(cliente)["datos"]["conectado"] is False
    app.config["MARCAS"]["conectado"] = True
    notion.error = "Notion respondió 503"
    pasa()
    assert ver(cliente)["fuente_estado"] == "viejo" and len(cods(ver(cliente), "decidir")) == 2
    assert responde("ET-00001", "aceptar").status_code == 409
    assert puente.recibido == []


@pytest.mark.parametrize("cuerpo", [
    {}, {"codigo": "ET-1", "respuesta": "aceptar"}, {"codigo": "ET-00001", "respuesta": "borrar"},
    {"codigo": "ET-00001", "respuesta": "aceptar", "comentario": "x" * 301},
    {"codigo": "ET-00001", "respuesta": "aceptar", "comentario": 3},
    {"codigo": "ET-00001", "respuesta": "aceptar", "comentario": "a\x00b"}])
def test_cuerpo_mal(cliente, pasa, puente, cuerpo):  # noqa: F811
    pasa()
    assert cliente.post("/api/marcas/responder", json=cuerpo).status_code == 400


def test_el_modo_y_la_sesion_mandan(app, cliente, anonimo):
    assert anonimo.get("/api/marcas").status_code == 401
    assert anonimo.post("/api/marcas/responder", json={}).status_code == 401
    app.config["MODO"] = "interruptores"
    assert cliente.post("/api/marcas/responder", json={}).status_code == 403
    assert cliente.post("/api/marcas/leer").status_code == 202


def test_candidato_nuevo_avisa_y_lectura_a_medias_no_borra(cliente, pasa, notion):
    pasa()
    notion.log.append(log("ET-00009", "Pendiente", "2026-11-24"))
    assert pasa() == ["ET-00009"]
    assert [a["titulo"] for a in avisos(cliente)] == ["1 artículo espera tu respuesta"]
    d = ver(cliente)["datos"]
    assert d["semana"]["propuesto"] is True and d["decidir"][0]["codigo"] == "ET-00009"
    notion.bib = notion.bib[:3]
    pasa()
    j = ver(cliente)
    assert "no me fío" in j["datos"]["error"] and len(j["datos"]["decidir"]) == 3


def test_entre_dos_filas_del_log_manda_la_pendiente(cliente, pasa, notion):
    notion.log += [log("CP-00005", "Pendiente", "2026-10-01")]
    pasa()
    assert "CP-00005" in cods(ver(cliente), "decidir")


def test_cada_cuanto_lee(pasa, notion, puente, responde):  # noqa: F811
    pasa()
    n = notion.lecturas
    assert pasa(5) is None and notion.lecturas == n
    responde("ET-00001", "aceptar")
    pasa(1)
    assert notion.lecturas == n + 2  # con una respuesta en camino, cada minuto


# ───────── El lector de Notion ─────────

class Resp:
    def __init__(self, status, cuerpo):
        self.status_code, self._c = status, cuerpo

    def json(self):
        return self._c


class Sesion:
    def __init__(self, *resp):
        self.resp, self.pedido = list(resp), []

    def post(self, url, **k):
        self.pedido.append((url, json.loads(json.dumps(k["json"])), k["params"], k["headers"]))
        return self.resp.pop(0)


BASE = {"id": "abc", "propiedades": {"codigo": "CODE ITEM", "estado": "Estado", "ok": "PULIDO", "dia": "Fecha", "n": "Piezas"}}


# ───────── Claude propone, desde la nube ─────────

def _propuso(config, reloj, estado):
    c = db.conectar(config.db)
    guardar(c, "rutina-proponer-marcas", {"id_evento": f"{estado}:{reloj.dt}", "proceso": "cerveza.protocolo-marcas",
            "proyecto": "cerveza", "estado": estado, "ocurrido_en": db.iso(reloj.dt), "recibido_en": db.iso(reloj.dt)})
    c.close()


def test_al_acabar_de_proponer_se_lee_notion_sin_esperar(config, pasa, notion, reloj, cliente):
    pasa()
    reloj.dt += timedelta(seconds=30)
    _propuso(config, reloj, "completado")
    notion.log.append(log("ET-00009", "Pendiente"))
    assert pasa(1) == ["ET-00009"]
    assert "ET-00009" in {a["codigo"] for a in cliente.get("/api/marcas").get_json()["datos"]["decidir"]}
    assert pasa(1) is None  # ya leído: vuelve a su ritmo


def test_si_no_ha_propuesto_nada_no_hay_prisa(config, pasa, reloj):
    pasa()
    reloj.dt += timedelta(seconds=30)
    _propuso(config, reloj, "sin_pendientes")
    assert pasa(1) is None


def test_proponer_es_una_rutina_de_la_nube_que_solo_escribe_en_notion(app, cliente):
    p = app.config["REGISTRO"].get("cerveza.protocolo-marcas")
    assert p.motor == "claude-nube" and p["escribe"] == ["notion"] and p["gasta"] == ["cuota_claude"]
    x = next(x for x in cliente.get("/api/mandos").get_json()["datos"]["proyectos"]["cerveza"]["claude"] if x["id"] == p.id)
    assert x["programado"] is False and x["pide_huella"]                    # el horario nace apagado (P10)
    assert "no está conectada" in x["sin_conectar"]                         # y sin su clave, no se ofrece


# El texto de las rutinas no se sube al servidor: allí no hay nada que comparar
con_textos = pytest.mark.skipif(not (RAIZ_REPO / "rutinas-claude").is_dir(), reason="sin rutinas-claude/")


@con_textos
@pytest.mark.parametrize("tarea, proceso", [("proponer-marcas", "cerveza.protocolo-marcas"),
                                            ("identificar-lote-cerveza", "cerveza.identificar-lote")])
def test_el_texto_de_la_rutina_y_el_registro_dicen_lo_mismo(app, tarea, proceso):
    texto = (RAIZ_REPO / "rutinas-claude" / f"{tarea}.md").read_text(encoding="utf-8").split("---8<---")[1]
    p = app.config["REGISTRO"].get(proceso)
    assert p["claude"]["tarea"] == tarea and f'"proceso": "{proceso}"' in texto
    for estado in p["confirma"]["ok"] + p["confirma"]["parcial"] + p["confirma"]["fallo"]:
        assert f"- `{estado}`:" in texto
    script = (RAIZ_REPO / "despliegue" / "poner_rutina.sh").read_text(encoding="utf-8")
    var = re.search(r'os\.environ\["(\w+)"\]', texto)[1]
    assert re.search(rf"TAREA={tarea}; EMISOR=([\w-]+)\s+VAR={var};", script)


@con_textos
def test_la_rutina_lee_las_mismas_bases_que_el_centro(cfg):
    texto = (RAIZ_REPO / "rutinas-claude" / "proponer-marcas.md").read_text(encoding="utf-8")
    assert cfg["log"]["id"] in texto and cfg["biblioteca"]["id"] in texto
    assert marcas.CANDIDATO in texto


def pagina(cod):
    return {"id": "p" + cod, "url": "https://notion.so/" + cod, "properties": {
        "CODE ITEM": {"type": "title", "title": [{"plain_text": cod[:2]}, {"plain_text": cod[2:]}]},
        "Estado": {"type": "select", "select": None}, "PULIDO": {"type": "checkbox", "checkbox": True},
        "Fecha": {"type": "date", "date": {"start": "2026-11-17"}}, "Piezas": {"type": "number", "number": 3}}}


@pytest.fixture
def clave(tmp_path):
    f = tmp_path / "clave"
    f.write_text("secreto-de-prueba\n")
    return str(f)


def test_notion_por_paginas_y_solo_lo_que_se_pide(clave):
    s = Sesion(Resp(200, {"results": [pagina("CP-1")], "has_more": True, "next_cursor": "z"}),
               Resp(200, {"results": [pagina("CP-2")], "has_more": False, "next_cursor": None}))
    f = LectorNotion(clave, s).filas(BASE)
    assert f[0] == {"pagina": "pCP-1", "url": "https://notion.so/CP-1", "codigo": "CP-1", "estado": "", "ok": True,
                    "dia": "2026-11-17", "n": 3} and len(f) == 2
    url, cuerpo, params, cab = s.pedido[1]
    assert url.endswith("/data_sources/abc/query") and cuerpo == {"page_size": 100, "start_cursor": "z"}
    assert ("filter_properties", "Estado") in params and cab["Notion-Version"] == VERSION


@pytest.mark.parametrize("resp", [Resp(401, {}), Resp(200, {}), Resp(200, {"results": [{"id": "x", "properties": {}}]})])
def test_notion_que_falla_no_enseña_la_clave(clave, resp):
    with pytest.raises(ErrorLectura) as e:
        LectorNotion(clave, Sesion(resp)).filas(BASE)
    assert "secreto" not in str(e.value)
