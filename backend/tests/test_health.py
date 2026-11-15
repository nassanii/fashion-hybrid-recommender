# The health endpoint answers with 200, so the server is up and reachable
def test_health_returns_200(client):
    response = client.get("/health")
    assert response.status_code == 200


# models_ready is True, so the lifespan (triggered by `with TestClient` in conftest) loaded all the models
def test_health_models_are_loaded(client):
    response = client.get("/health")
    data = response.json()
    assert data["models_ready"] is True
