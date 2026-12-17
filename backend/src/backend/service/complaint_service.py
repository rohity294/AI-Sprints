
import logging
import datetime
from decimal import Decimal
from typing import Optional
import uuid

from backend.exceptions.custom_exceptions import ForbiddenRoleException, InvalidTransitionException
from backend.exceptions.exception_types import ExceptionTypes
from backend.repository.models.complaint import Complaint
from backend.schemas.complaint_schemas import CreateComplaintRequest, UpdateComplaintRequest
from backend.repository.account_repository import AccountRepository
from backend.repository.complaint_history_repository import ComplaintHistoryRepository
from backend.repository.complaint_repository import ComplaintRepository
from backend.repository.complaint_history_repository import ComplaintHistoryRepository
from backend.repository.account_repository import AccountRepository
from backend.repository.employee_repository import EmployeeRepository
from backend.repository.models.account import Account
from backend.repository.models.complaint import Complaint
from backend.repository.models.complaint_history import ComplaintHistory
from backend.repository.models.complaint_status import ComplaintStatus
from backend.repository.models.employee import Employee, Role
from sqlmodel import UUID, Session

logger = logging.getLogger(__name__)


class ComplaintService:
    """
    Service class for handling complaint reviews.
    """
    STATUS_TRANSITION_PERMISSIONS = {
        "OPEN": ["ANALYST", "REVIEWER", "REVIEW_MANAGER"],
        "IN_PROGRESS": ["ANALYST", "REVIEWER", "REVIEW_MANAGER"],
        "UNDER_REVIEW": ["REVIEWER", "REVIEW_MANAGER"],
        "ESCALATED": ["REVIEW_MANAGER"],
        "CLOSED": ["REVIEW_MANAGER"]
    }

    TRANSACTION_APPROVAL_THRESHOLDS = {
        "LOW": 1000.00,
        "MEDIUM": 5000.00,
        "HIGH": 10000.00
    }

    VALID_STATUS_TRANSITIONS = {
        "OPEN": ["IN_PROGRESS", "ESCALATED", "UNDER_REVIEW"],
        "IN_PROGRESS": ["UNDER_REVIEW", "ESCALATED", "CLOSED"],
        "UNDER_REVIEW": ["IN_PROGRESS", "ESCALATED", "CLOSED"],
        "ESCALATED": ["CLOSED"],
        "CLOSED": []
    }

    def __init__(self):
        self.complaint_repository = ComplaintRepository()
        self.complaint_history_repository = ComplaintHistoryRepository()
        self.employee_repository = EmployeeRepository()
        self.account_repository = AccountRepository()

    def get_complaint_by_id(self, db: Session, complaint_id: str) -> Complaint:
        """Retrieve a complaint by its ID."""
        complaint = self.complaint_repository.get_complaint_by_id(db, complaint_id)
        logger.info("service_operation operation=complaint.get_by_id outcome=success")
        return complaint

    def get_single_complaint_change_item(self, db: Session, complaint_history_id: str) -> ComplaintHistory:
        """Retrieve a single complaint change item by its history ID."""
        history_item = self.complaint_history_repository.get_single_complaint_change_item(db, complaint_history_id)
        logger.info("service_operation operation=complaint_history.get_by_id outcome=success")
        return history_item

    def get_complaint_change_history(self, db: Session, complaint_id: str) -> list[ComplaintHistory]:
        """Retrieve the change history for a specific complaint by complaint ID."""
        history = self.complaint_history_repository.get_complaint_change_history_by_id(db, complaint_id)
        logger.info("service_operation operation=complaint_history.get_by_complaint_id outcome=success")
        return history

    def create_complaint(self, db: Session, complaint: CreateComplaintRequest) -> Complaint:
        complaint_model = Complaint(
            complaint_id="CMP-" + uuid.uuid4().hex,
            customer_id=complaint.customer_id,
            account_id=complaint.account_id,
            received_at=datetime.datetime.now(datetime.timezone.utc),
            category=complaint.category,
            status=ComplaintStatus.OPEN,
            customer_message=complaint.customer_message,
            priority=None, # TODO: Implement priority assignment logic based on complaint details
            assigned_to=self._assign_complaint(db, Role.ANALYST)
        )
        created_complaint = self.complaint_repository.create_complaint(db, complaint_model)
        logger.info("service_operation operation=complaint.create outcome=success")
        return created_complaint


    def update_complaint(self, db: Session, update_request: UpdateComplaintRequest, complaint_id: str) -> ComplaintHistory:
        complaint_model = self.complaint_repository.get_complaint_by_id(db, complaint_id)
        # employee_model = self.employee_repository.get_employee_by_id(db, complaint_model.assigned_to)

        # self._verify_role(complaint_model.status, employee_model.role)
        self._is_valid_status_transition(complaint_model.status, update_request.new_status)

        # Update the complaint status before committing the history record.
        old_status = complaint_model.status
        complaint_model.status = update_request.new_status
        complaint_model.outcome = update_request.outcome
        updated_complaint = self.complaint_repository.update_complaint(db, complaint_model)
        complaint_history = ComplaintHistory(
                    complaint_history_id="CSH-" + uuid.uuid4().hex,
                    complaint_id=complaint_model.complaint_id,
                    old_status=old_status,
                    new_status=updated_complaint.status,
                    changed_by=update_request.changed_by, # Can who is making the change be different from the assigned employee if needed
                    changed_at=datetime.datetime.now(datetime.timezone.utc),
                    comments=update_request.comments,
                    agent_recommendation=update_request.agent_recommendation,
                    agent_resolution_rationale=update_request.agent_resolution_rationale,
                    evidence_refs=update_request.evidence_refs,
                    verified_facts=update_request.verified_facts,
                    unresolved_claims=update_request.unresolved_claims,
                )
        created_history = self.complaint_history_repository.create_complaint_change_item(db, complaint_history)
        logger.info(
            "service_operation operation=complaint.update outcome=success old_status=%s new_status=%s",
            old_status,
            updated_complaint.status,
        )
        return created_history




    # Currently assigns the complaint to the first available employee with the specified role
    def _assign_complaint(self, db: Session, role: Role) -> str:
        employee = self.employee_repository.get_employee_by_role(db, role)[0]
        return employee.employee_id

    def _is_valid_status_transition(self, current_status: str, new_status: str):
        valid_transitions = self.VALID_STATUS_TRANSITIONS.get(current_status, [])
        if new_status not in valid_transitions:
            raise InvalidTransitionException(f"Invalid status transition from '{current_status}' to '{new_status}'.")
        return True

    def _verify_role(self, current_status: str, role: Role):
        allowed_roles = self.STATUS_TRANSITION_PERMISSIONS.get(current_status, [])
        if role not in allowed_roles:
            raise ForbiddenRoleException(f"Employee role '{role}' is not allowed to process '{current_status}' complaints.")
        return True

    def _is_medium_transaction(self, account: Account) -> bool:
        if ((Decimal(str(account.balance)) > self.TRANSACTION_APPROVAL_THRESHOLDS["MEDIUM"]) and
            (Decimal(str(account.balance)) <= self.TRANSACTION_APPROVAL_THRESHOLDS["HIGH"])):
            return True
        return False

    def _is_high_transaction(self, account: Account) -> bool:
        if Decimal(str(account.balance)) > self.TRANSACTION_APPROVAL_THRESHOLDS["HIGH"]:
            return True
        return False
        def get_all_complaints(self, db: Session) -> list[Complaint]:
                        return self.complaint_repository.get_all_complaints(db)
