"""Rutina de «la playa» (C-RUT, C-RUT-PLAYA, C-RUT-PLAYA-FALLOS, § A8, § A19.11, § A20.14)."""
from datetime import timedelta

import pytest

from centro import acceso, db, rutinas
from centro.eventos import guardar, marcar_lanzamiento

RID = "cerveza.publicar-coleccion"


class Motores:
    """Puente y rutina de Claude simulados: aceptan y guardan; la prueba decide qué evento llega."""

    def __init__(self):
        self.llamadas = []

    def puente(self, cuerpo):
        self.llamadas.append(("n8n", cuerpo["accion"], cuerpo["parametros"], cuerpo["lanzamiento_id"]))
        return 202

    def nube(self, tarea, cuerpo):
        self.llamadas.append(("nube", tarea, cuerpo["parametros"], cuerpo["lanzamiento_id"]))
        return 202


@pytest.fixture
def motores(app):
    m = Motores()
    app.config["PUENTE"] = m.puente
    app.config["CLAUDE_NUBE"] = m.nube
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
    c = db.conectar(config.db)
    try:
        c.execute("INSERT INTO flujos VALUES ('qLh2HjUqGozf39Oq', 1, 0, ?)", (db.iso(reloj()),))  # RAMA LOTE encendido
        c.execute("INSERT INTO flujos VALUES ('Rr874Wzu2UA2v67U', 0, 0, ?)", (db.iso(reloj()),))  # BARRIDO apagado
    finally:
        c.close()
    r = cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "JORGE"}}).get_json()["datos"]
    titulos = [x["titulo"] for x in r["comprobaciones"]]
    assert r["puede_empezar"] is True
    assert "RAMA LOTE está encendido" in titulos and "4. BARRIDO DE ENRIQUECIMIENTO está apagado" in titulos
    assert any("API de pago" in t for t in titulos)
    app.config["PUENTE"] = None
    r = cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "JORGE"}}).get_json()["datos"]
    assert r["puede_empezar"] is False


def test_parametro_fuera_de_lista(cliente, motores):
    assert cliente.post(f"/api/rutinas/{RID}/comprobar", json={"parametros": {"coleccion": "OTRA"}}).status_code == 400


def test_no_toca_interruptores(app, cliente, motores, huella, reloj, config):
    """P10: una rutina entera no deja ninguna acción de interruptor."""
    empezar(cliente, huella)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    c = db.conectar(config.db)
    try:
        assert c.execute("SELECT COUNT(*) FROM acciones WHERE accion LIKE 'flujo.%' OR accion LIKE 'todos.%'").fetchone()[0] == 0
    finally:
        c.close()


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
