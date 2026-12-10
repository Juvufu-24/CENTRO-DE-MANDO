"""Hito 1: solo lectura. El Centro mira n8n y no cambia nada fuera de sí mismo, ni por la web ni por centro-n8n."""
import pytest

from centro.web import crear_app
from centro_n8n.servicio import crear_app as crear_servicio
from conftest import CLAVE_PRUEBA, _hash
from test_n8n import CLAVE, INTERNO, SQL, n8n, puente, registro  # noqa: F401 (fixtures)


@pytest.fixture
def web_solo(config, reloj, monkeypatch):
    monkeypatch.setenv("CENTRO_SOLO_LECTURA", "1")
    app = crear_app(config, reloj=reloj, tokens={}, clave_hash=_hash())
    c = app.test_client()
    assert c.post("/api/acceso/contrasena", json={"contrasena": CLAVE_PRUEBA}).status_code == 200
    return c


@pytest.mark.parametrize("ruta,cuerpo", [
    ("/api/flujos/cerveza.sql/interruptor", {"encender": True}),
    ("/api/todos/cerveza/interruptor", {"encender": False}),
    ("/api/procesos/cerveza.sql/lanzar", {"parametros": {}}),
    ("/api/rutinas/cerveza.publicar-coleccion/empezar", {"parametros": {"coleccion": "EDU"}}),
    ("/api/enviar", {"entrada": "https://example.com/x"}),
])
def test_la_web_rechaza_lo_que_actua(web_solo, ruta, cuerpo):
    r = web_solo.post(ruta, json=cuerpo)
    assert r.status_code == 403
    assert r.get_json()["error"] == "solo_lectura"


def test_la_web_sigue_dejando_leer_y_entrar(web_solo):
    assert web_solo.get("/api/registro").status_code == 200
    assert 'data-solo="1"' in web_solo.get("/clasica").get_data(as_text=True)
    assert 'data-modo="lectura"' in web_solo.get("/").get_data(as_text=True)
    assert web_solo.post("/api/acceso/salir").status_code in (200, 204)  # salir no es «actuar»


def test_sin_la_variable_no_hay_solo_lectura(cliente):
    r = cliente.post("/api/flujos/cerveza.sql/interruptor", json={"encender": True})
    assert r.status_code != 403 or r.get_json().get("error") != "solo_lectura"


def test_centro_n8n_no_deja_escribir_ni_llama_a_n8n(registro, n8n):
    est, falso = n8n
    llamadas = []

    def t(metodo, ruta, params=None, json=None):
        llamadas.append((metodo, ruta))
        return puente(falso, {"X-N8N-API-KEY": CLAVE})(metodo, ruta, params=params, json=json)

    s = crear_servicio(registro, t, INTERNO, solo_lectura=True).test_client()
    h = {"X-Centro-Interno": INTERNO}
    assert s.get("/flujos", headers=h).status_code == 200
    llamadas.clear()
    for ruta in (f"/flujos/{SQL}/encender", f"/flujos/{SQL}/apagar", "/ejecuciones/1/parar"):
        r = s.post(ruta, headers=h, json={})
        assert r.status_code == 403
    assert llamadas == []  # ni siquiera una lectura previa: la petición no pasa de la puerta


# Hito 3a (§ A25.7): modo «interruptores». Enciende y apaga; no lanza, no corre rutinas, no envía.

@pytest.fixture
def web_interruptores(config, reloj, monkeypatch):
    monkeypatch.setenv("CENTRO_MODO", "interruptores")
    app = crear_app(config, reloj=reloj, tokens={}, clave_hash=_hash())
    c = app.test_client()
    assert c.post("/api/acceso/contrasena", json={"contrasena": CLAVE_PRUEBA}).status_code == 200
    return c


@pytest.mark.parametrize("ruta,cuerpo", [
    ("/api/procesos/cerveza.sql/lanzar", {"parametros": {}}),
    ("/api/rutinas/cerveza.publicar-coleccion/empezar", {"parametros": {"coleccion": "EDU"}}),
    ("/api/enviar", {"entrada": "https://example.com/x"}),
])
def test_modo_interruptores_rechaza_lanzar_y_enviar(web_interruptores, ruta, cuerpo):
    r = web_interruptores.post(ruta, json=cuerpo)
    assert r.status_code == 403
    assert r.get_json()["error"] == "aun_no"


@pytest.mark.parametrize("ruta,cuerpo", [
    ("/api/flujos/cerveza.sql/interruptor", {"encender": True}),
    ("/api/todos/cerveza/interruptor", {"encender": False}),
])
def test_modo_interruptores_deja_pasar_los_interruptores(web_interruptores, ruta, cuerpo):
    r = web_interruptores.post(ruta, json=cuerpo)
    # Llega a su ruta (que pedirá el permiso de reconfirmación), no la para el modo.
    assert (r.get_json() or {}).get("error") not in ("solo_lectura", "aun_no")
    assert 'data-modo="interruptores"' in web_interruptores.get("/").get_data(as_text=True)


def test_modo_no_valido_no_arranca(config, reloj, monkeypatch):
    monkeypatch.setenv("CENTRO_MODO", "todo")
    with pytest.raises(SystemExit):
        crear_app(config, reloj=reloj, tokens={}, clave_hash=_hash())


def test_centro_n8n_en_modo_interruptores(registro, n8n):
    est, falso = n8n
    llamadas = []

    def t(metodo, ruta, params=None, json=None):
        llamadas.append((metodo, ruta))
        return puente(falso, {"X-N8N-API-KEY": CLAVE})(metodo, ruta, params=params, json=json)

    s = crear_servicio(registro, t, INTERNO, modo="interruptores").test_client()
    h = {"X-Centro-Interno": INTERNO}
    llamadas.clear()
    assert s.post("/ejecuciones/1/parar", headers=h, json={}).status_code == 403
    assert llamadas == []
    r = s.post(f"/flujos/{SQL}/apagar", headers=h, json={})
    assert r.status_code == 200
    assert ("POST", f"/api/v1/workflows/{SQL}/deactivate") in llamadas
