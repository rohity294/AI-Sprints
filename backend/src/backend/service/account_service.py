import logging
import uuid
from decimal import Decimal, InvalidOperation

from backend.repository.account_repository import AccountRepository
from backend.repository.models.account import Account, AccountType
from sqlmodel import Session

logger = logging.getLogger(__name__)


class AccountService:
    """Service class for handling account operations."""

    def __init__(self) -> None:
        self.account_repository = AccountRepository()

    def create_account(self, db: Session, account: Account) -> Account:
        account_model = Account(
            account_id="ACC-" + uuid.uuid4().hex,
            customer_id=account.customer_id,
            account_number=account.account_number,
            type=account.type,
            status=account.status,
            balance=account.balance,
            opened_date=account.opened_date,
        )
        created_account = self.account_repository.create_account(db, account_model)
        logger.info("service_operation operation=account.create outcome=success")
        return created_account

    def get_account_by_id(self, db: Session, account_id: str) -> Account:
        account = self.account_repository.get_account_by_id(db, account_id)
        logger.info("service_operation operation=account.get_by_id outcome=success")
        return account

    def get_account_by_type(self, db: Session, account_type: AccountType) -> list[Account]:
        accounts = self.account_repository.get_account_by_type(db, account_type)
        logger.info("service_operation operation=account.get_by_type outcome=success")
        return accounts

    def get_all_accounts(self, db: Session) -> list[Account]:
        accounts = self.account_repository.get_all_accounts(db)
        logger.info("service_operation operation=account.get_all outcome=success")
        return accounts

    def update_account(self, db: Session, account: Account) -> Account:
        updated_account = self.account_repository.update_account(db, account)
        logger.info("service_operation operation=account.update outcome=success")
        return updated_account

    def _get_account_and_valid_amount(
        self, db: Session, account_id: str, amount: Decimal, operation: str
    ) -> tuple[Account, Decimal]:
        if not amount.is_finite() or amount <= 0:
            raise ValueError(
                f"{operation} amount must be a finite positive amount."
            )
        try:
            normalized_amount = amount.quantize(Decimal("0.01"))
        except InvalidOperation as error:
            raise ValueError(
                f"{operation} amount must be representable to two decimal places."
            ) from error
        if normalized_amount != amount:
            raise ValueError(f"{operation} amount cannot have fractional cents.")

        account = self.account_repository.get_account_by_id(db, account_id)
        try:
            current_balance = Decimal(account.balance)
        except InvalidOperation as error:
            raise ValueError("Account balance is not a valid decimal amount.") from error
        if not current_balance.is_finite():
            raise ValueError("Account balance is not a finite decimal amount.")

        return account, normalized_amount

    def credit_account(
        self, db: Session, account_id: str, amount: Decimal
    ) -> Account:
        account, normalized_amount = self._get_account_and_valid_amount(
            db, account_id, amount, "Credit"
        )
        credited_account = self.account_repository.credit_account(
            db, account, normalized_amount
        )
        logger.info("service_operation operation=account.credit outcome=success")
        return credited_account

    def debit_account(
        self, db: Session, account_id: str, amount: Decimal
    ) -> Account:
        account, normalized_amount = self._get_account_and_valid_amount(
            db, account_id, amount, "Debit"
        )
        debited_account = self.account_repository.debit_account(
            db, account, normalized_amount
        )
        logger.info("service_operation operation=account.debit outcome=success")
        return debited_account

    def delete_account(self, db: Session, account_id: str) -> Account:
        deleted_account = self.account_repository.delete_account(db, account_id)
        logger.info("service_operation operation=account.delete outcome=success")
        return deleted_account