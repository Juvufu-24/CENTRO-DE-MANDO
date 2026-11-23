"""Calculador de estado (C-PROC-LISTA): tabla de casos, precedencia, contadores y «cuándo»."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from centro import db, registro as reg
from centro.config import RAIZ_REPO
from centro.estados import Situacion, calcular, cuando
from centro.eventos import guardar
from conftest import TOKENS_CLARO

MAD = ZoneInfo("Europe/Madrid")
R = reg.cargar(RAIZ_REPO / "config" / "procesos")
SQL = R.get("cerveza.sql")


def mad(*a):
    return datetime(*a, tzinfo=MAD).astimezone(timezone.utc)


def ev(estado, t, **k):
    return {"estado": estado, "ocurrido_en": db.iso(t), "duracion_segundos": None, **k}


AHORA = mad(2026, 11, 24, 10, 0)


@pytest.mark.parametrize("situacion,esperado", [
    (Situacion(publicado=True), "programado"),
    (Situacion(publicado=False, ultimo=ev("fallido", mad(2026, 11, 24, 4, 5))), "apagado"),
    (Situacion(publicado=True, ultimo=ev("iniciado", mad(2026, 11, 24, 9, 50))), "en_curso"),
    (Situacion(publicado=True, ultimo=ev("fallido", mad(2026, 11, 24, 4, 5))), "error"),
    (Situacion(publicado=True, ultimo=ev("parcial", mad(2026, 11, 24, 4, 5))), "revision"),
    (Situacion(publicado=True, ultimo=ev("completado", mad(2026, 11, 24, 4, 5))), "confirmado"),
    (Situacion(publicado=True, ultimo=ev("sin_pendientes", mad(2026, 11, 24, 4, 5))), "confirmado"),
    (Situacion(publicado=True, ultimo=ev("completado", mad(2026, 11, 23, 4, 5))), "programado"),  # > 24 h
    (Situacion(publicado=True, sin_senal=ev("sin_senal", mad(2026, 11, 24, 4, 21))), "sin_senal"),
    # Precedencia
    (Situacion(publicado=False, sin_senal=ev("sin_senal", mad(2026, 11, 24, 4, 21))), "apagado"),
    (Situacion(publicado=True, ultimo=ev("iniciado", mad(2026, 11, 24, 4, 0)),
               sin_senal=ev("sin_senal", mad(2026, 11, 24, 4, 31))), "sin_senal"),
    (Situacion(publicado=True, ultimo=ev("fallido", mad(2026, 11, 24, 4, 5)),
               ejecucion_en_curso={"empezo_en": db.iso(mad(2026, 11, 24, 9, 55))}), "en_curso"),
    # Una señal posterior al «Sin señal» lo resuelve
    (Situacion(publicado=True, ultimo=ev("completado", mad(2026, 11, 24, 4, 30)),
               sin_senal=ev("sin_senal", mad(2026, 11, 24, 4, 21))), "confirmado"),
    # Sin leer n8n todavía: no se inventa «Apagado»
    (Situacion(publicado=None), "programado"),
])
def test_tabla_de_estados(situacion, esperado):
    assert calcular(SQL, situacion, AHORA) == esperado


def test_cuando_en_hora_de_madrid():
    assert cuando(SQL, "programado", Situacion(), mad(2026, 11, 24, 6, 0)) == "en 9 h (15:00)"
    assert cuando(SQL, "programado", Situacion(), mad(2026, 11, 24, 3, 30)) == "en 30 min (04:00)"
    s = Situacion(ultimo=ev("iniciado", mad(2026, 11, 24, 4, 0)))
    assert cuando(SQL, "en_curso", s, mad(2026, 11, 24, 4, 12)) == "desde 04:00 (lleva 12 min)"
    s = Situacion(ultimo=ev("completado", mad(2026, 11, 24, 4, 4), duracion_segundos=240))
    assert cuando(SQL, "confirmado", s, mad(2026, 11, 24, 9, 0)) == "hoy 04:04 · 4 min"
    assert cuando(R.get("cerveza.formulario"), "programado", Situacion(), AHORA) == "sin hora (espera su disparo)"


def test_cuando_con_cambio_de_hora():
    """El 25/10/2026 a las 00:30 la próxima de SQL es a las 04:00 de Madrid (CET): 03:00 UTC."""
    t = mad(2026, 10, 25, 0, 30)
    assert cuando(SQL, "programado", Situacion(), t) == "en 4 h (04:00)"  # 4 h 30 reales: la hora de más
    t = mad(2027, 3, 28, 0, 30)
    assert cuando(SQL, "programado", Situacion(), t) == "en 2 h (04:00)"  # con la hora de menos


def _post(cliente, cuerpo):
    return cliente.post("/api/eventos", json=cuerpo, headers={"Authorization": f"Bearer {TOKENS_CLARO['n8n']}"})


def test_api_procesos_contadores_y_moneys_sin_detalle(cliente, config, reloj):
    reloj.dt = mad(2026, 11, 24, 10, 0)
    _post(cliente, {"proceso": "moneys.fase2", "proyecto": "moneys", "estado": "fallido", "id_evento": "5:fallido",
                    "ocurrido_en": db.iso(mad(2026, 11, 24, 9, 0)), "resumen": "Mercadona 34,20", "procesados": 3})
    # Caso (b): fallido y luego completado pasa de Error a Confirmado solo
    _post(cliente, {"proceso": "cerveza.sql", "proyecto": "cerveza", "estado": "fallido", "id_evento": "6:fallido",
                    "ocurrido_en": db.iso(mad(2026, 11, 24, 4, 3)), "resumen": "Sheet 429"})
    r = cliente.get("/api/procesos").get_json()
    filas = {f["id"]: f for f in r["datos"]["procesos"]}
    assert filas["cerveza.sql"]["estado"] == "error"
    _post(cliente, {"proceso": "cerveza.sql", "proyecto": "cerveza", "estado": "completado", "id_evento": "7:completado",
                    "ocurrido_en": db.iso(mad(2026, 11, 24, 4, 9)), "procesados": 12})
    r = cliente.get("/api/procesos").get_json()
    filas = {f["id"]: f for f in r["datos"]["procesos"]}
    assert filas["cerveza.sql"]["estado"] == "confirmado"
    assert filas["cerveza.sql"]["ultimo"]["procesados"] == 12
    # MONEYS: la respuesta no contiene resumen ni procesados (C-PROC-LISTA)
    m = filas["moneys.fase2"]
    assert m["estado"] == "error" and "resumen" not in m["ultimo"] and "procesados" not in m["ultimo"]
    assert "Mercadona" not in str(r)
    # La suma de contadores es Todos
    cont = r["datos"]["contadores"]
    assert sum(v for k, v in cont.items() if k != "todos") == cont["todos"] == len(R)
    # Sin lectura de n8n: el contrato de § A19.2 lo dice
    assert r["fuente_estado"] == "sin_respuesta"
    # Orden: lo grave primero
    estados = [f["estado"] for f in r["datos"]["procesos"]]
    assert estados.index("error") < estados.index("programado")


def test_fuente_vieja_tras_3_minutos(cliente, config, reloj):
    c = db.conectar(config.db)
    try:
        c.execute("INSERT INTO flujos VALUES ('Q0eDeja1cyYI1TJO', 1, 0, ?)", (db.iso(reloj()),))
    finally:
        c.close()
    assert cliente.get("/api/procesos").get_json()["fuente_estado"] == "fresco"
    reloj.dt += timedelta(minutes=3, seconds=1)
    assert cliente.get("/api/procesos").get_json()["fuente_estado"] == "viejo"
