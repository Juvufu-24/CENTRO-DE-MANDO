"""Acceso (§ A2, § A19.1, § A20.6): contraseña, sesión, frenos y permisos de un solo uso."""
from datetime import timedelta

from centro import acceso, db
from conftest import CLAVE_PRUEBA


def _entrar(c, clave=CLAVE_PRUEBA, ip="203.0.113.7"):
    return c.post("/api/acceso/contrasena", json={"contrasena": clave}, environ_base={"REMOTE_ADDR": ip})


def test_las_rutas_de_lectura_piden_sesion(anonimo):
    assert anonimo.get("/api/procesos").status_code == 401
    assert anonimo.get("/api/registro").status_code == 401
    assert anonimo.get("/salud").status_code in (200, 503)  # /salud no pide sesión (§ A20.9)


def test_entrar_y_cookie_estricta(anonimo):
    r = _entrar(anonimo)
    assert r.status_code == 200
    cab = r.headers["Set-Cookie"]
    assert "HttpOnly" in cab and "Secure" in cab and "SameSite=Strict" in cab
    assert "Max-Age=2592000" in cab  # 30 días
    assert anonimo.get("/api/procesos").status_code == 200


def test_contrasena_mala(anonimo):
    assert _entrar(anonimo, "no-es-esta").status_code == 401
    assert anonimo.get("/api/procesos").status_code == 401


def test_la_sesion_caduca_a_los_30_dias_y_se_puede_cerrar(anonimo, reloj):
    _entrar(anonimo)
    reloj.dt += timedelta(days=29, hours=23)
    assert anonimo.get("/api/procesos").status_code == 200
    reloj.dt += timedelta(hours=2)
    assert anonimo.get("/api/procesos").status_code == 401
    _entrar(anonimo)
    anonimo.post("/api/acceso/salir")
    anonimo.set_cookie("centro_sesion", "inventada")
    assert anonimo.get("/api/procesos").status_code == 401


def test_freno_de_10_intentos_por_ip_en_15_minutos(anonimo, reloj):
    for _ in range(10):
        assert _entrar(anonimo, "mala").status_code == 401
    assert _entrar(anonimo).status_code == 429  # ni con la buena
    assert _entrar(anonimo, ip="198.51.100.9").status_code == 200  # otra IP sí
    reloj.dt += timedelta(minutes=15, seconds=1)
    assert _entrar(anonimo).status_code == 200


def test_tope_diario_bloquea_hasta_reactivar(anonimo, reloj, config):
    for i in range(50):
        _entrar(anonimo, "mala", ip=f"198.51.100.{i}")
    r = _entrar(anonimo, ip="192.0.2.1")
    assert r.status_code == 423  # bloqueada hasta reactivarla por SSH
    c = db.conectar(config.db)
    try:
        c.execute("DELETE FROM ajustes_acceso WHERE clave = 'contrasena_bloqueada'")  # lo que hace «reactivar»
    finally:
        c.close()
    assert _entrar(anonimo, ip="192.0.2.1").status_code == 200


def test_hash_de_contrasena():
    h = acceso.hash_clave("una-contraseña-larga-de-prueba")
    assert h.startswith("scrypt$") and "una-contraseña" not in h
    assert acceso.comprobar_clave("una-contraseña-larga-de-prueba", h)
    assert not acceso.comprobar_clave("otra", h)
    assert not acceso.comprobar_clave("x", "basura")


def test_permiso_atado_a_accion_y_parametros_y_de_un_solo_uso(config, app, reloj):
    """§ A19.1: «encender todos los de Cerveza» no sirve para «apagar todos»; un uso, 5 minutos."""
    c = db.conectar(config.db)
    try:
        ahora = reloj()
        t = acceso.emitir_permiso(c, "nieto", "todos.encender", {"proyecto": "cerveza"}, ahora)
        assert not acceso.consumir_permiso(c, t, "nieto", "todos.apagar", {"proyecto": "cerveza"}, ahora)
        assert not acceso.consumir_permiso(c, t, "nieto", "todos.encender", {"proyecto": "moneys"}, ahora)
        assert acceso.consumir_permiso(c, t, "nieto", "todos.encender", {"proyecto": "cerveza"}, ahora)
        assert not acceso.consumir_permiso(c, t, "nieto", "todos.encender", {"proyecto": "cerveza"}, ahora)
        t2 = acceso.emitir_permiso(c, "nieto", "flujo.apagar", {"id": "cerveza.sql"}, ahora)
        assert not acceso.consumir_permiso(c, t2, "nieto", "flujo.apagar", {"id": "cerveza.sql"},
                                           ahora + timedelta(minutes=5, seconds=1))
        assert not acceso.consumir_permiso(c, None, "nieto", "flujo.apagar", {}, ahora)
        # El token no se guarda en claro
        assert c.execute("SELECT COUNT(*) FROM permisos_reauth WHERE hash = ?", (t,)).fetchone()[0] == 0
    finally:
        c.close()


def test_la_pagina_no_lleva_scripts_en_linea(anonimo):
    """§ A20.10: CSP sin unsafe-inline, así que la página no puede llevar <script> ni style en línea."""
    r = anonimo.get("/")
    html = r.get_data(as_text=True)
    assert r.status_code == 200 and "<script src=" in html
    assert "<script>" not in html and "style=" not in html and "onclick" not in html
    js = anonimo.get("/static/app.js").get_data(as_text=True)
    assert "innerHTML" not in js
