"""Enviar (C-TRA-ENVIO, M-10), Mandos y Registro de la interfaz v2."""
from datetime import timedelta

import pytest

from centro import db
from centro.cron import describir
from centro.enviar import origen


class Cola:
    def __init__(self):
        self.recibido = []

    def __call__(self, cuerpo):
        self.recibido.append(cuerpo)
        o = origen(cuerpo["entrada"])
        if o is None:
            return 200, {"ok": False, "estado": "Rechazada", "motivo": "Entrada no reconocida"}
        return 200, {"ok": True, "estado": "Pendiente", "origen": o}


@pytest.fixture
def cola(app):
    c = Cola()
    app.config["COLA"] = c
    return c


def _env(cliente, entrada, **k):
    return cliente.post("/api/enviar", json={"entrada": entrada, **k})


def test_envia_los_dos_campos_del_formulario_sin_huella(cliente, cola):
    r = _env(cliente, "https://youtu.be/abc123", forzar_whisper=True)
    assert r.status_code == 200 and r.get_json()["origen"] == "YouTube"
    assert cola.recibido == [{"entrada": "https://youtu.be/abc123", "forzar_whisper": True}]


def test_rechazada_por_el_flujo(cliente, cola):
    r = _env(cliente, "esto no es un link")
    assert r.status_code == 422 and r.get_json()["motivo"] == "Entrada no reconocida"


def test_repetido_en_24_h_pregunta(cliente, cola, reloj):
    _env(cliente, "https://x.com/a/status/1")
    r = _env(cliente, "https://x.com/a/status/1")
    assert r.status_code == 409 and r.get_json()["error"] == "repetido"
    assert _env(cliente, "https://x.com/a/status/1", repetir=True).status_code == 200
    reloj.dt += timedelta(hours=25)
    assert _env(cliente, "https://x.com/a/status/1").status_code == 200
    assert len(cola.recibido) == 3


def test_flujo_apagado(cliente, cola, config, reloj):
    c = db.conectar(config.db)
    try:
        c.execute("INSERT INTO flujos VALUES ('862yEdXdOdWJGnui', 0, 0, ?)", (db.iso(reloj()),))
    finally:
        c.close()
    r = _env(cliente, "https://youtu.be/abc")
    assert r.status_code == 409 and r.get_json()["error"] == "apagado" and cola.recibido == []


def test_vacio_o_largo(cliente, cola):
    assert _env(cliente, "  ").status_code == 400
    assert _env(cliente, "https://youtu.be/" + "a" * 3000).status_code == 400


def test_ultimos_envios(cliente, cola):
    _env(cliente, "https://youtu.be/abc")
    assert cliente.get("/api/enviar/ultimos").get_json()["datos"][0]["resultado"] == "aceptado"


def test_origen():
    assert origen("https://www.youtube.com/watch?v=1") == "YouTube"
    assert origen("https://twitter.com/a/status/1") == "X"
    assert origen("C:\\Users\\a\\clase.mp4") == "Archivo local"
    assert origen("https://example.org/charla") == "Otro link"
    assert origen("hola") is None


def test_horario_en_palabras():
    """C-SW-FLUJO: «0 3,14 * * *» se lee «cada día a las 03:00 y 14:00»; lo no reconocido, tal cual."""
    assert describir("0 3,14 * * *") == "cada día a las 03:00 y 14:00"
    assert describir("0 12 * * 5") == "los viernes a las 12:00"
    assert describir("0 */12 * * *") == "cada 12 h"
    assert describir("5 4 1 * *") == "5 4 1 * *"


def test_mandos(cliente, config, reloj):
    c = db.conectar(config.db)
    try:
        c.execute("INSERT INTO flujos VALUES ('L0ngfO6gTBYdwLZU', 0, 0, ?)", (db.iso(reloj()),))
        c.execute("INSERT INTO flujos VALUES ('Q0eDeja1cyYI1TJO', 1, 1, ?)", (db.iso(reloj()),))
    finally:
        c.close()
    d = cliente.get("/api/mandos").get_json()["datos"]
    cer = d["proyectos"]["cerveza"]
    fotos = next(x for x in cer["flujos"] if x["id"] == "cerveza.fotos-web")
    assert fotos["publicado"] is False and fotos["estado"] == "apagado" and fotos["horario"] == "cada día a las 03:00 y 14:00"
    assert fotos["lanzable"] and fotos["pide_huella"]
    sql = next(x for x in cer["flujos"] if x["id"] == "cerveza.sql")
    assert sql["borrador_distinto"] is True
    assert {x["id"] for x in cer["candados"]} == {"cerveza.control"}
    assert "cerveza.nucleo-codigo" in {x["id"] for x in cer["sub"]}
    fase2 = next(x for x in d["proyectos"]["moneys"]["sub"] if x["id"] == "moneys.fase2")
    assert fase2["lanzable"] is True and fase2["pide_huella"]  # suelta, por el Lanzador v2 (§ A28)
    assert d["todos"]["cerveza"]["total"] == 10 and d["todos"]["cerveza"]["publicados"] == 1
    claude = {x["id"] for x in cer["claude"]}
    assert "cerveza.identificar-lote" in claude


def test_actividad_sin_detalle_de_moneys(cliente):
    from conftest import TOKENS_CLARO
    cliente.post("/api/eventos", headers={"Authorization": f"Bearer {TOKENS_CLARO['n8n']}"},
                 json={"proceso": "moneys.fase1", "proyecto": "moneys", "estado": "completado", "id_evento": "1:c",
                       "ocurrido_en": "2026-11-24T03:00:00+00:00", "resumen": "Mercadona", "procesados": 3})
    d = cliente.get("/api/actividad").get_json()["datos"]
    assert d[0]["titulo"] == "1. FASE I Imputs" and "Mercadona" not in str(d)
