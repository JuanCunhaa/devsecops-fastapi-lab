"""Testes de segurança: cada um tenta explorar uma falha e só passa se a exploração não funcionar."""
import hashlib
import os
import pickle
import re
import time
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient

from app import database, main, settings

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
    main.login_attempts.clear()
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


INTERNAL_URLS = ["http://localhost:8000/health", "http://169.254.169.254/latest/meta-data/", "http://10.0.0.5/"]


def strings_in_settings():
    return re.findall(r'"([^"\n]+)"', Path(settings.__file__).read_text(encoding="utf-8"))


def bearer(payload, key):
    token = jwt.encode(payload, key, algorithm="HS256")
    return {"Authorization": "Bearer " + (token.decode() if isinstance(token, bytes) else token)}


@pytest.fixture
def requests_made(monkeypatch):
    calls = []

    class FakeResponse:
        status_code = 200
        content = b"conteudo interno"

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse()

    monkeypatch.setattr(main.requests, "get", fake_get)
    return calls


def test_admin_token_cannot_be_forged_with_key_from_source(client):
    for key in strings_in_settings():
        resp = client.get("/me", headers=bearer({"sub": "admin", "role": "admin"}, key))
        assert resp.status_code == 401, "token de administrador forjado com uma chave escrita no código"


def test_admin_password_is_not_in_source(client):
    for password in strings_in_settings():
        main.login_attempts.clear()
        resp = client.post("/login", json={"username": "admin", "password": password})
        assert resp.status_code == 401, "login de administrador com uma senha escrita no código"


def test_login_token_has_expiration(client, attendant):
    assert "exp" in client.get("/me", headers=attendant).json(), "token de login nunca expira"


def test_expired_token_is_rejected(client):
    payload = {"sub": "atendente", "role": "user", "exp": int(time.time()) - 60}
    resp = client.get("/me", headers=bearer(payload, settings.SECRET_KEY))
    assert resp.status_code == 401, "token vencido foi aceito"


def test_login_does_not_log_password(client, caplog):
    client.post("/login", json={"username": "atendente", "password": "senhaerrada"})
    assert "senhaerrada" not in caplog.text, "senha gravada no log"


def test_create_patient_does_not_log_personal_data(client, attendant, caplog):
    patient = {"nome": "Paciente Ficticio", "cpf": "123.123.123-12", "diagnostico": "diagnostico sigiloso"}
    assert client.post("/patients", json=patient, headers=attendant).status_code == 200
    assert not [value for value in patient.values() if value in caplog.text], "dados do paciente gravados no log"


def test_stored_password_is_not_plain_md5(client):
    conn = database.get_conn()
    stored = conn.execute("SELECT password_hash FROM users WHERE username = 'atendente'").fetchone()[0]
    conn.close()
    assert stored != hashlib.md5(b"atendente1").hexdigest(), "senha descoberta comparando o hash MD5"


def test_same_password_generates_different_hashes():
    hashes = {database.hash_password("senha-ficticia") for _ in range(2)}
    assert len(hashes) == 2, "senhas iguais geram o mesmo hash"


def test_greet_escapes_html(client):
    resp = client.get("/greet", params={"name": "<script>alert(1)</script>"})
    assert "<script>" not in resp.text, "script enviado pelo usuário foi devolvido na página"


@pytest.mark.parametrize("script", ["admin.js", "app.js", "painel.js"])
def test_screens_do_not_insert_raw_html(client, script):
    resp = client.get("/ui/js/" + script)
    assert resp.status_code == 200
    assert "innerHTML" not in resp.text, "tela insere dados na página como HTML"


@pytest.mark.parametrize("url", INTERNAL_URLS)
def test_fetch_blocks_internal_address(client, admin, requests_made, url):
    client.get("/fetch", params={"url": url}, headers=admin)
    assert requests_made == [], "servidor acessou um endereço interno"


def test_fetch_verifies_certificate(client, admin, requests_made):
    client.get("/fetch", params={"url": "https://93.184.216.34/"}, headers=admin)
    assert requests_made[0][1].get("verify", True) is True, "certificado do site não foi verificado"


def test_fetch_does_not_follow_redirects(client, admin, requests_made):
    client.get("/fetch", params={"url": "https://93.184.216.34/"}, headers=admin)
    assert requests_made[0][1].get("allow_redirects") is False, "redirecionamento pode levar a um endereço interno"


def test_reset_token_is_not_returned_to_requester(client):
    resp = client.post("/reset-token", params={"username": "admin"})
    assert not re.search(r"\d{6}", resp.text), "código de recuperação entregue a quem não fez login"


def test_login_limits_failed_attempts(client):
    codes = [client.post("/login", json={"username": "atendente", "password": "errada"}).status_code for _ in range(20)]
    assert 429 in codes, "20 senhas erradas seguidas sem nenhum bloqueio"


def test_missing_document_does_not_expose_error(client, admin):
    unsafe_client = TestClient(main.app, raise_server_exceptions=False)
    resp = unsafe_client.get("/files/inexistente.txt", headers=admin)
    assert resp.status_code == 404, "documento inexistente causou erro interno"


def test_other_origins_cannot_read_responses(client):
    resp = client.get("/health", headers={"Origin": "https://site-malicioso.example"})
    assert "access-control-allow-origin" not in resp.headers, "qualquer site pode ler as respostas da API"


def test_internal_error_does_not_expose_details(client, attendant, monkeypatch):
    def broken_connection():
        raise RuntimeError("detalhe interno")

    monkeypatch.setattr(main, "get_conn", broken_connection)
    resp = TestClient(main.app, raise_server_exceptions=False).get("/stats", headers=attendant)
    assert resp.status_code == 500
    assert "detalhe interno" not in resp.text, "erro interno exposto na resposta"


@pytest.mark.parametrize("header", ["content-security-policy", "x-content-type-options", "x-frame-options"])
def test_pages_send_security_headers(client, header):
    assert header in client.get("/ui/login.html").headers, "cabeçalho de segurança ausente"


def test_application_does_not_run_as_root():
    assert os.getuid() != 0, "aplicação executada como root"
