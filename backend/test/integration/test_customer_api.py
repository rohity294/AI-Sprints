from fastapi.testclient import TestClient
from datetime import datetime, timezone
import pytest
from sqlmodel import Session

from test.factories import make_customer_model, make_customer_request



def test_get_customers_by_id(session: Session, client: TestClient):
    customer = make_customer_model()
    session.add(customer)
    session.commit()

    response = client.get(f"/customer/{customer.customer_id}")
    assert response.status_code == 200
    
    customer = response.json()
    assert customer["customer_id"] == "CST-customer-1"
    assert customer["first_name"] == "John"
    assert customer["last_name"] == "Doe"
    assert customer["email"] == "john.doe@example.test"
    assert customer["phone_number"] == "555-0100"
    assert customer["customer_segment"] == "STANDARD"
    assert datetime.fromisoformat(customer["date_joined"]) == datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

def test_get_customers_by_id_not_found(session: Session, client: TestClient):
    response = client.get("/customer/non-existent-id")
    assert response.status_code == 404
    assert response.json() == {
            "status": "NOT_FOUND", 
            "code": 404,
            "message": "Customer was not found."}

def test_get_customers(session: Session, client: TestClient):
    customer_1 = make_customer_model()
    customer_2 = make_customer_model(customer_id="CST-customer-2", email="jane.doe@example.test")
    session.add(customer_1)
    session.add(customer_2)
    session.commit()

    response = client.get("/customer/all")
    assert response.status_code == 200
    customers = response.json()
    assert any(c["customer_id"] == "CST-customer-1" for c in customers)
    assert any(c["first_name"] == "John" for c in customers)
    assert any(c["last_name"] == "Doe" for c in customers)
    assert any(c["email"] == "john.doe@example.test" for c in customers)
    assert any(c["phone_number"] == "555-0100" for c in customers)
    assert any(c["customer_segment"] == "STANDARD" for c in customers)
    assert any(c["customer_id"] == "CST-customer-2" for c in customers)
    assert any(c["email"] == "jane.doe@example.test" for c in customers)

def test_create_customer(session: Session, client: TestClient):
    customer_data = make_customer_request()
    response = client.post("/customer", json=customer_data)

    assert response.status_code == 201
    created_customer = response.json()
    assert created_customer["customer_id"] is not None # Randomly generated ID
    assert created_customer["first_name"] == "John"
    assert created_customer["last_name"] == "Doe"
    assert created_customer["email"] == "john.doe@example.test"
    assert created_customer["phone_number"] == "5550100"
    assert created_customer["customer_segment"] == "STANDARD"
    assert datetime.fromisoformat(created_customer["date_joined"]) <= datetime.now(timezone.utc)

def test_create_customer_invalid_email(session: Session, client: TestClient):
    customer_data = make_customer_request(email="invalid-email")
    response = client.post("/customer", json=customer_data)

    assert response.status_code == 422
    assert "email" in response.json()["detail"][0]["loc"]

@pytest.mark.parametrize("phone_number", ["invalid-phone", "123", "22222123123331231231231"])
def test_create_customer_invalid_phone_number(session: Session, client: TestClient, phone_number: str):
    customer_data = make_customer_request(phone_number=phone_number)
    response = client.post("/customer", json=customer_data)

    assert response.status_code == 422
    assert "phone_number" in response.json()["detail"][0]["loc"]