"""Extraction package — schemas, prompts, and init for TreatyLedger.

Public surface for LLM-assisted document extraction: Pydantic output
schemas (see :mod:`app.extraction.schemas`) and prompt templates
(see :mod:`app.extraction.prompts`).

LLM output is a suggestion, never an authoritative business decision.
Extraction results are validated against these schemas before entering
the approval workflow.
"""

from .prompts import (
    ADDENDUM_EXTRACTION_PROMPT,
    CLAUSE_EXTRACTION_PROMPT,
    STATEMENT_EXTRACTION_PROMPT,
    SYSTEM_PROMPT,
)
from .schemas import (
    AddendumExtractionOutput,
    ClauseExtractionOutput,
    ExtractionDraftCreate,
    StatementExtractionOutput,
)

__all__ = [
    "ADDENDUM_EXTRACTION_PROMPT",
    "CLAUSE_EXTRACTION_PROMPT",
    "STATEMENT_EXTRACTION_PROMPT",
    "SYSTEM_PROMPT",
    "AddendumExtractionOutput",
    "ClauseExtractionOutput",
    "ExtractionDraftCreate",
    "StatementExtractionOutput",
]
