import hashlib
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
    return Config(db=str(tmp_path / "centro.db"), procesos=str(RAIZ_REPO / "config" / "procesos"),
                  emisores=str(RAIZ_REPO / "config" / "emisores.yaml"),
                  n8n_servicio_url="http://centro-n8n.prueba", n8n_servicio_token="interno")


@pytest.fixture
def app(config, reloj):
    return crear_app(config, reloj=reloj, tokens={k: sha(v) for k, v in TOKENS_CLARO.items()})


@pytest.fixture
def cliente(app):
    return app.test_client()
