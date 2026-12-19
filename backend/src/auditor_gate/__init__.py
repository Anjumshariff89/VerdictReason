"""Synchronous post-generation auditor_gate for /search (POST /api/analyze)."""

from src.auditor_gate.gate import audit, build_safe_fallback
from src.auditor_gate.schemas import (
    AuditLog,
    NoticesEnforcedRecord,
    RemovedGroupRecord,
    StrippedSentenceRecord,
)
from src.auditor_gate.sentence_splitter import split_legal_sentences

__all__ = [
    "AuditLog",
    "NoticesEnforcedRecord",
    "RemovedGroupRecord",
    "StrippedSentenceRecord",
    "audit",
    "build_safe_fallback",
    "split_legal_sentences",
]
