"""Rutina de «la playa» (C-RUT, C-RUT-PLAYA, C-RUT-PLAYA-FALLOS, § A8, § A19.11, § A20.14)."""
from datetime import timedelta

import pytest

from centro import acceso, db, lanzar, rutinas, tareas
from centro.eventos import guardar, marcar_lanzamiento

RID = "cerveza.publicar-coleccion"


class Motores:
    """Puente y rutina de Claude simulados: aceptan y guardan; la prueba decide qué evento llega."""

    def __init__(self):
        self.llamadas = []

    def puente(self, cuerpo):
        self.llamadas.append(("n8n", cuerpo["accion"], cuerpo["parametros"], cuerpo["lanzamiento_id"]))
        return 202

    def tiene(self, tarea):
        return tarea == "identificar-lote-cerveza"

    def __call__(self, tarea, cuerpo):  # la rutina de la nube (CLAUDE_NUBE)
        self.llamadas.append(("nube", tarea, cuerpo["parametros"], cuerpo["lanzamiento_id"]))
        return 200, "https://claude.ai/code/cse_prueba"


@pytest.fixture
def motores(app):
    m = Motores()
    app.config["PUENTE"] = m.puente
    app.config["CLAUDE_NUBE"] = m
    return m


@pytest.fixture
def huella(config, reloj):
    def emitir(accion, parametros):
        c = db.conectar(config.db)
        try:
            return acceso.emitir_permiso(c, "nieto", accion, parametros, reloj())
        finally:
            c.close()
    return emitir


def responder(app, motores, estado, procesados=None, resumen=None, reloj=None):
    """El motor termina el último lanzamiento: manda su evento con el lanzamiento_id."""
    _, accion, _, lid = motores.llamadas[-1]
    c = db.conectar(app.config["CENTRO"].db)
    try:
        f = c.execute("SELECT proceso FROM lanzamientos WHERE id = ?", (lid,)).fetchone()
        p = app.config["REGISTRO"].get(f["proceso"])
        ev = {"id_evento": f"{lid}:{estado}", "proceso": p.id, "proyecto": p.proyecto, "estado": estado,
              "ocurrido_en": db.iso(reloj()), "procesados": procesados, "resumen": resumen, "lanzamiento_id": lid}
        guardar(c, "n8n", ev)
        marcar_lanzamiento(c, ev)
        rutinas.avanzar(c, app, reloj())
    finally:
        c.close()


def ver(cliente):
    return cliente.get("/api/rutinas").get_json()["datos"][0]


def empezar(cliente, huella, coleccion="EDU"):
    t = huella("rutina", {"id": RID, "coleccion": coleccion})
    return cliente.post(f"/api/rutinas/{RID}/empezar", json={"parametros": {"coleccion": coleccion}},
                        headers={"X-Permiso": t})


def test_la_rutina_pide_huella_una_vez(cliente, motores, huella):
    r = cliente.post(f"/api/rutinas/{RID}/empezar", json={"parametros": {"coleccion": "EDU"}})
    assert r.status_code == 403 and motores.llamadas == []
    assert empezar(cliente, huella).status_code == 202
    assert motores.llamadas[0][:3] == ("n8n", "cerveza.importar", {"coleccion": "EDU"})


