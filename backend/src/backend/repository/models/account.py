from enum import Enum

from sqlmodel import SQLModel, Field
from datetime import datetime


class AccountType(str, Enum):
    SAVINGS = "SAVINGS"
    CHECKING = "CHECKING"
    CREDIT = "CREDIT"


class AccountStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    CLOSED = "CLOSED"


class Account(SQLModel, table=True):
    account_id: str = Field(default=None, primary_key=True)
    customer_id: str = Field(foreign_key="customer.customer_id")
    account_number: str
    type: AccountType
    status: AccountStatus
    balance: str
    opened_date: datetime