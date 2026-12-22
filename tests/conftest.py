import os
import secrets
import tempfile

# Banco temporário só para os testes (precisa ser definido antes de importar a aplicação).
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DB_PATH"] = _tmp.name
os.environ["ADMIN_PASSWORD"] = os.getenv("ADMIN_PASSWORD") or secrets.token_hex(16)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import settings  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def token(client):
    resp = client.post("/login", json={"username": "atendente", "password": "atendente1"})
    assert resp.status_code == 200
    return resp.json()["access_token"]


@pytest.fixture(scope="session")
def admin_token(client):
    resp = client.post("/login", json={"username": "admin", "password": settings.ADMIN_PASSWORD})
    assert resp.status_code == 200
    return resp.json()["access_token"]