def test_recorrido_completo_con_tandas_y_parcial(app, cliente, motores, huella, reloj):
    """La playa entera: importar en tandas hasta sin_pendientes, identificar en la nube, dar de alta,
    enriquecer con un parcial y subir. Termina «con avisos», suena y enseña la suma de procesados."""
    reloj.dt = reloj.dt.replace(hour=11)  # mediodía en Madrid: fuera del silencio nocturno
    empezar(cliente, huella)
    responder(app, motores, "completado", 17, reloj=reloj)
    assert "tanda 2 · 17 movidas" in ver(cliente)["ejecucion"]["textos"][0]  # la 2.ª ya sale
    responder(app, motores, "completado", 17, reloj=reloj)
    responder(app, motores, "completado", 6, reloj=reloj)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)  # 4.ª tanda
    e = ver(cliente)["ejecucion"]
    assert e["paso"] == 1 and e["textos"][0] == "Hecho · 40 procesados en 4 tandas"
    assert motores.llamadas[-1][:2] == ("nube", "identificar-lote-cerveza")
    responder(app, motores, "completado", 40, "40 fotos · 6 sin identificar", reloj=reloj)
    assert motores.llamadas[-1][1] == "cerveza.lote"
    responder(app, motores, "completado", reloj=reloj)
    for _ in range(3):
        responder(app, motores, "completado", 10, reloj=reloj)
    responder(app, motores, "parcial", 1, "3 a pendiente_revision", reloj=reloj)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    assert motores.llamadas[-1][1] == "cerveza.sync"
    responder(app, motores, "completado", 31, reloj=reloj)
    e = ver(cliente)["ejecucion"]
    assert e["estado"] == "fin" and e["sumas"] == [40, 40, 0, 31, 31]
    assert e["textos"][3].startswith("Parcial")
    av = [a for a in cliente.get("/api/avisos").get_json()["datos"]["avisos"] if a["tipo"] == "Rutina"]
    assert len(av) == 1 and av[0]["suena"] and "con avisos" in av[0]["titulo"]


def test_un_fallo_para_y_se_reintenta_desde_ese_paso(app, cliente, motores, huella, reloj):
    """C-RUT-PLAYA-FALLOS: se para, avisa grave y «Reintentar desde este paso» relanza solo ese paso."""
    empezar(cliente, huella)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    responder(app, motores, "completado", 40, reloj=reloj)
    responder(app, motores, "fallido", resumen="FOTO_NO_ENCONTRADA_EN_DRIVE", reloj=reloj)
    e = ver(cliente)["ejecucion"]
    assert e["estado"] == "parada" and e["paso"] == 2 and "FOTO_NO_ENCONTRADA" in e["textos"][2]
    av = [a for a in cliente.get("/api/avisos").get_json()["datos"]["avisos"] if a["tipo"] == "Rutina"]
    assert av and av[0]["grave"] and "paso 3" in av[0]["titulo"]
    n = len(motores.llamadas)
    eid = e["id"]
    assert cliente.post(f"/api/rutinas/ejecuciones/{eid}/reintentar").status_code == 403
    t = huella("rutina.reintentar", {"ejecucion": eid})
    assert cliente.post(f"/api/rutinas/ejecuciones/{eid}/reintentar", headers={"X-Permiso": t}).status_code == 202
    assert len(motores.llamadas) == n + 1 and motores.llamadas[-1][1] == "cerveza.lote"
    assert ver(cliente)["ejecucion"]["estado"] == "curso"


def test_sin_nada_que_identificar_no_da_de_alta(app, cliente, motores, huella, reloj):
    """Sin fotos no hay _listado.txt y RAMA LOTE fallaría: ese paso se salta y lo dice."""
    empezar(cliente, huella)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    e = ver(cliente)["ejecucion"]
    assert e["paso"] == 3 and e["textos"][2].startswith("No hacía falta")
    assert motores.llamadas[-1][1] == "cerveza.enriquecer"


def test_centro_tareas_tambien_avanza_la_rutina(app, cliente, motores, huella, reloj, config):
    """Con la pantalla cerrada la avanza centro-tareas, con su propio contexto: tiene que traer lo mismo."""
    empezar(cliente, huella)
    ctx = tareas.contexto(config, app.config["REGISTRO"])
    ctx.config.update(PUENTE=motores.puente, CLAUDE_NUBE=motores, CENTRO=config)
    responder(ctx, motores, "sin_pendientes", 0, reloj=reloj)
    assert motores.llamadas[-1][:2] == ("nube", "identificar-lote-cerveza")
    c = db.conectar(config.db)
    try:
        f = c.execute("SELECT estado, sesion_url FROM lanzamientos WHERE id = ?", (motores.llamadas[-1][3],)).fetchone()
    finally:
        c.close()
    assert tuple(f) == ("aceptado", "https://claude.ai/code/cse_prueba")


