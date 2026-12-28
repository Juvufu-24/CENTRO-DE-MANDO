"""Arranque local del Centro de mando, todo contra simulados. Nada sale de 127.0.0.1.

    python app/arrancar_local.py                         # con Windows Hello (o la llave que ofrezca el navegador)
    python app/arrancar_local.py --autenticador-prueba   # con un autenticador de prueba en la página
    python app/arrancar_local.py --desplazar 100         # puertos 8120, 8121, 5779 y 5780 (si los otros están ocupados)
    python app/arrancar_local.py --base app/local/otra.db  # otra base (por defecto, app/local/centro.db)

Abre http://localhost:8020 (no 127.0.0.1: WebAuthn no acepta una IP como dominio).

- n8n simulado         127.0.0.1:5679  (con datos de ejemplo)
- puente falso         127.0.0.1:5680  (CM · PUENTE, rutinas de Claude y webhook de la cola, simulados)
- centro-n8n           127.0.0.1:8021  (la única pieza del Centro que conoce la clave de n8n)
- centro-web           127.0.0.1:8020
- centro-tareas        cada 5 s en local (60 s en el servidor): latido, lectura de n8n, vigilante,
                       avisos y rutinas

Las claves y tokens se generan al vuelo para esta sesión y no se escriben en ningún archivo. La
contraseña de la sesión se imprime para poder entrar y registrar la llave. La base (`app/local/centro.db`)
sí se conserva entre arranques, con las llaves registradas.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import sqlite3
import struct
import subprocess
import sys
import time
import zlib
from contextlib import closing
from pathlib import Path

APP = Path(__file__).resolve().parent


def sha(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def opcion(nombre, defecto):
    if nombre in sys.argv:
        i = sys.argv.index(nombre)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return defecto


def ocupado(puerto: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


def ejemplo_notion() -> Path:
    """Una copia del ejemplo de Notion para esta sesión: el puente falso la cambia al contestar en Marcas."""
    destino = APP / "local" / "notion_marcas.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_bytes((APP / "simulados" / "notion_marcas.json").read_bytes())
    return destino


def _png(color: tuple[int, int, int], ancho=360, alto=480) -> bytes:
    """Una foto de mentira: un color liso."""
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress((b"\0" + bytes(color) * ancho) * alto)) + trozo(b"IEND", b""))


def ejemplo_coleccion() -> Path:
    """La web de la colección, de mentira: sus dos bases y unas fotos. El puente falso cambia la insignia aquí."""
    raiz = APP / "local" / "coleccion"
    (raiz / "fotos").mkdir(parents=True, exist_ok=True)
    piezas = json.loads((APP / "simulados" / "notion_marcas.json").read_text(encoding="utf-8"))["biblioteca"]
    for n in ("biblioteca.db", "coleccion.db"):
        (raiz / n).unlink(missing_ok=True)
    with closing(sqlite3.connect(raiz / "coleccion.db")) as c, c:
        c.execute("CREATE TABLE items (codigo TEXT PRIMARY KEY, nombre TEXT, marca TEXT, ruta_foto TEXT)")
        for i, p in enumerate(piezas):
            foto = f"{p['codigo']}.png" if p["codigo"] != "ET-90009" else None  # una sin foto
            c.execute("INSERT INTO items VALUES (?,?,?,?)", (p["codigo"], p["nombre"], p["marca"], foto))
            if foto:
                (raiz / "fotos" / foto).write_bytes(_png((40 + 25 * i, 160 - 12 * i, 90 + 15 * i)))
    with closing(sqlite3.connect(raiz / "biblioteca.db")) as c, c:
        c.execute("CREATE TABLE articulos (code_item TEXT PRIMARY KEY, marca TEXT)")
        c.execute("CREATE TABLE insignias (marca TEXT PRIMARY KEY, code_item TEXT NOT NULL, fecha TEXT NOT NULL)")
        c.executemany("INSERT INTO articulos VALUES (?,?)", [(p["codigo"], p["marca"]) for p in piezas if p["publicado"]])
    return raiz


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
    prueba = "--autenticador-prueba" in sys.argv
    d = int(opcion("--desplazar", "0"))
    web, servicio, n8n, puente_p = 8020 + d, 8021 + d, 5679 + d, 5680 + d
    # En Windows dos servidores pueden enlazar el mismo puerto sin error: se comprueba antes
    en_uso = [x for x in (web, servicio, n8n, puente_p) if ocupado(x)]
    if en_uso:
        print(f"Puertos ocupados: {en_uso}. ¿Hay otro arranque local en marcha? Páralo o usa --desplazar 100.")
        return 2
    t = {k: secrets.token_urlsafe(32) for k in
         ("n8n_api", "interno", "emisor_n8n", "emisor_rutina_lote", "emisor_rutina_marcas",
          "emisor_rutina_formato", "puente", "nube")}
    contrasena = secrets.token_urlsafe(18)
    sys.path.insert(0, str(APP))
    from centro.acceso import hash_clave
    base = dict(os.environ)
    base.update({
        "PYTHONPATH": str(APP), "PYTHONIOENCODING": "utf-8",
        "CENTRO_CLAVE_HASH": hash_clave(contrasena),
        "CENTRO_ORIGEN": f"http://localhost:{web}", "CENTRO_RP_ID": "localhost",
        "CENTRO_PUERTO": str(web), "CENTRO_N8N_PUERTO": str(servicio), "N8N_FALSO_PUERTO": str(n8n),
        "PUENTE_FALSO_PUERTO": str(puente_p),
        "CENTRO_AUTENTICADOR_PRUEBA": "1" if prueba else "0",
        "CENTRO_MODO_LOCAL": "1", "CENTRO_CICLO_S": "5",
        "CENTRO_N8N_URL": f"http://127.0.0.1:{servicio}", "CENTRO_N8N_TOKEN_INTERNO": t["interno"],
        "CENTRO_HOJA_EJEMPLO": str(APP / "simulados" / "hoja_cerveza.json"),
        "CENTRO_NOTION_EJEMPLO": str(ejemplo_notion()),
        "CENTRO_COLECCION_EJEMPLO": str(ejemplo_coleccion()),
        "CENTRO_SALUD": str(APP.parent / "config" / "salud.local.yaml"),
        "CENTRO_TOKEN_N8N_SHA256": sha(t["emisor_n8n"]),
        "CENTRO_TOKEN_RUTINA_IDENTIFICAR_LOTE_SHA256": sha(t["emisor_rutina_lote"]),
        "CENTRO_TOKEN_RUTINA_PROPONER_MARCAS_SHA256": sha(t["emisor_rutina_marcas"]),
        "CENTRO_TOKEN_RUTINA_FORMATO_SHA256": sha(t["emisor_rutina_formato"]),
        "CENTRO_PUENTE_URL": f"http://127.0.0.1:{puente_p}/webhook/centro-mando", "CENTRO_PUENTE_TOKEN": t["puente"],
        "CENTRO_TOKEN_PUENTE_SHA256": sha(t["puente"]),
        **{f"CENTRO_RUTINA_{n}_URL": f"http://127.0.0.1:{puente_p}/v1/claude_code/routines/{r}/fire"
           for n, r in (("IDENTIFICAR_LOTE_CERVEZA", "identificar-lote-cerveza"), ("PROPONER_MARCAS", "proponer-marcas"),
                        ("TRANSCRIPCIONES", "transcripciones"))},
        "CENTRO_RUTINA_PROPONER_MARCAS_TOKEN": t["nube"],
        "CENTRO_RUTINA_IDENTIFICAR_LOTE_CERVEZA_TOKEN": t["nube"], "CENTRO_RUTINA_TRANSCRIPCIONES_TOKEN": t["nube"],
        "CENTRO_COLA_WEBHOOK": f"http://127.0.0.1:{puente_p}/webhook/cola-transcripcion",
    })
    if "--base" in sys.argv:
        base["CENTRO_DB"] = str(Path(opcion("--base", "")).resolve())
    puente = {"CENTRO_URL": f"http://127.0.0.1:{web}", "N8N_URL": f"http://127.0.0.1:{n8n}", "N8N_API_KEY": t["n8n_api"],
              "PUENTE_TOKEN": t["puente"], "EMISOR_N8N_TOKEN": t["emisor_n8n"], "CLAUDE_NUBE_TOKEN": t["nube"],
              "TOKENS_RUTINA": json.dumps({"identificar-lote-cerveza": t["emisor_rutina_lote"],
                                           "proponer-marcas": t["emisor_rutina_marcas"],
                                           "transcripciones": t["emisor_rutina_formato"]})}
    piezas = [
        ("n8n-simulado", [sys.executable, str(APP / "simulados" / "n8n_falso.py")], {"N8N_API_KEY": t["n8n_api"]}),
        ("puente-falso", [sys.executable, str(APP / "simulados" / "puente_falso.py")], puente),
        ("centro-n8n", [sys.executable, "-m", "centro_n8n"], {"N8N_API_KEY": t["n8n_api"], "N8N_URL": f"http://127.0.0.1:{n8n}"}),
        ("centro-web", [sys.executable, "-m", "centro.web"], {}),
        ("centro-tareas", [sys.executable, "-m", "centro.tareas"], {}),
    ]
    procesos = []
    for nombre, orden, extra in piezas:
        env = dict(base)
        env.pop("N8N_API_KEY", None)  # la clave de n8n solo la ven centro-n8n y los simulados (§ A20.2)
        env.update(extra)
        procesos.append((nombre, subprocess.Popen(orden, cwd=APP, env=env)))
        time.sleep(1.0)
    print(f"\nCentro de mando en local: http://localhost:{web}  (no 127.0.0.1: WebAuthn no acepta una IP)")
    print(f"Contraseña de esta sesión: {contrasena}")
    print(f"Token de emisor «n8n» de esta sesión (para mandar eventos a mano): {t['emisor_n8n']}")
    print("Autenticador: " + ("DE PRUEBA en la página (no es Windows Hello)" if prueba else
                              "el del navegador (Windows Hello). Si no lo ofrece: --autenticador-prueba"))
    print("Ctrl+C para parar.\n")
    try:
        while all(p.poll() is None for _, p in procesos):
            time.sleep(1)
        for nombre, p in procesos:
            if p.poll() is not None:
                print(f"{nombre} se ha parado (código {p.returncode})")
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        for _, p in procesos:
            p.terminate()


if __name__ == "__main__":
    sys.exit(main())
