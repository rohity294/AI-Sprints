

from datetime import datetime

from backend.repository.models.complaint import Category, Outcome
from backend.repository.models.complaint_status import ComplaintStatus
from pydantic import BaseModel, Field
from typing import Literal, Optional


class UpdateComplaintRequest(BaseModel):
    new_status: ComplaintStatus
    changed_by: str
    comments: Optional[str] = Field(default=None)
    agent_recommendation: str | None = None
    agent_resolution_rationale: str | None = None
    evidence_refs: list[str] | None = None
    verified_facts: list[str] | None = None
    unresolved_claims: list[str] | None = None
    outcome: Outcome | None = None

class CreateComplaintRequest(BaseModel):
    customer_id: str
    account_id: Optional[str] = Field(default=None)
    category: Category
    customer_message: str


class ReviewerResolutionRequest(BaseModel):
    changed_by: str
    final_outcome: Outcome
    comments: str = Field(min_length=1)