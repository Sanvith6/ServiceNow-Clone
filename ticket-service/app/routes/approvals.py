import os
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, HTTPException

from app import db
from app.schemas import Ticket
from shared.constants import STATUS_APPROVED, STATUS_FAILED, STATUS_IN_PROGRESS, STATUS_PENDING_APPROVAL
from shared.constants import TASK_FAILED, TASK_RUNNING

router = APIRouter(prefix="/tickets", tags=["approvals"])


@router.post("/{ticket_id}/approve", response_model=Ticket)
async def approve_ticket(ticket_id: str) -> Ticket:
    found = db.get_ticket(ticket_id)
    if not found:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if found["status"] != STATUS_PENDING_APPROVAL:
        raise HTTPException(status_code=400, detail="Ticket is not pending approval")

    approved_at = datetime.now(UTC).isoformat()
    db.update_ticket(ticket_id, {"status": STATUS_APPROVED, "approved_at": approved_at})
    db.update_ticket(
        ticket_id,
        {
            "status": STATUS_IN_PROGRESS,
            "fulfillment_task_status": TASK_RUNNING,
            "automation_triggered_at": datetime.now(UTC).isoformat(),
        },
    )

    automation_url = os.getenv("AUTOMATION_URL", "http://localhost:8001/automation/run")
    api_key = os.getenv("AUTOMATION_API_KEY", "local-dev-key")
    payload = {
        "ticket_id": ticket_id,
        "instance_type": found["instance_type"],
        "request_type": found["request_type"],
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                automation_url,
                json=payload,
                headers={"x-api-key": api_key},
            )
            resp.raise_for_status()
    except Exception as exc:
        db.update_ticket(
            ticket_id,
            {
                "status": STATUS_FAILED,
                "fulfillment_task_status": TASK_FAILED,
                "error_reason": f"Automation trigger failed: {exc}",
            },
        )
        raise HTTPException(status_code=502, detail="Automation trigger failed") from exc

    updated = db.get_ticket(ticket_id)
    return Ticket(**updated)
