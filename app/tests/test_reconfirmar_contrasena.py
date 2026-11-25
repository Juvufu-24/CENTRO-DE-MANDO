"""Reconfirmar con la contraseña en el ordenador (decisión de Nieto del 25/11/2026), con sus contrapesos
(S-07): mismo freno que la entrada, registro de cada intento y sesión cerrada tras tres fallos."""
from centro import acceso, db
from conftest import CLAVE_PRUEBA
from test_llaves import entrar, reconfirmar, registrar
from autenticador import Autenticador


def _reconf(c, accion="flujo.apagar", parametros=None, clave=CLAVE_PRUEBA, ip="203.0.113.7"):
    return c.post("/api/acceso/reconfirmar/contrasena", environ_base={"REMOTE_ADDR": ip},
                  json={"accion": accion, "parametros": parametros or {"id": "cerveza.fotos-web"}, "contrasena": clave})


def _usar(app, permiso, accion="flujo.apagar", parametros=None):
    c = db.conectar(app.config["CENTRO"].db)
    try:
        return acceso.consumir_permiso(c, permiso, "nieto", accion, parametros or {"id": "cerveza.fotos-web"},
                                       app.config["RELOJ"]())
    finally:
        c.close()


def test_el_ordenador_confirma_con_la_contrasena(cliente, app):
    assert cliente.get("/api/acceso/llaves").get_json()["datos"]["confirma_con"] == "contrasena"
    r = _reconf(cliente)
    assert r.status_code == 200
    p = r.get_json()["permiso"]
    assert not _usar(app, p, "todos.apagar", {"ambito": "global"})  # atado a la acción
    assert _usar(app, p)
    assert not _usar(app, p)  # un solo uso


def test_contrasena_mal_no_da_permiso_y_queda_en_el_registro(cliente, config):
    r = _reconf(cliente, clave="mala")
    assert r.status_code == 401 and "permiso" not in r.get_json() and r.get_json()["quedan"] == 2
    _reconf(cliente)
    c = db.conectar(config.db)
    try:
        filas = c.execute("SELECT resultado FROM acciones WHERE accion = 'reconfirmacion.contrasena' ORDER BY n").fetchall()
    finally:
        c.close()
    assert [f[0] for f in filas] == ['{"ok": false}', '{"ok": true}']


def test_tres_fallos_seguidos_cierran_la_sesion(cliente):
    assert _reconf(cliente, clave="mala").status_code == 401
    _reconf(cliente)  # uno bueno pone el contador a cero
    for _ in range(2):
        assert _reconf(cliente, clave="mala").get_json().get("sesion_cerrada") is None
    r = _reconf(cliente, clave="mala")
    assert r.status_code == 401 and r.get_json()["sesion_cerrada"] is True
    assert cliente.get("/api/procesos").status_code == 401


def test_cuenta_en_el_mismo_freno_que_la_entrada(cliente, app):
    otro = app.test_client()
    for _ in range(9):
        otro.post("/api/acceso/contrasena", json={"contrasena": "mala"}, environ_base={"REMOTE_ADDR": "203.0.113.7"})
    assert _reconf(cliente, clave="mala").status_code == 401  # el 10.º fallo desde esa IP
    assert _reconf(cliente).status_code == 429  # frenada, aun con la buena


def test_un_aparato_con_llave_confirma_con_la_huella(cliente, app):
    aut = Autenticador()
    assert registrar(cliente, aut).status_code == 200
    # En la misma sesión en la que se registró, ya confirma con la huella
    assert cliente.get("/api/acceso/llaves").get_json()["datos"]["confirma_con"] == "llave"
    assert _reconf(cliente).status_code == 409
    movil = app.test_client()
    assert entrar(movil, aut).status_code == 200
    assert movil.get("/api/acceso/llaves").get_json()["datos"]["confirma_con"] == "llave"
    assert _reconf(movil).status_code == 409
    assert reconfirmar(movil, aut, "flujo.apagar", {"id": "cerveza.fotos-web"}).status_code == 200
    # Y el ordenador, con su propia sesión de contraseña, sigue con la contraseña
    pc = app.test_client()
    pc.post("/api/acceso/contrasena", json={"contrasena": CLAVE_PRUEBA})
    assert pc.get("/api/acceso/llaves").get_json()["datos"]["confirma_con"] == "contrasena"
    assert _reconf(pc).status_code == 200


def test_la_contrasena_no_da_de_alta_otra_llave(cliente, app):
    """§ A20.6: con una llave registrada, la nueva exige la huella de una que exista."""
    assert registrar(cliente, Autenticador()).status_code == 200
    pc = app.test_client()
    pc.post("/api/acceso/contrasena", json={"contrasena": CLAVE_PRUEBA})
    assert _reconf(pc, "llave.registrar", {}).status_code == 403
    assert registrar(pc, Autenticador()).status_code == 403


def test_revocar_la_llave_desde_el_ordenador_cierra_sus_sesiones(cliente, app):
    """§ A19.1: si se pierde el móvil, se entra con la contraseña en otro aparato y se revoca."""
    aut = Autenticador()
    registrar(cliente, aut)
    movil = app.test_client()
    entrar(movil, aut)
    pc = app.test_client()
    pc.post("/api/acceso/contrasena", json={"contrasena": CLAVE_PRUEBA})
    lid = pc.get("/api/acceso/llaves").get_json()["datos"]["llaves"][0]["id"]
    permiso = _reconf(pc, "llave.revocar", {"id": lid}).get_json()["permiso"]
    assert pc.post(f"/api/acceso/llaves/{lid}/revocar", headers={"X-Permiso": permiso}).status_code == 200
    assert movil.get("/api/procesos").status_code == 401
    assert app.test_client().post("/api/acceso/llave/opciones").status_code == 404  # ninguna llave activa