def test_el_disparador_llama_como_en_la_medicion(app, monkeypatch):
    """M-31: POST a la URL /fire de esa rutina, con su token y la versión beta; el id va en el texto."""
    visto = {}

    class R:
        status_code = 200

        def json(self):
            return {"type": "routine_fire", "claude_code_session_url": "https://claude.ai/code/cse_1"}

    monkeypatch.setattr(lanzar.requests, "post", lambda url, **k: visto.update(url=url, **k) or R())
    monkeypatch.setenv("CENTRO_RUTINA_IDENTIFICAR_LOTE_CERVEZA_URL", "https://ejemplo.test/trig/fire")
    monkeypatch.setenv("CENTRO_RUTINA_IDENTIFICAR_LOTE_CERVEZA_TOKEN", "t")
    nube = lanzar.nube_por_defecto(app.config["REGISTRO"])
    assert nube.tiene("identificar-lote-cerveza") and not nube.tiene("transcripciones")
    assert nube("identificar-lote-cerveza", {"parametros": {}, "lanzamiento_id": "abc"}) == (200, "https://claude.ai/code/cse_1")
    assert visto["url"] == "https://ejemplo.test/trig/fire" and visto["json"] == {"text": "lanzamiento_id=abc"}
    assert visto["headers"]["Authorization"] == "Bearer t"
    assert visto["headers"]["anthropic-beta"] == "experimental-cc-routine-2026-04-01"


def test_sin_confirmacion_en_su_tiempo_maximo_se_para(app, cliente, motores, huella, reloj):
    empezar(cliente, huella)
    reloj.dt += timedelta(minutes=61)  # el importador tiene 60 min
    c = db.conectar(app.config["CENTRO"].db)
    try:
        rutinas.avanzar(c, app, reloj())
    finally:
        c.close()
    e = ver(cliente)["ejecucion"]
    assert e["estado"] == "parada" and "Sin confirmación" in e["textos"][0]


def test_cancelar_no_lanza_el_siguiente(app, cliente, motores, huella, reloj):
    empezar(cliente, huella)
    eid = ver(cliente)["ejecucion"]["id"]
    assert cliente.post(f"/api/rutinas/ejecuciones/{eid}/cancelar").status_code == 200
    n = len(motores.llamadas)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    assert len(motores.llamadas) == n and ver(cliente)["ejecucion"]["estado"] == "cancelada"


def test_paso_en_curso_ajeno_espera_y_cuenta(app, cliente, motores, huella, reloj, config):
    """§ A20.14: si el proceso del paso ya está en curso, espera; si acaba bien, cuenta como el paso."""
    empezar(cliente, huella)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    c = db.conectar(config.db)
    try:  # RAMA LOTE arranca por su propio activador antes de que le toque
        guardar(c, "n8n", {"id_evento": "x:iniciado", "proceso": "cerveza.rama-lote", "proyecto": "cerveza",
                           "estado": "iniciado", "ocurrido_en": db.iso(reloj())})
    finally:
        c.close()
    responder(app, motores, "completado", 40, reloj=reloj)  # termina identificar
    e = ver(cliente)["ejecucion"]
    assert e["paso"] == 2 and "Esperando" in e["textos"][2]
    assert motores.llamadas[-1][0] == "nube"  # no ha lanzado RAMA LOTE
    c = db.conectar(config.db)
    try:
        reloj.dt += timedelta(minutes=5)
        guardar(c, "n8n", {"id_evento": "x:completado", "proceso": "cerveza.rama-lote", "proyecto": "cerveza",
                           "estado": "completado", "ocurrido_en": db.iso(reloj())})
        rutinas.avanzar(c, app, reloj())
    finally:
        c.close()
    e = ver(cliente)["ejecucion"]
    assert e["paso"] == 3 and e["textos"][2] == "Hecho por la ejecución que ya estaba en curso"
    assert motores.llamadas[-1][1] == "cerveza.enriquecer"


