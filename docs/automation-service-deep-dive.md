# Automation-Service Deep Dive (File-by-File + Trigger Flow)

This document explains:
1. What each file in `automation-service` does.
2. How automation is triggered from backend approval.
3. The exact request/response and status transition flow.
4. How both EC2 and S3 fulfillment paths are handled.

## 1) What Is `automation-service`?

`automation-service` is the fulfillment microservice.  
It receives a validated trigger from `ticket-service`, provisions either a server or an S3 bucket, then calls back to `ticket-service` to update ticket state.

## 2) How It Is Triggered From Backend

Trigger starts in `ticket-service/app/routes/approvals.py` when this endpoint is called:

```http
POST /tickets/{ticket_id}/approve
```

After approval validation, `ticket-service` sends a backend-to-backend call:

```python
automation_url = os.getenv("AUTOMATION_URL", "http://localhost:8001/automation/run")
api_key = os.getenv("AUTOMATION_API_KEY", "local-dev-key")
payload = {
    "ticket_id": ticket_id,
    "instance_type": found["instance_type"],
    "request_type": found["request_type"],
}

async with httpx.AsyncClient(timeout=10.0) as client:
    resp = await client.post(
        automation_url,
        json=payload,
        headers={"x-api-key": api_key},
    )
    resp.raise_for_status()
```

So `automation-service` is not triggered directly by frontend; it is triggered by backend approval logic.

## 3) API Entry in Automation-Service

Main API endpoint is in `automation-service/app/main.py`:

```python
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
```

This endpoint handles:
1. API key authentication.
2. Idempotency guard (`_processed` set).
3. Hand-off to worker logic.
4. Success or duplicate response.

## 4) File-by-File Explanation

### `automation-service/app/main.py`

Role:
1. Creates FastAPI app.
2. Exposes `/health`.
3. Exposes `/automation/run`.
4. Validates `x-api-key`.
5. Prevents duplicate processing using `_processed`.
6. Calls worker (`process_ticket`).

Why important:
- This is the control gateway for automation execution.

---

### `automation-service/app/schemas.py`

Role:
Defines request/response models for `/automation/run`.

```python
class AutomationRunRequest(BaseModel):
    ticket_id: str = Field(min_length=4)
    request_type: str = REQUEST_TYPE_CREATE_SERVER
    instance_type: str = "t3.micro"

class AutomationRunResponse(BaseModel):
    ticket_id: str
    status: str
    instance_id: str | None = None
    bucket_name: str | None = None
    note: str | None = None
```

Why important:
- Enforces payload shape and minimum validation.
- Carries both the incoming request type and the resulting resource identifier.

---

### `automation-service/app/worker.py`

Role:
Orchestrates fulfillment plus callback update.

Success path:
1. Reads `request_type`.
2. Calls `create_server(instance_type)` for EC2 requests.
3. Calls `create_bucket(ticket_id)` for S3 requests.
4. Calls ticket-service patch with:
   - `status = completed`
   - `instance_id` or `bucket_name`
   - `fulfillment_task_status = success`
   - `completed_at`

Failure path:
1. Catches exception.
2. Calls ticket-service patch with:
   - `status = failed`
   - `fulfillment_task_status = failed`
   - `error_reason`

Why important:
- Contains the fulfillment branching logic and closes the automation loop.

---

### `automation-service/app/aws_client.py`

Role:
Provision adapter with two fulfillment modes and two AWS runtime modes.

Supported request types:
1. EC2 server requests
2. S3 bucket requests

Runtime modes:
1. `USE_AWS=false` (mock mode)
- EC2 returns fake ID like `i-mock123456`.
- S3 returns generated unique bucket name without calling AWS.

2. `USE_AWS=true` (real mode)
- EC2 requires `AWS_AMI_ID` and calls boto3 `ec2.run_instances(...)`.
- S3 generates a unique bucket name and calls boto3 `s3.create_bucket(...)`.
- S3 also tags the bucket with `Name` and `CreatedAt`.

Bucket name generation:
- Pattern: `servicenow-<ticket-id>-<random-suffix>`
- Example: `servicenow-req-101-a1b2c3d4e5`

Why important:
- Decouples infrastructure-specific code from API and worker logic.

---

### `automation-service/app/ticket_client.py`

Role:
Callback client to update ticket-service via PATCH.

Main behavior:
1. Reads `TICKET_SERVICE_URL` (default `http://localhost:8000`).
2. Builds patch body dynamically.
3. Sends:
```http
PATCH /tickets/{ticket_id}
```
4. Raises exception if callback fails.

Why important:
- This is how automation result becomes visible in ticket UI.

---

### `automation-service/app/logger.py`

Role:
Provides reusable structured logger (timestamp + level + logger name + message).

Used by worker to log:
- completion with `ticket`, `instance_id`, and `bucket_name`
- failure with error reason

Why important:
- Gives audit trail in terminal logs during demo and interview explanation.

---

### `automation-service/app/__init__.py`

Role:
- Package marker.
- Enables module imports like `from app.worker import ...`.

---

### `automation-service/requirements.txt`

Dependencies:
1. `fastapi` and `uvicorn` for API server.
2. `httpx` for callback HTTP calls.
3. `pydantic` for model validation.
4. `boto3` for AWS EC2 and S3 provisioning.

## 5) End-to-End Sequence (Backend-Centric)

1. Frontend calls `POST /tickets/{id}/approve` on ticket-service.
2. ticket-service sets ticket to `approved` then `in_progress`.
3. ticket-service calls automation-service `POST /automation/run` with API key.
4. automation-service validates key and idempotency.
5. automation-service worker provisions EC2 or S3 depending on request type.
6. worker patches ticket-service with final status and `instance_id` or `bucket_name`.
7. frontend polls `GET /tickets` and shows updated resource details.

## 6) What to Say in Interview (Automation Focus)

I designed automation-service as the fulfillment boundary. It accepts only authenticated backend triggers, applies idempotency to avoid duplicate provisioning, and isolates provisioning logic in an adapter that supports mock and real AWS modes. The worker branches on request type so the same approval flow can provision either EC2 or S3. It always writes result back to ticket-service through callback PATCH, so UI status and created resource identifiers are driven from backend state, not frontend assumptions.

## 7) Trigger Payload and Callback Payload Examples

### Trigger sent by ticket-service for EC2

```json
{
  "ticket_id": "REQ-101",
  "request_type": "create_server",
  "instance_type": "t3.micro"
}
```

### Trigger sent by ticket-service for S3

```json
{
  "ticket_id": "REQ-102",
  "request_type": "create_bucket",
  "instance_type": "t3.micro"
}
```

### Success callback for EC2

```json
{
  "status": "completed",
  "instance_id": "i-0123456789abcdef0",
  "fulfillment_task_status": "success",
  "completed_at": "2026-03-12T12:34:56.123456+00:00"
}
```

### Success callback for S3

```json
{
  "status": "completed",
  "bucket_name": "servicenow-req-102-a1b2c3d4e5",
  "fulfillment_task_status": "success",
  "completed_at": "2026-03-12T12:34:56.123456+00:00"
}
```

### Failure callback sent by automation-service

```json
{
  "status": "failed",
  "error_reason": "ClientError: AWS was not able to validate the provided access credentials",
  "fulfillment_task_status": "failed"
}
```
