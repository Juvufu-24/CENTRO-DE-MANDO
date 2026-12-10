"""Revisiones de Nieto (P16, Q-M13 (a), C-REV): la de ACTUALIZAR, su bloqueo y su cierre."""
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


def test_actualizar_abre_una_revision_que_bloquea_otro_actualizar_y_el_csv(cliente, puente, huella, reloj):  # noqa: F811
    reloj.dt = mad(2026, 12, 10, 10, 0)
    r = _actualizar(cliente, huella)
    assert r.status_code == 202 and puente.recibido[0]["accion"] == "moneys.actualiza"
    lid = r.get_json()["lanzamiento_id"]
    _ev(cliente, "completado", 5, lid)
    _ev(cliente, "completado", 5, lid)  # reenvío: no abre otra
    rv = _revisiones(cliente)
    assert len(rv) == 1 and rv[0]["titulo"] == "Revisión actualizar · diciembre 2026" and rv[0]["estado"] == "abierta"
    avisos = cliente.get("/api/avisos?ver=sin").get_json()["datos"]["avisos"]
    assert [a["titulo"] for a in avisos if a["tipo"] == "Revisión"] == ["Revisión actualizar · diciembre 2026"]
    # Bloquea otro ACTUALIZAR y el CSV (Q-M13)
    r = _actualizar(cliente, huella, mes=1, anio=2027)
    assert r.status_code == 409 and "Revisión actualizar · diciembre 2026" in r.get_json()["error"]
    filas = {p["id"]: p for p in cliente.get("/api/procesos").get_json()["datos"]["procesos"]}
    assert filas["moneys.actualizar"]["estado"] == "revision"
    assert filas["moneys.actualizar"]["revision"] == rv[0]["id"]  # la fila lleva a la revisión, no a «Reintentar»
    cliente.post(f"/api/revisiones/{rv[0]['id']}/cerrar", json={"resultado": "buena"})
    filas = {p["id"]: p for p in cliente.get("/api/procesos").get_json()["datos"]["procesos"]}
    assert filas["moneys.actualizar"]["revision"] is None


def test_cerrarla_desbloquea_y_queda_en_el_registro(cliente, puente, huella, reloj):  # noqa: F811
    reloj.dt = mad(2026, 12, 10, 10, 0)
    lid = _actualizar(cliente, huella).get_json()["lanzamiento_id"]
    _ev(cliente, "parcial", 5, lid)
    rid = _revisiones(cliente)[0]["id"]
    assert cliente.post(f"/api/revisiones/{rid}/cerrar", json={"resultado": "rechazada"}).status_code == 400
    assert cliente.post(f"/api/revisiones/{rid}/cerrar", json={"resultado": "buena"}).get_json() == {"ok": True, "estado": "buena"}
    assert cliente.post(f"/api/revisiones/{rid}/cerrar", json={"resultado": "buena"}).status_code == 409
    a = cliente.get("/api/avisos?ver=todos").get_json()["datos"]["avisos"]
    assert [x["resuelto_como"] for x in a if x["tipo"] == "Revisión"] == ["dada por buena"]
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
    """Un ACTUALIZAR de Telegram (sin lanzamiento del Centro) también abre la suya y sustituye la anterior."""
    reloj.dt = mad(2026, 12, 10, 10, 0)
    _ev(cliente, "completado", 5)
    _ev(cliente, "fallido", 6)
    rv = _revisiones(cliente)
    assert [(x["titulo"], x["estado"]) for x in rv] == [("Revisión del fallo de actualizar", "abierta"),
                                                       ("Revisión actualizar", "sustituida")]
