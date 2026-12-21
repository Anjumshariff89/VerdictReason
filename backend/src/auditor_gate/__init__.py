"""Synchronous post-generation auditor_gate for /search (POST /api/analyze)."""

from src.auditor_gate.gate import audit, build_safe_fallback
from src.auditor_gate.schemas import (
    AuditLog,
    NoticesEnforcedRecord,
    RemovedGroupRecord,
    StrippedSentenceRecord,
)
from src.auditor_gate.sentence_splitter import split_legal_sentences
from src.auditor_gate.trace_sanitizer import sanitize_trace

__all__ = [
    "AuditLog",
    "NoticesEnforcedRecord",
    "RemovedGroupRecord",
    "StrippedSentenceRecord",
    "audit",
    "build_safe_fallback",
    "sanitize_trace",
    "split_legal_sentences",
]
