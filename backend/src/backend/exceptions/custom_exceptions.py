
from backend.exceptions.exception_types import ExceptionTypes

class ForbiddenRoleException(Exception):
    """
    Exception raised when an employee with a forbidden role attempts to perform an action.
    """
    def __init__(self, message: str = "An error occurred with the database."):
            self.http_status = ExceptionTypes.FORBIDDEN
            self.http_code = 403
            self.message = message
            super().__init__(self.message)

class InvalidTransitionException(Exception):
    """
    Exception raised when an invalid status transition is attempted.
    """
    def __init__(self, message: str = "An invalid transition was attempted."):
        self.http_status = ExceptionTypes.BAD_REQUEST
        self.http_code = 400
        self.message = message
        super().__init__(self.message)

class DatabaseException(Exception):
    """
    Exception raised for database-related errors.
    """
    def __init__(self, http_status: str, http_code: int, message: str = "An error occurred with the database."):
        self.http_status = http_status
        self.http_code = http_code
        self.message = message
        super().__init__(self.message)

class DataNotFoundException(DatabaseException):
    """
    Exception raised when requested data is not found.
    """
    def __init__(self, message: str = "Requested data was not found."):
        super().__init__(ExceptionTypes.NOT_FOUND, 404, message)

class ValidationException(Exception):
        def __init__(self, message: str = "Validation failed."):
                    self.http_status = ExceptionTypes.BAD_REQUEST
                    self.http_code = 422
                    self.message = message
                    super().__init__(self.message)
