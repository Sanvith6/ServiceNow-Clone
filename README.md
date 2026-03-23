# ServiceNow-Style EC2 Request Automation 

ServiceNow-style automation project that simulates enterprise ITSM fulfillment:

1. User raises an EC2 provisioning request.
2. Request is manually approved.
3. Automation service triggers provisioning.
4. Ticket is updated with final status and audit fields.

## Why This Project

- Demonstrates approval-gated infrastructure automation.
- Mimics a practical ServiceNow request-to-fulfillment flow.
- Supports both interview-safe mock mode and real AWS execution mode.

## Demo Screens

### 1) Service Request UI

![Service Request UI](docs/images/ui-service-request-console.png)

### 2) Automation Service Execution

![Automation Service Terminal](docs/images/automation-service-terminal-success.png)

### 3) AWS EC2 Provisioned Instance

![AWS EC2 Instance Created](docs/images/aws-ec2-instance-created.png)

## High-Level Architecture

```mermaid
flowchart LR
    U[User / Analyst] --> UI[Service Request UI]
    UI --> TS[ticket-service :8000]
    TS -->|POST /automation/run| AS[automation-service :8001]
    AS -->|boto3 RunInstances| AWS[(AWS EC2)]
    AS -->|PATCH /tickets/:id| TS
    TS --> UI
```

## Workflow Lifecycle

```mermaid
stateDiagram-v2
    [*] --> pending_approval
    pending_approval --> approved: manual approve
    approved --> in_progress: trigger automation
    in_progress --> completed: EC2 provisioned
    in_progress --> failed: validation / trigger / AWS error
```

## Tech Stack

- Backend: FastAPI, Pydantic, httpx
- Cloud: AWS EC2 via boto3
- Testing: pytest
- Runtime: Python 3.11

## Repository Layout

- `ticket-service/`: APIs, request state transitions, UI endpoint, in-memory request store
- `automation-service/`: automation API, worker logic, AWS adapter, callback updater
- `shared/`: constants shared across services
- `tests/`: ticket flow and automation behavior tests
- `docs/images/`: screenshots used in documentation

## Local Setup

### Prerequisites

- Python 3.11
- PowerShell (Windows) or equivalent shell

### Install Dependencies

```powershell
cd c:\project\ServiceNow
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r ticket-service\requirements.txt
pip install -r automation-service\requirements.txt
pip install -r requirements-dev.txt
```

### Start ticket-service (Terminal 1)

```powershell
cd c:\project\ServiceNow
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH="c:\project\ServiceNow"
$env:AUTOMATION_URL="http://localhost:8001/automation/run"
$env:AUTOMATION_API_KEY="local-dev-key"
python -m uvicorn app.main:app --app-dir ticket-service --host 0.0.0.0 --port 8000
```

### Start automation-service (Terminal 2)

Mock mode:

```powershell
cd c:\project\ServiceNow
.\.venv\Scripts\Activate.ps1
$env:PYTHONPATH="c:\project\ServiceNow"
$env:AUTOMATION_API_KEY="local-dev-key"
$env:USE_AWS="false"
python -m uvicorn app.main:app --app-dir automation-service --host 0.0.0.0 --port 8001
```

AWS mode:

```powershell
$env:AUTOMATION_API_KEY="local-dev-key"
$env:USE_AWS="true"
$env:AWS_REGION="us-east-1"
$env:AWS_DEFAULT_REGION="us-east-1"
$env:AWS_AMI_ID="ami-xxxxxxxxxxxxxxxxx"
python -m uvicorn app.main:app --app-dir automation-service --host 0.0.0.0 --port 8001
```

Open UI:

- `http://localhost:8000/`

## API Endpoints

- `POST /tickets` create request
- `POST /tickets/{ticket_id}/approve` approve and trigger automation
- `GET /tickets` list requests
- `GET /tickets/{ticket_id}` get request details
- `GET /health` service health

## Ticket Audit Fields

- `status`: `pending_approval -> approved -> in_progress -> completed|failed`
- `fulfillment_task_status`: `pending -> running -> success|failed`
- `requested_at`, `approved_at`, `automation_triggered_at`, `completed_at`
- `instance_id` on success
- `error_reason` on failure

## Validation

```powershell
cd c:\project\ServiceNow
.\.venv\Scripts\Activate.ps1
python -m pytest -q
```

## Notes

- This project is a ServiceNow-style automation simulation, not a full ServiceNow platform replacement.
- For detailed component and sequence design, see [architecture.md](architecture.md).
- If publishing publicly, review screenshots for account-specific details and redact if needed.
