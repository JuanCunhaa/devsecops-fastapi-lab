"""Testes de regressão: servem para conferir que as mudanças não quebraram a aplicação."""


def auth(token):
    return {"Authorization": "Bearer " + token}


def test_login_ok_returns_token(client):
    resp = client.post("/login", json={"username": "atendente", "password": "atendente1"})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_login_wrong_password_is_rejected(client):
    resp = client.post("/login", json={"username": "atendente", "password": "errada"})
    assert resp.status_code == 401


def test_me_requires_token(client):
    assert client.get("/me").status_code == 401


def test_me_returns_user_data(client, token):
    resp = client.get("/me", headers=auth(token))
    assert resp.status_code == 200
    assert resp.json()["sub"] == "atendente"
    assert resp.json()["role"] == "user"


def test_stats_has_counters(client, token):
    resp = client.get("/stats", headers=auth(token))
    assert resp.status_code == 200
    assert resp.json()["total"] >= 4
    assert resp.json()["menores"] >= 2


def test_patient_crud_flow(client, token):
    payload = {
        "nome": "Cadastro Teste Ficticio",
        "cpf": "999.999.999-99",
        "nascimento": "01/01/2010",
        "responsavel": "Responsavel Ficticio",
        "diagnostico": "observacao ficticia",
    }
    created = client.post("/patients", json=payload, headers=auth(token))
    assert created.status_code == 200
    patient_id = created.json()["id"]

    fetched = client.get("/patients/" + str(patient_id), headers=auth(token))
    assert fetched.status_code == 200
    assert fetched.json()["nome"] == payload["nome"]

    payload["nome"] = "Cadastro Teste Atualizado"
    updated = client.put("/patients/" + str(patient_id), json=payload, headers=auth(token))
    assert updated.status_code == 200
    assert client.get("/patients/" + str(patient_id), headers=auth(token)).json()["nome"] == "Cadastro Teste Atualizado"

    removed = client.delete("/patients/" + str(patient_id), headers=auth(token))
    assert removed.status_code == 200
    assert client.get("/patients/" + str(patient_id), headers=auth(token)).status_code == 404


def test_search_filters_by_name(client, token):
    resp = client.get("/patients", params={"name": "Aluno"}, headers=auth(token))
    assert resp.status_code == 200
    assert all("Aluno" in p["nome"] for p in resp.json())


def test_documents_endpoint_reads_sample_file(client, admin_token):
    resp = client.get("/files/leiame.txt", headers=auth(admin_token))
    assert resp.status_code == 200
    assert "ficticio" in resp.text.lower()


def test_ui_pages_are_served(client):
    assert "Entrar" in client.get("/ui/login.html").text
    assert client.get("/ui/painel.html").status_code == 200
    assert client.get("/ui/admin.html").status_code == 200
    assert client.get("/ui/js/app.js").status_code == 200
    assert client.get("/ui/css/style.css").status_code == 200


def test_root_redirects_to_login(client):
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code in (302, 307)
    assert resp.headers["location"].endswith("/ui/login.html")
