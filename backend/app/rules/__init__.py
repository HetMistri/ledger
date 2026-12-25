"""Rule graph extraction package.

Exposes the SQLAlchemy 2.x declarative models defined in :mod:`app.rules.models`.

Alembic's ``env.py`` currently sets ``target_metadata = None`` (placeholder). To
enable autogeneration, point it here, e.g.::

    from app.rules.models import Base
    target_metadata = Base.metadata
"""

from app.rules.models import (
    Base,
    AddendumNode,
    ClauseNode,
    ExtractionDraft,
    RuleVersion,
)

__all__ = [
    "Base",
    "AddendumNode",
    "ClauseNode",
    "ExtractionDraft",
    "RuleVersion",
]
