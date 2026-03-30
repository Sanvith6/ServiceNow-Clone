from typing import Literal

from pydantic import BaseModel, Field

from shared.constants import (
    REQUEST_TYPE_CREATE_BUCKET,
    REQUEST_TYPE_CREATE_SERVER,
    STATUS_APPROVED,
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_IN_PROGRESS,
    STATUS_PENDING_APPROVAL,
    TASK_FAILED,
    TASK_PENDING,
    TASK_RUNNING,
    TASK_SUCCESS,
)


TicketStatus = Literal[
    STATUS_PENDING_APPROVAL,
    STATUS_APPROVED,
    STATUS_IN_PROGRESS,
    STATUS_COMPLETED,
    STATUS_FAILED,
]


FulfillmentTaskStatus = Literal[
    TASK_PENDING,
    TASK_RUNNING,
    TASK_SUCCESS,
    TASK_FAILED,
]


class CreateTicketRequest(BaseModel):
    request_type: Literal[REQUEST_TYPE_CREATE_SERVER, REQUEST_TYPE_CREATE_BUCKET] = (
        REQUEST_TYPE_CREATE_SERVER
    )
    instance_type: str = Field(default="t3.micro", min_length=3)


class Ticket(BaseModel):
    ticket_id: str
    request_type: str
    instance_type: str
    status: TicketStatus
    fulfillment_task_status: FulfillmentTaskStatus
    instance_id: str | None = None
    bucket_name: str | None = None
    error_reason: str | None = None
    requested_at: str
    approved_at: str | None = None
    automation_triggered_at: str | None = None
    completed_at: str | None = None


class TicketPatch(BaseModel):
    status: TicketStatus | None = None
    fulfillment_task_status: FulfillmentTaskStatus | None = None
    instance_id: str | None = None
    bucket_name: str | None = None
    error_reason: str | None = None
    approved_at: str | None = None
    automation_triggered_at: str | None = None
    completed_at: str | None = None
