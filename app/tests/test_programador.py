"""El horario que lleva el Centro para las rutinas de Claude (§ A27.6) y RAMA LOTE completa."""
from datetime import datetime, timedelta, timezone

import pytest

from centro import db, programador, rutinas, vigilante
from test_rutinas import huella, motores, responder  # noqa: F401  (fixtures compartidas)

PID, LOTE = "cerveza.identificar-lote", "cerveza.rama-lote-completa"


def utc(h, m, d=10):  # en diciembre, Madrid = UTC + 1
    return datetime(2026, 12, d, h, m, tzinfo=timezone.utc)


@pytest.fixture
def c(app, config):
    c = db.conectar(config.db)
    yield c
    c.close()


def poner(cliente, huella, on):
    t = huella("horario.encender" if on else "horario.apagar", {"id": PID})
    return cliente.post(f"/api/horarios/{PID}/interruptor", json={"encender": on}, headers={"X-Permiso": t})


def fila(cliente):
    return next(x for x in cliente.get("/api/mandos").get_json()["datos"]["proyectos"]["cerveza"]["claude"] if x["id"] == PID)


def test_nace_apagado_y_pide_huella(app, c, cliente, motores, huella, reloj):
    reloj.dt = utc(5, 31)
    f = fila(cliente)
    assert f["programado"] is False and f["proxima"] is None and f["lanzable"]
    assert programador.pasada(c, app, reloj()) == []
    assert cliente.post(f"/api/horarios/{PID}/interruptor", json={"encender": True}).status_code == 403
    assert fila(cliente)["programado"] is False
    for otro in ("cerveza.barrido", "transcripciones.formato"):  # n8n lleva el suyo; Transcripciones, sin tocar
        assert cliente.post(f"/api/horarios/{otro}/interruptor", json={"encender": True}).status_code == 404


def test_se_lanza_una_vez_a_su_hora(app, c, cliente, motores, huella, reloj):
    reloj.dt = utc(4, 0)
    assert poner(cliente, huella, True).status_code == 200
    assert fila(cliente)["proxima"] == db.iso(utc(5, 30))
    assert programador.pasada(c, app, utc(5, 29)) == []
    assert programador.pasada(c, app, utc(5, 30)) == [PID]
    assert programador.pasada(c, app, utc(5, 31)) == []
    assert [x[:3] for x in motores.llamadas] == [("nube", "identificar-lote-cerveza", {})]
    assert programador.pasada(c, app, utc(5, 30, 11)) == [PID]  # y al día siguiente, otra vez


def test_encender_tarde_no_lanza_la_hora_pasada_y_el_retraso_tiene_tope(app, c, cliente, motores, huella, reloj):
    reloj.dt = utc(5, 45)
    poner(cliente, huella, True)
    assert programador.pasada(c, app, utc(5, 46)) == []
    assert programador.pasada(c, app, utc(6, 31, 11)) == []      # 61 min tarde: se deja pasar
    assert programador.pasada(c, app, utc(5, 50, 12)) == [PID]   # 20 min tarde: se recupera


def test_apagado_deja_de_lanzarse(app, c, cliente, motores, huella, reloj):
    reloj.dt = utc(4, 0)
    poner(cliente, huella, True)
    poner(cliente, huella, False)
    assert programador.pasada(c, app, utc(5, 30)) == [] and motores.llamadas == []


def test_si_no_se_puede_lanzar_lo_dice(app, c, cliente, motores, huella, reloj):
    reloj.dt = utc(4, 0)
    poner(cliente, huella, True)
    app.config["CLAUDE_NUBE"] = None
    assert programador.pasada(c, app, utc(5, 30)) == []
    ev = c.execute("SELECT * FROM eventos WHERE proceso = ?", (PID,)).fetchone()
    assert ev["estado"] == "fallido" and "no está conectada" in ev["resumen"]


def test_si_no_avisa_en_su_tiempo_es_sin_senal(app, c, cliente, motores, huella, reloj):
    reloj.dt = utc(4, 0)
    poner(cliente, huella, True)
    programador.pasada(c, app, utc(5, 30))
    r = app.config["REGISTRO"]
    assert PID not in vigilante.revisar(c, r, utc(6, 59))
    assert PID in vigilante.revisar(c, r, utc(7, 1))
    assert PID not in vigilante.revisar(c, r, utc(7, 2))


def lanzar_lote(cliente, huella):
    return cliente.post(f"/api/rutinas/{LOTE}/empezar", json={"parametros": {}},
                        headers={"X-Permiso": huella("rutina", {"id": LOTE})})


def test_rama_lote_completa_de_principio_a_fin(app, cliente, motores, huella, reloj):
    assert lanzar_lote(cliente, huella).status_code == 202
    responder(app, motores, "completado", 3, reloj=reloj)
    responder(app, motores, "completado", 3, reloj=reloj)
    responder(app, motores, "completado", 3, reloj=reloj)
    responder(app, motores, "sin_pendientes", 0, reloj=reloj)
    responder(app, motores, "completado", 3, reloj=reloj)
    assert [x[1] for x in motores.llamadas] == ["identificar-lote-cerveza", "cerveza.lote", "cerveza.enriquecer",
                                                "cerveza.enriquecer", "cerveza.sync"]
    e = next(r for r in cliente.get("/api/rutinas").get_json()["datos"] if r["id"] == LOTE)["ejecucion"]
    assert e["estado"] == "fin"
    av = [a for a in cliente.get("/api/avisos").get_json()["datos"]["avisos"] if a["tipo"] == "Rutina"]
    assert av[0]["detalle"].startswith("Identificar PDT LISTAR 3")  # sin colección no queda un «: » suelto


def test_dos_rutinas_con_los_mismos_pasos_no_van_a_la_vez(app, cliente, motores, huella, reloj):
    lanzar_lote(cliente, huella)
    otra = "cerveza.publicar-coleccion"
    r = cliente.post(f"/api/rutinas/{otra}/empezar", json={"parametros": {"coleccion": "EDU"}},
                     headers={"X-Permiso": huella("rutina", {"id": otra, "coleccion": "EDU"})})
    assert r.status_code == 409 and "RAMA LOTE completa" in r.get_json()["error"]
    assert len(motores.llamadas) == 1


def test_encender_un_flujo_pasada_su_hora_no_es_sin_senal(app, c):
    """RAMA LOTE (08:00) encendida a las 14:21: no faltó a su hora, estaba apagada. Al día siguiente sí cuenta."""
    from centro.interruptores import guardar_lectura
    r = app.config["REGISTRO"]
    wf = r.get("cerveza.rama-lote").workflow_id
    with app.app_context():
        guardar_lectura([{"workflow_id": wf, "publicado": False}], utc(13, 0))
        guardar_lectura([{"workflow_id": wf, "publicado": True}], utc(13, 21))
        guardar_lectura([{"workflow_id": wf, "publicado": True}], utc(13, 22))
    assert "cerveza.rama-lote" not in vigilante.revisar(c, r, utc(13, 23))
    assert "cerveza.rama-lote" not in vigilante.revisar(c, r, utc(7, 10, 11))
    assert "cerveza.rama-lote" in vigilante.revisar(c, r, utc(7, 30, 11))
