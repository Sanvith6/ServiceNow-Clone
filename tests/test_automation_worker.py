import os

from fastapi.testclient import TestClient

from conftest import load_automation_service_app


def test_automation_completes_and_is_idempotent(monkeypatch):
    os.environ["AUTOMATION_API_KEY"] = "test-key"
    app = load_automation_service_app()

    calls = {"count": 0}

    async def fake_process(ticket_id: str, request_type: str, instance_type: str):
        calls["count"] += 1
        assert request_type == "create_server"
        return "completed", "i-mock999999", None

    import app.main as main_module

    monkeypatch.setattr(main_module, "process_ticket", fake_process)

    client = TestClient(app)
    payload = {
        "ticket_id": "REQ-777",
        "request_type": "create_server",
        "instance_type": "t3.micro",
    }

    first = client.post("/automation/run", json=payload, headers={"x-api-key": "test-key"})
    assert first.status_code == 200
    assert first.json()["status"] == "completed"
    assert first.json()["instance_id"] == "i-mock999999"
    assert first.json()["bucket_name"] is None

    second = client.post("/automation/run", json=payload, headers={"x-api-key": "test-key"})
    assert second.status_code == 200
    assert second.json()["status"] == "duplicate_ignored"
    assert calls["count"] == 1


def test_automation_returns_bucket_name_for_bucket_request(monkeypatch):
    os.environ["AUTOMATION_API_KEY"] = "test-key"
    app = load_automation_service_app()

    async def fake_process(ticket_id: str, request_type: str, instance_type: str):
        assert ticket_id == "REQ-888"
        assert request_type == "create_bucket"
        assert instance_type == "t3.micro"
        return "completed", None, "servicenow-req-888-abc1234567"

    import app.main as main_module

    monkeypatch.setattr(main_module, "process_ticket", fake_process)

    client = TestClient(app)
    payload = {
        "ticket_id": "REQ-888",
        "request_type": "create_bucket",
        "instance_type": "t3.micro",
    }

    response = client.post("/automation/run", json=payload, headers={"x-api-key": "test-key"})
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["instance_id"] is None
    assert response.json()["bucket_name"] == "servicenow-req-888-abc1234567"
