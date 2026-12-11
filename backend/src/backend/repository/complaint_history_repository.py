
import logging

from sqlmodel import Session, col, select
from backend.exceptions.custom_exceptions import DatabaseException, DataNotFoundException
from backend.exceptions.exception_types import ExceptionTypes

from backend.repository.models.complaint_history import ComplaintHistory

logger = logging.getLogger(__name__)


class ComplaintHistoryRepository:
    """Repository for complaint history data."""

    def __init__(self) -> None:
        pass

    def get_single_complaint_change_item(self, db: Session, complaint_history_id: str) -> ComplaintHistory:
        statement = select(ComplaintHistory).where(ComplaintHistory.complaint_history_id == complaint_history_id)
        complaint_history = db.exec(statement).first()
        if complaint_history is None:
            raise DataNotFoundException(f"ComplaintHistory {complaint_history_id!r} was not found.")
        logger.info("repository_operation operation=complaint_history.get_by_id outcome=success")
        return complaint_history

    def create_complaint_change_item(self, db: Session, complaint_history: ComplaintHistory) -> ComplaintHistory:
        db.add(complaint_history)
        db.commit()
        db.refresh(complaint_history)
        logger.info("repository_operation operation=complaint_history.create outcome=success")
        return complaint_history    

    def get_complaint_change_history_by_id(self, db: Session, complaint_id: str) -> list[ComplaintHistory]:
        statement = select(ComplaintHistory).where(ComplaintHistory.complaint_id == complaint_id).order_by(col(ComplaintHistory.changed_at).desc())
        complaint_history_list = db.exec(statement).all()
        if not complaint_history_list:
            raise DataNotFoundException(f"ComplaintHistory for complaint {complaint_id!r} was not found.")
        logger.info("repository_operation operation=complaint_history.get_by_complaint_id outcome=success")
        return list(complaint_history_list)