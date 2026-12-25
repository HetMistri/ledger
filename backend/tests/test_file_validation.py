from __future__ import annotations

import json

import pytest

from app.ingestion.errors import (
    FileTooLargeError,
    InvalidFileTypeError,
    UnsafeFilenameError,
)
from app.ingestion.file_validation import (
    MAX_FILE_SIZE_BYTES,
    detect_content_type,
    validate_filename,
    validate_upload,
)

PDF = b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
TXT = b"Treaty clause text, synthetic fixture.\n"
JSON_DOC = json.dumps({"clause": "synthetic"}).encode("utf-8")


@pytest.mark.parametrize("filename", ["treaty.pdf", "notes.txt", "statement.json", "a-b_c.2026.txt"])
def test_safe_filenames_accepted(filename):
    assert validate_filename(filename) == filename


@pytest.mark.parametrize(
    "filename",
    [
        "",
        "../secret.pdf",
        "a/b.pdf",
        "a\\b.pdf",
        "..",
        ".hidden",
        "trailing.",
        "C:\\evil.pdf",
        "CON.txt",
        " leading.txt",
        "trailing.txt ",
        "a\x00b.txt",
        "x" * 256,
    ],
)
def test_unsafe_filenames_rejected(filename):
    with pytest.raises(UnsafeFilenameError):
        validate_filename(filename)


def test_magic_byte_detection():
    assert detect_content_type(PDF) == ("application/pdf", "pdf")
    assert detect_content_type(TXT) == ("text/plain", "txt")
    assert detect_content_type(JSON_DOC) == ("application/json", "json")


def test_extension_cannot_mask_binary_content():
    with pytest.raises(InvalidFileTypeError):
        validate_upload("spoofed.txt", b"\x00\x01\x02\x7fMZ")


def test_empty_file_rejected():
    with pytest.raises(InvalidFileTypeError):
        detect_content_type(b"")


def test_size_limit_enforced():
    with pytest.raises(FileTooLargeError):
        validate_upload("large.pdf", b"%PDF-" + b"a" * (MAX_FILE_SIZE_BYTES - 5 + 1))


def test_upload_at_size_limit_accepted():
    content = b"%PDF-" + b"a" * (MAX_FILE_SIZE_BYTES - 5)
    validated = validate_upload("exact.pdf", content)
    assert validated.content_type == "application/pdf"
    assert validated.safe_filename == "exact.pdf"


def test_malformed_json_is_txt_not_json():
    validated = validate_upload("broken.json", b"{not valid json")
    assert validated.detected_kind == "txt"


def test_json_nan_rejected_as_json():
    assert validate_upload("nan.json", b'{"a": NaN}').detected_kind == "txt"
