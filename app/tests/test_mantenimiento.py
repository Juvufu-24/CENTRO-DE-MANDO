"""Retención de 90 días y copia diaria de la base (§ A4, § A20.12)."""
from datetime import timedelta

from centro import db, mantenimiento
from centro.eventos import guardar


def _ev(c, i, proceso, cuando, estado="completado"):
    guardar(c, "n8n", {"id_evento": f"{i}:{estado}", "proceso": proceso, "proyecto": proceso.split(".")[0],
                       "estado": estado, "ocurrido_en": db.iso(cuando)})


def test_poda_a_90_dias_sin_perder_el_ultimo_de_cada_proceso(config, reloj):
    db.iniciar(config.db)
    c = db.conectar(config.db)
    try:
        ahora = reloj()
        _ev(c, 1, "cerveza.sql", ahora - timedelta(days=120))
        _ev(c, 2, "cerveza.sql", ahora - timedelta(days=100))
        _ev(c, 3, "cerveza.sql", ahora - timedelta(days=10))
        _ev(c, 4, "cerveza.marcas", ahora - timedelta(days=200))  # el único de marcas: se queda
        assert mantenimiento.podar(c, ahora) == 2
        quedan = {f["id_evento"] for f in c.execute("SELECT id_evento FROM eventos")}
        assert quedan == {"3:completado", "4:completado"}
    finally:
        c.close()


def test_copia_diaria_y_14_dias(config, reloj, tmp_path):
    db.iniciar(config.db)
    carpeta = tmp_path / "copias"
    for d in range(16):
        assert mantenimiento.copiar(config.db, carpeta, reloj() + timedelta(days=d)) is not None
    assert mantenimiento.copiar(config.db, carpeta, reloj() + timedelta(days=15)) is None  # una al día
    copias = sorted(carpeta.glob("centro.db.*"))
    assert len(copias) == 14
    c = db.conectar(str(copias[-1]))
    try:
        assert c.execute("SELECT COUNT(*) FROM eventos").fetchone()[0] == 0  # es una base válida
    finally:
        c.close()
