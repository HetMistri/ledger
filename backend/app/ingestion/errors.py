from __future__ import annotations


class IngestionError(Exception):
    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class UnsafeFilenameError(IngestionError):
    status_code = 400


class InvalidFileTypeError(IngestionError):
    status_code = 415


class FileTooLargeError(IngestionError):
    status_code = 413


class InvalidStatementError(IngestionError):
    status_code = 422


class InvalidEdgarReferenceError(IngestionError):
    status_code = 422


class StatementConflictError(IngestionError):
    status_code = 409


class StorageIntegrityError(IngestionError):
    status_code = 500
