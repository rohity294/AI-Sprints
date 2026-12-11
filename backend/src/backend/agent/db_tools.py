import json
from collections.abc import Sequence
from decimal import Decimal

from fastmcp import FastMCP
from pydantic import BaseModel
from sqlmodel import Session

from backend.repository.db_manager import engine
from backend.repository.models.account import Account, AccountType
from backend.repository.models.employee import Employee, Role
from backend.schemas.complaint_schemas import CreateComplaintRequest, UpdateComplaintRequest
from backend.schemas.customer_schema import CustomerRequest
from backend.service.account_service import AccountService
from backend.service.complaint_service import ComplaintService
from backend.service.customer_service import CustomerService
from backend.service.employee_service import EmployeeService

mcp_server = FastMCP("Bank Services")

complaint_service = ComplaintService()
customer_service = CustomerService()
account_service = AccountService()
employee_service = EmployeeService()

# ensure models and lists of models are serialized to JSON correctly
def _serialize_result(result: BaseModel | Sequence[BaseModel]) -> str:
    if isinstance(result, BaseModel):
        return result.model_dump_json()
    return json.dumps([item.model_dump(mode="json") for item in result])


@mcp_server.tool
def get_complaint_tool(complaint_id: str) -> str:
    """Retrieve a complaint by its ID."""
    with Session(engine) as session:
        complaint = complaint_service.get_complaint_by_id(session, complaint_id)
        if not complaint:
            return f"Complaint {complaint_id} not found."
        return _serialize_result(complaint)


@mcp_server.tool
def get_complaint_change_item_tool(complaint_history_id: str) -> str:
    """Retrieve one complaint history item by its ID."""
    with Session(engine) as session:
        item = complaint_service.get_single_complaint_change_item(
            session, complaint_history_id
        )
        return _serialize_result(item)


@mcp_server.tool
def get_complaint_change_history_tool(complaint_id: str) -> str:
    """Retrieve the change history for a complaint."""
    with Session(engine) as session:
        history = complaint_service.get_complaint_change_history(session, complaint_id)
        return _serialize_result(history)


@mcp_server.tool
def create_complaint_tool(complaint: CreateComplaintRequest) -> str:
    """Create a complaint."""
    with Session(engine) as session:
        created_complaint = complaint_service.create_complaint(session, complaint)
        return _serialize_result(created_complaint)


@mcp_server.tool
def update_complaint_tool(
    complaint_id: str,
    update_request: UpdateComplaintRequest,
) -> str:
    """Update a complaint and record its status change."""
    with Session(engine) as session:
        history = complaint_service.update_complaint(
            session, update_request, complaint_id
        )
        return _serialize_result(history)


@mcp_server.tool
def create_customer_tool(customer: CustomerRequest) -> str:
    """Create a customer."""
    with Session(engine) as session:
        created_customer = customer_service.create_customer(session, customer)
        return _serialize_result(created_customer)


@mcp_server.tool
def get_customer_tool(customer_id: str) -> str:
    """Retrieve a customer by its ID."""
    with Session(engine) as session:
        customer = customer_service.get_customer_by_id(session, customer_id)
        if not customer:
            return f"Customer {customer_id} not found."
        return _serialize_result(customer)


@mcp_server.tool
def get_customers_by_segment_tool(customer_segment: str) -> str:
    """Retrieve customers in a segment."""
    with Session(engine) as session:
        customers = customer_service.get_customer_by_segment(session, customer_segment)
        return _serialize_result(customers)


@mcp_server.tool
def get_all_customers_tool() -> str:
    """Retrieve all customers."""
    with Session(engine) as session:
        customers = customer_service.get_all_customers(session)
        return _serialize_result(customers)


@mcp_server.tool
def update_customer_tool(
    customer_id: str,
    update_request: CustomerRequest,
) -> str:
    """Update a customer's details."""
    with Session(engine) as session:
        customer = customer_service.update_customer(
            session, update_request, customer_id
        )
        return _serialize_result(customer)


@mcp_server.tool
def delete_customer_tool(customer_id: str) -> str:
    """Delete a customer by its ID."""
    with Session(engine) as session:
        customer = customer_service.delete_customer(session, customer_id)
        return _serialize_result(customer)


@mcp_server.tool
def create_account_tool(account: Account) -> str:
    """Create an account."""
    with Session(engine) as session:
        created_account = account_service.create_account(session, account)
        return _serialize_result(created_account)


@mcp_server.tool
def get_account_tool(account_id: str) -> str:
    """Retrieve an account by its ID."""
    with Session(engine) as session:
        account = account_service.get_account_by_id(session, account_id)
        return _serialize_result(account)


@mcp_server.tool
def credit_account_tool(account_id: str, amount: Decimal) -> str:
    """Add a positive amount, up to two decimal places, to an account."""
    with Session(engine) as session:
        account = account_service.credit_account(session, account_id, amount)
        return _serialize_result(account)


@mcp_server.tool
def debit_account_tool(account_id: str, amount: Decimal) -> str:
    """Subtract a positive amount, up to two decimal places, from an account."""
    with Session(engine) as session:
        account = account_service.debit_account(session, account_id, amount)
        return _serialize_result(account)


@mcp_server.tool
def get_accounts_by_type_tool(account_type: AccountType) -> str:
    """Retrieve accounts of a given type."""
    with Session(engine) as session:
        accounts = account_service.get_account_by_type(session, account_type)
        return _serialize_result(accounts)


@mcp_server.tool
def get_all_accounts_tool() -> str:
    """Retrieve all accounts."""
    with Session(engine) as session:
        accounts = account_service.get_all_accounts(session)
        return _serialize_result(accounts)


@mcp_server.tool
def update_account_tool(account: Account) -> str:
    """Update an account."""
    with Session(engine) as session:
        updated_account = account_service.update_account(session, account)
        return _serialize_result(updated_account)


@mcp_server.tool
def delete_account_tool(account_id: str) -> str:
    """Delete an account by its ID."""
    with Session(engine) as session:
        account = account_service.delete_account(session, account_id)
        return _serialize_result(account)


@mcp_server.tool
def create_employee_tool(employee: Employee) -> str:
    """Create an employee."""
    with Session(engine) as session:
        created_employee = employee_service.create_employee(session, employee)
        return _serialize_result(created_employee)


@mcp_server.tool
def get_employee_tool(employee_id: str) -> str:
    """Retrieve an employee by its ID."""
    with Session(engine) as session:
        employee = employee_service.get_employee_by_id(session, employee_id)
        return _serialize_result(employee)


@mcp_server.tool
def get_employees_by_role_tool(role: Role) -> str:
    """Retrieve employees with a given role."""
    with Session(engine) as session:
        employees = employee_service.get_employee_by_role(session, role)
        return _serialize_result(employees)


@mcp_server.tool
def get_all_employees_tool() -> str:
    """Retrieve all employees."""
    with Session(engine) as session:
        employees = employee_service.get_all_employees(session)
        return _serialize_result(employees)


@mcp_server.tool
def update_employee_tool(employee: Employee) -> str:
    """Update an employee."""
    with Session(engine) as session:
        updated_employee = employee_service.update_employee(session, employee)
        return _serialize_result(updated_employee)


@mcp_server.tool
def delete_employee_tool(employee_id: str) -> str:
    """Delete an employee by its ID."""
    with Session(engine) as session:
        employee = employee_service.delete_employee(session, employee_id)
        return _serialize_result(employee)
