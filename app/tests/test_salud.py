"""Salud de los motores (C-ARM-PIE, § A12, § A20.9)."""
from datetime import timedelta

from centro import db, registro as reg, salud, tareas
from centro.config import RAIZ_REPO

R = reg.cargar(RAIZ_REPO / "config" / "procesos")
SONDAS = salud.cargar_config(RAIZ_REPO / "config" / "salud.yaml")


class Sonda:
    def __init__(self):
        self.caidos = set()

    def __call__(self, s):
        return s["nombre"] not in self.caidos


def _motor(cliente, m):
    d = cliente.get("/api/salud").get_json()["datos"]
    return next(x for x in d["motores"] if x["motor"] == m), d


def test_ambar_al_primer_fallo_rojo_al_segundo_y_verde_solo(cliente, config, reloj):
    """Caso de control de C-ARM-PIE: parar la colección da ámbar a 1 min y rojo a 2; volver la deja verde."""
    sonda = Sonda()
    tareas.ciclo(config, R, reloj(), sondas=SONDAS, sonda=sonda)
    assert _motor(cliente, "coleccion")[0]["estado"] == "verde"
    sonda.caidos.add("Web de la colección")
    reloj.dt += timedelta(minutes=1)
    tareas.ciclo(config, R, reloj(), sondas=SONDAS, sonda=sonda)
    assert _motor(cliente, "coleccion")[0]["estado"] == "ambar"
    reloj.dt += timedelta(minutes=1)
    tareas.ciclo(config, R, reloj(), sondas=SONDAS, sonda=sonda)
    m, d = _motor(cliente, "coleccion")
    assert m["estado"] == "rojo" and d["peor"] == "rojo"
    sonda.caidos.clear()
    reloj.dt += timedelta(minutes=1)
    tareas.ciclo(config, R, reloj(), sondas=SONDAS, sonda=sonda)
    m, d = _motor(cliente, "coleccion")
    assert m["estado"] == "verde" and d["peor"] == "verde"


def test_vigilante_muerto_pone_el_pie_en_rojo(cliente, config, reloj):
    tareas.ciclo(config, R, reloj(), sondas=SONDAS, sonda=Sonda())
    reloj.dt += timedelta(minutes=3, seconds=1)
    d = cliente.get("/api/salud").get_json()
    assert d["datos"]["vigilante_vivo"] is False and d["datos"]["aviso_vigilante"] == "el vigilante no responde"
    assert d["datos"]["peor"] == "rojo"


def test_umbral_configurable_por_motor(tmp_path):
    p = tmp_path / "s.yaml"
    p.write_text("fallos_para_rojo: 2\nsondas:\n  x: {nombre: X, tipo: tcp, host: 127.0.0.1, puerto: 1, fallos_para_rojo: 3}\n",
                 encoding="utf-8")
    assert salud.cargar_config(p)["x"]["umbral"] == 3


def test_la_sonda_real_no_guarda_cuerpos(config, reloj):
    """Una sonda a un puerto cerrado de 127.0.0.1 falla sin lanzar excepción y sin datos que guardar."""
    assert salud.sondear({"tipo": "tcp", "host": "127.0.0.1", "puerto": 9}, timeout=0.5) is False
    assert salud.sondear({"tipo": "http", "url": "http://127.0.0.1:9/salud"}, timeout=0.5) is False


def test_salud_pide_sesion(anonimo):
    assert anonimo.get("/api/salud").status_code == 401