def test_comprobacion_previa(app, cliente, motores, config, reloj):
    def poner(wid, publicado):
        c = db.conectar(config.db)
        c.execute("INSERT OR REPLACE INTO flujos VALUES (?, ?, 0, ?)", (wid, publicado, db.iso(reloj())))
        c.close()

    def comprobar():
        return cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "JORGE"}}).get_json()["datos"]

    c = db.conectar(config.db)
    try:
        c.execute("INSERT INTO flujos VALUES ('qLh2HjUqGozf39Oq', 1, 0, ?)", (db.iso(reloj()),))  # RAMA LOTE encendido
        c.execute("INSERT INTO flujos VALUES ('Rr874Wzu2UA2v67U', 0, 0, ?)", (db.iso(reloj()),))  # BARRIDO apagado
    finally:
        c.close()
    r = cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "JORGE"}}).get_json()["datos"]
    titulos = [x["titulo"] for x in r["comprobaciones"]]
    assert r["puede_empezar"] is True  # P17: no bloquea, el protocolo lo enciende y lo dice
    assert not any(x["bloquea"] for x in r["comprobaciones"])
    assert "4. BARRIDO DE ENRIQUECIMIENTO está apagado" in titulos
    assert any("API de pago" in t for t in titulos)
    poner("Rr874Wzu2UA2v67U", 1)
    assert comprobar()["puede_empezar"] is True  # caso de control
    poner("Q0eDeja1cyYI1TJO", 0)  # 6. SQL no es un paso, pero 5. FOTOS WEB lo llama al terminar
    r = comprobar()
    assert r["puede_empezar"] is True and any("6. SQL" in x["titulo"] for x in r["comprobaciones"])
    poner("Q0eDeja1cyYI1TJO", 1)
    app.config["CLAUDE_NUBE"] = lanzar.ClaudeNube({})
    r = comprobar()
    assert r["puede_empezar"] is False and any("no está conectada" in x["texto"] for x in r["comprobaciones"])
    app.config["CLAUDE_NUBE"], app.config["PUENTE"] = motores, None
    r = cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "JORGE"}}).get_json()["datos"]
    assert r["puede_empezar"] is False


def test_parametro_fuera_de_lista(cliente, motores):
    assert cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "OTRA"}}).status_code == 400


# ── P17 (§ A29): el protocolo manda sobre los interruptores ──

IMPORTADOR, RAMA, BARRIDO = "OzAw7HA2ytBfOq2d", "qLh2HjUqGozf39Oq", "Rr874Wzu2UA2v67U"
FOTOS, SQL, CONTROL = "L0ngfO6gTBYdwLZU", "Q0eDeja1cyYI1TJO", "RieCcY6Pwvxn4OCk"


class N8nFalso:
    """centro-n8n simulado: apunta cada cambio. `rompe` hace fallar un cambio concreto."""

    def __init__(self, app, reloj, apagados):
        self.cambios, self.rompe, self.motores = [], set(), None
        c = db.conectar(app.config["CENTRO"].db)
        try:
            for p in app.config["REGISTRO"].de_n8n():
                c.execute("INSERT OR REPLACE INTO flujos VALUES (?, ?, 0, ?)",
                          (p.workflow_id, int(p.workflow_id not in apagados), db.iso(reloj())))
        finally:
            c.close()

    def _cambia(self, que, wf, publicado):
        if (que, wf) in self.rompe:
            return 502, {"error": "n8n"}
        self.cambios.append((que, wf, len(self.motores.llamadas)))
        return 200, {"workflow_id": wf, "publicado": publicado, "borrador_distinto": False}

    def encender(self, wf, aceptar_borrador=False, protocolo=False):
        assert aceptar_borrador and protocolo
        return self._cambia("on", wf, True)

    def apagar(self, wf):
        return self._cambia("off", wf, False)


