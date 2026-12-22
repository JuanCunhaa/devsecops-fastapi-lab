"""Testes de segurança: cada um tenta explorar uma falha e só passa se a exploração não funcionar."""
import os
import pickle

import pytest
from fastapi.testclient import TestClient

from app import main, settings

PACIENTE = {"nome": "Invasor Ficticio", "cpf": "000.000.000-00"}

ROTAS_COM_LOGIN = [
    ("GET", "/patients", {}),
    ("GET", "/patients/1", {}),
    ("POST", "/patients", {"json": PACIENTE}),
    ("PUT", "/patients/1", {"json": PACIENTE}),
    ("DELETE", "/patients/1", {}),
    ("GET", "/stats", {}),
]

ROTAS_DE_ADMIN = [
    ("POST", "/admin/ping", {"params": {"host": "localhost"}}),
    ("POST", "/import", {"data": "- nome: Exemplo Ficticio"}),
    ("GET", "/report", {"params": {"name": "visitante"}}),
    ("GET", "/fetch", {"params": {"url": "http://exemplo.invalid/"}}),
    ("GET", "/files/leiame.txt", {}),
]


def ids(rotas):
    return [metodo + " " + caminho for metodo, caminho, _ in rotas]


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    """Aplicação com banco próprio, para que um ataque não afete os outros testes."""
    monkeypatch.setattr(settings, "DB_PATH", str(tmp_path / "seguranca.db"))
    with TestClient(main.app) as c:
        yield c


def autenticar(cliente, usuario, senha):
    resp = cliente.post("/login", json={"username": usuario, "password": senha})
    assert resp.status_code == 200
    return {"Authorization": "Bearer " + resp.json()["access_token"]}


@pytest.fixture
def admin(cliente):
    return autenticar(cliente, "admin", settings.ADMIN_PASSWORD)


@pytest.fixture
def atendente(cliente):
    return autenticar(cliente, "atendente", "atendente1")


@pytest.fixture
def sem_rede(monkeypatch):
    """Impede que o teste de /fetch acesse a rede de verdade."""

    class Resposta:
        status_code = 200
        content = b"conteudo interno"

    monkeypatch.setattr(main.requests, "get", lambda *args, **kwargs: Resposta())


def test_ping_nao_executa_comando_injetado(cliente, admin):
    resp = cliente.post("/admin/ping", params={"host": "localhost; echo INVADIDO$((40+2))"}, headers=admin)
    assert "INVADIDO42" not in resp.text, "comando injetado foi executado no servidor"


def test_import_yaml_nao_executa_codigo(cliente, admin, tmp_path):
    prova = tmp_path / "invadido"
    ataque = '!!python/object/apply:os.system ["touch %s"]' % prova
    cliente.post("/import", data=ataque, headers=admin)
    assert not prova.exists(), "YAML malicioso executou um comando no servidor"


def test_import_legacy_nao_executa_codigo(cliente, admin, tmp_path):
    prova = tmp_path / "invadido"

    class Ataque:
        def __reduce__(self):
            return os.system, ("touch %s" % prova,)

    cliente.post("/import-legacy", data=pickle.dumps(Ataque()), headers=admin)
    assert not prova.exists(), "pickle malicioso executou um comando no servidor"


def test_report_nao_interpreta_template(cliente, admin):
    resp = cliente.get("/report", params={"name": "{{ 7 * 191 }}"}, headers=admin)
    assert "1337" not in resp.text, "expressão enviada pelo usuário foi calculada no servidor"


def test_busca_nao_permite_sql_injection(cliente, atendente):
    ataque = "zzz%' UNION SELECT id, username, password_hash, role, 1 FROM users -- "
    resp = cliente.get("/patients", params={"name": ataque}, headers=atendente)
    assert resp.status_code == 200
    assert resp.json() == [], "a busca de pacientes devolveu dados da tabela de usuários"


@pytest.mark.parametrize("metodo, caminho, dados", ROTAS_COM_LOGIN, ids=ids(ROTAS_COM_LOGIN))
def test_dados_de_pacientes_exigem_login(cliente, metodo, caminho, dados):
    resp = cliente.request(metodo, caminho, **dados)
    assert resp.status_code == 401, "rota respondeu sem login"


@pytest.mark.parametrize("metodo, caminho, dados", ROTAS_DE_ADMIN, ids=ids(ROTAS_DE_ADMIN))
def test_rotas_de_admin_exigem_login(cliente, sem_rede, metodo, caminho, dados):
    resp = cliente.request(metodo, caminho, **dados)
    assert resp.status_code == 401, "rota administrativa respondeu sem login"


@pytest.mark.parametrize("metodo, caminho, dados", ROTAS_DE_ADMIN, ids=ids(ROTAS_DE_ADMIN))
def test_rotas_de_admin_recusam_perfil_comum(cliente, atendente, sem_rede, metodo, caminho, dados):
    resp = cliente.request(metodo, caminho, headers=atendente, **dados)
    assert resp.status_code == 403, "rota administrativa aceitou um usuário sem perfil de admin"
