from enum import Enum

from sqlmodel import SQLModel, Field


class Role(str, Enum):
    ANALYST = "ANALYST"
    REVIEWER = "REVIEWER"
    REVIEW_MANAGER = "REVIEW_MANAGER"


class Employee(SQLModel, table=True):
    employee_id: str = Field(default=None, primary_key=True)
    first_name: str
    last_name: str
    email: str
    role: Role