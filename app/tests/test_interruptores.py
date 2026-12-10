"""Interruptores (C-SW-FLUJO, C-SW-TODOS, § A6.3) contra el n8n simulado, con huella simulada."""
import pytest

from centro import acceso, db
from centro.n8n_cliente import ClienteN8n
from centro_n8n.servicio import crear_app as crear_servicio
from simulados.n8n_falso import crear_app as crear_falso, sembrar
from test_n8n import CLAVE, INTERNO, puente

SQL, FOTOS, CONTROL = "Q0eDeja1cyYI1TJO", "L0ngfO6gTBYdwLZU", "RieCcY6Pwvxn4OCk"


@pytest.fixture
def est(app):
    e = sembrar(app.config["REGISTRO"])
    falso = crear_falso(CLAVE, e).test_client()
    servicio = crear_servicio(app.config["REGISTRO"], puente(falso, {"X-N8N-API-KEY": CLAVE}), INTERNO).test_client()
    app.config["N8N"] = ClienteN8n("http://centro-n8n", INTERNO, transporte=puente(servicio, {"X-Centro-Interno": INTERNO}))
    app.config["PAUSA_INTERRUPTORES"] = 0
    return e


@pytest.fixture
def huella(config, reloj):
    """Lo que hará la verificación WebAuthn (pendiente): emitir un permiso para una acción concreta."""
    def emitir(accion, parametros):
        c = db.conectar(config.db)
        try:
            return acceso.emitir_permiso(c, "nieto", accion, parametros, reloj())
        finally:
            c.close()
    return emitir


def _uno(cliente, pid, encender, permiso=None, **extra):
    h = {"X-Permiso": permiso} if permiso else {}
    return cliente.post(f"/api/flujos/{pid}/interruptor", json={"encender": encender, **extra}, headers=h)


def _todos(cliente, ambito, encender, permiso=None):
    h = {"X-Permiso": permiso} if permiso else {}
    return cliente.post(f"/api/todos/{ambito}/interruptor", json={"encender": encender}, headers=h)


def test_sin_sesion_no(anonimo, est):
    assert _uno(anonimo, "cerveza.fotos-web", False).status_code == 401


def test_todo_cambio_pide_huella(cliente, est, huella):
    """Caso de control de § A2: sin reconfirmación no se cambia nada, aunque la sesión esté abierta."""
    r = _uno(cliente, "cerveza.fotos-web", False)
    assert r.status_code == 403 and est.flujos[FOTOS]["active"] is True
    t = huella("flujo.apagar", {"id": "cerveza.fotos-web"})
    r = _uno(cliente, "cerveza.fotos-web", False, t)
    assert r.status_code == 200 and r.get_json()["publicado"] is False and est.flujos[FOTOS]["active"] is False
    # El mismo permiso no vale dos veces, ni para la acción contraria
    assert _uno(cliente, "cerveza.fotos-web", True, t).status_code == 403
    t = huella("flujo.encender", {"id": "cerveza.fotos-web", "aceptar_borrador": False})
    assert _uno(cliente, "cerveza.fotos-web", True, t).status_code == 200
    assert est.flujos[FOTOS]["active"] is True


def test_el_permiso_de_un_flujo_no_sirve_para_otro(cliente, est, huella):
    t = huella("flujo.apagar", {"id": "cerveza.fotos-web"})
    assert _uno(cliente, "cerveza.sql", False, t).status_code == 403
    assert est.flujos[SQL]["active"] is True


def test_candado_sin_interruptor(cliente, est, huella):
    t = huella("flujo.apagar", {"id": "cerveza.control"})
    assert _uno(cliente, "cerveza.control", False, t).status_code == 403
    assert est.flujos[CONTROL]["active"] is True


def test_encender_un_borrador_avisa(cliente, est, huella):
    _uno(cliente, "cerveza.sql", False, huella("flujo.apagar", {"id": "cerveza.sql"}))
    r = _uno(cliente, "cerveza.sql", True, huella("flujo.encender", {"id": "cerveza.sql", "aceptar_borrador": False}))
    assert r.status_code == 409 and "sin publicar" in r.get_json()["detalle"]
    assert est.flujos[SQL]["active"] is False


def test_apagar_todos_deja_receptores_encendidos(cliente, est, huella):
    """Caso de control de § A6.3: tras apagar todo, 0 publicados en el grupo y los receptores en 1."""
    r = _todos(cliente, "global", False, huella("todos.apagar", {"ambito": "global"}))
    d = r.get_json()
    assert r.status_code == 200 and d["ok"] and d["maestro"]["estado"] == "apagado" and d["maestro"]["total"] == 12  # § A24: la fase I ya no entra
    grupo = {p.workflow_id for p in cliente.application.config["REGISTRO"].en_todos()}
    assert all(not est.flujos[wf]["active"] for wf in grupo)
    assert est.flujos[CONTROL]["active"] and est.flujos["x0jrrlNRP4iHbLYh"]["active"]
    # Apagar va al revés del orden de encendido
    orden = [x["id"] for x in d["flujos"]]
    assert orden.index("cerveza.aplicar-foto") > orden.index("cerveza.marcas")