@pytest.fixture
def con_n8n(app, motores, reloj):
    def poner(*apagados):
        n = app.config["N8N"] = N8nFalso(app, reloj, apagados)
        n.motores = motores
        return n
    return poner


def apagados(config):
    c = db.conectar(config.db)
    try:
        return {f[0] for f in c.execute("SELECT workflow_id FROM flujos WHERE publicado = 0")}
    finally:
        c.close()


def test_el_protocolo_enciende_lo_que_usa_y_lo_deja_como_estaba(app, cliente, motores, huella, reloj, config, con_n8n):
    todos = {IMPORTADOR, RAMA, BARRIDO, FOTOS, SQL}
    n = con_n8n(*todos)
    assert empezar(cliente, huella).status_code == 202
    assert n.cambios == [("on", IMPORTADOR, 0)] and motores.llamadas[0][1] == "cerveza.importar"  # antes de lanzar
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    assert n.cambios[-1][:2] == ("off", IMPORTADOR)  # nadie más lo usa
    responder(app, motores, "completado", 5, reloj=reloj)
    responder(app, motores, "completado", 5, reloj=reloj)
    responder(app, motores, "completado", 5, reloj=reloj)   # una tanda: sigue encendido para la siguiente
    assert [x[:2] for x in n.cambios[-2:]] == [("on", BARRIDO), ("off", RAMA)]
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    assert [x[:2] for x in n.cambios[-3:]] == [("on", FOTOS), ("on", SQL), ("off", BARRIDO)]
    responder(app, motores, "completado", 5, reloj=reloj)
    assert ver(cliente)["ejecucion"]["estado"] == "fin"
    assert apagados(config) == todos
    assert sorted(x[1] for x in n.cambios if x[0] == "on") == sorted(x[1] for x in n.cambios if x[0] == "off") == sorted(todos)
    acc = [x for x in cliente.get("/api/actividad").get_json()["datos"] if x["titulo"] == "El protocolo encendió"]
    assert len(acc) == 5


def test_lo_que_ya_estaba_encendido_ni_se_toca(app, cliente, motores, huella, reloj, config, con_n8n):
    """Caso de control: P10 sigue valiendo para lo que el protocolo no necesita cambiar."""
    n = con_n8n("aPhtRSZh4gFpfoSa")  # Marcas, que este protocolo no usa
    empezar(cliente, huella)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    responder(app, motores, "completado", 1, reloj=reloj)
    assert ver(cliente)["ejecucion"]["estado"] == "fin" and n.cambios == [] and apagados(config) == {"aPhtRSZh4gFpfoSa"}


def test_si_se_para_tambien_lo_devuelve_y_al_reintentar_lo_enciende(app, cliente, motores, huella, reloj, config, con_n8n):
    n = con_n8n(IMPORTADOR)
    empezar(cliente, huella)
    responder(app, motores, "fallido", resumen="DRIVE", reloj=reloj)
    e = ver(cliente)["ejecucion"]
    assert e["estado"] == "parada" and apagados(config) == {IMPORTADOR}
    cliente.post(f"/api/rutinas/ejecuciones/{e['id']}/reintentar",
                 headers={"X-Permiso": huella("rutina.reintentar", {"ejecucion": e["id"]})})
    assert [x[0] for x in n.cambios] == ["on", "off", "on"] and len(motores.llamadas) == 2


def test_al_cancelar_espera_a_que_acabe_lo_que_corre(app, cliente, motores, huella, reloj, config, con_n8n):
    """5. FOTOS WEB llama a 6. SQL al final: apagarlo antes lo dejaría a medias."""
    con_n8n(FOTOS, SQL)
    empezar(cliente, huella)
    for _ in range(3):
        responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    assert motores.llamadas[-1][1] == "cerveza.sync" and apagados(config) == set()
    eid = ver(cliente)["ejecucion"]["id"]
    assert cliente.post(f"/api/rutinas/ejecuciones/{eid}/cancelar").status_code == 200
    ver(cliente)
    assert apagados(config) == set()
    responder(app, motores, "completado", 1, reloj=reloj)
    assert apagados(config) == {FOTOS, SQL}


