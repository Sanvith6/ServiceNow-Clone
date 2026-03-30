from pydantic import BaseModel, Field

from shared.constants import REQUEST_TYPE_CREATE_SERVER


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
