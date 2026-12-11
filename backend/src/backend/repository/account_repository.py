
import logging
from decimal import Decimal

from sqlalchemy import Numeric, String, cast, func, update
from sqlmodel import Session, col, select
from backend.exceptions.custom_exceptions import DataNotFoundException

from backend.repository.models.account import Account, AccountType

logger = logging.getLogger(__name__)


class AccountRepository:
    """Repository for account data."""

    def __init__(self) -> None:
        pass


    def get_account_by_id(self, db: Session, account_id: str) -> Account:
        account = db.get(Account, account_id)
        if account is None:
            raise DataNotFoundException(f"Account {account_id!r} was not found.")
        logger.info("repository_operation operation=account.get_by_id outcome=success")
        return account

    def get_account_by_type(self, db: Session, account_type: AccountType) -> list[Account]:
        """Retrieves accounts by their type."""
        accounts = db.exec(select(Account).where(Account.type == account_type)).all()
        if not accounts:
            raise DataNotFoundException(f"No accounts with type {account_type!r} were found.")
        logger.info("repository_operation operation=account.get_by_type outcome=success")
        return list(accounts)

    def get_all_accounts(self, db: Session) -> list[Account]:
        """Retrieves all accounts."""
        accounts = db.exec(select(Account)).all()
        logger.info("repository_operation operation=account.get_all outcome=success")
        return list(accounts)

    def create_account(self, db: Session, account: Account) -> Account:
        """Persists a new account."""
        db.add(account)
        db.commit()
        db.refresh(account)
        logger.info("repository_operation operation=account.create outcome=success")
        return account

    def update_account(self, db: Session, account: Account) -> Account:
        """Updates an existing account."""
        existing_account = self.get_account_by_id(db, account.account_id)
        existing_account.type = account.type
        existing_account.status = account.status
        existing_account.balance = account.balance
        db.add(existing_account)
        db.commit()
        db.refresh(existing_account)
        logger.info("repository_operation operation=account.update outcome=success")
        return existing_account

    def credit_account(
        self, db: Session, account: Account, amount: Decimal
    ) -> Account:
        """Atomically adds an amount to an account balance."""
        new_balance = cast(
            func.round(cast(col(Account.balance), Numeric()) + amount, 2),
            String,
        )
        result = db.exec(
            update(Account)
            .where(col(Account.account_id) == account.account_id)
            .values(balance=new_balance)
        )
        if result.rowcount != 1:
            db.rollback()
            raise DataNotFoundException(
                f"Account {account.account_id!r} was not found."
            )

        db.commit()
        db.refresh(account)
        logger.info("repository_operation operation=account.credit outcome=success")
        return account

    def debit_account(
        self, db: Session, account: Account, amount: Decimal
    ) -> Account:
        """Atomically subtracts an amount from an account balance."""
        new_balance = cast(
            func.round(cast(col(Account.balance), Numeric()) - amount, 2),
            String,
        )
        result = db.exec(
            update(Account)
            .where(col(Account.account_id) == account.account_id)
            .values(balance=new_balance)
        )
        if result.rowcount != 1:
            db.rollback()
            raise DataNotFoundException(
                f"Account {account.account_id!r} was not found."
            )

        db.commit()
        db.refresh(account)
        logger.info("repository_operation operation=account.debit outcome=success")
        return account

    def delete_account(self, db: Session, account_id: str) -> Account:
        """Deletes an account by ID."""
        account = self.get_account_by_id(db, account_id)
        db.delete(account)
        db.commit()
        logger.info("repository_operation operation=account.delete outcome=success")
        return account