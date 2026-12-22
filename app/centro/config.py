"""Configuración por variables de entorno (los nombres, en `.env.example`; los valores, nunca en git)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

RAIZ_REPO = Path(__file__).resolve().parents[2]


@dataclass
class Config:
    db: str = field(default_factory=lambda: os.environ.get("CENTRO_DB", str(RAIZ_REPO / "app" / "local" / "centro.db")))
    procesos: str = field(default_factory=lambda: os.environ.get("CENTRO_PROCESOS", str(RAIZ_REPO / "config" / "procesos")))
    emisores: str = field(default_factory=lambda: os.environ.get("CENTRO_EMISORES", str(RAIZ_REPO / "config" / "emisores.yaml")))
    rutinas: str = field(default_factory=lambda: os.environ.get("CENTRO_RUTINAS", str(RAIZ_REPO / "config" / "rutinas")))
    salud: str = field(default_factory=lambda: os.environ.get("CENTRO_SALUD", str(RAIZ_REPO / "config" / "salud.yaml")))
    ciclo: str = field(default_factory=lambda: os.environ.get("CENTRO_CICLO", str(RAIZ_REPO / "config" / "ciclos" / "moneys-mensual.yaml")))
    protocolo: str = field(default_factory=lambda: os.environ.get("CENTRO_PROTOCOLO", str(RAIZ_REPO / "config" / "protocolo.yaml")))
    marcas: str = field(default_factory=lambda: os.environ.get("CENTRO_MARCAS", str(RAIZ_REPO / "config" / "marcas.yaml")))
    enlaces: str = field(default_factory=lambda: os.environ.get("CENTRO_ENLACES", str(RAIZ_REPO / "config" / "enlaces.yaml")))
    # Dónde escucha centro-n8n. En el servidor, un socket local (§ A20.2); en local, 127.0.0.1.
    n8n_servicio_url: str = field(default_factory=lambda: os.environ.get("CENTRO_N8N_URL", "http://127.0.0.1:8021"))
    # Token interno entre centro-web/centro-tareas y centro-n8n (no es la clave de n8n).
    n8n_servicio_token: str = field(default_factory=lambda: os.environ.get("CENTRO_N8N_TOKEN_INTERNO", ""))
    # Carpeta de las copias diarias (§ A20.12); vacía = sin copias (en local)
    copias: str = field(default_factory=lambda: os.environ.get("CENTRO_COPIAS", ""))
    latido_max_s: int = 180
    vigilante_cada_s: int = field(default_factory=lambda: int(os.environ.get("CENTRO_CICLO_S", "60")))


def cargar_tokens_emisores() -> dict[str, str]:
    """Hashes SHA-256 de los tokens de emisor: CENTRO_TOKEN_<EMISOR>_SHA256 (§ A4, § A20.5)."""
    tokens = {}
    for k, v in os.environ.items():
        if k.startswith("CENTRO_TOKEN_") and k.endswith("_SHA256") and v:
            emisor = k[len("CENTRO_TOKEN_"):-len("_SHA256")].lower().replace("_", "-")
            tokens[emisor] = v.strip().lower()
    return tokens


# Modo del Centro en el servidor (03_HOJA_DE_RUTA, § A25.7):
#   lectura        hito 1: mira n8n y no cambia nada
#   interruptores  hito 3a: enciende y apaga flujos; no lanza, no corre rutinas, no envía a la cola
#   completo       todo
# CENTRO_MODO manda; sin ella, CENTRO_SOLO_LECTURA=1 equivale a «lectura» (compatible con el hito 1).
MODOS = ("lectura", "interruptores", "completo")


def modo_desde_entorno() -> str:
    m = os.environ.get("CENTRO_MODO", "").strip().lower()
    if m:
        if m not in MODOS:
            raise SystemExit(f"CENTRO_MODO no válido: {m!r} (vale {', '.join(MODOS)})")
        return m
    return "lectura" if os.environ.get("CENTRO_SOLO_LECTURA") == "1" else "completo"
