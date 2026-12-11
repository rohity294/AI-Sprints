
import logging

from backend.repository.customer_repository import CustomerRepository
from backend.repository.models.customer import Customer
from backend.schemas.customer_schema import CustomerRequest
from sqlmodel import Session
import datetime
import uuid

logger = logging.getLogger(__name__)


class CustomerService:
    def __init__(self) -> None:
        self.customer_repository = CustomerRepository()

    def create_customer(self, db: Session, customer: CustomerRequest) -> Customer:
        customer_model = Customer(
            customer_id="CUST-" + uuid.uuid4().hex,
            first_name=customer.first_name,
            last_name=customer.last_name,
            email=customer.email,
            phone_number=customer.phone_number,
            customer_segment=customer.customer_segment,
            date_joined=datetime.datetime.now(datetime.timezone.utc)
        )
        created_customer = self.customer_repository.create_customer(db, customer_model)
        logger.info("service_operation operation=customer.create outcome=success")
        return created_customer

    def get_customer_by_id(self, db: Session, customer_id: str) -> Customer:
        customer = self.customer_repository.get_customer_by_id(db, customer_id)
        logger.info("service_operation operation=customer.get_by_id outcome=success")
        return customer

    def get_customer_by_segment(self, db: Session, customer_segment: str) -> list[Customer]:
        customers = self.customer_repository.get_customer_by_segment(db, customer_segment)
        logger.info("service_operation operation=customer.get_by_segment outcome=success")
        return customers

    def get_all_customers(self, db: Session) -> list[Customer]:
        customers = self.customer_repository.get_all_customers(db)
        logger.info("service_operation operation=customer.get_all outcome=success")
        return customers

    def update_customer(
        self,
        db: Session,
        update_request: CustomerRequest,
        customer_id: str,
    ) -> Customer:
        customer = self.customer_repository.get_customer_by_id(db, customer_id)
        customer.first_name = update_request.first_name
        customer.last_name = update_request.last_name
        customer.email = update_request.email
        customer.phone_number = update_request.phone_number
        customer.customer_segment = update_request.customer_segment
        updated_customer = self.customer_repository.update_customer(db, customer)
        logger.info("service_operation operation=customer.update outcome=success")
        return updated_customer

    def delete_customer(self, db: Session, customer_id: str) -> Customer:
        deleted_customer = self.customer_repository.delete_customer(db, customer_id)
        logger.info("service_operation operation=customer.delete outcome=success")
        return deleted_customer