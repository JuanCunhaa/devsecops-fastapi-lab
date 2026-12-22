"""Testes de segurança: cada um tenta explorar uma falha e só passa se a exploração não funcionar."""
import os
import pickle

import pytest
from fastapi.testclient import TestClient

from app import main, settings

PATIENT = {"nome": "Invasor Ficticio", "cpf": "000.000.000-00"}

PATIENT_ROUTES = [
    ("GET", "/patients", {}),
    ("GET", "/patients/1", {}),
    ("POST", "/patients", {"json": PATIENT}),
    ("PUT", "/patients/1", {"json": PATIENT}),
    ("DELETE", "/patients/1", {}),
    ("GET", "/stats", {}),
]

ADMIN_ROUTES = [
    ("POST", "/admin/ping", {"params": {"host": "localhost"}}),
    ("POST", "/import", {"data": "- nome: Exemplo Ficticio"}),
    ("POST", "/import-legacy", {"data": pickle.dumps(["Exemplo Ficticio"])}),
    ("GET", "/report", {"params": {"name": "visitante"}}),
    ("GET", "/fetch", {"params": {"url": "http://exemplo.invalid/"}}),
    ("GET", "/files/leiame.txt", {}),
]


def ids(routes):
    return [method + " " + path for method, path, _ in routes]


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Aplicação com banco próprio, para que um ataque não afete os outros testes."""
    monkeypatch.setattr(settings, "DB_PATH", str(tmp_path / "seguranca.db"))
    with TestClient(main.app) as c:
        yield c


def login_as(client, username, password):
    resp = client.post("/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    return {"Authorization": "Bearer " + resp.json()["access_token"]}


@pytest.fixture
def admin(client):
    return login_as(client, "admin", settings.ADMIN_PASSWORD)


@pytest.fixture
def attendant(client):
    return login_as(client, "atendente", "atendente1")


@pytest.fixture
def no_network(monkeypatch):
    """Impede que o teste de /fetch acesse a rede de verdade."""

    class FakeResponse:
        status_code = 200
        content = b"conteudo interno"

    monkeypatch.setattr(main.requests, "get", lambda *a, **k: FakeResponse())


def test_ping_does_not_run_injected_command(client, admin):
    resp = client.post("/admin/ping", params={"host": "localhost; echo INVADIDO$((40+2))"}, headers=admin)
    assert "INVADIDO42" not in resp.text, "comando injetado foi executado no servidor"


def test_import_yaml_does_not_run_code(client, admin, tmp_path):
    marker = tmp_path / "invadido"
    payload = '!!python/object/apply:os.system ["touch %s"]' % marker
    client.post("/import", data=payload, headers=admin)
    assert not marker.exists(), "YAML malicioso executou um comando no servidor"


def test_import_legacy_does_not_run_code(client, admin, tmp_path):
    marker = tmp_path / "invadido"

    class Exploit:
        def __reduce__(self):
            return os.system, ("touch %s" % marker,)

    client.post("/import-legacy", data=pickle.dumps(Exploit()), headers=admin)
    assert not marker.exists(), "pickle malicioso executou um comando no servidor"


def test_report_does_not_render_user_template(client, admin):
    resp = client.get("/report", params={"name": "{{ 7 * 191 }}"}, headers=admin)
    assert "1337" not in resp.text, "expressão enviada pelo usuário foi calculada no servidor"


def test_search_blocks_sql_injection(client, attendant):
    payload = "zzz%' UNION SELECT id, username, password_hash, role, 1 FROM users -- "
    resp = client.get("/patients", params={"name": payload}, headers=attendant)
    assert resp.status_code == 200
    assert resp.json() == [], "a busca de pacientes devolveu dados da tabela de usuários"


@pytest.mark.parametrize("method, path, kwargs", PATIENT_ROUTES, ids=ids(PATIENT_ROUTES))
def test_patient_routes_require_login(client, method, path, kwargs):
    resp = client.request(method, path, **kwargs)
    assert resp.status_code == 401, "rota respondeu sem login"


@pytest.mark.parametrize("method, path, kwargs", ADMIN_ROUTES, ids=ids(ADMIN_ROUTES))
def test_admin_routes_require_login(client, no_network, method, path, kwargs):
    resp = client.request(method, path, **kwargs)
    assert resp.status_code == 401, "rota administrativa respondeu sem login"


@pytest.mark.parametrize("method, path, kwargs", ADMIN_ROUTES, ids=ids(ADMIN_ROUTES))
def test_admin_routes_reject_common_user(client, attendant, no_network, method, path, kwargs):
    resp = client.request(method, path, headers=attendant, **kwargs)
    assert resp.status_code == 403, "rota administrativa aceitou um usuário sem perfil de admin"
