
import logging

from backend.repository.models.employee import Employee
from sqlmodel import Session, select
from backend.exceptions.custom_exceptions import DataNotFoundException

logger = logging.getLogger(__name__)


class EmployeeRepository:
    '''
    Repository class for handling employee data.
    '''
    def __init__(self) -> None:
        pass

    def get_employee_by_id(self, db: Session, employee_id: str) -> Employee:
        '''
        Retrieves an employee by their ID.
        '''
        employee = db.get(Employee, employee_id)
        if employee is None:
            raise DataNotFoundException(f"Employee {employee_id!r} was not found.")
        logger.info("repository_operation operation=employee.get_by_id outcome=success")
        return employee
    
    def get_employee_by_role(self, db: Session, role: str) -> list[Employee]:
        '''
        Retrieves employees by their role.
        '''
        employees = db.exec(select(Employee).where(Employee.role == role)).all()
        if not employees:
            raise DataNotFoundException(f"No employees with role {role!r} were found.")
        logger.info("repository_operation operation=employee.get_by_role outcome=success")
        return list(employees)

    def get_all_employees(self, db: Session) -> list[Employee]:
        """Retrieves all employees."""
        employees = db.exec(select(Employee)).all()
        logger.info("repository_operation operation=employee.get_all outcome=success")
        return list(employees)

    def create_employee(self, db: Session, employee: Employee) -> Employee:
        """Persists a new employee."""
        db.add(employee)
        db.commit()
        db.refresh(employee)
        logger.info("repository_operation operation=employee.create outcome=success")
        return employee

    def update_employee(self, db: Session, employee: Employee) -> Employee:
        """Updates an existing employee."""
        existing_employee = self.get_employee_by_id(db, employee.employee_id)
        existing_employee.first_name = employee.first_name
        existing_employee.last_name = employee.last_name
        existing_employee.email = employee.email
        existing_employee.role = employee.role
        db.add(existing_employee)
        db.commit()
        db.refresh(existing_employee)
        logger.info("repository_operation operation=employee.update outcome=success")
        return existing_employee

    def delete_employee(self, db: Session, employee_id: str) -> Employee:
        """Deletes an employee by ID."""
        employee = self.get_employee_by_id(db, employee_id)
        db.delete(employee)
        db.commit()
        logger.info("repository_operation operation=employee.delete outcome=success")
        return employee