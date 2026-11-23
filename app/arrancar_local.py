"""Arranque local de las cuatro piezas, todas contra el n8n simulado. Nada sale de 127.0.0.1.

    python app/arrancar_local.py

- n8n simulado        127.0.0.1:5679
- centro-n8n          127.0.0.1:8021  (la única que conoce la clave, aquí la del simulado)
- centro-web          127.0.0.1:8020  (/salud, /api/registro, POST /api/eventos)
- centro-tareas       cada minuto: latido, lectura de n8n y vigilante

Las claves y tokens se generan al vuelo para esta sesión y no se escriben en ningún archivo, salvo el
token de emisor de prueba, que se imprime para poder mandar eventos a mano.
"""
from __future__ import annotations

import hashlib
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

APP = Path(__file__).resolve().parent


def main() -> int:
    sys.stdout.reconfigure(line_buffering=True, encoding="utf-8")
    clave_n8n = secrets.token_urlsafe(24)
    interno = secrets.token_urlsafe(24)
    token_n8n = secrets.token_urlsafe(32)
    contrasena = secrets.token_urlsafe(18)
    sys.path.insert(0, str(APP))
    from centro.acceso import hash_clave
    base = dict(os.environ)
    base["CENTRO_CLAVE_HASH"] = hash_clave(contrasena)
    base.update({
        "PYTHONPATH": str(APP),
        "PYTHONIOENCODING": "utf-8",
        "CENTRO_N8N_URL": "http://127.0.0.1:8021",
        "CENTRO_SALUD": str(APP.parent / "config" / "salud.local.yaml"),
        "CENTRO_N8N_TOKEN_INTERNO": interno,
        "CENTRO_TOKEN_N8N_SHA256": hashlib.sha256(token_n8n.encode()).hexdigest(),
    })
    piezas = [
        ("n8n-simulado", [sys.executable, str(APP / "simulados" / "n8n_falso.py")], {"N8N_API_KEY": clave_n8n}),
        ("centro-n8n", [sys.executable, "-m", "centro_n8n"],
         {"N8N_API_KEY": clave_n8n, "N8N_URL": "http://127.0.0.1:5679"}),
        ("centro-web", [sys.executable, "-m", "centro.web"], {}),
        ("centro-tareas", [sys.executable, "-m", "centro.tareas"], {}),
    ]
    procesos = []
    for nombre, orden, extra in piezas:
        env = dict(base)
        env.update(extra)
        if nombre != "centro-n8n" and nombre != "n8n-simulado":
            env.pop("N8N_API_KEY", None)  # la clave de n8n solo la ve centro-n8n (§ A20.2)
        procesos.append((nombre, subprocess.Popen(orden, cwd=APP, env=env)))
        time.sleep(1.0)
    print("\nCentro de mando en local: http://127.0.0.1:8020/salud")
    print(f"Token de emisor «n8n» para esta sesión: {token_n8n}")
    print(f"Contraseña de esta sesión (POST /api/acceso/contrasena): {contrasena}")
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
