from unittest.mock import Mock


from backend.exceptions.custom_exceptions import ForbiddenRoleException, InvalidTransitionException
from backend.repository.models.employee import Employee, Role
from backend.service.complaint_service import ComplaintService
import pytest

@pytest.fixture
def setup_service_with_mock_repositories():
    complaint_repository = Mock()
    complaint_history_repository = Mock()
    employee_repository = Mock()
    account_repository = Mock()

    service = ComplaintService()
    service.complaint_repository = complaint_repository
    service.complaint_history_repository = complaint_history_repository
    service.employee_repository = employee_repository
    service.account_repository = account_repository
    return service

def test_verify_role_forbidden_role_exception(setup_service_with_mock_repositories):
    mock_employee = Employee(employee_id="emp123", first_name="John", last_name="Doe", email="john.doe@example.com", role=Role.ANALYST)
    service = setup_service_with_mock_repositories

    with pytest.raises(ForbiddenRoleException):
        service._verify_role("UNDER_REVIEW", mock_employee.role)

def test_verify_role_allowed_role(setup_service_with_mock_repositories):
    mock_employee = Employee(employee_id="emp456", first_name="Jane", last_name="Smith", email="jane.smith@example.com", role=Role.REVIEWER)
    service = setup_service_with_mock_repositories

    assert service._verify_role("UNDER_REVIEW", mock_employee.role) == True


@pytest.mark.parametrize("current_status, new_status", [
    ("OPEN", "IN_PROGRESS"),
    ("OPEN", "ESCALATED"),
    ("OPEN", "UNDER_REVIEW"),
    ("IN_PROGRESS", "UNDER_REVIEW"),
    ("IN_PROGRESS", "ESCALATED"),
    ("IN_PROGRESS", "CLOSED"),
    ("UNDER_REVIEW", "IN_PROGRESS"),
    ("UNDER_REVIEW", "ESCALATED"),
    ("UNDER_REVIEW", "CLOSED"),
    ("ESCALATED", "CLOSED"),
])
def test_is_valid_status_transition(setup_service_with_mock_repositories, current_status, new_status):
    service = setup_service_with_mock_repositories
    
    assert service._is_valid_status_transition(current_status, new_status) == True

@pytest.mark.parametrize("current_status, new_status", [
    ("OPEN", "CLOSED"),
    ("IN_PROGRESS", "OPEN"),
    ("UNDER_REVIEW", "OPEN"),
    ("ESCALATED", "OPEN"),
    ("ESCALATED", "IN_PROGRESS"),
    ("ESCALATED", "UNDER_REVIEW"),
    ("CLOSED", "OPEN"),
    ("CLOSED", "UNDER_REVIEW"),
    ("CLOSED", "IN_PROGRESS"),
    ("CLOSED", "ESCALATED"),
])
def test_invalid_status_transition(setup_service_with_mock_repositories, current_status, new_status):
    service = setup_service_with_mock_repositories

    with pytest.raises(InvalidTransitionException):
        service._is_valid_status_transition(current_status, new_status)

@pytest.mark.parametrize("balance, expected", [
    (15000.00, True),
    (9999.99, False),
    (10000.01, True),
])
def test_is_high_transaction(setup_service_with_mock_repositories, balance, expected):
    mock_account = Mock()
    mock_account.balance = balance
    service = setup_service_with_mock_repositories

    assert service._is_high_transaction(mock_account) == expected

@pytest.mark.parametrize("balance, expected", [
    (500.00, False),
    (15000.00, False),
    (4999.99, False),
    (9999.99, True),
    (10000.01, False),
])
def test_is_medium_transaction(setup_service_with_mock_repositories, balance, expected):
    mock_account = Mock()
    mock_account.balance = balance
    service = setup_service_with_mock_repositories

    assert service._is_medium_transaction(mock_account) == expected

def test_assign_complaint(setup_service_with_mock_repositories):
    service = setup_service_with_mock_repositories
    mock_db = Mock()
    mock_employee = Mock()
    mock_employee.employee_id = "emp123"
    mock_employee.role = Role.ANALYST
    service.employee_repository.get_employee_by_role = Mock(return_value=[mock_employee])

    assigned_to = service._assign_complaint(mock_db, Role.ANALYST)
    assert assigned_to == "emp123"

def test_update_complaint(setup_service_with_mock_repositories):
    service = setup_service_with_mock_repositories
    mock_db = Mock()
    mock_complaint = Mock()
    mock_complaint.complaint_id = "CMP-123"
    mock_complaint.status = "OPEN"
    mock_complaint.assigned_to = "emp456"
    mock_employee = Mock()
    mock_employee.role = Role.ANALYST
    update_request = Mock()
    update_request.new_status = "IN_PROGRESS"
    update_request.changed_by = "emp456"
    update_request.comments = "Updating status"

    service.complaint_repository.get_complaint_by_id = Mock(return_value=mock_complaint)
    service.employee_repository.get_employee_by_id = Mock(return_value=mock_employee)
    service.complaint_repository.update_complaint = Mock()
    service.complaint_history_repository.create_complaint_change_item = Mock()

    result = service.update_complaint(mock_db, update_request, "CMP-123")
    assert result is not None
    service.complaint_repository.update_complaint.assert_called_once_with(mock_db, mock_complaint)
    service.complaint_history_repository.create_complaint_change_item.assert_called_once()
    assert mock_complaint.status == "IN_PROGRESS"

def test_update_complaint_invalid_transition(setup_service_with_mock_repositories):
    service = setup_service_with_mock_repositories
    mock_db = Mock()
    mock_complaint = Mock()
    mock_complaint.complaint_id = "CMP-123"
    mock_complaint.status = "OPEN"
    mock_complaint.assigned_to = "emp456"
    mock_employee = Mock()
    mock_employee.role = Role.ANALYST
    update_request = Mock()
    update_request.new_status = "CLOSED"
    update_request.changed_by = "emp456"
    update_request.comments = "Updating status"

    service.complaint_repository.get_complaint_by_id = Mock(return_value=mock_complaint)
    service.employee_repository.get_employee_by_id = Mock(return_value=mock_employee)

    with pytest.raises(InvalidTransitionException):
        service.update_complaint(mock_db, update_request, "CMP-123")
    service.complaint_repository.update_complaint.assert_not_called()
    service.complaint_history_repository.create_complaint_change_item.assert_not_called()

def test_update_complaint_forbidden_role(setup_service_with_mock_repositories):
    service = setup_service_with_mock_repositories
    mock_db = Mock()
    mock_complaint = Mock()
    mock_complaint.complaint_id = "CMP-123"
    mock_complaint.status = "ESCALATED"
    mock_complaint.assigned_to = "emp456"
    mock_employee = Mock()
    mock_employee.role = Role.REVIEWER
    update_request = Mock()
    update_request.new_status = "CLOSED"
    update_request.changed_by = "emp456"
    update_request.comments = "Updating status"

    service.complaint_repository.get_complaint_by_id = Mock(return_value=mock_complaint)
    service.employee_repository.get_employee_by_id = Mock(return_value=mock_employee)

    with pytest.raises(ForbiddenRoleException):
        service.update_complaint(mock_db, update_request, "CMP-123")
    service.complaint_repository.update_complaint.assert_not_called()
    service.complaint_history_repository.create_complaint_change_item.assert_not_called()