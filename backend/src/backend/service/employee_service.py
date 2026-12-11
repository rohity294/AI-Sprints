import logging
import uuid

from backend.repository.employee_repository import EmployeeRepository
from backend.repository.models.employee import Employee, Role
from sqlmodel import Session

logger = logging.getLogger(__name__)


class EmployeeService:
    """Service class for handling employee operations."""

    def __init__(self) -> None:
        self.employee_repository = EmployeeRepository()

    def create_employee(self, db: Session, employee: Employee) -> Employee:
        employee_model = Employee(
            employee_id="EMP-" + uuid.uuid4().hex,
            first_name=employee.first_name,
            last_name=employee.last_name,
            email=employee.email,
            role=employee.role,
        )
        created_employee = self.employee_repository.create_employee(db, employee_model)
        logger.info("service_operation operation=employee.create outcome=success")
        return created_employee

    def get_employee_by_id(self, db: Session, employee_id: str) -> Employee:
        employee = self.employee_repository.get_employee_by_id(db, employee_id)
        logger.info("service_operation operation=employee.get_by_id outcome=success")
        return employee

    def get_employee_by_role(self, db: Session, role: Role) -> list[Employee]:
        employees = self.employee_repository.get_employee_by_role(db, role)
        logger.info("service_operation operation=employee.get_by_role outcome=success")
        return employees

    def get_all_employees(self, db: Session) -> list[Employee]:
        employees = self.employee_repository.get_all_employees(db)
        logger.info("service_operation operation=employee.get_all outcome=success")
        return employees

    def update_employee(self, db: Session, employee: Employee) -> Employee:
        updated_employee = self.employee_repository.update_employee(db, employee)
        logger.info("service_operation operation=employee.update outcome=success")
        return updated_employee

    def delete_employee(self, db: Session, employee_id: str) -> Employee:
        deleted_employee = self.employee_repository.delete_employee(db, employee_id)
        logger.info("service_operation operation=employee.delete outcome=success")
        return deleted_employee