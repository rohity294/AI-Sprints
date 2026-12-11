from typing import Optional

from backend.repository.models.complaint_status import ComplaintStatus
from sqlmodel import SQLModel, Field
from sqlalchemy import JSON
from datetime import datetime

class ComplaintHistory(SQLModel, table=True):
    complaint_history_id: str = Field(default=None, primary_key=True)
    complaint_id: str = Field(foreign_key="complaint.complaint_id")
    old_status: ComplaintStatus
    new_status: ComplaintStatus
    changed_at: datetime
    changed_by: str = Field(foreign_key="employee.employee_id")
    comments: Optional[str] = Field(default=None, nullable=True)
    agent_recommendation: str | None = None
    agent_resolution_rationale: str | None = None
    evidence_refs: list[str] | None = Field(default=None, sa_type=JSON)
    verified_facts: list[str] | None = Field(default=None, sa_type=JSON)
    unresolved_claims: list[str] | None = Field(default=None, sa_type=JSON)