"""La foto insignia: qué foto enseña cada marca, cuándo se da por cambiada y lo que nunca debe pasar."""
import sqlite3
from contextlib import closing
from datetime import timedelta

import pytest

from centro import acceso, db, insignias, vigilante
from test_lanzar import _verificar, puente  # noqa: F401 (fixture)

ACCION = "cerveza.marca-insignia"


class Coleccion:
    """La web de la colección: sus dos bases y sus fotos."""

    def __init__(self, raiz):
        self.raiz = raiz
        (raiz / "fotos").mkdir()
        with closing(sqlite3.connect(raiz / "coleccion.db")) as c, c:
            c.execute("CREATE TABLE items (codigo TEXT PRIMARY KEY, nombre TEXT, marca TEXT, ruta_foto TEXT)")
            c.executemany("INSERT INTO items VALUES (?,?,?,?)", [
                ("ET-00001", "Alba", "Alba", "ET-00001.jpg"), ("ET-00002", "Alba tostada", " ALBA ", "ET-00002.png"),
                ("CP-00003", "Brisa", "Brisa", "CP-00003.jpg"), ("ET-00004", "Alba sin foto", "Alba", None),
                ("ET-00005", "Alba perdida", "Alba", "ET-00005.jpg"), ("ET-00006", "Alba rara", "Alba", "../secreto.jpg")])
        for n in ("ET-00001.jpg", "ET-00002.png", "CP-00003.jpg"):
            (raiz / "fotos" / n).write_bytes(n.encode())
        (raiz / "secreto.jpg").write_bytes(b"no")
        self.sql("CREATE TABLE articulos (code_item TEXT PRIMARY KEY, marca TEXT)")
        self.sql("CREATE TABLE insignias (marca TEXT PRIMARY KEY, code_item TEXT NOT NULL, fecha TEXT NOT NULL)")
        self.sql("INSERT INTO articulos VALUES ('ET-00001', 'Alba'), ('CP-00003', 'Brisa')")

    def sql(self, q, *v):
        with closing(sqlite3.connect(self.raiz / "biblioteca.db")) as c, c:
            c.execute(q, v)

    def pon(self, marca, cod):
        self.sql("INSERT OR REPLACE INTO insignias VALUES (?,?, 'hoy')", marca, cod)


@pytest.fixture
def web(tmp_path, app):
    raiz = tmp_path / "web"
    raiz.mkdir()
    app.config["INSIGNIAS"].update(biblioteca=str(raiz / "biblioteca.db"), coleccion=str(raiz / "coleccion.db"),
                                   fotos=str(raiz / "fotos"))
    return Coleccion(raiz)


@pytest.fixture
def cambia(cliente, config, reloj):
    """Cambia como la pantalla: pide sin permiso y, si hace falta, confirma justo lo que le han dicho."""
    def _(articulo, foto, **mas):
        cuerpo = {"articulo": articulo, "foto": foto, **mas}
        r = cliente.post("/api/insignias/cambiar", json=cuerpo)
        if r.status_code != 403:
            return r
        j = r.get_json()
        c = db.conectar(config.db)
        permiso = acceso.emitir_permiso(c, "nieto", j["accion"], j["parametros"], reloj())
        c.close()
        return cliente.post("/api/insignias/cambiar", json=cuerpo, headers={"X-Permiso": permiso})
    return _


@pytest.fixture
def pasa(app, config, reloj):
    def _(minutos):
        reloj.dt += timedelta(minutes=minutos)
        c = db.conectar(config.db)
        try:
            vigilante.sin_acuse(c, app.config["REGISTRO"], reloj.dt)
            insignias.pasada(c, app.config["INSIGNIAS"], reloj.dt)
            return [dict(f) for f in c.execute("SELECT * FROM avisos WHERE tipo = 'Marcas'")]
        finally:
            c.close()
    return _


def de(cliente, cod):
    return next(a for a in cliente.get("/api/insignias").get_json()["datos"] if a["articulo"] == cod)


def test_que_foto_enseña_cada_marca(cliente, web):
    assert de(cliente, "ET-00001")["foto"] == "ET-00001"
    web.pon("alba", "ET-00002")
    assert (de(cliente, "ET-00001")["foto"], de(cliente, "CP-00003")["foto"]) == ("ET-00002", "CP-00003")
    web.pon("alba", "ET-00005")  # elegida, pero su archivo no está: la web enseña la del artículo
    a = de(cliente, "ET-00001")
    assert (a["foto"], a["elegida"]) == ("ET-00001", "ET-00005")


def test_no_se_da_por_hecho_hasta_verlo_en_la_web(cliente, anonimo, web, puente, cambia, pasa):  # noqa: F811
    r = cambia("ET-00001", "ET-00002")
    assert r.status_code == 202
    lid = r.get_json()["id"]
    params = {"articulo": "ET-00001", "foto": "ET-00002", "otra_marca": "no"}
    assert puente.recibido == [{"accion": ACCION, "parametros": params, "lanzamiento_id": lid}]
    assert _verificar(anonimo, lid, ACCION, {**params, "foto": "CP-00003"}).status_code != 200  # control: otra orden no vale
    assert _verificar(anonimo, lid, ACCION, params).get_json()["valido"]
    assert de(cliente, "ET-00001")["cambio"]["estado"] == "enviada"
    assert cambia("ET-00001", "ET-00002").status_code == 409  # una en camino por marca
    web.pon("alba", "ET-00002")
    a = de(cliente, "ET-00001")
    assert (a["foto"], a["cambio"]) == ("ET-00002", None)
    assert pasa(60) == []


