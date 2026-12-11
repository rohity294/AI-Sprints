from pydantic import BaseModel

from backend.repository.models.complaint_status import ComplaintStatus

class AgentRequest(BaseModel):
    complaint_id: str
    message: str


class AgentResponse(BaseModel):
    complaint_id: str
    status: ComplaintStatus
    message: str