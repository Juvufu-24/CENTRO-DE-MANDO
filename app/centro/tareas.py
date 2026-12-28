"""centro-tareas: el trabajo de fondo (§ A1). Cada minuto: latido, lectura de n8n y vigilante.

En el servidor: `python -m centro.tareas` como `centro-tareas.service` (Restart=always, § A19.6).
"""
from __future__ import annotations

import logging
import time
from types import SimpleNamespace

from . import avisos, db, insignias, mantenimiento, marcas, notion, programador, protocolo, registro as reg, rutinas, salud, sheets, vigilante
from .config import Config

log = logging.getLogger("centro-tareas")


def contexto(config: Config, registro, n8n=None) -> SimpleNamespace:
    """Lo que necesitan las rutinas para lanzar sus pasos, igual que en centro-web."""
    from . import ciclo as guia, lanzar, rutinas
    from .n8n_cliente import ClienteN8n
    return SimpleNamespace(config={"REGISTRO": registro, "RUTINAS": rutinas.cargar(config.rutinas, registro),
                                   "CICLO": guia.cargar(config.ciclo, registro),
                                   "N8N": n8n or ClienteN8n(config.n8n_servicio_url, config.n8n_servicio_token),
                                   "PUENTE": lanzar.puente_por_defecto(), "CLAUDE_NUBE": lanzar.nube_por_defecto(registro)})


def ciclo(config: Config, registro: reg.Registro, ahora, n8n=None, sondas=None, sonda=None, ctx=None,
          proto=None, marca=None) -> dict:
    """Una vuelta. `n8n` es un cliente de centro-n8n (o None si no hay); si falla, el resto sigue."""
    db.iniciar(config.db)  # idempotente: no depende de que centro-web haya arrancado antes
    c = db.conectar(config.db)
    try:
        db.latir(c, "centro-tareas", ahora)
        leido = False
        if n8n is not None:
            try:
                n8n.sincronizar(c, registro, ahora)
                leido = True
            except Exception as ex:  # n8n caído no para al vigilante ni al latido
                log.warning("no se pudo leer n8n: %s", type(ex).__name__)
        nuevos = vigilante.revisar(c, registro, ahora)
        estados_salud = {}
        if sondas:
            estados_salud = salud.pasada(c, sondas, ahora, sonda or salud.sondear)
        if ctx is not None:
            try:
                programador.pasada(c, ctx, ahora)
            except Exception as ex:
                log.warning("horarios: %s", type(ex).__name__)
            try:
                rutinas.avanzar(c, ctx, ahora)
            except Exception as ex:
                log.warning("rutinas: %s", ex)
        if proto is not None:  # (configuración, lector del Sheet de Cerveza)
            try:
                protocolo.pasada(c, proto[0], proto[1], ahora)
            except Exception as ex:
                log.warning("protocolo: %s", type(ex).__name__)
        if marca is not None:  # (configuración, lector de Notion)
            try:
                marcas.pasada(c, marca[0], marca[1], ahora)
            except Exception as ex:
                log.warning("marcas: %s", type(ex).__name__)
            try:
                insignias.pasada(c, insignias.cargar(marca[0]), ahora)
            except Exception as ex:
                log.warning("insignias: %s", type(ex).__name__)
        avisos.procesar(c, registro, ahora)
        return {"n8n_leido": leido, "sin_senal": nuevos, "salud": estados_salud}
    finally:
        c.close()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    config = Config()
    db.iniciar(config.db)
    registro = reg.cargar(config.procesos)
    from .n8n_cliente import ClienteN8n
    n8n = ClienteN8n(config.n8n_servicio_url, config.n8n_servicio_token)
    sondas = salud.cargar_config(config.salud)
    ctx = contexto(config, registro, n8n)
    proto = (protocolo.cargar(config.protocolo), sheets.lector_por_defecto())
    if proto[1] is None:
        log.info("sin lector del Sheet de Cerveza: Protocolo queda sin datos (poner_sheets.sh)")
    cfg_marcas = marcas.cargar(config.marcas, registro)
    marca = (cfg_marcas, notion.lector_por_defecto(cfg_marcas))
    if marca[1] is None:
        log.info("sin lector de Notion: Marcas queda sin datos")
    log.info("arranca con %d procesos y %d sondas", len(registro), len(sondas))
    while True:
        ahora = db.ahora()
        r = ciclo(config, registro, ahora, n8n, sondas, ctx=ctx, proto=proto, marca=marca)
        try:
            c = db.conectar(config.db)
            try:
                mantenimiento.podar(c, ahora)
            finally:
                c.close()
            if config.copias:
                mantenimiento.copiar(config.db, config.copias, ahora)
        except Exception as ex:
            log.warning("mantenimiento: %s", type(ex).__name__)
        if r["sin_senal"]:
            log.info("sin señal: %s", ", ".join(r["sin_senal"]))
        time.sleep(config.vigilante_cada_s)


if __name__ == "__main__":
    main()
