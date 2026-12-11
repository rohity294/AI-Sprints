from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from backend.repository.models import (
    Account,
    AccountStatus,
    AccountType,
    Category,
    Complaint,
    ComplaintHistory,
    ComplaintStatus,
    Customer,
    Employee,
    Priority,
    Role,
)


@dataclass
class ValidModelData:
    customer: Customer
    employee: Employee
    account: Account
    complaint: Complaint
    complaint_history: ComplaintHistory

_default_customer_id = "CST-customer-1"
_default_account_id = "account-1"
_default_complaint_id = "complaint-1"
_default_complaint_history_id = "history-1"
_default_employee_id = "employee-1"

def make_customer_model(
        customer_id: str = _default_customer_id,
        first_name: str = "John",
        last_name: str = "Doe",
        email: str = "john.doe@example.test",
        phone_number: str = "555-0100",
        customer_segment: str = "STANDARD",
        date_joined: datetime = datetime(2026, 1, 1, tzinfo=timezone.utc)
) -> Customer:
    return Customer(
        customer_id=customer_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        phone_number=phone_number,
        customer_segment=customer_segment,
        date_joined=date_joined,
    )


def make_employee_model(
        employee_id: str = _default_employee_id,
        first_name: str = "Alex",
        last_name: str = "Morgan",
        email: str = "alex.morgan@example.test",
        role: Role = Role.ANALYST,
) -> Employee:
    return Employee(
        employee_id=employee_id,
        first_name=first_name,
        last_name=last_name,
        email=email,
        role=role,
    )


def make_account_model(
        customer_id: str = _default_customer_id,
        account_id: str = _default_account_id,
        account_number: str = "0001",
        type: AccountType = AccountType.CHECKING,
        status: AccountStatus = AccountStatus.ACTIVE,
        balance: str = "2500.00",
        opened_date: datetime = datetime(2026, 1, 2, tzinfo=timezone.utc)
) -> Account:
    return Account(
        account_id=account_id,
        customer_id=customer_id,
        account_number=account_number,
        type=type,
        status=status,
        balance=balance,
        opened_date=opened_date,
    )


def make_complaint_model(
    complaint_id: str = _default_complaint_id,
    customer_id: str = _default_customer_id,
    account_id: str = _default_account_id,
    received_at: datetime = datetime(2026, 1, 3, tzinfo=timezone.utc),
    category: Category = Category.BILLING,
    priority: Priority = Priority.MEDIUM,
    status: ComplaintStatus = ComplaintStatus.IN_PROGRESS,
    customer_message: str = "Please review this billing question.",
    assigned_to: str = _default_employee_id,
) -> Complaint:
    return Complaint(
        complaint_id=complaint_id,
        customer_id=customer_id,
        account_id=account_id,
        received_at=received_at,
        category=category,
        priority=priority,
        status=status,
        customer_message=customer_message,
        assigned_to=assigned_to,
    )


def make_complaint_history_model(
    complaint_id: str = _default_complaint_id,
    changed_by: str = _default_employee_id,
    complaint_history_id: str = _default_complaint_history_id,
    old_status: ComplaintStatus = ComplaintStatus.OPEN,
    new_status: ComplaintStatus = ComplaintStatus.IN_PROGRESS,
    changed_at: datetime = datetime(2026, 1, 4, tzinfo=timezone.utc),
    comments: str = "Started review."
) -> ComplaintHistory:
    return ComplaintHistory(
        complaint_history_id=complaint_history_id,
        complaint_id=complaint_id,
        old_status=old_status,
        new_status=new_status,
        changed_at=changed_at,
        changed_by=changed_by,
        comments=comments,
    )


def make_complaint_request(
    customer_id: str = _default_customer_id,
    account_id: Optional[str] = None,
    received_at: datetime = datetime(2026, 1, 3, tzinfo=timezone.utc),
    category: str = "BILLING",
    customer_message: str = "Please review this billing question.",
) -> dict:
    return {
        "customer_id": customer_id,
        "account_id": account_id,
        "received_at": received_at.isoformat(),
        "category": category,
        "customer_message": customer_message,
    }


def make_complaint_update_request(
    new_status: str = "CLOSED",
    changed_by: str = _default_employee_id,
    comments: Optional[str] = "Review completed.",
) -> dict:
    return {
        "new_status": new_status,
        "changed_by": changed_by,
        "comments": comments,
    }


def make_valid_model_data() -> ValidModelData:
    customer = make_customer_model()
    employee = make_employee_model()
    account = make_account_model()
    complaint = make_complaint_model()
    complaint_history = make_complaint_history_model()

    return ValidModelData(
        customer=customer,
        employee=employee,
        account=account,
        complaint=complaint,
        complaint_history=complaint_history,
    )

def make_customer_request(
    first_name: str = "John",
    last_name: str = "Doe",
    email: str = "john.doe@example.test",
    phone_number: str = "5550100",
    customer_segment: str = "STANDARD"
) -> dict:
    customer_request = {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "phone_number": phone_number,
        "customer_segment": customer_segment,
    }
    return customer_request