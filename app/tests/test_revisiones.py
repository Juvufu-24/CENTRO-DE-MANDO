"""Revisiones de Nieto (P16, C-1, C-REV): las de ACTUALIZAR, su bloqueo y su cierre."""
import sqlite3
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from centro import db
from conftest import TOKENS_CLARO
from test_lanzar import TOKEN_PUENTE, PuenteFalso, _lanzar, _verificar  # noqa: F401
from test_lanzar import huella, puente  # noqa: F401  (fixtures)

MAD = ZoneInfo("Europe/Madrid")


def mad(*a):
    return datetime(*a, tzinfo=MAD).astimezone(timezone.utc)


def _ev(cliente, estado, n, lid=None, resumen=None, proceso="moneys.actualizar"):
    ev = {"proceso": proceso, "proyecto": "moneys", "estado": estado, "id_evento": f"puente:{n}:final",
          "ocurrido_en": db.iso(mad(2026, 12, 10, 10, n)), "lanzamiento_id": lid, "resumen": resumen}
    return cliente.post("/api/eventos", json=ev, headers={"Authorization": f"Bearer {TOKENS_CLARO['n8n']}"})


def _actualizar(cliente, huella, mes=12, anio=2026):  # noqa: F811
    params = {"mes": mes, "anio": anio}
    return _lanzar(cliente, "moneys.actualizar", params, permiso=huella({"id": "moneys.actualizar", **params}))


def _revisiones(cliente):
    cliente.get("/api/avisos?ver=sin")  # procesa los eventos nuevos
    return cliente.get("/api/revisiones").get_json()["revisiones"]


def test_actualizar_abre_dos_revisiones_que_bloquean_otro_actualizar_y_el_csv(cliente, puente, huella, reloj):  # noqa: F811
    reloj.dt = mad(2026, 12, 10, 10, 0)
    r = _actualizar(cliente, huella)
    assert r.status_code == 202 and puente.recibido[0]["accion"] == "moneys.actualiza"
    lid = r.get_json()["lanzamiento_id"]
    _ev(cliente, "completado", 5, lid)
    _ev(cliente, "completado", 5, lid)  # reenvío: no abre otra
    rv = _revisiones(cliente)
    titulos = ["Revisión fase III · diciembre 2026", "Revisión fase II · diciembre 2026"]
    assert [x["titulo"] for x in rv] == titulos and {x["estado"] for x in rv} == {"abierta"}
    assert all(x["mirar"] for x in rv)
    avisos = cliente.get("/api/avisos?ver=sin").get_json()["datos"]["avisos"]
    assert sorted(a["titulo"] for a in avisos if a["tipo"] == "Revisión") == sorted(titulos)
    # Bloquea otro ACTUALIZAR y el CSV (Q-M13)
    r = _actualizar(cliente, huella, mes=1, anio=2027)
    assert r.status_code == 409 and all(t in r.get_json()["error"] for t in titulos)
    filas = {p["id"]: p for p in cliente.get("/api/procesos").get_json()["datos"]["procesos"]}
    assert filas["moneys.actualizar"]["estado"] == "confirmado"  # lo que hay que mirar es cada fase
    for fase, x in (("moneys.fase3", rv[0]), ("moneys.fase2", rv[1])):  # la fila lleva a la revisión, no a «Reintentar»
        assert filas[fase]["estado"] == "revision" and filas[fase]["revision"] == x["id"]
    cliente.post(f"/api/revisiones/{rv[0]['id']}/cerrar", json={"resultado": "buena"})
    filas = {p["id"]: p for p in cliente.get("/api/procesos").get_json()["datos"]["procesos"]}
    assert filas["moneys.fase3"]["revision"] is None and filas["moneys.fase2"]["revision"] == rv[1]["id"]
    assert _actualizar(cliente, huella, mes=1, anio=2027).status_code == 409  # con una basta para bloquear


def test_cerrarla_desbloquea_y_queda_en_el_registro(cliente, puente, huella, reloj):  # noqa: F811
    reloj.dt = mad(2026, 12, 10, 10, 0)
    lid = _actualizar(cliente, huella).get_json()["lanzamiento_id"]
    _ev(cliente, "parcial", 5, lid)
    rid = _revisiones(cliente)[0]["id"]
    assert cliente.post(f"/api/revisiones/{rid}/cerrar", json={"resultado": "rechazada"}).status_code == 400
    assert cliente.post(f"/api/revisiones/{rid}/cerrar", json={"resultado": "buena"}).get_json() == {"ok": True, "estado": "buena"}
    assert cliente.post(f"/api/revisiones/{rid}/cerrar", json={"resultado": "buena"}).status_code == 409
    a = cliente.get("/api/avisos?ver=todos").get_json()["datos"]["avisos"]
    assert sorted(x["resuelto_como"] or "" for x in a if x["tipo"] == "Revisión") == ["", "dada por buena"]
    assert cliente.post(f"/api/revisiones/{_revisiones(cliente)[1]['id']}/cerrar", json={"resultado": "buena"}).status_code == 200
    filas = {p["id"]: p for p in cliente.get("/api/procesos").get_json()["datos"]["procesos"]}
    assert filas["moneys.actualizar"]["estado"] == "confirmado"  # a medias, pero ya mirado
    assert _actualizar(cliente, huella, mes=1, anio=2027).status_code == 202


