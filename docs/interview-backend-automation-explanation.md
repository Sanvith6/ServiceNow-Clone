# Interview Explanation: Backend + Automation Flow (ServiceNow-Style Infrastructure Request)

Use this as your interview narrative. It explains exactly what happens from frontend request to infrastructure creation and UI update, with code-backed details.

## 1) Project Goal You Should State First

I built a ServiceNow-style request fulfillment workflow where:
1. A user raises an EC2 provisioning request or an S3 bucket request.
2. The request must be manually approved.
3. Approval triggers an automation microservice.
4. Automation provisions the requested AWS resource in mock or real mode.
5. The frontend reflects final status and the created resource identifier.

This demonstrates controlled automation, approval gating, extensible fulfillment, and end-to-end traceability.

## 2) Services and Responsibilities

1. `ticket-service` (port 8000)
- Owns ticket lifecycle and state transitions.
- Serves the frontend UI.
- Validates and stores request records.
- Calls automation-service on approval.

2. `automation-service` (port 8001)
- Accepts only authenticated trigger calls (`x-api-key`).
- Runs fulfillment logic.
- Branches to EC2 or S3 based on request type.
- Calls back to ticket-service with success or failure and audit fields.

3. Shared constants
- Centralized request types, ticket states, and task states in `shared/constants.py`.

## 3) Frontend Request Path

Frontend file: `ticket-service/app/static/index.html`

### A) Create Ticket
1. User selects request type.
2. Browser sends:
```http
POST /tickets
Content-Type: application/json

{
  "request_type": "create_server",
  "instance_type": "t3.micro"
}
```
or
```http
POST /tickets
Content-Type: application/json

{
  "request_type": "create_bucket",
  "instance_type": "t3.micro"
}
```
3. `ticket-service` creates a ticket with:
- `status = pending_approval`
- `fulfillment_task_status = pending`
- timestamps (`requested_at`)
- empty `instance_id` and `bucket_name`
4. Frontend reloads `/tickets` and shows the new row.

### B) Approve Ticket
1. User clicks `Approve` on a row.
2. Browser sends:
```http
POST /tickets/{ticket_id}/approve
```
3. `ticket-service` validates current state is `pending_approval`.
4. It updates lifecycle:
- `status = approved` plus `approved_at`
- immediately to `status = in_progress`, `fulfillment_task_status = running`, `automation_triggered_at`
5. Then `ticket-service` sends trigger to automation-service:
```http
POST /automation/run
x-api-key: <AUTOMATION_API_KEY>

{
  "ticket_id": "REQ-101",
  "instance_type": "t3.micro",
  "request_type": "create_bucket"
}
```
6. Frontend reloads and shows ticket in progress.

## 4) Automation-Service Execution Path

Main entry: `automation-service/app/main.py`

1. Validates API key from header `x-api-key`.
2. Checks idempotency set `_processed`.
- if same `ticket_id` already completed, returns `duplicate_ignored`.
3. Calls `process_ticket(ticket_id, request_type, instance_type)`.

Worker logic: `automation-service/app/worker.py`

1. Reads `request_type`.
2. For `create_server`, calls `create_server(instance_type)`.
3. For `create_bucket`, calls `create_bucket(ticket_id)`.
4. On success, calls back ticket-service `PATCH /tickets/{id}` with:
- `status = completed`
- `instance_id` for EC2 or `bucket_name` for S3
- `fulfillment_task_status = success`
- `completed_at = timestamp`
5. On exception, callback sets:
- `status = failed`
- `fulfillment_task_status = failed`
- `error_reason = ExceptionType: message`

## 5) AWS Provisioning Logic (Real vs Mock)

File: `automation-service/app/aws_client.py`

### Mock mode (`USE_AWS=false`)
- EC2 returns generated fake ID like `i-mock123456`.
- S3 returns generated bucket name like `servicenow-req-101-a1b2c3d4e5`.
- No real AWS call is made.

