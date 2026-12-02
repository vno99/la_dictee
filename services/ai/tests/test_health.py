from fastapi.testclient import TestClient
from app.main import app


def test_health_reports_status_and_cuda_flag():
    r = TestClient(app).get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert isinstance(body["cuda"], bool)


def test_health_reports_cuda_flag_without_gpu(monkeypatch):
    monkeypatch.setattr("torch.cuda.is_available", lambda: False)
    from app.main import app as fresh_app

    assert TestClient(fresh_app).get("/health").json()["cuda"] is False