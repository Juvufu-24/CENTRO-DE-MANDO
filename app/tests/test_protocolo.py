"""Protocolo de Cerveza (C-CER-PROT): lectura por columnas, seguimiento, avisos y lo que nunca debe pasar."""
from datetime import timedelta
from types import SimpleNamespace

import pytest

from centro import db, protocolo
from centro.sheets import AMBITO, ErrorLectura, LectorGoogle, _letra

ID, REV = "pdt_identificación", "pendiente_revision"


class Hoja:
    """El Sheet, en memoria. `error` simula a Google caído."""

    def __init__(self, n=60):
        self.filas = {f"CP-{i:05d}": "publicado" for i in range(n)}
        self.error, self.lecturas, self.extra = None, 0, []

    def columnas(self, hoja, nombres):
        self.lecturas += 1
        if self.error:
            raise ErrorLectura(self.error)
        pares = list(self.filas.items()) + self.extra
        return [{"fila": i + 2, "CODE ITEM": k, "ITEM": f"pieza {k}", "MARCA": "M", "COLECCIÓN": "EDU", "ESTADO": v,
                 "IMAGEN URL": "https://drive.google.com/x"} for i, (k, v) in enumerate(pares)]


@pytest.fixture
def cfg(config):
    return protocolo.cargar(config.protocolo)


@pytest.fixture
def hoja():
    h = Hoja()
    h.filas.update({"CP-00001": ID, "CP-00002": REV, "CP-00003": "pdt_revisión", "CP-00004": "pdt_regeneración"})
    return h


@pytest.fixture
def pasa(app, config, cfg, hoja, reloj):
    def _(minutos=10):
        reloj.dt += timedelta(minutes=minutos)
        c = db.conectar(config.db)
        try:
            return protocolo.pasada(c, cfg, hoja, reloj.dt)
        finally:
            c.close()
    return _


def ver(cliente):
    r = cliente.get("/api/protocolo")
    assert r.status_code == 200
    return r.get_json()


def test_la_primera_lectura_no_trae_nada_nuevo(cliente, pasa):
    assert ver(cliente)["fuente_estado"] == "sin_dato"
    assert pasa() == []
    j = ver(cliente)
    d = j["datos"]
    assert [x["code_item"] for x in d["codigos"]] == ["CP-00001", "CP-00002", "CP-00003"]  # regeneración no es protocolo
    assert d["nuevos"] == 0 and all(x["desde_antes"] for x in d["codigos"])
    assert (d["piezas"], d["por_revisar"], j["fuente_estado"]) == (60, 3, "fresco")
    assert [x["code_item"] for x in d["codigos"] if x["errata"]] == ["CP-00003"]  # Q-C3: errata de pendiente_revision
    assert d["codigos"][2]["grupo"] == "revision"
    assert not [a for a in cliente.get("/api/avisos?ver=todos").get_json()["datos"]["avisos"] if a["tipo"] == "Protocolo"]


def test_entra_cambia_sale_y_reentra(cliente, pasa, hoja):
    pasa()
    hoja.filas["CP-00010"] = ID
    assert pasa() == ["CP-00010"]
    d = ver(cliente)["datos"]
    assert d["codigos"][0]["code_item"] == "CP-00010" and d["nuevos"] == 1  # lo nuevo, arriba
    hoja.filas["CP-00010"] = REV
    assert pasa() == []  # cambiar de grupo no es entrar otra vez
    hoja.filas["CP-00010"] = "completo"
    pasa()
    s = ver(cliente)["datos"]["salidos"]
    assert [(x["code_item"], x["estado_salida"]) for x in s] == [("CP-00010", "completo")]
    assert [x["estado"] for x in s[0]["historial"]] == [ID, REV, "completo"]
    hoja.filas["CP-00010"] = REV
    assert pasa() == ["CP-00010"]
    x = ver(cliente)["datos"]["codigos"][0]
    assert (x["reentradas"], x["salio_en"], x["dias"]) == (1, None, 0)


def test_un_codigo_borrado_del_sheet_lo_dice(cliente, pasa, hoja):
    pasa()
    del hoja.filas["CP-00002"]
    pasa()
    assert ver(cliente)["datos"]["salidos"][0]["estado_salida"] == "ya no está en el Sheet"


def test_un_aviso_agrupado_que_no_suena(cliente, pasa, hoja):
    pasa()
    hoja.filas.update({"CP-00010": ID, "CP-00011": ID, "CP-00012": REV})
    pasa()
    a = [x for x in cliente.get("/api/avisos?ver=sin").get_json()["datos"]["avisos"] if x["tipo"] == "Protocolo"]
    assert [(x["titulo"], x["suena"], x["grave"]) for x in a] == [("3 códigos nuevos en protocolo", False, False)]


def test_visto_solo_quita_los_que_se_han_visto(cliente, pasa, hoja):
    pasa()
    hoja.filas.update({"CP-00010": ID, "CP-00011": ID})
    pasa()
    assert cliente.post("/api/protocolo/visto", json={"codigos": ["CP-00010"]}).status_code == 200
    assert [x["code_item"] for x in ver(cliente)["datos"]["codigos"] if x["nuevo"]] == ["CP-00011"]
    assert cliente.post("/api/protocolo/visto", json={"codigos": "todos"}).status_code == 400


