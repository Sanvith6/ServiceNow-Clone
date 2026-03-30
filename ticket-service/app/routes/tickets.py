from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException

from app import db
from app.schemas import CreateTicketRequest, Ticket, TicketPatch
from shared.constants import STATUS_PENDING_APPROVAL
from shared.constants import TASK_PENDING

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.post("", response_model=Ticket)
def create_ticket(payload: CreateTicketRequest) -> Ticket:
    created = db.create_ticket(
        {
            "request_type": payload.request_type,
            "instance_type": payload.instance_type,
            "status": STATUS_PENDING_APPROVAL,
            "fulfillment_task_status": TASK_PENDING,
            "instance_id": None,
            "bucket_name": None,
            "error_reason": None,
            "requested_at": datetime.now(UTC).isoformat(),
            "approved_at": None,
            "automation_triggered_at": None,
            "completed_at": None,
        }
    )
    return Ticket(**created)


@router.get("", response_model=list[Ticket])
def list_all_tickets() -> list[Ticket]:
    return [Ticket(**t) for t in db.list_tickets()]


@router.get("/{ticket_id}", response_model=Ticket)
def get_one_ticket(ticket_id: str) -> Ticket:
    found = db.get_ticket(ticket_id)
    if not found:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return Ticket(**found)


@router.patch("/{ticket_id}", response_model=Ticket)
def patch_ticket(ticket_id: str, patch: TicketPatch) -> Ticket:
    updates = patch.model_dump(exclude_none=True)
    updated = db.update_ticket(ticket_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return Ticket(**updated)
