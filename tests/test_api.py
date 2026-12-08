from fastapi.testclient import TestClient
from api.main import app
import api.main as main

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_summarize_rejects_file_over_limit(monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_SIZE_BYTES", 4)

    r = client.post(
        "/summarize",
        files={"file": ("large.txt", b"12345", "text/plain")},
    )

    assert r.status_code == 413
    assert "taille maximale" in r.json()["detail"]
