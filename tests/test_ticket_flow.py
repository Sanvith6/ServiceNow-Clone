import importlib

from fastapi.testclient import TestClient

from conftest import load_ticket_service_app


def test_create_and_approve_ticket_to_completed(monkeypatch):
    app = load_ticket_service_app()
    approvals = importlib.import_module("app.routes.approvals")
    db = importlib.import_module("app.db")

    class _FakeResponse:
        def raise_for_status(self):
            return None

    class _FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url, json, headers):
            db.update_ticket(
                json["ticket_id"],
                {"status": "completed", "instance_id": "i-mock123456"},
            )
            return _FakeResponse()

    monkeypatch.setattr(approvals.httpx, "AsyncClient", lambda timeout: _FakeClient())

    client = TestClient(app)
    created = client.post(
        "/tickets",
        json={"request_type": "create_server", "instance_type": "t3.micro"},
    )
    assert created.status_code == 200
    ticket_id = created.json()["ticket_id"]

    approved = client.post(f"/tickets/{ticket_id}/approve")
    assert approved.status_code == 200

    final_ticket = client.get(f"/tickets/{ticket_id}")
    assert final_ticket.status_code == 200
    data = final_ticket.json()
    assert data["status"] == "completed"
    assert data["instance_id"] == "i-mock123456"
    assert data["bucket_name"] is None


def test_create_and_approve_bucket_ticket(monkeypatch):
    app = load_ticket_service_app()
    approvals = importlib.import_module("app.routes.approvals")
    db = importlib.import_module("app.db")

    class _FakeResponse:
        def raise_for_status(self):
            return None

    class _FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url, json, headers):
            assert json["request_type"] == "create_bucket"
            db.update_ticket(
                json["ticket_id"],
                {
                    "status": "completed",
                    "bucket_name": "servicenow-req-101-abc1234567",
                },
            )
            return _FakeResponse()

    monkeypatch.setattr(approvals.httpx, "AsyncClient", lambda timeout: _FakeClient())

    client = TestClient(app)
    created = client.post(
        "/tickets",
        json={"request_type": "create_bucket", "instance_type": "t3.micro"},
    )
    assert created.status_code == 200
    ticket_id = created.json()["ticket_id"]

    approved = client.post(f"/tickets/{ticket_id}/approve")
    assert approved.status_code == 200

    final_ticket = client.get(f"/tickets/{ticket_id}")
    assert final_ticket.status_code == 200
    data = final_ticket.json()
    assert data["status"] == "completed"
    assert data["instance_id"] is None
    assert data["bucket_name"] == "servicenow-req-101-abc1234567"
