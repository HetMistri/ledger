from __future__ import annotations

import json
import os
from dataclasses import dataclass

from app.ingestion.errors import (
    FileTooLargeError,
    InvalidFileTypeError,
    UnsafeFilenameError,
)

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPES = ("application/pdf", "text/plain", "application/json")
_PDF_MAGIC = b"%PDF-"
_CONTROL_BYTES = {b for b in range(32) if b not in (9, 10, 13)}
_WINDOWS_RESERVED = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


@dataclass(frozen=True)
class ValidatedFile:
    content_type: str
    detected_kind: str
    safe_filename: str


def validate_filename(filename: str) -> str:
    if not isinstance(filename, str) or not filename or len(filename) > 255:
        raise UnsafeFilenameError("filename is required and must be at most 255 characters")
    if any(ch in filename for ch in ("/", "\\", "\x00", ":")) or ".." in filename:
        raise UnsafeFilenameError("filename must not contain path separators or traversal sequences")
    if os.path.isabs(filename) or filename.startswith(".") or filename.endswith("."):
        raise UnsafeFilenameError("filename must be a relative file name")
    if filename != filename.strip():
        raise UnsafeFilenameError("filename must not have leading or trailing whitespace")
    if filename.split(".")[0].upper() in _WINDOWS_RESERVED:
        raise UnsafeFilenameError("filename uses a reserved device name")
    return filename


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"invalid JSON constant: {value}")


def detect_content_type(content: bytes) -> tuple[str, str]:
    if not content:
        raise InvalidFileTypeError("empty file is not an allowed document type")
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise FileTooLargeError("file exceeds the 10 MB limit")
    if content.startswith(_PDF_MAGIC):
        return "application/pdf", "pdf"
    if any(byte in _CONTROL_BYTES for byte in content):
        raise InvalidFileTypeError("file contains binary control bytes")
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidFileTypeError("file is not valid UTF-8 text or PDF") from exc
    try:
        json.loads(text, parse_constant=_reject_json_constant)
    except ValueError:
        return "text/plain", "txt"
    return "application/json", "json"


def validate_upload(filename: str, content: bytes) -> ValidatedFile:
    safe_filename = validate_filename(filename)
    if len(content) > MAX_FILE_SIZE_BYTES:
        raise FileTooLargeError("file exceeds the 10 MB limit")
    content_type, detected_kind = detect_content_type(content)
    return ValidatedFile(
        content_type=content_type,
        detected_kind=detected_kind,
        safe_filename=safe_filename,
    )
