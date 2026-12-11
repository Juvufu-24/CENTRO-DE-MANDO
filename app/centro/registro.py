"""Registro de procesos (§ A3) y su validador, con la regla de huella de § A20.7.

Un archivo por proceso en `config/procesos/<proyecto>/<id>.yaml`. Se valida entero al arrancar:
si un archivo está mal, el Centro no arranca (un error de configuración se ve, no se adivina).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from .cron import Cron, CronInvalido

MOTORES = {"n8n", "claude-nube", "claude-portatil", "servidor"}
INTERRUPTORES = {"normal", "siempre", "ninguno"}
ESTADOS = {"iniciado", "esperando", "completado", "sin_pendientes", "parcial", "fallido", "rechazado"}
# «rechazado»: el destino no ejecutó nada (p. ej. el Lanzador MONEYS con un mes cerrado); no es éxito ni fallo
# Destinos que cuentan como «escribe en datos de Nieto» y gastos que piden huella (§ A20.7).
ESCRIBE = {"sheet_maestro", "drive", "notion", "web", "splitwise", "sheet_moneys"}
GASTA = {"anthropic_api", "cuota_claude"}
TIPOS_PARAM = {"lista", "entero", "archivo"}

OBLIGATORIOS = ["id", "proyecto", "nombre", "motor", "lanzar", "escribe", "gasta",
                "confirma", "horario", "margen_min"]
# Textos para la pantalla, en llano: opcionales. Sin ellos se enseña el nombre de n8n (INTERFAZ_V3.md § 5, A-3 y A-4)
TEXTOS = {"corto", "para_que", "ojo_encender", "ojo_apagar"}
CONOCIDOS = set(OBLIGATORIOS) | {"n8n", "claude", "avisos_proximos", "ciclo", "nota"} | TEXTOS


class RegistroInvalido(ValueError):
    def __init__(self, errores: list[str]):
        super().__init__("\n".join(errores))
        self.errores = errores


@dataclass(frozen=True)
class Proceso:
    datos: dict[str, Any]

    def __getitem__(self, k):
        return self.datos[k]

    def get(self, k, defecto=None):
        return self.datos.get(k, defecto)

    @property
    def id(self) -> str:
        return self.datos["id"]

    @property
    def proyecto(self) -> str:
        return self.datos["proyecto"]

    @property
    def motor(self) -> str:
        return self.datos["motor"]

    @property
    def workflow_id(self) -> str | None:
        return (self.datos.get("n8n") or {}).get("workflow_id")

    @property
    def interruptor(self) -> str:
        return (self.datos.get("n8n") or {}).get("interruptor", "ninguno")

    @property
    def crons(self) -> list[Cron]:
        return [Cron(h["cron"], h.get("zona", "Europe/Madrid")) for h in self.datos["horario"]]

    @property
    def pide_huella(self) -> bool:
        return bool(self.datos["lanzar"]["reconfirmar"])

    @property
    def textos(self) -> dict[str, str | None]:
        """Lo que se enseña: nombre corto, para qué sirve y qué avisar al encender o apagar."""
        return {"corto": self.get("corto") or self.datos["nombre"],
                **{k: self.get(k) for k in ("para_que", "ojo_encender", "ojo_apagar")}}

    @property
    def sin_detalle(self) -> bool:
        """P15 / Q-M5: los eventos de MONEYS se guardan sin `resumen` ni `procesados`."""
        return self.proyecto == "moneys"


def _validar_uno(d: Any, ruta: Path, raiz: Path) -> list[str]:
    e: list[str] = []
    rel = ruta.relative_to(raiz).as_posix()
    if not isinstance(d, dict):
        return [f"{rel}: no es un mapa YAML"]
    for k in OBLIGATORIOS:
        if k not in d:
            e.append(f"{rel}: falta «{k}»")
    for k in d:
        if k not in CONOCIDOS:
            e.append(f"{rel}: campo desconocido «{k}»")
    if e:
        return e
    for k in sorted(TEXTOS & set(d)):
        if not isinstance(d[k], str) or not d[k].strip():
            e.append(f"{rel}: «{k}» tiene que ser un texto")
    proyecto_carpeta = ruta.parent.name
    if d["proyecto"] != proyecto_carpeta:
        e.append(f"{rel}: proyecto «{d['proyecto']}» no coincide con su carpeta «{proyecto_carpeta}»")
    if d["id"] != f"{proyecto_carpeta}.{ruta.stem}":
        e.append(f"{rel}: el id debe ser «{proyecto_carpeta}.{ruta.stem}»")
    if d["motor"] not in MOTORES:
        e.append(f"{rel}: motor «{d['motor']}» no es uno de {sorted(MOTORES)}")
    if d["motor"] == "n8n":
        n = d.get("n8n")
        if not isinstance(n, dict) or not n.get("workflow_id"):
            e.append(f"{rel}: un proceso de n8n necesita n8n.workflow_id")
        else:
            if n.get("interruptor") not in INTERRUPTORES:
                e.append(f"{rel}: n8n.interruptor debe ser uno de {sorted(INTERRUPTORES)}")
            if n.get("interruptor") != "normal" and n.get("en_todos"):
                e.append(f"{rel}: un flujo con candado o sin interruptor no puede entrar en «todos»")
            if not isinstance(n.get("orden", 0), int):
                e.append(f"{rel}: n8n.orden debe ser un entero")
    elif d.get("n8n"):
        e.append(f"{rel}: solo los procesos de motor n8n llevan el bloque n8n")
    if d["motor"].startswith("claude") and not (d.get("claude") or {}).get("tarea"):
        e.append(f"{rel}: un proceso de Claude necesita claude.tarea")

    for x in d["escribe"] or []:
        if x not in ESCRIBE:
            e.append(f"{rel}: escribe «{x}» no es uno de {sorted(ESCRIBE)}")
    for x in d["gasta"] or []:
        if x not in GASTA:
            e.append(f"{rel}: gasta «{x}» no es uno de {sorted(GASTA)}")

    lanzar = d["lanzar"]
    if not isinstance(lanzar, dict) or "reconfirmar" not in lanzar:
        e.append(f"{rel}: lanzar.reconfirmar es obligatorio")
    else:
        # § A20.7: la regla de la huella la hace cumplir el validador, no cada ficha.
        if (d["escribe"] or d["gasta"]) and lanzar["reconfirmar"] is not True:
            e.append(f"{rel}: escribe en datos o gasta cuota/API: lanzar.reconfirmar tiene que ser true (§ A20.7)")
        for p in lanzar.get("parametros") or []:
            if not isinstance(p, dict) or p.get("tipo") not in TIPOS_PARAM or not p.get("nombre"):
                e.append(f"{rel}: parámetro mal declarado {p!r} (tipos: {sorted(TIPOS_PARAM)}; sin texto libre, § A20.10)")
            elif p["tipo"] == "lista" and not p.get("valores"):
                e.append(f"{rel}: el parámetro «{p['nombre']}» de tipo lista necesita valores")
            elif p["tipo"] == "archivo" and (not str(p.get("extension", "")).startswith(".")
                                             or not isinstance(p.get("max_bytes"), int) or p["max_bytes"] <= 0):
                e.append(f"{rel}: el parámetro «{p['nombre']}» de tipo archivo necesita extension (.csv) y max_bytes")

    c = d["confirma"]
    if not isinstance(c, dict) or not isinstance(c.get("tiempo_max_min"), int):
        e.append(f"{rel}: confirma.tiempo_max_min debe ser un entero")
    else:
        for grupo in ("ok", "parcial", "fallo"):
            for est in c.get(grupo) or []:
                if est not in ESTADOS:
                    e.append(f"{rel}: confirma.{grupo} tiene un estado desconocido «{est}»")

    for h in d["horario"] or []:
        try:
            Cron(h["cron"], h.get("zona", "Europe/Madrid"))
        except (CronInvalido, KeyError, TypeError) as ex:
            e.append(f"{rel}: horario inválido {h!r} ({ex})")
    if not isinstance(d["margen_min"], int) or d["margen_min"] <= 0:
        e.append(f"{rel}: margen_min debe ser un entero positivo")
    return e


class Registro:
    def __init__(self, procesos: list[Proceso]):
        self.procesos = {p.id: p for p in procesos}

    def __iter__(self):
        return iter(sorted(self.procesos.values(), key=lambda p: p.id))

    def __len__(self):
        return len(self.procesos)

    def get(self, id_: str) -> Proceso | None:
        return self.procesos.get(id_)

    def por_workflow(self, wf: str) -> Proceso | None:
        for p in self.procesos.values():
            if p.workflow_id == wf:
                return p
        return None

    def de_n8n(self) -> list[Proceso]:
        return [p for p in self if p.motor == "n8n"]

    def en_todos(self, proyecto: str | None = None) -> list[Proceso]:
        g = [p for p in self.de_n8n() if p["n8n"].get("en_todos")
             and (proyecto is None or p.proyecto == proyecto)]
        return sorted(g, key=lambda p: (p["n8n"].get("orden", 100), p.id))


def cargar(carpeta: str | Path) -> Registro:
    raiz = Path(carpeta)
    errores: list[str] = []
    procesos: list[Proceso] = []
    archivos = sorted(raiz.glob("*/*.yaml"))
    if not archivos:
        raise RegistroInvalido([f"{raiz}: no hay ningún proceso"])
    for ruta in archivos:
        try:
            d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
        except yaml.YAMLError as ex:
            errores.append(f"{ruta.relative_to(raiz).as_posix()}: YAML ilegible ({ex})")
            continue
        err = _validar_uno(d, ruta, raiz)
        errores += err
        if not err:
            procesos.append(Proceso(d))
    vistos: dict[str, str] = {}
    for p in procesos:
        wf = p.workflow_id
        if wf:
            if wf in vistos:
                errores.append(f"workflow_id {wf} repetido en {vistos[wf]} y {p.id} (una entrada por id, § A6.3)")
            vistos[wf] = p.id
    ids = {p.id for p in procesos}
    for p in procesos:
        padre = (p.get("n8n") or {}).get("dentro_de")
        if padre and (padre not in ids or padre == p.id):
            errores.append(f"{p.id}: n8n.dentro_de «{padre}» no es otro proceso")
    if errores:
        raise RegistroInvalido(errores)
    return Registro(procesos)
