import os

from fastapi import FastAPI, Header, HTTPException

from app.schemas import AutomationRunRequest, AutomationRunResponse
from app.worker import process_ticket
from shared.constants import STATUS_COMPLETED

app = FastAPI(title="Automation Service", version="1.0.0")
_processed: set[str] = set()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "automation-service"}


@app.post("/automation/run", response_model=AutomationRunResponse)
async def run_automation(
    payload: AutomationRunRequest, x_api_key: str | None = Header(default=None)
) -> AutomationRunResponse:
    expected_key = os.getenv("AUTOMATION_API_KEY", "local-dev-key")
    if x_api_key != expected_key:
        raise HTTPException(status_code=401, detail="Invalid API key")

    if payload.ticket_id in _processed:
        return AutomationRunResponse(
            ticket_id=payload.ticket_id,
            status="duplicate_ignored",
            note="Ticket already processed",
        )

    status, instance_id, bucket_name = await process_ticket(
        ticket_id=payload.ticket_id,
        request_type=payload.request_type,
        instance_type=payload.instance_type,
    )

    if status == STATUS_COMPLETED:
        _processed.add(payload.ticket_id)
    return AutomationRunResponse(
        ticket_id=payload.ticket_id,
        status=status,
        instance_id=instance_id,
        bucket_name=bucket_name,
    )
