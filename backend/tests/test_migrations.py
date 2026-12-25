"""Migrations apply, reverse, and match the ORM models."""

from __future__ import annotations

import os
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, inspect

from alembic import command
from app.db.base import Base
from app.exceptions import models as _exceptions  # noqa: F401
from app.reconciliation import models as _reconciliation  # noqa: F401
from app.rules import models as _rules  # noqa: F401

BACKEND = Path(__file__).resolve().parents[1]


def test_upgrade_downgrade_and_model_match(tmp_path, monkeypatch):
    url = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{(tmp_path / 'm.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config()
    config.set_main_option("script_location", str(BACKEND / "alembic"))
    engine = create_engine(url)
    try:
        command.upgrade(config, "head")
        with engine.connect() as connection:
            diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
        structural = [
            d for d in diff if isinstance(d, tuple) and d[0] in {"add_table", "remove_table", "add_column", "remove_column", "add_fk"}
        ]
        assert structural == []
        command.downgrade(config, "base")
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    finally:
        engine.dispose()
