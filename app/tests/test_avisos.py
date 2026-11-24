"""Avisos (C-AV-PEST, C-AV-N8N, § A9)."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from centro import avisos, db
from conftest import TOKENS_CLARO

MAD = ZoneInfo("Europe/Madrid")


def mad(*a):
    return datetime(*a, tzinfo=MAD).astimezone(timezone.utc)


def _post(cliente, **k):
    ev = {"proceso": "cerveza.fotos-web", "proyecto": "cerveza", "estado": "fallido", "id_evento": "1:fallido",
          "ocurrido_en": db.iso(mad(2026, 11, 24, 14, 5)), "resumen": "Drive 403"}
    ev.update(k)
    return cliente.post("/api/eventos", json=ev, headers={"Authorization": f"Bearer {TOKENS_CLARO['n8n']}"})


def _avisos(cliente, ver="sin", tipo=None):
    a = cliente.get(f"/api/avisos?ver={ver}").get_json()["datos"]["avisos"]
    return [x for x in a if tipo is None or x["tipo"] == tipo]


def test_un_fallido_crea_un_aviso_y_el_reenvio_no_otro(cliente, reloj):
    reloj.dt = mad(2026, 11, 24, 14, 10)
    _post(cliente)
    _post(cliente)  # mismo id_evento
    a = _avisos(cliente, tipo="Error de n8n")
    assert len(a) == 1 and a[0]["estado"] == "nuevo" and a[0]["grave"] and a[0]["detalle"] == "Drive 403"
    assert a[0]["titulo"] == "Error: 5. FOTOS WEB"


def test_tres_fallos_en_20_min_son_una_fila(cliente, reloj):
    reloj.dt = mad(2026, 11, 24, 14, 40)
    for i, m in enumerate((0, 10, 20)):
        _post(cliente, id_evento=f"{i}:fallido", ocurrido_en=db.iso(mad(2026, 11, 24, 14, m)))
    a = _avisos(cliente, tipo="Error de n8n")
    assert len(a) == 1 and a[0]["n"] == 3 and a[0]["titulo"] == "3 errores de 5. FOTOS WEB"


def test_se_resuelve_solo_con_un_completado_del_mismo_proceso(cliente, reloj):
    """Caso de control de C-AV-PEST: un completado de otro proceso no lo resuelve."""
    reloj.dt = mad(2026, 11, 24, 15, 0)
    _post(cliente)
    _post(cliente, proceso="cerveza.sql", estado="completado", id_evento="9:completado",
          ocurrido_en=db.iso(mad(2026, 11, 24, 14, 30)))
    assert len(_avisos(cliente, tipo="Error de n8n")) == 1
    _post(cliente, estado="completado", id_evento="2:completado", ocurrido_en=db.iso(mad(2026, 11, 24, 14, 40)))
    assert _avisos(cliente, tipo="Error de n8n") == []
    r = _avisos(cliente, "todos", "Error de n8n")[0]
    assert r["estado"] == "resuelto" and r["resuelto_como"] == "resuelto solo a las 14:40"


def test_la_revision_no_se_resuelve_sola(cliente, reloj):
    reloj.dt = mad(2026, 11, 24, 15, 0)
    _post(cliente, estado="parcial", id_evento="3:parcial", resumen="3 a pendiente_revision")
    _post(cliente, estado="completado", id_evento="4:completado", ocurrido_en=db.iso(mad(2026, 11, 24, 14, 50)))
    a = _avisos(cliente, tipo="Revisión")
    assert len(a) == 1 and a[0]["estado"] == "nuevo"


def test_moneys_sin_detalle(cliente, reloj):
    reloj.dt = mad(2026, 11, 24, 15, 0)
    _post(cliente, proceso="moneys.fase1", proyecto="moneys", resumen="Mercadona 34,20")
    a = _avisos(cliente, tipo="Error de n8n")[0]
    assert "Mercadona" not in str(a) and a["proyecto"] == "moneys"


def test_marcar_visto_resolver_y_reabrir_quedan_en_el_registro(cliente, reloj, config):
    reloj.dt = mad(2026, 11, 24, 15, 0)
    _post(cliente)
    a = _avisos(cliente, tipo="Error de n8n")[0]
    assert cliente.post(f"/api/avisos/{a['id']}", json={"estado": "visto"}).status_code == 200
    assert _avisos(cliente, tipo="Error de n8n")[0]["estado"] == "visto"
    cliente.post(f"/api/avisos/{a['id']}", json={"estado": "resuelto"})
    assert _avisos(cliente, tipo="Error de n8n") == []
    cliente.post(f"/api/avisos/{a['id']}", json={"estado": "nuevo"})
    assert _avisos(cliente, tipo="Error de n8n")[0]["estado"] == "nuevo"
    c = db.conectar(config.db)
    try:
        acc = [f["accion"] for f in c.execute("SELECT accion FROM acciones")]
    finally:
        c.close()
    assert acc == ["aviso.resuelto_a_mano", "aviso.reabierto"]


def test_contador_de_nuevos_por_proyecto(cliente, reloj):
    reloj.dt = mad(2026, 11, 24, 15, 0)
    _post(cliente)
    d = cliente.get("/api/avisos").get_json()["datos"]
    assert d["nuevos"]["cerveza"]["nuevos"] == 1 and d["graves_abiertos"]["cerveza"] == 1


def test_reglas_solo_registro_y_silencio_nocturno(cliente, reloj):
    cliente.post("/api/preferencias/avisos", json={"regla": "err", "valor": "registro"})
    reloj.dt = mad(2026, 11, 24, 15, 0)
    _post(cliente)
    assert _avisos(cliente, tipo="Error de n8n") == []  # «Solo registro»: no entra en la pestaña
    cliente.post("/api/preferencias/avisos", json={"regla": "err", "valor": None})
    # De noche solo suena lo grave: una revisión a las 02:00 no suena
    reloj.dt = mad(2026, 11, 25, 2, 0)
    _post(cliente, estado="parcial", id_evento="7:parcial", ocurrido_en=db.iso(mad(2026, 11, 25, 2, 0)))
    rev = _avisos(cliente, tipo="Revisión")[0]
    assert rev["suena"] is False
    assert cliente.post("/api/preferencias/avisos", json={"regla": "err", "valor": "gritar"}).status_code == 400


def test_salud_roja_avisa_y_verde_resuelve(config):
    db.iniciar(config.db)
    c = db.conectar(config.db)
    try:
        t = mad(2026, 11, 24, 10, 0)
        avisos.salud_cambio(c, "coleccion", "Web de la colección", "ambar", "rojo", t)
        avisos.salud_cambio(c, "coleccion", "Web de la colección", "rojo", "rojo", t + timedelta(minutes=1))
        assert c.execute("SELECT COUNT(*) FROM avisos WHERE tipo = 'Salud' AND estado = 'nuevo'").fetchone()[0] == 1
        avisos.salud_cambio(c, "coleccion", "Web de la colección", "rojo", "verde", t + timedelta(minutes=2))
        assert c.execute("SELECT estado FROM avisos WHERE tipo = 'Salud'").fetchone()[0] == "resuelto"
    finally:
        c.close()