def test_volver_a_la_del_articulo(cliente, web, puente, cambia):  # noqa: F811
    assert cambia("ET-00001", "").status_code == 409  # ya es la suya
    web.pon("alba", "ET-00002")
    assert cambia("ET-00001", "ET-00001").status_code == 202  # su propio código es «volver»
    assert puente.recibido[0]["parametros"]["foto"] == ""
    web.sql("DELETE FROM insignias")
    assert de(cliente, "ET-00001")["cambio"] is None


@pytest.mark.parametrize("articulo,foto,dice", [
    ("ET-00002", "ET-00001", "no está en la web"), ("ET-00001", "ET-09999", "no está en la web"),
    ("ET-00001", "ET-00004", "no tiene foto"), ("ET-00001", "ET-00005", "no tiene foto"),
    ("ET-00001", "ET-00006", "no tiene foto"), ("ET-00001", "CP-00003", "es de Brisa")])
def test_lo_que_no_se_puede_no_llega_al_puente(web, puente, cambia, articulo, foto, dice):  # noqa: F811
    r = cambia(articulo, foto)
    assert r.status_code == 409 and dice in r.get_json()["error"]
    assert puente.recibido == []


def test_de_otra_marca_no_ni_pidiendolo(web, puente, cambia):  # noqa: F811
    assert cambia("ET-00001", "CP-00003", otra_marca=True).status_code == 409
    assert puente.recibido == []


def test_la_marca_para_buscar_en_la_web_es_la_de_sus_piezas(cliente, web):
    web.sql("UPDATE articulos SET marca = 'ALBA' WHERE code_item = 'ET-00001'")
    assert (de(cliente, "ET-00001")["marca"], de(cliente, "ET-00001")["marca_web"]) == ("ALBA", "Alba")


@pytest.mark.parametrize("cuerpo", [{}, {"articulo": "ET-00001"}, {"articulo": "x", "foto": ""}, {"articulo": "ET-00001", "foto": "x"},
                                    {"articulo": "ET-00001", "foto": 3}])
def test_cuerpo_mal(cliente, web, puente, cuerpo):  # noqa: F811
    assert cliente.post("/api/insignias/cambiar", json=cuerpo).status_code == 400


def test_si_no_llega_avisa_una_vez(cliente, web, puente, cambia, pasa):  # noqa: F811
    cambia("ET-00001", "ET-00002")
    avisos = pasa(2)
    assert len(avisos) == 1 and "Alba" in avisos[0]["titulo"]
    assert de(cliente, "ET-00001")["cambio"]["motivo"].startswith("El puente no lo recogió")
    assert len(pasa(60)) == 1
    assert cambia("ET-00001", "ET-00002").status_code == 202  # se puede repetir


def test_recogido_pero_nunca_visto(anonimo, web, puente, cambia, pasa):  # noqa: F811
    lid = cambia("ET-00001", "ET-00002").get_json()["id"]
    _verificar(anonimo, lid, ACCION, puente.recibido[0]["parametros"])
    assert pasa(9) == []
    (web.raiz / "biblioteca.db").rename(web.raiz / "x")  # ni con la web ilegible se da por hecho
    assert "10 minutos" in pasa(2)[0]["detalle"]


def test_puente_que_rechaza(cliente, web, puente, cambia):  # noqa: F811
    puente.codigo = 400
    assert cambia("ET-00001", "ET-00002").status_code == 502
    assert de(cliente, "ET-00001")["cambio"]["estado"] == "fallida"


def test_las_fotos(cliente, anonimo, web):
    r = cliente.get("/api/insignias/foto/ET-00002")
    assert (r.status_code, r.data, r.mimetype) == (200, b"ET-00002.png", "image/png")
    assert "private" in r.headers["Cache-Control"] and "public" not in r.headers["Cache-Control"]
    for cod in ("ET-00004", "ET-00005", "ET-00006", "ET-09999", "secreto"):  # el 6 apunta fuera de la carpeta
        assert cliente.get("/api/insignias/foto/" + cod).status_code == 404
    assert anonimo.get("/api/insignias/foto/ET-00002").status_code == 401
    assert cliente.get("/api/insignias/pieza/ET-00004").get_json()["datos"]["tiene_foto"] is False
    assert cliente.get("/api/insignias/pieza/ET-09999").status_code == 404


def test_sin_la_tabla_no_hay_ninguna_elegida(cliente, web):
    web.sql("DROP TABLE insignias")  # la web la crea al elegir la primera
    assert (de(cliente, "ET-00001")["foto"], de(cliente, "ET-00001")["elegida"]) == ("ET-00001", "")


def test_sin_la_web_lo_dice_y_no_crea_nada(cliente, web, puente, cambia):  # noqa: F811
    (web.raiz / "biblioteca.db").unlink()
    assert cliente.get("/api/insignias").status_code == 503
    assert cambia("ET-00001", "ET-00002").status_code == 503
    (web.raiz / "coleccion.db").unlink()
    assert cliente.get("/api/insignias/pieza/ET-00001").status_code == 503
    assert not list(web.raiz.glob("*.db")) and puente.recibido == []


def test_el_modo_y_la_sesion_mandan(app, cliente, anonimo, web):
    assert anonimo.get("/api/insignias").status_code == 401
    assert anonimo.post("/api/insignias/cambiar", json={}).status_code == 401
    app.config["MODO"] = "interruptores"
    assert cliente.post("/api/insignias/cambiar", json={"articulo": "ET-00001", "foto": "ET-00002"}).status_code == 403