### Real AWS mode (`USE_AWS=true`)
For both flows, the service reads AWS credentials from environment variables or the normal boto3 chain.

EC2 path:
1. Reads `AWS_REGION`
2. Reads `AWS_AMI_ID`.
3. Uses `boto3.client("ec2")`.
4. Calls `run_instances`.
5. Returns created `InstanceId`.

S3 path:
1. Reads `AWS_REGION`.
2. Generates a globally unique bucket name from the ticket id.
3. Uses `boto3.client("s3")`.
4. Calls `create_bucket` and `put_bucket_tagging`.
5. Returns created `bucket_name`.

## 6) How Frontend Gets Updated

Important interview point: frontend never talks directly to AWS.

1. Automation service patches ticket-service with `instance_id` or `bucket_name`.
2. Frontend periodically calls:
```http
GET /tickets
```
3. Table rendering shows the appropriate resource column value based on request type.

So when callback writes `instance_id` or `bucket_name`, UI shows it automatically on next refresh or poll.

## 7) End-to-End State Machine You Can Recite

Ticket state:
`pending_approval -> approved -> in_progress -> completed | failed`

Fulfillment task state:
`pending -> running -> success | failed`

Audit fields maintained:
- `requested_at`
- `approved_at`
- `automation_triggered_at`
- `completed_at`
- `error_reason` on failure

This gives observability and supports incident-style audit trails.

## 8) Security and Reliability Points to Mention

1. Automation endpoint is protected using API key header.
2. Approval is mandatory before automation starts.
3. Idempotency guard prevents duplicate processing for same ticket.
4. Failure handling writes explicit reason back into ticket.
5. Mock mode allows deterministic demos and safe testing.
6. S3 bucket names are generated uniquely to avoid global name collisions.

## 9) Suggested Interview Script

I designed this as two microservices. The ticket-service owns request intake and approval workflow, and the automation-service owns infrastructure execution.  

From UI, user creates either a `create_server` or `create_bucket` request, which stores a ticket as `pending_approval`. When approver clicks approve, ticket-service moves it to `in_progress` and calls automation-service with ticket context and API key.  

Automation-service validates the key, ensures idempotency, then calls an AWS adapter. In mock mode it returns deterministic resource identifiers. In AWS mode it either runs EC2 `RunInstances` for server requests or creates an S3 bucket with a globally unique name for bucket requests.  

After provisioning, automation-service does a callback patch to ticket-service with `completed` status, the created resource identifier, task success, and completion timestamp. If provisioning fails, it patches `failed` and stores a clear `error_reason`.  

Frontend is simple: it keeps reading `/tickets` and renders the returned resource, so the created instance or bucket appears automatically once callback update is written.

## 10) Strong Q&A Answers

1. Why split services?
- Separation of concerns: request workflow and infrastructure execution scale independently and fail independently.

2. How did you avoid duplicate provisioning?
- Idempotency guard in automation-service using processed ticket IDs.

3. How do you support multiple resource types without changing the approval flow?
- I pass `request_type` into the automation layer and branch inside the worker while keeping the ticket lifecycle identical.

4. How do you prove operational visibility?
- Explicit lifecycle states plus timestamped audit fields and error reason.

5. How production-ready is this?
- Core pattern is production-grade, but the in-memory DB should be replaced and async queue or retries should be added.

## 11) File Map for Technical Discussion

- `ticket-service/app/static/index.html`: frontend request type selection, polling, and table update.
- `ticket-service/app/routes/tickets.py`: create, list, get, and patch ticket APIs.
- `ticket-service/app/routes/approvals.py`: approval and trigger automation call.
- `automation-service/app/main.py`: auth, idempotency, and run endpoint.
- `automation-service/app/worker.py`: success and failure orchestration and callback.
- `automation-service/app/aws_client.py`: mock and real AWS EC2 or S3 creation logic.
- `automation-service/app/ticket_client.py`: callback patch to ticket-service.
- `shared/constants.py`: canonical request and lifecycle constants.
