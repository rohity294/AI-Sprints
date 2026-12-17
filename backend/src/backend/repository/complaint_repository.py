
import logging

from backend.exceptions.exception_types import ExceptionTypes
from sqlmodel import Session, col, select, update
from backend.exceptions.custom_exceptions import DataNotFoundException

from backend.repository.models.complaint import Complaint

logger = logging.getLogger(__name__)


class ComplaintRepository:
    """Repository for complaint data."""

    def __init__(self) -> None:
        pass

    def create_complaint(self, db: Session, complaint: Complaint) -> Complaint:
        db.add(complaint)
        db.commit()
        db.refresh(complaint)
        logger.info("repository_operation operation=complaint.create outcome=success")
        return complaint

    def get_complaint_by_id(self, db: Session, complaint_id: str) -> Complaint:
        statement = select(Complaint).where(Complaint.complaint_id == complaint_id)
        complaint = db.exec(statement).first()
        if complaint is None:
            raise DataNotFoundException(f"Complaint {complaint_id!r} was not found.")
        logger.info("repository_operation operation=complaint.get_by_id outcome=success")
        return complaint

    def update_complaint(self, db: Session, complaint: Complaint) -> Complaint:
        statement = select(Complaint).where(Complaint.complaint_id == complaint.complaint_id)
        existing_complaint = db.exec(statement).first()
        if existing_complaint is None:
            raise DataNotFoundException(f"Complaint {complaint.complaint_id!r} was not found.")
        existing_complaint = complaint
        db.add(existing_complaint)
        db.commit()
        db.refresh(existing_complaint)
        logger.info("repository_operation operation=complaint.update outcome=success")
        return existing_complaint
        def get_all_complaints(self, db: Session) -> list[Complaint]:
                    complaints = list(db.exec(select(Complaint)).all())
                    logger.info("repository_operation operation=complaint.get_all outcome=success")
			return list(db.exec(select(Complaint)).all())
