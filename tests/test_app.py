import pytest
from fastapi.testclient import TestClient

from ragdoc.app import create_app


@pytest.fixture(scope="module")
def client(docs_dir):
    return TestClient(create_app(docs_dir))


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["documents"] >= 11 and body["mode"] == "extraits"  # 12 avec la photo (OCR)


def test_ask_returns_answer_with_sources(client):
    body = client.post("/api/ask", json={"question": "Où se trouve la vanne générale d'eau ?"}).json()
    assert body["status"] == "trouvee"
    assert "niveau -1" in body["text"] and body["sources"][0]["doc"] == "07_PLOMBERIE_fuite_eau.docx"


def test_question_validation(client):
    assert client.post("/api/ask", json={"question": ""}).status_code == 422
    assert client.post("/api/ask", json={"question": "x" * 501}).status_code == 422
    assert client.post("/api/ask", json={"question": "valide ?", "top_k": 50}).status_code == 422


def test_only_indexed_documents_can_be_opened(client):
    assert client.get("/documents/07_PLOMBERIE_fuite_eau.docx").status_code == 200
    assert client.get("/documents/secret.txt").status_code == 404
    assert client.get("/documents/..%2F..%2Fetc%2Fpasswd").status_code == 404


def test_home_page(client):
    r = client.get("/")
    assert r.status_code == 200 and "Assistant de documentation technique" in r.text
