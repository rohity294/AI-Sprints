import logging

from sqlmodel import Session, select
from backend.repository.models.customer import Customer
from backend.exceptions.custom_exceptions import DatabaseException, DataNotFoundException
from backend.exceptions.exception_types import ExceptionTypes

logger = logging.getLogger(__name__)


class CustomerRepository:
    def __init__(self) -> None:
        pass
    
    def get_customer_by_id(self, db: Session, customer_id: str) -> Customer:
        customer = db.get(Customer, customer_id)
        if customer is None:
            raise DataNotFoundException(f"Customer {customer_id!r} was not found.")
        logger.info("repository_operation operation=customer.get_by_id outcome=success")
        return customer

    def get_customer_by_segment(self, db: Session, customer_segment: str) -> list[Customer]:
        """Retrieves customers by their segment."""
        customers = db.exec(
            select(Customer).where(Customer.customer_segment == customer_segment)
        ).all()
        if not customers:
            raise DataNotFoundException(
                f"No customers with segment {customer_segment!r} were found."
            )
        logger.info("repository_operation operation=customer.get_by_segment outcome=success")
        return list(customers)

    def create_customer(self, db: Session, customer: Customer) -> Customer:
        if not self._has_unique_email(db, customer.email):
            raise DatabaseException(ExceptionTypes.CONFLICT, 409, f"Email {customer.email!r} is already in use.")
        db.add(customer)
        db.commit()
        db.refresh(customer)
        logger.info("repository_operation operation=customer.create outcome=success")
        return customer

    def get_all_customers(self, db: Session) -> list[Customer]:
        customers = db.exec(select(Customer)).all()
        logger.info("repository_operation operation=customer.get_all outcome=success")
        return list(customers)

    def update_customer(self, db: Session, customer: Customer) -> Customer:
        """Updates an existing customer."""
        existing_customer = self.get_customer_by_id(db, customer.customer_id)
        if not self._has_unique_email(db, customer.email, customer.customer_id):
            raise DatabaseException(
                ExceptionTypes.CONFLICT,
                409,
                f"Email {customer.email!r} is already in use.",
            )
        existing_customer.first_name = customer.first_name
        existing_customer.last_name = customer.last_name
        existing_customer.email = customer.email
        existing_customer.phone_number = customer.phone_number
        existing_customer.customer_segment = customer.customer_segment
        db.add(existing_customer)
        db.commit()
        db.refresh(existing_customer)
        logger.info("repository_operation operation=customer.update outcome=success")
        return existing_customer

    def delete_customer(self, db: Session, customer_id: str) -> Customer:
        """Deletes a customer by ID."""
        customer = self.get_customer_by_id(db, customer_id)
        db.delete(customer)
        db.commit()
        logger.info("repository_operation operation=customer.delete outcome=success")
        return customer

    def _has_unique_email(
        self,
        db: Session,
        email: str,
        exclude_customer_id: str | None = None,
    ) -> bool:
        statement = select(Customer).where(Customer.email == email)
        if exclude_customer_id is not None:
            statement = statement.where(Customer.customer_id != exclude_customer_id)
        result = db.exec(statement).first()
        return result is None