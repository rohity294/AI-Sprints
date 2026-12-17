from backend.schemas.complaint_schemas import CreateComplaintRequest


def test_create_complaint_request_accepts_frontend_category():
    request = CreateComplaintRequest.model_validate(
        {
            "customer_id": "CST-001",
            "account_id": None,
            "category": "ATM_ISSUE",
            "customer_message": "ATM card not working",
        }
    )

    assert request.category.value == "ATM_ISSUE"
