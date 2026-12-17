from enum import Enum
from typing import Optional
from backend.repository.models.complaint_status import ComplaintStatus
from sqlmodel import SQLModel, Field
from datetime import datetime


class Category(str, Enum):
    ATM_ISSUE = "ATM_ISSUE"
    CARD_ISSUE = "CARD_ISSUE"
    CREDIT_CARD = "CREDIT_CARD"
    DEBIT_CARD = "DEBIT_CARD"
    FRAUD = "FRAUD"
    LOAN = "LOAN"
    MORTGAGE = "MORTGAGE"
    ONLINE_BANKING = "ONLINE_BANKING"
    SERVICE = "SERVICE"
    PRODUCT = "PRODUCT"
    BILLING = "BILLING"
    OTHER = "OTHER"


class Priority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class Outcome(str, Enum):
    UPHOLD = "UPHOLD"
    DECLINE = "DECLINE"

class Complaint(SQLModel, table=True):
    complaint_id: str = Field(default=None, primary_key=True)
    customer_id: str = Field(foreign_key="customer.customer_id", nullable=False)
    account_id: Optional[str] = Field(foreign_key="account.account_id", nullable=True)
    received_at: datetime
    category: Category
    priority: Optional[Priority]
    status: ComplaintStatus
    customer_message: str
    assigned_to: str = Field(foreign_key="employee.employee_id", default=None, nullable=False)
    outcome: Outcome | None = Field(default=None, nullable=True)