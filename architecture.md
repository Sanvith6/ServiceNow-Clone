# Architecture Design

## Objective

Design a lightweight ServiceNow-style fulfillment system where approval of a server request triggers automated EC2 provisioning and updates the originating ticket with final results.

## Component View

```mermaid
flowchart TB
    subgraph Presentation
        UI[Web UI<br/>/ and /ui]
    end

    subgraph Request Domain
        TS[ticket-service]
        DB[(In-memory ticket store)]
    end

    subgraph Fulfillment Domain
        AS[automation-service]
        WK[worker]
        AWS[(AWS EC2 API)]
    end

    UI --> TS
    TS --> DB
    TS -->|POST /automation/run| AS
    AS --> WK
    WK --> AWS
    WK -->|PATCH /tickets/{id}| TS
```

## Request Processing Sequence

```mermaid
sequenceDiagram
    participant User
    participant TicketService
    participant AutomationService
    participant Worker
    participant AWS

    User->>TicketService: POST /tickets (create_server)
    TicketService-->>User: ticket_id, pending_approval

    User->>TicketService: POST /tickets/{id}/approve
    TicketService->>TicketService: status=approved -> in_progress
    TicketService->>AutomationService: POST /automation/run
    AutomationService->>Worker: process_ticket(id, instance_type)
    Worker->>AWS: RunInstances
    AWS-->>Worker: instance_id
    Worker->>TicketService: PATCH /tickets/{id} completed + instance_id
    TicketService-->>User: completed
```

## Lifecycle Model

### Ticket Status

```text
pending_approval -> approved -> in_progress -> completed | failed
```

### Fulfillment Task Status

```text
pending -> running -> success | failed
```

## Data Contract (Ticket)

- `ticket_id`: unique request identifier (`REQ-xxx`)
- `request_type`: currently `create_server`
- `instance_type`: requested EC2 type
- `status`: ticket lifecycle state
- `fulfillment_task_status`: automation lifecycle state
- `requested_at`, `approved_at`, `automation_triggered_at`, `completed_at`
- `instance_id`: set on success
- `error_reason`: set on failure

## Key Design Decisions

- Split request management and fulfillment into separate services.
- Keep manual approval as a strict gate before provisioning.
- Use callback update from automation-service to close the loop.
- Add idempotency guard in automation-service to ignore duplicate runs.
- Keep a mock provisioning mode for repeatable demos and testing.

## Reliability and Failure Handling

- If automation trigger call fails, ticket is marked `failed`.
- If AWS provisioning fails, worker updates ticket with error reason.
- API key validation protects automation trigger endpoint.
- Lifecycle fields preserve auditability for interview/demo explanation.

## Security and Operational Notes

- Never commit AWS credentials to repository.
- Use env vars or `aws configure` for credentials.
- Use least-privilege IAM policies for production.
- Rotate any key that was exposed during testing.

## Scale and Extension Paths

- Replace in-memory store with PostgreSQL/DynamoDB.
- Add async queue (SQS/RabbitMQ) between approval and automation execution.
- Add retry/backoff policy around AWS calls and callback PATCH.
- Add RBAC, approval policies, and notification hooks.
- Add observability stack: structured logs, metrics, tracing.
