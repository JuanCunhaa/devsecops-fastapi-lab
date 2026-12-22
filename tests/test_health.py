def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_patients_returns_list(client, token):
    response = client.get("/patients", params={"name": "Ficticio"}, headers={"Authorization": "Bearer " + token})
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1
