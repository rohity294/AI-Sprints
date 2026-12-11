from datetime import datetime, timezone

from fastapi.testclient import TestClient
import pytest
from sqlmodel import Session

from backend.repository.models import ComplaintStatus
from test.factories import (
    ValidModelData,
    make_complaint_history_model,
    make_complaint_model,
    make_complaint_request,
    make_complaint_update_request,
    make_complaint_model,
)


def test_get_complaint_by_id(
    session: Session,
    client: TestClient
):
    complaint = make_complaint_model()
    session.add(complaint)
    session.commit()

    response = client.get(f"/complaint/{complaint.complaint_id}")

    assert response.status_code == 200
    complaint = response.json()
    assert complaint["complaint_id"] == "complaint-1"
    assert complaint["customer_id"] == "CST-customer-1"
    assert complaint["account_id"] == "account-1"
    assert complaint["category"] == "BILLING"
    assert complaint["status"] == "IN_PROGRESS"
    assert complaint["customer_message"] == "Please review this billing question."
    assert complaint["assigned_to"] == "employee-1"

def test_get_complaint_by_id_not_found(client: TestClient):
    response = client.get("/complaint/non-existent-id")

    assert response.status_code == 404
    assert response.json() == {
        "status": "NOT_FOUND",
        "code": 404,
        "message": "Complaint 'non-existent-id' was not found.",
    }

def test_create_complaint(session: Session, client: TestClient, valid_model_data: ValidModelData):
    session.add(valid_model_data.customer)
    session.add(valid_model_data.employee)
    session.commit()

    response = client.post("/complaint/create", json=make_complaint_request())

    assert response.status_code == 201
    complaint = response.json()
    assert complaint["complaint_id"].startswith("CMP-")
    assert complaint["customer_id"] == "CST-customer-1"
    assert complaint["account_id"] is None
    assert datetime.fromisoformat(complaint["received_at"]) <= datetime.now(timezone.utc)
    assert complaint["category"] == "BILLING"
    assert complaint["priority"] is None
    assert complaint["status"] == "OPEN"
    assert complaint["customer_message"] == "Please review this billing question."
    assert complaint["assigned_to"] == "employee-1"


def test_create_complaint_invalid_category(client: TestClient):
    response = client.post(
        "/complaint/create",
        json=make_complaint_request(category="INVALID"),
    )

    assert response.status_code == 422
    assert "category" in response.json()["detail"][0]["loc"]


def test_get_complaint_change_item(
    session: Session,
    client: TestClient,
    valid_model_data: ValidModelData,
):
    session.add_all(
        [
            valid_model_data.customer,
            valid_model_data.employee,
            valid_model_data.account,
            valid_model_data.complaint,
        ]
    )
    session.commit()
    session.add(valid_model_data.complaint_history)
    session.commit()

    response = client.get("/complaint/change_item/history-1")

    assert response.status_code == 200
    history = response.json()
    assert history["complaint_history_id"] == "history-1"
    assert history["complaint_id"] == "complaint-1"
    assert history["old_status"] == "OPEN"
    assert history["new_status"] == "IN_PROGRESS"
    assert history["changed_by"] == "employee-1"
    assert history["comments"] == "Started review."


def test_get_complaint_change_item_not_found(client: TestClient):
    response = client.get("/complaint/change_item/non-existent-id")

    assert response.status_code == 404
    assert response.json() == {
        "status": "NOT_FOUND",
        "code": 404,
        "message": "ComplaintHistory 'non-existent-id' was not found.",
    }


def test_get_complaint_change_history(
    session: Session,
    client: TestClient,
    valid_model_data: ValidModelData,
):
    session.add_all(
        [
            valid_model_data.customer,
            valid_model_data.employee,
            valid_model_data.account,
            valid_model_data.complaint,
        ]
    )
    session.commit()
    later_history = make_complaint_history_model(
        complaint_history_id="history-2",
        changed_at=datetime(2026, 1, 5, tzinfo=timezone.utc),
        comments="Completed review.",
    )
    session.add_all([valid_model_data.complaint_history, later_history])
    session.commit()

    response = client.get("/complaint/change_history/complaint-1")

    assert response.status_code == 200
    history = response.json()
    assert [item["complaint_history_id"] for item in history] == ["history-2", "history-1"]
    assert history[0]["complaint_id"] == "complaint-1"
    assert history[0]["old_status"] == "OPEN"
    assert history[0]["new_status"] == "IN_PROGRESS"
    assert history[0]["changed_by"] == "employee-1"
    assert history[0]["comments"] == "Completed review."


def test_get_complaint_change_history_not_found(client: TestClient):
    response = client.get("/complaint/change_history/non-existent-id")

    assert response.status_code == 404
    assert response.json() == {
        "status": "NOT_FOUND",
        "code": 404,
        "message": "ComplaintHistory for complaint 'non-existent-id' was not found.",
    }


def test_update_complaint(
    session: Session,
    client: TestClient,
    valid_model_data: ValidModelData,
):
    session.add_all(
        [
            valid_model_data.customer,
            valid_model_data.employee,
            valid_model_data.account,
            valid_model_data.complaint,
            valid_model_data.complaint_history,
        ]
    )
    session.commit()

    response = client.patch(
        "/complaint/update/complaint-1",
        json=make_complaint_update_request(comments="Review completed."),
    )

    assert response.status_code == 201
    history = response.json()
    assert history["complaint_history_id"].startswith("CSH-")
    assert history["complaint_id"] == "complaint-1"
    assert history["old_status"] == "IN_PROGRESS"
    assert history["new_status"] == "CLOSED"
    assert history["changed_by"] == "employee-1"
    assert history["comments"] == "Review completed."


def test_update_complaint_invalid_transition(
    session: Session,
    client: TestClient,
    valid_model_data: ValidModelData,
):
    session.add_all(
        [
            valid_model_data.customer,
            valid_model_data.employee,
            valid_model_data.account,
            valid_model_data.complaint,
        ]
    )
    session.commit()

    response = client.patch(
        "/complaint/update/complaint-1",
        json=make_complaint_update_request(new_status="OPEN"),
    )

    assert response.status_code == 400
    assert response.json() == {
        "status": "BAD_REQUEST",
        "code": 400,
        "message": "Invalid status transition from 'ComplaintStatus.IN_PROGRESS' to 'ComplaintStatus.OPEN'.",
    }


def test_update_complaint_forbidden_role(
    session: Session,
    client: TestClient,
    valid_model_data: ValidModelData,
):
    valid_model_data.complaint.status = ComplaintStatus.UNDER_REVIEW
    session.add_all(
        [
            valid_model_data.customer,
            valid_model_data.employee,
            valid_model_data.account,
            valid_model_data.complaint,
        ]
    )
    session.commit()

    response = client.patch(
        "/complaint/update/complaint-1",
        json=make_complaint_update_request(),
    )

    assert response.status_code == 403
    assert response.json() == {
        "status": "FORBIDDEN",
        "code": 403,
        "message": "Employee role 'Role.ANALYST' is not allowed to process 'ComplaintStatus.UNDER_REVIEW' complaints.",
    }