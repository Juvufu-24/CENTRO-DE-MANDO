"""Llave de acceso WebAuthn (C-ARM-ACCESO, § A2, § A19.1, § A20.6), con un autenticador de software."""
from datetime import timedelta

import pytest

from autenticador import Autenticador
from conftest import CLAVE_PRUEBA


def registrar(cliente, aut, nombre="Portátil", permiso=None):
    h = {"X-Permiso": permiso} if permiso else {}
    r = cliente.post("/api/acceso/llaves/registro/opciones", json={}, headers=h)
    if r.status_code != 200:
        return r
    o = r.get_json()
    return cliente.post("/api/acceso/llaves/registro/verificar",
                        json={"reto_id": o["reto_id"], "credencial": aut.crear(o["opciones"]), "nombre": nombre})


def entrar(cliente, aut, **k):
    o = cliente.post("/api/acceso/llave/opciones").get_json()
    return cliente.post("/api/acceso/llave/verificar", json={"reto_id": o["reto_id"], "credencial": aut.firmar(o["opciones"], **k)})


def reconfirmar(cliente, aut, accion, parametros, **k):
    o = cliente.post("/api/acceso/reconfirmar/opciones", json={"accion": accion, "parametros": parametros}).get_json()
    return cliente.post("/api/acceso/reconfirmar/verificar",
                        json={"reto_id": o["reto_id"], "credencial": aut.firmar(o["opciones"], **k)})


@pytest.fixture
def aut():
    return Autenticador()


@pytest.fixture
def con_llave(cliente, aut):
    r = registrar(cliente, aut)
    assert r.status_code == 200, r.get_json()
    return cliente


def test_primera_llave_con_la_contrasena_y_entrar_con_ella(con_llave, app, aut):
    nuevo = app.test_client()
    assert nuevo.get("/api/procesos").status_code == 401
    r = entrar(nuevo, aut)
    assert r.status_code == 200
    assert "HttpOnly" in r.headers["Set-Cookie"] and "SameSite=Strict" in r.headers["Set-Cookie"]
    assert nuevo.get("/api/procesos").status_code == 200
    ll = nuevo.get("/api/acceso/llaves").get_json()["datos"]
    assert ll["sesion_via"] == "llave" and ll["llaves"][0]["nombre"] == "Portátil"


def test_la_llave_nueva_avisa(con_llave):
    avisos = con_llave.get("/api/avisos").get_json()["datos"]["avisos"]
    assert any(a["tipo"] == "Acceso" and "Llave nueva" in a["titulo"] and a["suena"] for a in avisos)


def test_firma_alterada_o_de_otro_dominio_se_rechaza(con_llave, app, aut):
    """Caso de control de C-ARM-ACCESO, punto 2."""
    nuevo = app.test_client()
    assert entrar(nuevo, aut, estropear=True).status_code == 401
    assert entrar(nuevo, aut, origen="https://otro.example").status_code == 401
    assert entrar(nuevo, aut, rp_id="otro.example").status_code == 401
    assert entrar(nuevo, Autenticador()).status_code == 401  # una llave que no está registrada
    assert nuevo.get("/api/procesos").status_code == 401


def test_el_reto_vale_una_vez(con_llave, app, aut):
    nuevo = app.test_client()
    o = nuevo.post("/api/acceso/llave/opciones").get_json()
    cred = aut.firmar(o["opciones"])
    assert nuevo.post("/api/acceso/llave/verificar", json={"reto_id": o["reto_id"], "credencial": cred}).status_code == 200
    assert nuevo.post("/api/acceso/llave/verificar", json={"reto_id": o["reto_id"], "credencial": cred}).status_code == 400


