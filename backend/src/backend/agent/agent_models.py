

from attr import dataclass
from backend.rag.retrieval_service import RetrievedChunk
from typing import TypedDict, Literal
from pydantic import BaseModel, Field
from datetime import datetime
from backend.repository.models.complaint_status import ComplaintStatus
from sqlalchemy import Enum
from enum import Enum


@dataclass
class Customer(TypedDict):
    customer_id: str
    first_name: str
    last_name: str
    email: str

@dataclass
class Complaint(TypedDict):
    complaint_id: str
    customer_id: str
    account_id: str | None
    complaint_message: str
    status: ComplaintStatus
    complaint_category: str
    received_at: datetime
    assigned_to: str

@dataclass
class ComplaintHistory(TypedDict):
    complaint_id: str
    status: Literal["open", "closed", "pending"]
    updated_at: datetime
    comments: str | None

@dataclass
class Account(TypedDict):
    account_id: str
    customer_id: str
    account_type: Literal["savings", "checking", "credit"]
    date_created: datetime
    balance: float

@dataclass
class Reviewer(TypedDict):
    employee_id: str
    first_name: str
    last_name: str
    role: Literal["analyst", "reviewer", "review_manager"]

@dataclass
class CustomerInformation(TypedDict):
    customer: Customer
    account: Account | None
    reviewer: Reviewer | None
    complaint_history: list[ComplaintHistory]

@dataclass
class PolicyInformation(TypedDict):
    answer: str
    chunk_ids: list[str]
    chunks: list[RetrievedChunk]
    distance_scores: list[float]
    rerank_scores: list[float]
    rerank: bool

class AgentReviewStatus(str, Enum):
    HUMAN_REVIEW = "HUMAN_REVIEW" 
    IN_PROGRESS = "IN_PROGRESS"

class ReviewerDecision(BaseModel):
    employee_id: str
    status: Literal["OPEN", "IN_PROGRESS", "ESCALATED", "UNDER_REVIEW", "CLOSED"]
    final_outcome: Outcome
    comments: str = Field(min_length=1)

class Outcome(str, Enum):
    UPHOLD = "UPHOLD"
    DECLINE = "DECLINE"