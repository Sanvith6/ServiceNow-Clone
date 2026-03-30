# Architecture Design

## Objective

Design a lightweight ServiceNow-style fulfillment system where approval of an infrastructure request triggers automated provisioning and updates the originating ticket with final results.

Supported request types:

- `create_server` for EC2 provisioning
- `create_bucket` for S3 bucket provisioning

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
        EC2[(AWS EC2 API)]
        S3[(AWS S3 API)]
    end

    UI --> TS
    TS --> DB
    TS -->|POST /automation/run| AS
    AS --> WK
    WK --> EC2
    WK --> S3
    WK -->|PATCH /tickets/:id| TS
```

## Request Processing Sequence

```mermaid
sequenceDiagram
    participant User
    participant TicketService
    participant AutomationService
    participant Worker
    participant AWS

    User->>TicketService: POST /tickets (create_server or create_bucket)
    TicketService-->>User: ticket_id, pending_approval

    User->>TicketService: POST /tickets/:id/approve
    TicketService->>TicketService: status=approved -> in_progress
    TicketService->>AutomationService: POST /automation/run
    AutomationService->>Worker: process_ticket(id, request_type, instance_type)
    alt create_server
        Worker->>AWS: RunInstances
        AWS-->>Worker: instance_id
        Worker->>TicketService: PATCH completed + instance_id
    else create_bucket
        Worker->>AWS: CreateBucket
        AWS-->>Worker: bucket_name
        Worker->>TicketService: PATCH completed + bucket_name
    end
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
- `request_type`: `create_server` or `create_bucket`
- `instance_type`: requested EC2 type, ignored for S3 fulfillment
- `status`: ticket lifecycle state
- `fulfillment_task_status`: automation lifecycle state
- `requested_at`, `approved_at`, `automation_triggered_at`, `completed_at`
- `instance_id`: set on EC2 success
- `bucket_name`: set on S3 success
- `error_reason`: set on failure

## Key Design Decisions

- Split request management and fulfillment into separate services.
- Keep manual approval as a strict gate before provisioning.
- Use callback update from automation-service to close the loop.
- Add idempotency guard in automation-service to ignore duplicate runs.
- Support multiple request types behind the same approval workflow.
- Generate globally unique S3 bucket names using ticket id plus random suffix.
- Keep a mock provisioning mode for repeatable demos and testing.

## Reliability and Failure Handling

- If automation trigger call fails, ticket is marked `failed`.
- If AWS provisioning fails, worker updates ticket with error reason.
- API key validation protects automation trigger endpoint.
- Lifecycle fields preserve auditability for interview/demo explanation.
- Duplicate approve-trigger attempts are ignored by automation-service once completed.

## Security and Operational Notes

- Never commit AWS credentials to repository.
- Use environment variables or `aws configure` for credentials.
- For S3, use credentials with `s3:CreateBucket` and `s3:PutBucketTagging`.
- For EC2, use credentials with `ec2:RunInstances` and a valid `AWS_AMI_ID`.
- Rotate any key that was exposed during testing.

## Scale and Extension Paths

- Replace in-memory store with PostgreSQL/DynamoDB.
- Add async queue (SQS/RabbitMQ) between approval and automation execution.
- Add retry/backoff policy around AWS calls and callback PATCH.
- Add RBAC, approval policies, and notification hooks.
- Add more fulfillment types such as RDS, IAM users, or EBS volumes.
- Add observability stack: structured logs, metrics, tracing.
