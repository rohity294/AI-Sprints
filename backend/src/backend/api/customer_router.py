from backend.repository.db_manager import get_session
from backend.repository.models.customer import Customer
from fastapi import APIRouter, Depends
from backend.schemas.customer_schema import CustomerRequest, CustomerResponse
from backend.service.customer_service import CustomerService
from sqlmodel import Session

customer_router = APIRouter()

service = CustomerService()

@customer_router.post("/customer", status_code=201)
def create_customer(request: CustomerRequest, db: Session = Depends(get_session)):
    return service.create_customer(db, request)


@customer_router.get("/customer/all", response_model=list[CustomerResponse])
def get_all_customers(db: Session = Depends(get_session)):
    return service.get_all_customers(db)

@customer_router.get("/customer/{customer_id}", response_model=CustomerResponse)
def get_customer_by_id(customer_id: str, db: Session = Depends(get_session)):
    return service.get_customer_by_id(db, customer_id)