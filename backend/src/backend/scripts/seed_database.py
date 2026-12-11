import argparse
from datetime import datetime, timezone

from backend.repository.models.complaint import Outcome
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, delete

from backend.repository.db_manager import engine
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


def seed_database(database_engine: Engine) -> None:
    """Replace existing model rows with a small, connected starter dataset."""
    SQLModel.metadata.create_all(database_engine)

    employees = [
        Employee(
            employee_id="EMP-ANALYST",
            first_name="Avery",
            last_name="Quinn",
            email="avery.quinn@example.test",
            role=Role.ANALYST,
        ),
        Employee(
            employee_id="EMP-REVIEWER",
            first_name="Morgan",
            last_name="Ellis",
            email="morgan.ellis@example.test",
            role=Role.REVIEWER,
        ),
        Employee(
            employee_id="EMP-REVIEW-MANAGER",
            first_name="Taylor",
            last_name="Brooks",
            email="taylor.brooks@example.test",
            role=Role.REVIEW_MANAGER,
        ),
    ]
    customer = Customer(
        customer_id="CST-001",
        first_name="Jordan",
        last_name="Lee",
        email="jordan.lee@example.test",
        phone_number="5550101",
        customer_segment="STANDARD",
        date_joined=datetime(2025, 1, 1, tzinfo=timezone.utc),
    )
    account = Account(
        account_id="ACC-001",
        customer_id=customer.customer_id,
        account_number="0000000001",
        type=AccountType.CHECKING,
        status=AccountStatus.ACTIVE,
        balance="1250.00",
        opened_date=datetime(2025, 1, 2, tzinfo=timezone.utc),
    )
    complaints = [
        Complaint(
            complaint_id="CMP-001",
            customer_id=customer.customer_id,
            account_id=account.account_id,
            received_at=datetime(2025, 2, 1, tzinfo=timezone.utc),
            category=Category.BILLING,
            priority=Priority.MEDIUM,
            status=ComplaintStatus.IN_PROGRESS,
            customer_message="Please review this billing question.",
            assigned_to="EMP-REVIEWER",
            outcome=Outcome.UPHOLD,
        ),
        Complaint(
            complaint_id="CMP-002",
            customer_id=customer.customer_id,
            account_id=account.account_id,
            received_at=datetime(2025, 2, 2, tzinfo=timezone.utc),
            category=Category.SERVICE,
            priority=Priority.HIGH,
            status=ComplaintStatus.ESCALATED,
            customer_message="Please investigate this service issue.",
            assigned_to="EMP-REVIEW-MANAGER",
            outcome=Outcome.DECLINE,
        ),
    ]
    complaint_histories = [
        ComplaintHistory(
            complaint_history_id="HIST-001",
            complaint_id="CMP-001",
            old_status=ComplaintStatus.OPEN,
            new_status=ComplaintStatus.UNDER_REVIEW,
            changed_at=datetime(2025, 2, 1, 1, tzinfo=timezone.utc),
            changed_by="EMP-ANALYST",
            comments="Review started.",
        ),
        ComplaintHistory(
            complaint_history_id="HIST-002",
            complaint_id="CMP-001",
            old_status=ComplaintStatus.UNDER_REVIEW,
            new_status=ComplaintStatus.IN_PROGRESS,
            changed_at=datetime(2025, 2, 1, 2, tzinfo=timezone.utc),
            changed_by="EMP-REVIEWER",
            comments="Investigation is in progress.",
            agent_recommendation="APPROVE",
            agent_resolution_rationale="The billing records support the customer's concern.",
            evidence_refs=["billing-statement-001", "account-activity-001"],
            verified_facts=[
                "A billing transaction appears on the customer's account.",
                "The customer reported a billing concern.",
            ],
            unresolved_claims=[],
        ),
        ComplaintHistory(
            complaint_history_id="HIST-003",
            complaint_id="CMP-002",
            old_status=ComplaintStatus.OPEN,
            new_status=ComplaintStatus.ESCALATED,
            changed_at=datetime(2025, 2, 2, 1, tzinfo=timezone.utc),
            changed_by="EMP-REVIEW-MANAGER",
            comments="Escalated for manager review.",
        ),
    ]

    with Session(database_engine) as session:
        with session.begin():
            for model in (ComplaintHistory, Complaint, Account, Customer, Employee):
                session.exec(delete(model))

            session.add_all(employees)
            session.add(customer)
            session.flush()

            session.add(account)
            session.flush()

            session.add_all(complaints)
            session.flush()

            session.add_all(complaint_histories)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clear and reseed the database configured for the backend."
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="confirm deletion of all existing rows in the model tables",
    )
    args = parser.parse_args()
    if not args.yes:
        parser.error("this command clears existing data; rerun with --yes to confirm")

    seed_database(engine)
    print("Database cleared and seeded successfully.")


if __name__ == "__main__":
    main()
