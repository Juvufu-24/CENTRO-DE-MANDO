import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))

from centro.config import Config, RAIZ_REPO  # noqa: E402
from centro.web import crear_app  # noqa: E402

TOKENS_CLARO = {"n8n": "token-de-prueba-n8n", "portatil": "token-de-prueba-portatil",
                "rutina-formato": "token-de-prueba-rutina"}


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


class Reloj:
    def __init__(self, dt):
        self.dt = dt

    def __call__(self):
        return self.dt


@pytest.fixture
def reloj():
    return Reloj(datetime(2026, 11, 24, 3, 0, tzinfo=timezone.utc))


@pytest.fixture
def config(tmp_path):
    # La guía de los tests arranca siempre con noviembre cerrado, diga lo que diga el archivo de verdad.
    ciclo = tmp_path / "ciclo.yaml"
    real = (RAIZ_REPO / "config" / "ciclos" / "moneys-mensual.yaml").read_text(encoding="utf-8")
    ciclo.write_text(re.sub(r'(?m)^ultimo_cerrado: .*$', 'ultimo_cerrado: "2026-11"', real), encoding="utf-8")
    return Config(db=str(tmp_path / "centro.db"), ciclo=str(ciclo), procesos=str(RAIZ_REPO / "config" / "procesos"),
                  emisores=str(RAIZ_REPO / "config" / "emisores.yaml"),
                  n8n_servicio_url="http://centro-n8n.prueba", n8n_servicio_token="interno")


CLAVE_PRUEBA = "contraseña-de-prueba-de-veinte-o-mas"
_HASH = None


def _hash():
    global _HASH
    if _HASH is None:
        from centro.acceso import hash_clave
        _HASH = hash_clave(CLAVE_PRUEBA)
    return _HASH


@pytest.fixture
def app(config, reloj):
    return crear_app(config, reloj=reloj, tokens={k: sha(v) for k, v in TOKENS_CLARO.items()}, clave_hash=_hash())


@pytest.fixture
def anonimo(app):
    return app.test_client()


@pytest.fixture
def cliente(app):
    """Cliente con sesión abierta por contraseña."""
    c = app.test_client()
    r = c.post("/api/acceso/contrasena", json={"contrasena": CLAVE_PRUEBA})
    assert r.status_code == 200
    return c