def test_un_rechazo_del_lanzador_no_abre_revision_y_dice_por_que(cliente, puente, huella, reloj):  # noqa: F811
    reloj.dt = mad(2026, 12, 10, 10, 0)
    lid = _actualizar(cliente, huella, mes=11).get_json()["lanzamiento_id"]
    assert _ev(cliente, "rechazado", 5, lid, resumen="Rechazado: noviembre 2026 está cerrado").status_code == 201
    assert _revisiones(cliente) == []
    a = cliente.get("/api/avisos?ver=sin").get_json()["datos"]["avisos"]
    assert [(x["tipo"], x["detalle"]) for x in a if x["tipo"] != "Acceso"] == [("Rechazado", "Rechazado: noviembre 2026 está cerrado")]
    assert _actualizar(cliente, huella, mes=12).status_code == 202  # nada bloquea


def test_de_moneys_solo_se_guarda_el_motivo_de_un_rechazo(cliente, config, reloj):
    reloj.dt = mad(2026, 12, 10, 10, 0)
    _ev(cliente, "completado", 1, resumen="12 gastos en Piso Madrid")
    _ev(cliente, "rechazado", 2, resumen="Rechazado: mes cerrado")
    c = db.conectar(config.db)
    try:
        assert [f["resumen"] for f in c.execute("SELECT resumen FROM eventos ORDER BY n")] == [None, "Rechazado: mes cerrado"]
    finally:
        c.close()


def test_relanzar_sustituye_la_abierta(cliente, puente, huella, reloj, config):  # noqa: F811
    """Un ACTUALIZAR de Telegram (sin lanzamiento del Centro) también abre las suyas y sustituye las anteriores."""
    reloj.dt = mad(2026, 12, 10, 10, 0)
    _ev(cliente, "completado", 5)
    _ev(cliente, "fallido", 6)
    rv = _revisiones(cliente)
    assert [(x["titulo"], x["estado"]) for x in rv] == [
        ("Revisión del fallo de la fase III", "abierta"), ("Revisión del fallo de la fase II", "abierta"),
        ("Revisión fase III", "sustituida"), ("Revisión fase II", "sustituida")]
    avisos = [a for a in cliente.get("/api/avisos?ver=todos").get_json()["datos"]["avisos"] if a["tipo"] == "Revisión"]
    assert sorted(str(a["resuelto_como"]) for a in avisos) == ["None", "None", "sustituida", "sustituida"]


def test_la_base_de_antes_se_pone_al_dia_sin_perder_nada(tmp_path):
    """Las bases ya creadas solo admitían una revisión por evento. Arrancar dos veces no cambia nada más."""
    ruta = str(tmp_path / "vieja.db")
    c = db.conectar(ruta)
    c.executescript("""CREATE TABLE revisiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT, proceso TEXT NOT NULL, titulo TEXT NOT NULL,
    mes INTEGER, anio INTEGER, motivo TEXT NOT NULL, evento_n INTEGER UNIQUE, lanzamiento_id TEXT,
    execution_url TEXT, abierta_en TEXT NOT NULL, estado TEXT NOT NULL, nota TEXT,
    cerrada_en TEXT, cerrada_por TEXT, aviso_id INTEGER
);
CREATE INDEX revisiones_estado ON revisiones (estado, proceso);
INSERT INTO revisiones (id, proceso, titulo, mes, anio, motivo, evento_n, abierta_en, estado, aviso_id)
VALUES (7, 'moneys.actualizar', 'Revisión actualizar · noviembre 2026', 11, 2026, 'ok', 12302, 'x', 'buena', 3);""")
    antes = [tuple(f) for f in c.execute("SELECT * FROM revisiones")]
    c.close()
    db.iniciar(ruta)
    db.iniciar(ruta)
    c = db.conectar(ruta)
    try:
        assert [tuple(f) for f in c.execute("SELECT * FROM revisiones")] == antes
        mete = "INSERT INTO revisiones (proceso, titulo, motivo, evento_n, abierta_en, estado) VALUES (?, 't', 'ok', 9, 'x', 'abierta')"
        c.execute(mete, ("moneys.fase2",))
        c.execute(mete, ("moneys.fase3",))
        with pytest.raises(sqlite3.IntegrityError):
            c.execute(mete, ("moneys.fase3",))
        assert c.execute("SELECT MIN(id) FROM revisiones WHERE evento_n = 9").fetchone()[0] == 8  # no se repite un id
    finally:
        c.close()