def test_reconfirmar_emite_un_permiso_atado_a_la_accion(con_llave, aut):
    """§ A19.1 y C-ARM-ACCESO punto 5: el permiso sale de la huella y solo vale para esa acción."""
    r = reconfirmar(con_llave, aut, "flujo.apagar", {"id": "cerveza.fotos-web"})
    assert r.status_code == 200
    permiso = r.get_json()["permiso"]
    from centro import acceso, db
    app = con_llave.application
    c = db.conectar(app.config["CENTRO"].db)
    try:
        ahora = app.config["RELOJ"]()
        assert not acceso.consumir_permiso(c, permiso, "nieto", "todos.apagar", {"ambito": "global"}, ahora)
        assert acceso.consumir_permiso(c, permiso, "nieto", "flujo.apagar", {"id": "cerveza.fotos-web"}, ahora)
        assert not acceso.consumir_permiso(c, permiso, "nieto", "flujo.apagar", {"id": "cerveza.fotos-web"}, ahora)
    finally:
        c.close()


def test_reconfirmar_con_firma_mala_no_da_permiso(con_llave, aut):
    r = reconfirmar(con_llave, aut, "flujo.apagar", {"id": "cerveza.fotos-web"}, estropear=True)
    assert r.status_code == 401 and "permiso" not in r.get_json()


def test_reconfirmar_sin_llaves_lo_dice(cliente):
    r = cliente.post("/api/acceso/reconfirmar/opciones", json={"accion": "flujo.apagar", "parametros": {}})
    assert r.status_code == 409


def test_la_segunda_llave_exige_la_huella_de_la_primera(con_llave, aut):
    """§ A20.6."""
    otra = Autenticador()
    assert registrar(con_llave, otra, "Android").status_code == 403
    permiso = reconfirmar(con_llave, aut, "llave.registrar", {}).get_json()["permiso"]
    assert registrar(con_llave, otra, "Android", permiso=permiso).status_code == 200
    assert len(con_llave.get("/api/acceso/llaves").get_json()["datos"]["llaves"]) == 2


def test_la_primera_llave_solo_con_sesion_de_contrasena(anonimo, aut):
    assert anonimo.post("/api/acceso/llaves/registro/opciones", json={}).status_code == 401


def test_revocar_pide_huella_y_la_revocada_no_entra(con_llave, app, aut):
    """C-ARM-ACCESO punto 6."""
    otra = Autenticador()
    registrar(con_llave, otra, "Android", permiso=reconfirmar(con_llave, aut, "llave.registrar", {}).get_json()["permiso"])
    ll = con_llave.get("/api/acceso/llaves").get_json()["datos"]["llaves"]
    android = next(x["id"] for x in ll if x["nombre"] == "Android")
    assert con_llave.post(f"/api/acceso/llaves/{android}/revocar").status_code == 403
    permiso = reconfirmar(con_llave, aut, "llave.revocar", {"id": android}).get_json()["permiso"]
    assert con_llave.post(f"/api/acceso/llaves/{android}/revocar", headers={"X-Permiso": permiso}).status_code == 200
    assert entrar(app.test_client(), otra).status_code == 401
    assert entrar(app.test_client(), aut).status_code == 200


def test_sin_verificacion_de_usuario_no_vale(cliente):
    """Se exige la huella (UV), no solo tocar la llave."""
    r = registrar(cliente, Autenticador(uv=False))
    assert r.status_code == 400
    assert cliente.get("/api/acceso/llaves").get_json()["datos"]["llaves"] == []


def test_el_reto_caduca(con_llave, app, aut, reloj):
    nuevo = app.test_client()
    o = nuevo.post("/api/acceso/llave/opciones").get_json()
    reloj.dt += timedelta(minutes=3, seconds=1)
    r = nuevo.post("/api/acceso/llave/verificar", json={"reto_id": o["reto_id"], "credencial": aut.firmar(o["opciones"])})
    assert r.status_code == 400


def test_entrar_con_contrasena_avisa(cliente):
    """§ A20.6: cada entrada con contraseña avisa."""
    avisos = cliente.get("/api/avisos").get_json()["datos"]["avisos"]
    assert any(a["tipo"] == "Acceso" and "contraseña" in a["titulo"] for a in avisos)
