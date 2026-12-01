from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from centro import db, registro as reg, tareas, vigilante
from centro.config import RAIZ_REPO
from centro.eventos import guardar

MAD = ZoneInfo("Europe/Madrid")
SQL_WF = "Q0eDeja1cyYI1TJO"


def mad(*a):
    return datetime(*a, tzinfo=MAD).astimezone(timezone.utc)


@pytest.fixture
def registro():
    return reg.cargar(RAIZ_REPO / "config" / "procesos")


@pytest.fixture
def c(config):
    db.iniciar(config.db)
    con = db.conectar(config.db)
    yield con
    con.close()


def _publicar(c, wf, si=True):
    c.execute("INSERT OR REPLACE INTO flujos (workflow_id, publicado, leido_en) VALUES (?,?,?)",
              (wf, int(si), db.iso(mad(2026, 11, 24, 4, 0))))


def _sin_senal(c, proceso):
    return c.execute("SELECT * FROM eventos WHERE proceso = ? AND estado = 'sin_senal'", (proceso,)).fetchall()


def test_caso_de_control_sql_publicado_sin_senal(c, registro):
    """§ A5: con 6. SQL publicado, a las 04:20 sin evento ni ejecución, sale «Sin señal»."""
    _publicar(c, SQL_WF)
    nuevos = vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 21))
    assert "cerveza.sql" in nuevos
    f = _sin_senal(c, "cerveza.sql")
    assert len(f) == 1 and "04:00" in f[0]["resumen"] and f[0]["emisor"] == "centro"


def test_dentro_del_margen_no_suena(c, registro):
    _publicar(c, SQL_WF)
    assert "cerveza.sql" not in vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 19))


def test_caso_de_control_despublicado_es_apagado(c, registro):
    """§ A5.4: con el flujo despublicado no es «Sin señal»; si saliera, el punto 4 estaría mal."""
    _publicar(c, SQL_WF, si=False)
    assert "cerveza.sql" not in vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 21))
    assert _sin_senal(c, "cerveza.sql") == []


def test_una_ejecucion_o_un_evento_cuentan_como_senal(c, registro, config):
    _publicar(c, SQL_WF)
    c.execute("INSERT INTO ejecuciones VALUES ('e1', ?, 'success', ?, ?, ?)",
              (SQL_WF, db.iso(mad(2026, 11, 24, 4, 0, 2)), db.iso(mad(2026, 11, 24, 4, 3)), db.iso(mad(2026, 11, 24, 4, 5))))
    assert "cerveza.sql" not in vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 21))
    # Fotos web (03:00), con evento de 10. en vez de ejecución leída
    _publicar(c, "L0ngfO6gTBYdwLZU")
    guardar(c, "n8n", {"id_evento": "9:completado", "proceso": "cerveza.fotos-web", "proyecto": "cerveza",
                       "estado": "completado", "ocurrido_en": db.iso(mad(2026, 11, 24, 3, 4))})
    assert "cerveza.fotos-web" not in vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 21))


def test_la_pasada_repetida_no_duplica(c, registro):
    _publicar(c, SQL_WF)
    vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 21))
    assert "cerveza.sql" not in vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 22))
    assert len(_sin_senal(c, "cerveza.sql")) == 1


def test_en_curso_mas_alla_del_tiempo_maximo(c, registro):
    """§ A5.3: «empezó a las 03:00 y no ha terminado» (FOTOS WEB, 30 min)."""
    _publicar(c, "L0ngfO6gTBYdwLZU")
    guardar(c, "n8n", {"id_evento": "7:iniciado", "proceso": "cerveza.fotos-web", "proyecto": "cerveza",
                       "estado": "iniciado", "ocurrido_en": db.iso(mad(2026, 11, 24, 3, 0))})
    assert "cerveza.fotos-web" not in vigilante.revisar(c, registro, mad(2026, 11, 24, 3, 29))
    assert "cerveza.fotos-web" in vigilante.revisar(c, registro, mad(2026, 11, 24, 3, 31))
    f = _sin_senal(c, "cerveza.fotos-web")
    assert len(f) == 1 and "Empezó a las 03:00" in f[0]["resumen"]


def test_ejecucion_colgada_en_n8n(c, registro):
    _publicar(c, SQL_WF)
    c.execute("INSERT INTO ejecuciones VALUES ('e2', ?, 'running', ?, NULL, ?)",
              (SQL_WF, db.iso(mad(2026, 11, 24, 4, 0)), db.iso(mad(2026, 11, 24, 4, 1))))
    assert "cerveza.sql" in vigilante.revisar(c, registro, mad(2026, 11, 24, 4, 31))


def test_una_ejecucion_de_antes_del_centro_no_suena(c, registro):
    """§ A23.4: lo anterior al 01/11/2026 no es del Centro (caso real del 02/12: una espera del 06/09)."""
    _publicar(c, SQL_WF)
    c.execute("INSERT INTO ejecuciones VALUES ('e3', ?, 'waiting', ?, NULL, ?)",
              (SQL_WF, db.iso(mad(2026, 9, 6, 19, 25)), db.iso(mad(2026, 9, 6, 19, 26))))
    vigilante.revisar(c, registro, mad(2026, 12, 2, 1, 0))
    colgadas = lambda: [f for f in _sin_senal(c, "cerveza.sql") if "Empezó a las" in f["resumen"]]
    assert colgadas() == []  # (su horario puede dar otra «Sin señal»; esta no)
    c.execute("INSERT INTO ejecuciones VALUES ('e4', ?, 'waiting', ?, NULL, ?)",
              (SQL_WF, db.iso(mad(2026, 11, 1, 0, 30)), db.iso(mad(2026, 11, 1, 0, 31))))
    vigilante.revisar(c, registro, mad(2026, 12, 2, 1, 0))
    assert len(colgadas()) == 1 and "Empezó a las 00:30" in colgadas()[0]["resumen"]


def test_los_receptores_y_formularios_sin_horario_no_suenan(c, registro):
    nuevos = vigilante.revisar(c, registro, mad(2026, 11, 24, 23, 0))
    assert not set(nuevos) & {"cerveza.control", "moneys.errores", "cerveza.formulario", "transcripciones.cola"}


# --- latido y /salud (§ A19.6, § A20.9) ---

def test_latido_y_salud(config, registro, reloj, cliente):
    assert cliente.get("/salud").status_code == 503
    tareas.ciclo(config, registro, reloj())
    assert cliente.get("/salud").status_code == 200
    reloj.dt = reloj.dt + timedelta(minutes=2, seconds=59)
    assert cliente.get("/salud").status_code == 200
    reloj.dt = reloj.dt + timedelta(seconds=2)
    r = cliente.get("/salud")
    assert r.status_code == 503 and r.get_json() == {"ok": False}  # sin detalles


def test_n8n_caido_no_para_el_ciclo(config, registro, reloj):
    class Caido:
        def sincronizar(self, *a):
            raise ConnectionError("sin respuesta")
    r = tareas.ciclo(config, registro, reloj(), Caido())
    assert r["n8n_leido"] is False
    c = db.conectar(config.db)
    try:
        assert db.ultimo_latido(c, "centro-tareas") == reloj()
    finally:
        c.close()
