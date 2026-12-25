from __future__ import annotations


class ExceptionAgentError(Exception):
    status_code = 400
    code = "exception_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class StatementNotFoundError(ExceptionAgentError):
    status_code = 404
    code = "statement_not_found"


class ExceptionNotFoundError(ExceptionAgentError):
    status_code = 404
    code = "exception_not_found"


class ReconciliationNotFoundError(ExceptionAgentError):
    status_code = 404
    code = "reconciliation_not_found"


class InvalidDiscrepancyError(ExceptionAgentError):
    status_code = 422
    code = "invalid_discrepancy"


class ExceptionConflictError(ExceptionAgentError):
    status_code = 409
    code = "exception_conflict"
