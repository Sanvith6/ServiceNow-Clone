# ServiceNow-Style Infrastructure Request Automation

ServiceNow-style automation project that simulates enterprise ITSM fulfillment for two infrastructure request types:

1. User raises an EC2 server request or an S3 bucket request.
2. Request is manually approved.
3. Automation service triggers fulfillment.
4. Ticket is updated with final status, audit fields, and created resource details.

## Why This Project

- Demonstrates approval-gated infrastructure automation.
- Mimics a practical ServiceNow request-to-fulfillment flow.
- Supports both interview-safe mock mode and real AWS execution mode.
- Shows how a single request workflow can fulfill different AWS resource types.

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
    AS -->|EC2 request| EC2[(AWS EC2)]
    AS -->|S3 request| S3[(AWS S3)]
    AS -->|PATCH /tickets/:id| TS
    TS --> UI
```

## Workflow Lifecycle

```mermaid
stateDiagram-v2
    [*] --> pending_approval
    pending_approval --> approved: manual approve
    approved --> in_progress: trigger automation
    in_progress --> completed: EC2 instance or S3 bucket created
    in_progress --> failed: validation / trigger / AWS error
```

## Tech Stack

- Backend: FastAPI, Pydantic, httpx
- Cloud: AWS EC2 and AWS S3 via boto3
- Testing: pytest
- Runtime: Python 3.11

## Repository Layout

- `ticket-service/`: APIs, request state transitions, UI endpoint, in-memory request store
- `automation-service/`: automation API, worker logic, AWS adapter, callback updater
- `shared/`: constants shared across services
- `tests/`: ticket flow and automation behavior tests
- `docs/images/`: screenshots used in documentation

## Supported Request Types

- `create_server`: provisions an EC2 instance and stores `instance_id`
- `create_bucket`: provisions an S3 bucket with a globally unique generated name and stores `bucket_name`

Bucket naming pattern:

- `servicenow-<ticket-id>-<random-suffix>`
- Example: `servicenow-req-101-a1b2c3d4e5`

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
cd c:\project\ServiceNow\ticket-service
$env:PYTHONPATH="c:\project\ServiceNow"
$env:AUTOMATION_URL="http://localhost:8001/automation/run"
$env:AUTOMATION_API_KEY="local-dev-key"
C:\project\ServiceNow\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### Start automation-service (Terminal 2)

Mock mode:

```powershell
cd c:\project\ServiceNow\automation-service
$env:PYTHONPATH="c:\project\ServiceNow"
$env:AUTOMATION_API_KEY="local-dev-key"
$env:TICKET_SERVICE_URL="http://localhost:8000"
$env:USE_AWS="false"
C:\project\ServiceNow\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

AWS mode using environment variables:

```powershell
cd c:\project\ServiceNow\automation-service
$env:PYTHONPATH="c:\project\ServiceNow"
$env:AWS_ACCESS_KEY_ID="<your-access-key>"
$env:AWS_SECRET_ACCESS_KEY="<your-secret-key>"
$env:AWS_REGION="us-east-1"
Remove-Item Env:AWS_SESSION_TOKEN -ErrorAction SilentlyContinue
$env:AUTOMATION_API_KEY="local-dev-key"
$env:TICKET_SERVICE_URL="http://localhost:8000"
$env:USE_AWS="true"
C:\project\ServiceNow\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

Notes:

- `AWS_AMI_ID` is required only for `create_server` requests.
- `AWS_AMI_ID` is not required for `create_bucket` requests.
- If you use temporary AWS credentials, set `AWS_SESSION_TOKEN` as well.

Open UI:

- `http://localhost:8000/`

## API Endpoints

- `POST /tickets` create request
- `POST /tickets/{ticket_id}/approve` approve and trigger automation
- `GET /tickets` list requests
- `GET /tickets/{ticket_id}` get request details
- `PATCH /tickets/{ticket_id}` callback update endpoint used by automation-service
- `GET /health` service health

## Ticket Audit Fields

- `status`: `pending_approval -> approved -> in_progress -> completed|failed`
- `fulfillment_task_status`: `pending -> running -> success|failed`
- `requested_at`, `approved_at`, `automation_triggered_at`, `completed_at`
- `instance_id` for EC2 success
- `bucket_name` for S3 success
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