def test_google_caido_enseña_lo_ultimo_bueno(cliente, pasa, hoja):
    pasa()
    hoja.error = "Google respondió 503"
    pasa()
    j = ver(cliente)
    assert j["fuente_estado"] == "viejo" and len(j["datos"]["codigos"]) == 3 and j["datos"]["error"] == "Google respondió 503"
    salud = lambda: {m["motor"]: m["estado"] for m in cliente.get("/api/salud").get_json()["datos"]["motores"]}  # noqa: E731
    assert salud()["sheet_cerveza"] == "ambar"
    for _ in range(4):
        pasa(1)  # un fallo se reintenta al minuto, no a los diez
    assert salud()["sheet_cerveza"] == "rojo"
    a = lambda: [x["titulo"] for x in cliente.get("/api/avisos?ver=sin").get_json()["datos"]["avisos"] if x["tipo"] == "Salud"]  # noqa: E731
    assert a() == ["Sheet de Cerveza no responde"]
    hoja.error = None
    pasa(1)
    assert salud()["sheet_cerveza"] == "verde" and a() == [] and ver(cliente)["fuente_estado"] == "fresco"


@pytest.mark.parametrize("quedan", [0, 20])
def test_una_lectura_a_medias_no_da_a_todos_por_salidos(cliente, pasa, hoja, quedan):
    pasa()
    hoja.filas = dict(list(hoja.filas.items())[20:20 + quedan])
    pasa()
    d = ver(cliente)["datos"]
    assert len(d["codigos"]) == 3 and d["salidos"] == [] and "no me fío" in d["error"]


def test_una_errata_nueva_no_pasa_en_silencio(cliente, pasa, hoja):
    hoja.filas.update({"CP-00020": "publcado", "CP-00021": ""})
    pasa()
    assert ver(cliente)["datos"]["desconocidos"] == {"publcado": 1, "(vacío)": 1}


def test_un_codigo_repetido_se_ve_dos_veces(cliente, pasa, hoja):
    hoja.extra = [("CP-00001", ID)]
    pasa()
    assert "CP-00001 (repetido 2)" in [x["code_item"] for x in ver(cliente)["datos"]["codigos"]]


def test_lee_cada_diez_minutos_o_cuando_se_pide(cliente, pasa, hoja):
    pasa()
    assert pasa(5) is None and hoja.lecturas == 1
    assert cliente.post("/api/protocolo/leer").status_code == 202
    assert ver(cliente)["datos"]["pedido"] is True
    assert pasa(1) == [] and hoja.lecturas == 2
    assert ver(cliente)["datos"]["pedido"] is False
    assert pasa(1) is None


def test_sin_sesion_no_hay_nada(anonimo):
    assert anonimo.get("/api/protocolo").status_code == 401
    assert anonimo.post("/api/protocolo/leer").status_code == 401


# --- El lector de Google, contra una API falsa

class Google:
    def __init__(self, cab, cols, codigo=200):
        self.cab, self.cols, self.codigo, self.pedido = cab, cols, codigo, []

    def get(self, url, params=None, timeout=None):
        self.pedido.append((url, params))
        if self.codigo != 200:
            return SimpleNamespace(status_code=self.codigo, json=dict)
        if "batchGet" not in url:
            return SimpleNamespace(status_code=200, json=lambda: {"values": [self.cab]})
        rangos = [v for k, v in params if k == "ranges"]
        return SimpleNamespace(status_code=200, json=lambda: {"valueRanges": [
            {"values": [self.cols[r.split("!")[1][0]]]} if r.split("!")[1][0] in self.cols else {} for r in rangos]})


HOJA = {"id": "x", "nombre": "CERVEZAS"}


def test_pide_solo_las_columnas_por_su_nombre():
    g = Google(["OTRA", "ESTADO", "CODE ITEM"], {"B": ["publicado", "", REV], "C": ["CP-1", "CP-2"]})
    filas = LectorGoogle("no-se-lee", sesion=g).columnas(HOJA, ["CODE ITEM", "ESTADO"])
    assert filas == [{"fila": 2, "CODE ITEM": "CP-1", "ESTADO": "publicado"}, {"fila": 3, "CODE ITEM": "CP-2", "ESTADO": ""},
                     {"fila": 4, "CODE ITEM": "", "ESTADO": REV}]  # Google recorta los vacíos del final
    assert [v for k, v in g.pedido[1][1] if k == "ranges"] == ["'CERVEZAS'!C2:C", "'CERVEZAS'!B2:B"]


def test_falta_una_columna_o_falla_google():
    with pytest.raises(ErrorLectura, match="faltan columnas.*ESTADO"):
        LectorGoogle("", sesion=Google(["CODE ITEM"], {})).columnas(HOJA, ["CODE ITEM", "ESTADO"])
    with pytest.raises(ErrorLectura, match="403"):
        LectorGoogle("", sesion=Google([], {}, 403)).columnas(HOJA, ["ESTADO"])


def test_una_clave_rota_no_sale_en_el_error(tmp_path):
    f = tmp_path / "clave.json"
    f.write_text('{"private_key": "SECRETO-123"}', encoding="utf-8")
    with pytest.raises(ErrorLectura) as ex:
        LectorGoogle(str(f)).columnas(HOJA, ["ESTADO"])
    assert "SECRETO" not in str(ex.value) and ex.value.__cause__ is None


def test_solo_se_pide_permiso_de_lectura():
    assert AMBITO.endswith("spreadsheets.readonly")
    assert [_letra(i) for i in (0, 16, 25, 26, 29, 701, 702)] == ["A", "Q", "Z", "AA", "AD", "ZZ", "AAA"]
