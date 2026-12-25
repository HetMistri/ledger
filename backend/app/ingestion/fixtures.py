from __future__ import annotations

import os
import re
from pathlib import Path

from app.ingestion.errors import UnsafeFilenameError
from app.ingestion.schemas import StatementDocument

DEFAULT_FIXTURES_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "statements"
_FIXTURE_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*\.json$")


def fixtures_dir() -> Path:
    override = os.getenv("TL_STATEMENT_FIXTURES_DIR")
    return Path(override) if override else DEFAULT_FIXTURES_DIR


def list_statement_fixtures() -> tuple[str, ...]:
    root = fixtures_dir()
    if not root.is_dir():
        return ()
    return tuple(sorted(path.stem for path in root.glob("*.json") if _FIXTURE_NAME.fullmatch(path.name)))


def load_statement_fixture(name: str) -> bytes:
    filename = f"{name}.json" if not name.endswith(".json") else name
    if not _FIXTURE_NAME.fullmatch(filename):
        raise UnsafeFilenameError("fixture name must be a simple .json file name")
    path = fixtures_dir() / filename
    if not path.is_file():
        raise UnsafeFilenameError("unknown statement fixture")
    return path.read_bytes()


def load_statement_fixture_model(name: str) -> StatementDocument:
    return StatementDocument.model_validate_json(load_statement_fixture(name))
