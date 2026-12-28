"""SQLite en modo WAL (§ A1). Una conexión por uso; el esquema se crea si no existe."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS eventos (
    n            INTEGER PRIMARY KEY AUTOINCREMENT,
    emisor       TEXT NOT NULL,
    id_evento    TEXT NOT NULL,
    proceso      TEXT NOT NULL,
    proyecto     TEXT NOT NULL,
    estado       TEXT NOT NULL,
    ocurrido_en  TEXT NOT NULL,
    recibido_en  TEXT NOT NULL,
    origen       TEXT,
    resumen      TEXT,
    procesados   INTEGER,
    duracion_segundos INTEGER,
    execution_url TEXT,
    ejecucion_id TEXT,
    lanzamiento_id TEXT,
    UNIQUE (emisor, id_evento)
);
CREATE INDEX IF NOT EXISTS eventos_proceso ON eventos (proceso, ocurrido_en);

CREATE TABLE IF NOT EXISTS latidos (
    nombre TEXT PRIMARY KEY,
    en     TEXT NOT NULL
);

-- Estado publicado de cada flujo, tal como lo leyó centro-n8n la última vez (§ A6.3: el real).
CREATE TABLE IF NOT EXISTS flujos (
    workflow_id TEXT PRIMARY KEY,
    publicado   INTEGER NOT NULL,
    borrador_distinto INTEGER,
    leido_en    TEXT NOT NULL
);

-- Desde cuándo está encendido (la última vez que pasó de apagado a encendido). Por disparador, porque el
-- estado lo escriben dos: la lectura de cada minuto y el cambio de interruptor.
CREATE TABLE IF NOT EXISTS flujos_encendidos (workflow_id TEXT PRIMARY KEY, desde TEXT NOT NULL);
-- Borrar y poner, y no «INSERT OR REPLACE»: si el cambio llega por un «ON CONFLICT DO UPDATE», SQLite no
-- respeta el REPLACE de dentro del disparador, y la segunda vez que se encendía un flujo fallaba toda lectura.
DROP TRIGGER IF EXISTS flujo_se_enciende;
CREATE TRIGGER IF NOT EXISTS flujo_encendido AFTER UPDATE OF publicado ON flujos
WHEN OLD.publicado = 0 AND NEW.publicado = 1
BEGIN
    DELETE FROM flujos_encendidos WHERE workflow_id = NEW.workflow_id;
    INSERT INTO flujos_encendidos (workflow_id, desde) VALUES (NEW.workflow_id, NEW.leido_en);
END;

-- Ejecuciones leídas de la API de n8n, sin datos de nodos (§ A6.4, P15).
CREATE TABLE IF NOT EXISTS ejecuciones (
    id          TEXT PRIMARY KEY,
    workflow_id TEXT NOT NULL,
    estado      TEXT NOT NULL,
    empezo_en   TEXT,
    acabo_en    TEXT,
    leido_en    TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ejecuciones_flujo ON ejecuciones (workflow_id, empezo_en);

CREATE TABLE IF NOT EXISTS usuarios (
    id   INTEGER PRIMARY KEY,
    nombre TEXT UNIQUE NOT NULL,
    rol  TEXT NOT NULL DEFAULT 'admin'
);
"""


def ahora() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def leer_iso(texto: str) -> datetime:
    dt = datetime.fromisoformat(texto.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("fecha sin zona horaria")
    return dt.astimezone(timezone.utc)


def conectar(ruta: str) -> sqlite3.Connection:
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(ruta, timeout=10, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=10000")
    c.execute("PRAGMA foreign_keys=ON")
    return c


def iniciar(ruta: str) -> None:
    """Crea todas las tablas (las de cada módulo también): ningún proceso depende de que otro arranque antes."""
    from . import acceso, avisos, ciclo, enviar, insignias, interruptores, lanzar, llaves, marcas, programador, protocolo, revisiones, rutinas, salud
    c = conectar(ruta)
    try:
        c.executescript(ESQUEMA)
        for m in (acceso, avisos, ciclo, enviar, insignias, interruptores, lanzar, llaves, marcas, programador, protocolo, revisiones,
                  rutinas, salud):
            c.executescript(m.ESQUEMA)
        revisiones.migrar(c)
        # Columnas añadidas después de la primera versión (bases ya creadas)
        _anadir(c, "lanzamientos", {"motor": "TEXT", "rutina": "TEXT", "sesion_url": "TEXT"})
        _anadir(c, "sesiones", {"llave_id": "TEXT", "fallos_reauth": "INTEGER NOT NULL DEFAULT 0"})
    finally:
        c.close()


def _anadir(c, tabla: str, columnas: dict[str, str]) -> None:
    hay = {f["name"] for f in c.execute(f"PRAGMA table_info({tabla})")}
    for nombre, tipo in columnas.items():
        if nombre not in hay:
            c.execute(f"ALTER TABLE {tabla} ADD COLUMN {nombre} {tipo}")


def latir(c: sqlite3.Connection, nombre: str, cuando: datetime | None = None) -> None:
    c.execute("INSERT INTO latidos (nombre, en) VALUES (?, ?) "
              "ON CONFLICT(nombre) DO UPDATE SET en = excluded.en", (nombre, iso(cuando or ahora())))


def ultimo_latido(c: sqlite3.Connection, nombre: str) -> datetime | None:
    f = c.execute("SELECT en FROM latidos WHERE nombre = ?", (nombre,)).fetchone()
    return leer_iso(f["en"]) if f else None
