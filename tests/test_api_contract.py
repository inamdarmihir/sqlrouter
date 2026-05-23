from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_structure():
    response = client.get('/health')
    assert response.status_code == 200
    body = response.json()
    assert {'status', 'sqlserver', 'qdrant', 'embedding_model', 'version'}.issubset(body.keys())


def test_query_validates_request_model():
    response = client.post('/query', json={})
    assert response.status_code == 422


def test_cache_invalidate_validates_request_model():
    response = client.post('/cache/invalidate', json={})
    assert response.status_code == 422
