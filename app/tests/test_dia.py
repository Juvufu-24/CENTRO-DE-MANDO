"""El día entero, los últimos siete días y los textos llanos (INTERFAZ_V3.md § 5, A-1 a A-5)."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from centro import db
from centro.dia import limites
from centro.registro import RegistroInvalido, cargar
from conftest import TOKENS_CLARO

MAD = ZoneInfo("Europe/Madrid")
SQL = "Q0eDeja1cyYI1TJO"


def mad(*a):
    return datetime(*a, tzinfo=MAD)


def _ejecucion(config, eid, wf, estado, empezo, acabo=None):
    c = db.conectar(config.db)
    try:
        c.execute("INSERT INTO ejecuciones VALUES (?,?,?,?,?,?)",
                  (eid, wf, estado, db.iso(empezo), db.iso(acabo) if acabo else None, db.iso(empezo)))
    finally:
        c.close()


def _post(cliente, **cuerpo):
    r = cliente.post("/api/eventos", json=cuerpo, headers={"Authorization": f"Bearer {TOKENS_CLARO['n8n']}"})
    assert r.status_code in (200, 201, 202), r.get_json()


def _dia(cliente, fecha=None):
    r = cliente.get("/api/dia" + (f"?fecha={fecha}" if fecha else ""))
    assert r.status_code == 200, r.get_json()
    return r.get_json()["datos"]


def test_una_ejecucion_y_su_evento_cuentan_una_vez(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 10, 0)
    _ejecucion(config, "900", SQL, "success", mad(2026, 11, 24, 4, 0), mad(2026, 11, 24, 4, 3))
    _post(cliente, proceso="cerveza.sql", proyecto="cerveza", estado="parcial", id_evento="900:parcial",
          ocurrido_en=db.iso(mad(2026, 11, 24, 4, 3)), resumen="11 de 12", procesados=11)
    d = _dia(cliente)
    suyas = [x for x in d["hechas"] if x["proceso"] == "cerveza.sql"]
    assert len(suyas) == 1
    s = suyas[0]
    assert s["estado"] == "parcial" and s["procesados"] == 11 and s["resumen"] == "11 de 12" and not s["lanzado"]
    assert db.leer_iso(s["inicio"]) == mad(2026, 11, 24, 4, 0) and db.leer_iso(s["fin"]) == mad(2026, 11, 24, 4, 3)
    assert db.leer_iso(d["ahora"]) == reloj.dt


def test_todas_las_horas_que_quedan_y_lo_apagado_no_sale(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 10, 0)
    horas = lambda: [db.leer_iso(x["en"]) for x in _dia(cliente)["futuras"] if x["proceso"] == "cerveza.sql"]
    assert horas() == [mad(2026, 11, 24, 15, 0), mad(2026, 11, 25, 4, 0)]  # 24 h: las dos, no solo la próxima
    c = db.conectar(config.db)
    c.execute("INSERT INTO flujos VALUES (?, 0, 0, ?)", (SQL, db.iso(reloj.dt)))
    c.close()
    assert horas() == []


def test_el_horario_de_claude_solo_si_lo_lleva_el_centro_y_esta_encendido(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 5, 0)
    ids = lambda: {x["proceso"] for x in _dia(cliente)["futuras"]}
    assert not ids() & {"cerveza.identificar-lote", "transcripciones.formato", "cerveza.protocolo-marcas"}
    c = db.conectar(config.db)
    c.execute("INSERT INTO programados (proceso, encendido, cambiado) VALUES ('cerveza.identificar-lote', 1, ?)", (db.iso(reloj.dt),))
    c.close()
    assert "cerveza.identificar-lote" in ids()


def test_un_fallo_se_da_por_resuelto_cuando_despues_sale_bien(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 16, 0)
    _ejecucion(config, "1", SQL, "error", mad(2026, 11, 24, 4, 0), mad(2026, 11, 24, 4, 1))
    assert [x["resuelta"] for x in _dia(cliente)["hechas"]] == [False]
    _ejecucion(config, "2", SQL, "success", mad(2026, 11, 24, 15, 0), mad(2026, 11, 24, 15, 1))
    assert [(x["estado"], x["resuelta"]) for x in _dia(cliente)["hechas"]] == [("fallo", True), ("ok", False)]


def test_lo_que_se_dispara_solo_no_va_al_dia(cliente, config, app, reloj):
    """El correo corre cada minuto: está en el Registro, no en el dibujo. Lanzado desde el Centro, sí va."""
    reloj.dt = mad(2026, 11, 24, 10, 0)
    wf = app.config["REGISTRO"].get("centro.cm-prueba-sub").workflow_id
    _ejecucion(config, "5", app.config["REGISTRO"].get("cerveza.procesar-correo").workflow_id, "error", mad(2026, 11, 24, 9, 0), mad(2026, 11, 24, 9, 1))
    _ejecucion(config, "6", wf, "success", mad(2026, 11, 24, 9, 0, 2), mad(2026, 11, 24, 9, 1))
    assert _dia(cliente)["hechas"] == []
    c = db.conectar(config.db)
    c.execute("INSERT INTO lanzamientos (id, proceso, accion, parametros, usuario, creado, caduca, estado, motor) "
              "VALUES ('L', 'centro.cm-prueba-sub', 'centro.prueba', '{}', 'nieto', ?, ?, 'terminado', 'n8n')",
              (db.iso(mad(2026, 11, 24, 9, 0)), db.iso(mad(2026, 11, 24, 9, 5))))
    c.close()
    # El puente avisa con SU ejecución (777), no con la 6: es la misma salida
    _post(cliente, proceso="centro.cm-prueba-sub", proyecto="centro", estado="completado", id_evento="777:completado",
          ocurrido_en=db.iso(mad(2026, 11, 24, 9, 1)), lanzamiento_id="L")
    l = _dia(cliente)["hechas"]
    assert len(l) == 1 and l[0]["lanzado"] and l[0]["estado"] == "ok"


def test_de_moneys_ni_resumen_ni_recuento(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 10, 0)
    _post(cliente, proceso="moneys.actualizar", proyecto="moneys", estado="completado", id_evento="8:completado",
          ocurrido_en=db.iso(mad(2026, 11, 24, 9, 0)), resumen="Mercadona 34,20", procesados=3)
    r = cliente.get("/api/dia")
    x = r.get_json()["datos"]["hechas"][0]
    assert x["proceso"] == "moneys.actualizar" and x["resumen"] is None and x["procesados"] is None
    assert "Mercadona" not in r.get_data(as_text=True)


def test_fechas_que_no_valen(cliente, reloj):
    reloj.dt = mad(2026, 11, 24, 10, 0)
    for f in ("2026-10-31", "2026-11-25", "ayer", "2026-13-01"):
        assert cliente.get("/api/dia?fecha=" + f).status_code == 400
    assert _dia(cliente, "2026-11-23")["futuras"] == []


def test_el_dia_del_cambio_de_hora_tiene_25_horas():
    a, b = limites(datetime(2027, 10, 31).date())
    assert (b - a).total_seconds() == 25 * 3600


def test_los_ultimos_siete_dias(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 16, 0)
    _ejecucion(config, "1", SQL, "success", mad(2026, 11, 22, 4, 0), mad(2026, 11, 22, 4, 1))
    _ejecucion(config, "2", SQL, "error", mad(2026, 11, 23, 4, 0), mad(2026, 11, 23, 4, 1))
    _ejecucion(config, "3", SQL, "error", mad(2026, 11, 24, 4, 0), mad(2026, 11, 24, 4, 1))
    _ejecucion(config, "4", SQL, "success", mad(2026, 11, 24, 15, 0), mad(2026, 11, 24, 15, 1))
    l = cliente.get("/api/procesos/cerveza.sql/dias").get_json()["datos"]
    assert [x["estado"] for x in l] == ["nada"] * 4 + ["bien", "fallo", "bien"]
    assert l[-1] == {"fecha": "2026-11-24", "estado": "bien", "veces": 2}
    assert cliente.get("/api/procesos/no.existe/dias").status_code == 404


@pytest.mark.parametrize("ruta", ["/api/dia", "/api/procesos/cerveza.sql/dias"])
def test_piden_sesion(anonimo, ruta):
    assert anonimo.get(ruta).status_code == 401


def test_todos_los_procesos_tienen_su_texto_llano(app, cliente):
    for p in app.config["REGISTRO"]:
        assert p.get("corto") and p.get("para_que"), p.id
        assert "playa" not in (p["corto"] + p["para_que"]).lower()
    m = cliente.get("/api/mandos").get_json()["datos"]["proyectos"]
    sql = next(x for x in m["cerveza"]["flujos"] if x["id"] == "cerveza.sql")
    assert sql["corto"] == "Sincronización web" and sql["ojo_apagar"] and sql["ojo_encender"] is None


def test_un_texto_vacio_no_pasa_el_validador(tmp_path, config):
    from pathlib import Path
    origen = (Path(config.procesos) / "cerveza" / "sql.yaml").read_text(encoding="utf-8")
    (tmp_path / "p" / "cerveza").mkdir(parents=True)
    f = tmp_path / "p" / "cerveza" / "sql.yaml"
    f.write_text(origen, encoding="utf-8")
    assert len(cargar(tmp_path / "p")) == 1
    f.write_text(origen.replace('corto: "Sincronización web"', "corto: 7"), encoding="utf-8")
    with pytest.raises(RegistroInvalido, match="corto"):
        cargar(tmp_path / "p")


def test_ultimo_uso_de_claude(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 10, 0)
    assert cliente.get("/api/salud").get_json()["datos"]["ultimo_claude"] is None
    c = db.conectar(config.db)
    for emisor, i, t in (("rutina-formato", "a", mad(2026, 11, 24, 9, 4)), ("centro", "b", mad(2026, 11, 24, 9, 30))):
        c.execute("INSERT INTO eventos (emisor, id_evento, proceso, proyecto, estado, ocurrido_en, recibido_en) "
                  "VALUES (?,?, 'transcripciones.formato', 'transcripciones', 'completado', ?, ?)", (emisor, i, db.iso(t), db.iso(t)))
    c.close()
    # Lo que apunta el propio Centro (un «sin señal») no es que Claude haya trabajado
    assert db.leer_iso(cliente.get("/api/salud").get_json()["datos"]["ultimo_claude"]) == mad(2026, 11, 24, 9, 4)
