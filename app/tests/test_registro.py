import shutil
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest
import yaml

from centro import registro as reg
from centro.config import RAIZ_REPO
from centro.cron import Cron, CronInvalido

PROCESOS = RAIZ_REPO / "config" / "procesos"
MAD = ZoneInfo("Europe/Madrid")


def test_el_registro_real_es_valido():
    r = reg.cargar(PROCESOS)
    assert len(r) == 32  # + ACTUALIZAR de MONEYS (§ A24), CM · PRUEBA (hito 1) y CM · PRUEBA-SUB (destino del puente, hito 3b)
    # Todos los flujos de n8n del inventario, una sola entrada por id (§ A6.3)
    assert len(r.de_n8n()) == 27


def test_todos_son_13_flujos():
    """§ A21 y § A24: 10 de Cerveza, 1 de MONEYS (el Lanzador v2; la fase I ya es sub-flujo) y 1 de Transcripciones."""
    r = reg.cargar(PROCESOS)
    assert len(r.en_todos("cerveza")) == 10
    assert len(r.en_todos("moneys")) == 1
    assert len(r.en_todos("transcripciones")) == 1
    ids = {p.id for p in r.en_todos()}
    assert "cerveza.centro-mando-tg" in ids
    assert not ids & {"cerveza.consultas", "cerveza.formulario", "cerveza.cambiar-foto"}
    # Los receptores tienen candado y no entran
    for pid in ("cerveza.control", "moneys.errores"):
        assert r.get(pid).interruptor == "siempre"
        assert pid not in ids


def test_orden_de_encendido_del_ciclo():
    """§ A6.3: 9D, importador, 1, 4, 5, 6, 8, y luego el resto."""
    orden = [p.id for p in reg.cargar(PROCESOS).en_todos("cerveza")]
    assert orden[:7] == ["cerveza.aplicar-foto", "cerveza.importador", "cerveza.rama-lote", "cerveza.barrido",
                         "cerveza.fotos-web", "cerveza.sql", "cerveza.marcas"]


def test_huella_en_lo_que_escribe_o_gasta():
    """§ A20.7: enriquecer, importar, marcas, 9D, sincronizar y las fases de MONEYS piden huella."""
    r = reg.cargar(PROCESOS)
    for pid in ("cerveza.barrido", "cerveza.importador", "cerveza.marcas", "cerveza.aplicar-foto",
                "cerveza.fotos-web", "moneys.fase1", "moneys.fase2", "moneys.fase3"):
        assert r.get(pid).pide_huella, pid
    for p in r:
        if p["escribe"] or p["gasta"]:
            assert p.pide_huella, p.id


@pytest.fixture
def copia(tmp_path):
    destino = tmp_path / "procesos"
    shutil.copytree(PROCESOS, destino)
    return destino


def _editar(ruta, **cambios):
    d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    for k, v in cambios.items():
        if "__" in k:
            a, b = k.split("__")
            d[a][b] = v
        else:
            d[k] = v
    ruta.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")


def test_validador_rechaza_escribir_sin_huella(copia):
    """Caso de control de § A20.7: quitar la huella a FOTOS WEB hace que el Centro no arranque."""
    _editar(copia / "cerveza" / "fotos-web.yaml", lanzar__reconfirmar=False)
    with pytest.raises(reg.RegistroInvalido) as ex:
        reg.cargar(copia)
    assert "fotos-web.yaml" in str(ex.value) and "A20.7" in str(ex.value)


def test_validador_rechaza_gastar_sin_huella(copia):
    _editar(copia / "cerveza" / "protocolo-marcas.yaml", escribe=[], lanzar__reconfirmar=False)
    with pytest.raises(reg.RegistroInvalido, match="A20.7"):
        reg.cargar(copia)


def test_validador_rechaza_id_repetido(copia):
    _editar(copia / "cerveza" / "sql.yaml", n8n__workflow_id="L0ngfO6gTBYdwLZU")
    with pytest.raises(reg.RegistroInvalido, match="repetido"):
        reg.cargar(copia)


def test_validador_rechaza_candado_en_todos(copia):
    _editar(copia / "cerveza" / "control.yaml", n8n__en_todos=True)
    with pytest.raises(reg.RegistroInvalido, match="todos"):
        reg.cargar(copia)


def test_validador_rechaza_motor_y_cron_y_campos(copia):
    _editar(copia / "moneys" / "fase1.yaml", motor="cohete")
    _editar(copia / "moneys" / "fase3.yaml", horario=[{"cron": "61 * * * *"}])
    _editar(copia / "moneys" / "lanzador.yaml", inventado=1)
    with pytest.raises(reg.RegistroInvalido) as ex:
        reg.cargar(copia)
    texto = str(ex.value)
    assert "cohete" in texto and "horario inválido" in texto and "inventado" in texto


def test_validador_rechaza_texto_libre(copia):
    _editar(copia / "moneys" / "fase2.yaml",
            lanzar__parametros=[{"nombre": "nota", "tipo": "texto"}])
    with pytest.raises(reg.RegistroInvalido, match="texto libre"):
        reg.cargar(copia)


def test_validador_rechaza_id_que_no_cuadra_con_archivo(copia):
    _editar(copia / "moneys" / "fase2.yaml", id="moneys.otra")
    with pytest.raises(reg.RegistroInvalido, match="el id debe ser"):
        reg.cargar(copia)


# --- cron en hora de Madrid ---

def _mad(*a):
    return datetime(*a, tzinfo=MAD).astimezone(timezone.utc)


def test_cron_anterior_y_siguiente():
    c = Cron("0 3,14 * * *")
    assert c.anterior(_mad(2026, 11, 24, 4, 20)) == _mad(2026, 11, 24, 3, 0)
    assert c.siguiente(_mad(2026, 11, 24, 4, 20)) == _mad(2026, 11, 24, 14, 0)
    assert c.anterior(_mad(2026, 11, 24, 2, 0)) == _mad(2026, 11, 23, 14, 0)


def test_cron_cambio_de_hora_octubre_y_marzo():
    """C-PROC-LISTA: cambios de hora del 25/10/2026 y del 28/03/2027."""
    c = Cron("0 3,14 * * *")
    # 25/10/2026: las 03:00 de Madrid ya son CET (UTC+1) -> 02:00 UTC
    assert c.siguiente(_mad(2026, 10, 25, 0, 30)) == datetime(2026, 10, 25, 2, 0, tzinfo=timezone.utc)
    # 28/03/2027: las 03:00 ya son CEST (UTC+2) -> 01:00 UTC
    assert c.siguiente(_mad(2027, 3, 28, 0, 30)) == datetime(2027, 3, 28, 1, 0, tzinfo=timezone.utc)
    # Una hora que no existe (02:30 del 28/03/2027) no se inventa
    assert Cron("30 2 * * *").siguiente(_mad(2027, 3, 28, 0, 0)) == _mad(2027, 3, 29, 2, 30)


def test_cron_semana_y_pasos():
    viernes = Cron("0 12 * * 5")
    assert viernes.anterior(_mad(2026, 11, 24, 10, 0)) == _mad(2026, 11, 20, 12, 0)
    cada12 = Cron("0 */12 * * *")
    assert cada12.anterior(_mad(2026, 11, 24, 11, 0)) == _mad(2026, 11, 24, 0, 0)
    with pytest.raises(CronInvalido):
        Cron("0 3 * *")