def test_encender_todos_excluye_borradores_y_queda_mixto(cliente, est, huella):
    _todos(cliente, "cerveza", False, huella("todos.apagar", {"ambito": "cerveza"}))
    r = _todos(cliente, "cerveza", True, huella("todos.encender", {"ambito": "cerveza"}))
    d = r.get_json()
    assert d["maestro"]["texto"] == "mixto: 9 de 10"
    assert d["reintentar"] == ["cerveza.sql"]
    assert est.flujos[SQL]["active"] is False  # el borrador no se publicó
    # El permiso de «encender Cerveza» no sirve para «apagar Cerveza»
    t = huella("todos.encender", {"ambito": "cerveza"})
    assert _todos(cliente, "cerveza", False, t).status_code == 403


def test_si_uno_falla_sigue_con_los_demas_sin_deshacer(cliente, est, huella):
    """C-SW-TODOS: un flujo que ya no existe en n8n deja «mixto» y dice cuál falló."""
    del est.flujos[FOTOS]
    r = _todos(cliente, "cerveza", False, huella("todos.apagar", {"ambito": "cerveza"}))
    d = r.get_json()
    assert d["ok"] is False and d["reintentar"] == ["cerveza.fotos-web"]
    assert d["maestro"]["estado"] == "apagado" or d["maestro"]["publicados"] == 0
    otros = [x for x in d["flujos"] if x["id"] != "cerveza.fotos-web"]
    assert all(x["ok"] for x in otros)


def test_el_maestro_es_el_real_aunque_lo_cambien_en_n8n(cliente, est):
    """§ A6.3: si alguien despublica en la interfaz de n8n, el Centro lo ve mixto y no lo corrige."""
    est.flujos[FOTOS]["active"] = False
    d = cliente.get("/api/todos/cerveza").get_json()
    assert d["datos"]["maestro"]["texto"] == "mixto: 9 de 10"
    assert est.flujos[FOTOS]["active"] is False


def test_las_acciones_quedan_anotadas(cliente, est, huella, config):
    _uno(cliente, "cerveza.fotos-web", False, huella("flujo.apagar", {"id": "cerveza.fotos-web"}))
    c = db.conectar(config.db)
    try:
        f = c.execute("SELECT * FROM acciones").fetchall()
    finally:
        c.close()
    assert len(f) == 1 and f[0]["accion"] == "flujo.apagar" and f[0]["usuario"] == "nieto"


def test_flujo_nunca_visto_encendido_no_se_publica_a_ciegas(cliente, est, huella):
    """Hipótesis H0-b: si n8n no dice qué versión estaba publicada, encender exige permiso expreso,
    y el encendido en bloque lo deja fuera con su motivo."""
    est.flujos[FOTOS]["active"], est.flujos[FOTOS]["activeVersionId"] = False, None
    r = _uno(cliente, "cerveza.fotos-web", True, huella("flujo.encender", {"id": "cerveza.fotos-web", "aceptar_borrador": False}))
    assert r.status_code == 409 and r.get_json()["motivo"] == "sin_version"
    d = _todos(cliente, "cerveza", True, huella("todos.encender", {"ambito": "cerveza"})).get_json()
    motivo = next(x["motivo"] for x in d["flujos"] if x["id"] == "cerveza.fotos-web")
    assert "no se sabe qué versión" in motivo and est.flujos[FOTOS]["active"] is False
    r = _uno(cliente, "cerveza.fotos-web", True, huella("flujo.encender", {"id": "cerveza.fotos-web", "aceptar_borrador": True}),
             aceptar_borrador=True)
    assert r.status_code == 200 and est.flujos[FOTOS]["active"] is True


def test_apagar_y_encender_dos_veces_no_rompe_la_lectura(cliente, est, huella, config, reloj):
    """El disparador de `flujos_encendidos` fallaba la segunda vez, y con él toda lectura de n8n (10/12/2026)."""
    from datetime import timedelta
    for _ in range(3):
        for encender in (False, True):
            reloj.dt += timedelta(minutes=1)
            p = huella("flujo.encender", {"id": "cerveza.fotos-web", "aceptar_borrador": False}) if encender \
                else huella("flujo.apagar", {"id": "cerveza.fotos-web"})
            assert _uno(cliente, "cerveza.fotos-web", encender, p).status_code == 200
    c = db.conectar(config.db)
    try:
        assert c.execute("SELECT COUNT(*) FROM flujos_encendidos WHERE workflow_id = ?", (FOTOS,)).fetchone()[0] == 1
        # Una base ya creada con el disparador malo también queda arreglada al arrancar
        c.executescript("DROP TRIGGER flujo_encendido; CREATE TRIGGER flujo_se_enciende AFTER UPDATE OF publicado ON flujos "
                        "BEGIN SELECT 1; END;")
        db.iniciar(config.db)
        assert [f[0] for f in c.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE 'flujo_%'")] == ["flujo_encendido"]
    finally:
        c.close()
