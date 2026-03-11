from pydantic import BaseModel, Field


class AutomationRunRequest(BaseModel):
    ticket_id: str = Field(min_length=4)
    request_type: str = "create_server"
    instance_type: str = "t3.micro"


class AutomationRunResponse(BaseModel):
    ticket_id: str
    status: str
    instance_id: str | None = None
    note: str | None = None