def test_si_nieto_toca_el_interruptor_manda_lo_ultimo(app, cliente, motores, huella, reloj, config, con_n8n):
    con_n8n(IMPORTADOR)
    empezar(cliente, huella)
    c = db.conectar(config.db)
    try:  # «Encender todos» o el suyo, a mitad
        t = huella("flujo.encender", {"id": "cerveza.importador", "aceptar_borrador": True})
        app.config["N8N"].encender = lambda wf, aceptar_borrador=False, protocolo=False: (
            200, {"workflow_id": wf, "publicado": True, "borrador_distinto": False})
        r = cliente.post("/api/flujos/cerveza.importador/interruptor", json={"encender": True, "aceptar_borrador": True},
                         headers={"X-Permiso": t})
        assert r.status_code == 200
        assert c.execute("SELECT COUNT(*) FROM rutinas_encendidos").fetchone()[0] == 0
    finally:
        c.close()
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    assert apagados(config) == set()


def test_si_n8n_no_lo_enciende_se_para_y_lo_dice(app, cliente, motores, huella, reloj, config, con_n8n):
    n = con_n8n(IMPORTADOR)
    n.rompe.add(("on", IMPORTADOR))
    empezar(cliente, huella)
    e = ver(cliente)["ejecucion"]
    assert e["estado"] == "parada" and "No se pudo encender" in e["motivo"] and motores.llamadas == []


def test_si_no_se_deja_apagar_lo_reintenta_y_avisa_una_vez(app, cliente, motores, huella, reloj, config, con_n8n):
    n = con_n8n(IMPORTADOR)
    n.rompe.add(("off", IMPORTADOR))
    empezar(cliente, huella)
    responder(app, motores, "fallido", reloj=reloj)
    for _ in range(8):
        ver(cliente)
    av = [a for a in cliente.get("/api/avisos").get_json()["datos"]["avisos"] if a["titulo"].startswith("Sigue encendido")]
    assert len(av) == 1 and apagados(config) == set()
    n.rompe.clear()
    ver(cliente)
    assert apagados(config) == {IMPORTADOR}


def test_lo_de_candado_lo_enciende_y_lo_deja_encendido(app, cliente, motores, huella, reloj, config, con_n8n):
    n = con_n8n(CONTROL)
    empezar(cliente, huella)
    responder(app, motores, "fallido", reloj=reloj)
    assert n.cambios == [("on", CONTROL, 0)] and apagados(config) == set()


def test_el_registro_nombra_la_rutina(cliente, motores, huella):
    empezar(cliente, huella)
    acc = [x for x in cliente.get("/api/actividad").get_json()["datos"] if x["tipo"] == "accion"]
    assert acc[0]["titulo"] == "Empezaste la rutina"
    assert acc[0]["texto"] == "rutina: Publicar las fotos de una colección, coleccion: EDU"


def test_su_propio_lanzamiento_no_cuenta_como_ajeno(app, cliente, motores, huella, reloj, config):
    """Carrera: el evento de la tanda llega antes de que su lanzamiento quede «terminado»."""
    empezar(cliente, huella)
    _, _, _, lid = motores.llamadas[-1]
    c = db.conectar(config.db)
    try:
        guardar(c, "n8n", {"id_evento": f"{lid}:completado", "proceso": "cerveza.importador", "proyecto": "cerveza",
                           "estado": "completado", "ocurrido_en": db.iso(reloj()), "procesados": 17, "lanzamiento_id": lid})
        rutinas.avanzar(c, app, reloj())  # sin marcar_lanzamiento todavía
    finally:
        c.close()
    e = ver(cliente)["ejecucion"]
    assert "Esperando" not in e["textos"][0] and len(motores.llamadas) == 2
