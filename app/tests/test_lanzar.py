"""Lanzar (§ A6.1, § A20.4, § A20.14) contra un puente simulado."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from centro import acceso, db
from conftest import TOKENS_CLARO, sha

TOKEN_PUENTE = "token-del-puente-de-prueba-de-32-bytes-o-mas"


class PuenteFalso:
    """Imita el primer tramo de CM · PUENTE: responde 202 y guarda lo recibido."""

    def __init__(self, codigo=202):
        self.recibido, self.codigo = [], codigo

    def __call__(self, cuerpo):
        self.recibido.append(cuerpo)
        return self.codigo


@pytest.fixture
def puente(app):
    p = PuenteFalso()
    app.config["PUENTE"] = p
    app.config["PUENTE_TOKEN_SHA256"] = sha(TOKEN_PUENTE)
    return p


@pytest.fixture
def huella(config, reloj):
    def emitir(parametros):
        c = db.conectar(config.db)
        try:
            return acceso.emitir_permiso(c, "nieto", "lanzar", parametros, reloj())
        finally:
            c.close()
    return emitir


def _lanzar(cliente, pid, parametros=None, permiso=None, **extra):
    h = {"X-Permiso": permiso} if permiso else {}
    return cliente.post(f"/api/procesos/{pid}/lanzar", json={"parametros": parametros or {}, **extra}, headers=h)


def _verificar(anonimo, lid, accion, parametros, token=TOKEN_PUENTE):
    return anonimo.get(f"/api/lanzamientos/{lid}/verificar",
                       query_string={"accion": accion, "parametros": json.dumps(parametros)},
                       headers={"Authorization": f"Bearer {token}"})


def test_lanzar_pide_huella_y_llega_al_puente(cliente, anonimo, puente, huella):
    assert _lanzar(cliente, "cerveza.fotos-web").status_code == 403
    assert puente.recibido == []
    r = _lanzar(cliente, "cerveza.fotos-web", permiso=huella({"id": "cerveza.fotos-web"}))
    assert r.status_code == 202
    lid = r.get_json()["lanzamiento_id"]
    assert puente.recibido == [{"accion": "cerveza.sync", "parametros": {}, "lanzamiento_id": lid}]
    # El puente pregunta: válido una vez, y nunca más
    assert _verificar(anonimo, lid, "cerveza.sync", {}).get_json() == {"valido": True}
    assert _verificar(anonimo, lid, "cerveza.sync", {}).status_code == 403


def test_caso_de_control_lanzamiento_inventado(anonimo, puente):
    """§ A20.4: con el token correcto y un lanzamiento_id inventado, el puente no ejecuta nada."""
    r = _verificar(anonimo, "inventado", "cerveza.sync", {})
    assert r.status_code == 403 and r.get_json()["valido"] is False


def test_verificar_exige_token_del_puente_y_lo_mismo_que_se_creo(cliente, anonimo, puente, huella):
    params = {"coleccion": "EDU"}
    r = _lanzar(cliente, "cerveza.importador", params, huella({"id": "cerveza.importador", **params}))
    lid = r.get_json()["lanzamiento_id"]
    assert _verificar(anonimo, lid, "cerveza.importar", params, token=TOKENS_CLARO["n8n"]).status_code == 401
    assert _verificar(anonimo, lid, "cerveza.sync", params).status_code == 403  # otra acción
    assert _verificar(anonimo, lid, "cerveza.importar", {"coleccion": "JORGE"}).status_code == 403  # otros parámetros
    assert _verificar(anonimo, lid, "cerveza.importar", params).status_code == 200


def test_las_fases_de_moneys_pasan_por_la_guia_se_lancen_desde_donde_se_lancen(cliente, puente, huella):
    """§ A11.3: la guía comprueba el bloqueo justo antes de lanzar, también desde Mandos."""
    params = {"mes": 12, "anio": 2026}
    r = _lanzar(cliente, "moneys.fase3", params, huella({"id": "moneys.fase3", **params}))
    assert r.status_code == 409 and r.get_json()["bloqueo"]["regla"] == "falta_antes"
    assert puente.recibido == []
    r = _lanzar(cliente, "moneys.fase2", params, huella({"id": "moneys.fase2", **params}))
    assert r.status_code == 202 and puente.recibido[0]["accion"] == "moneys.consolida"


def test_el_lanzamiento_caduca(cliente, anonimo, puente, huella, reloj):
    lid = _lanzar(cliente, "cerveza.sql", permiso=huella({"id": "cerveza.sql"})).get_json()["lanzamiento_id"]
    reloj.dt += timedelta(minutes=2, seconds=1)
    assert _verificar(anonimo, lid, "cerveza.sql", {}).status_code == 403


def test_parametros_cerrados(cliente, puente, huella):
    """§ A20.10: listas y rangos cerrados; nada que no esté declarado."""
    assert _lanzar(cliente, "cerveza.importador", {"coleccion": "OTRA"}).status_code == 400
    assert _lanzar(cliente, "cerveza.importador", {}).status_code == 400
    assert _lanzar(cliente, "cerveza.importador", {"coleccion": "EDU", "extra": 1}).status_code == 400
    from centro.lanzar import validar_parametros
    fase2 = cliente.application.config["REGISTRO"].get("moneys.fase2")
    for malo in ({"mes": 13, "anio": 2026}, {"mes": "11", "anio": 2026}, {"mes": True, "anio": 2026}):
        with pytest.raises(ValueError):
            validar_parametros(fase2, malo)
    ok = _lanzar(cliente, "cerveza.importador", {"coleccion": "EDU"}, huella({"id": "cerveza.importador", "coleccion": "EDU"}))
    assert ok.status_code == 202
    # El permiso es para esos parámetros: el de EDU no lanza JORGE
    t = huella({"id": "cerveza.importador", "coleccion": "EDU"})
    assert _lanzar(cliente, "cerveza.importador", {"coleccion": "JORGE"}, t).status_code == 403


def test_no_se_lanza_lo_que_esta_en_curso(cliente, puente, huella, config, reloj):
    from centro.eventos import guardar
    c = db.conectar(config.db)
    try:
        guardar(c, "n8n", {"id_evento": "1:iniciado", "proceso": "cerveza.sql", "proyecto": "cerveza",
                           "estado": "iniciado", "ocurrido_en": db.iso(reloj() - timedelta(minutes=1))})
    finally:
        c.close()
    r = _lanzar(cliente, "cerveza.sql", permiso=huella({"id": "cerveza.sql"}))
    assert r.status_code == 409 and puente.recibido == []


def test_dos_lanzamientos_seguidos_no(cliente, puente, huella):
    assert _lanzar(cliente, "cerveza.sql", permiso=huella({"id": "cerveza.sql"})).status_code == 202
    assert _lanzar(cliente, "cerveza.sql", permiso=huella({"id": "cerveza.sql"})).status_code == 409
    assert len(puente.recibido) == 1


def test_sin_accion_del_puente_o_puente_que_rechaza(cliente, puente, huella):
    assert _lanzar(cliente, "cerveza.formulario").status_code == 409  # un formulario: sin entrada invocable
    puente.codigo = 500
    r = _lanzar(cliente, "cerveza.marcas", permiso=huella({"id": "cerveza.marcas"}))
    assert r.status_code == 502


def test_sin_acuse_del_puente_en_60_s_es_error(cliente, anonimo, puente, huella, config, reloj):
    """§ A5.5: si el puente no verifica en 60 s, error de lanzamiento; uno verificado no."""
    from centro import registro as reg, vigilante
    from centro.config import RAIZ_REPO
    R = reg.cargar(RAIZ_REPO / "config" / "procesos")
    _lanzar(cliente, "cerveza.sql", permiso=huella({"id": "cerveza.sql"}))
    lid2 = _lanzar(cliente, "cerveza.marcas", permiso=huella({"id": "cerveza.marcas"})).get_json()["lanzamiento_id"]
    _verificar(anonimo, lid2, "cerveza.marcas", {})
    c = db.conectar(config.db)
    try:
        assert vigilante.sin_acuse(c, R, reloj() + timedelta(seconds=59)) == []
        assert vigilante.sin_acuse(c, R, reloj() + timedelta(seconds=61)) == ["cerveza.sql"]
        assert vigilante.sin_acuse(c, R, reloj() + timedelta(seconds=62)) == []  # no se repite
    finally:
        c.close()
    reloj.dt += timedelta(seconds=61)
    filas = {f["id"]: f for f in cliente.get("/api/procesos").get_json()["datos"]["procesos"]}
    assert filas["cerveza.sql"]["estado"] == "error"
    assert filas["cerveza.marcas"]["estado"] != "error"


# ───────── El CSV de Trade Republic (§ A25.4) ─────────
import base64
import hashlib

CSV = "Fecha;Concepto;Importe\n2026-12-01;PRUEBA;-1,00\n".encode()
B64 = base64.b64encode(CSV).decode()
MES = {"ciclo_mes": "2026-12"}  # de qué mes es el CSV: lo dice Nieto


def _csv(nombre="TR Diciembre 2026.csv", contenido=B64):
    return {"archivo": {"nombre": nombre, "contenido": contenido}}


def test_csv_llega_al_puente_fuera_de_parametros_y_no_se_guarda(cliente, anonimo, puente, huella, config, reloj):
    reloj.dt = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    datos = {"nombre": "TR Diciembre 2026.csv", "sha256": hashlib.sha256(B64.encode()).hexdigest(), "tamano": len(CSV)}
    r = _lanzar(cliente, "moneys.fase1", _csv(), **MES)
    assert r.status_code == 403 and r.get_json()["parametros"] == {"id": "moneys.fase1", "archivo": datos, **MES}
    r = _lanzar(cliente, "moneys.fase1", _csv(), permiso=huella({"id": "moneys.fase1", "archivo": datos, **MES}), **MES)
    assert r.status_code == 202
    lid = r.get_json()["lanzamiento_id"]
    assert puente.recibido == [{"accion": "moneys.csv", "parametros": {"archivo": datos}, "lanzamiento_id": lid,
                                "archivo": B64}]
    # El puente verifica con los datos del archivo (no con su contenido)
    assert _verificar(anonimo, lid, "moneys.csv", {"archivo": datos}).get_json() == {"valido": True}
    # Ni el contenido ni un trozo suyo están en la base
    crudo = open(config.db, "rb").read()
    assert B64.encode() not in crudo and b"PRUEBA;-1,00" not in crudo


@pytest.mark.parametrize("archivo, motivo", [
    ({"nombre": "TR.xlsx", "contenido": B64}, "tiene que ser un archivo .csv"),
    ({"nombre": "../TR.csv", "contenido": B64}, "tiene que ser un archivo .csv"),
    ({"nombre": "TR.csv", "contenido": "esto no es base64!"}, "no llega bien codificado"),
    ({"nombre": "TR.csv", "contenido": ""}, "está vacío"),
    ({"nombre": "TR.csv"}, "debe traer nombre y contenido"),
])
def test_csv_mal_se_rechaza_antes_de_nada(cliente, puente, archivo, motivo):
    r = _lanzar(cliente, "moneys.fase1", {"archivo": archivo})
    assert r.status_code == 400 and motivo in r.get_json()["error"] and puente.recibido == []


def test_csv_de_mas_de_2_mb_se_rechaza(cliente, puente):
    grande = base64.b64encode(b"x" * (2 * 1024 * 1024 + 1)).decode()
    r = _lanzar(cliente, "moneys.fase1", _csv(contenido=grande))
    assert r.status_code == 400 and "pasa de" in r.get_json()["error"] and puente.recibido == []


def test_el_limite_de_4_mb_es_solo_para_lanzar(cliente):
    relleno = "x" * (64 * 1024)
    assert cliente.post("/api/procesos/moneys.fase1/lanzar", json={"parametros": {"relleno": relleno}}).status_code == 400
    assert cliente.post("/api/acceso/contrasena", json={"contrasena": relleno}).status_code == 413


def _flujo(config, workflow_id, publicado):
    c = db.conectar(config.db)
    with c:
        c.execute("INSERT OR REPLACE INTO flujos (workflow_id, publicado, borrador_distinto, leido_en) VALUES (?,?,?,?)",
                  (workflow_id, int(publicado), 0, "2026-12-09T22:00:00"))
    c.close()


def test_no_se_lanza_lo_que_esta_apagado_en_n8n(cliente, puente, huella, config):
    # M-43: un flujo publicado no puede llamar a uno sin publicar; el Centro no manda una orden que va a fallar
    _flujo(config, "Rr874Wzu2UA2v67U", False)  # 4. BARRIDO, sin publicar
    r = _lanzar(cliente, "cerveza.barrido", permiso=huella({"id": "cerveza.barrido"}))
    assert r.status_code == 409 and "apagado" in r.get_json()["error"] and puente.recibido == []
    _flujo(config, "Rr874Wzu2UA2v67U", True)
    assert _lanzar(cliente, "cerveza.barrido", permiso=huella({"id": "cerveza.barrido"})).status_code == 202


def test_las_fases_de_moneys_miran_su_lanzador_no_su_flujo(cliente, puente, huella, config, reloj):
    reloj.dt = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    # La fase I está sin publicar a propósito; lo que llama el puente es el Lanzador v2 (n8n.via)
    _flujo(config, "Nr7Chj5RIUqzwBvV", False)
    _flujo(config, "6t8kjfoPJ44p9Fmh", False)
    datos = {"nombre": "TR Diciembre 2026.csv", "sha256": hashlib.sha256(B64.encode()).hexdigest(), "tamano": len(CSV)}
    r = _lanzar(cliente, "moneys.fase1", _csv(), permiso=huella({"id": "moneys.fase1", "archivo": datos, **MES}), **MES)
    assert r.status_code == 409 and "apagado" in r.get_json()["error"]
    _flujo(config, "6t8kjfoPJ44p9Fmh", True)
    assert _lanzar(cliente, "moneys.fase1", _csv(), permiso=huella({"id": "moneys.fase1", "archivo": datos, **MES}), **MES).status_code == 202
