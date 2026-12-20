"""Deterministic rule-based BSA/IEA and evidence-law query classifier (zero LLM)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.statutory_resolver.schemas import StatutoryResolverResult

_BSA_MENTION_RE = re.compile(
    r"\b(?:bsa|b\.s\.a\.|bharatiya\s+sakshya\s+adhiniyam)\b",
    re.IGNORECASE,
)
_IEA_MENTION_RE = re.compile(
    r"\b(?:iea|i\.e\.a\.|indian\s+evidence\s+act|evidence\s+act)\b",
    re.IGNORECASE,
)

# Specific evidence-law topic patterns (never match generic "evidence" or "court" alone)
EVIDENCE_TOPIC_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "electronic_evidence",
        re.compile(
            r"\b(?:"
            r"electronic\s+(?:record|records|evidence|communication|communications|document|documents|authentication|signature|certificate|certification)|"
            r"digital\s+(?:evidence|record|records|document|documents|recording|recordings|signature|authentication)|"
            r"electronic[-\s]+record\s+certificat(?:e|ion)|"
            r"hash\s+value|metadata\s+certificate|65b|bsa\s+63|63\s+bsa"
            r")\b",
            re.IGNORECASE,
        ),
        "electronic records digital evidence authentication certification",
    ),
    (
        "documentary_evidence",
        re.compile(
            r"\b(?:documentary\s+evidence|certified\s+cop(?:y|ies)|public\s+document|private\s+document)\b",
            re.IGNORECASE,
        ),
        "documentary evidence certified copy proof",
    ),
    (
        "oral_evidence",
        re.compile(
            r"\b(?:oral\s+evidence|hearsay|direct\s+oral\s+testimony)\b",
            re.IGNORECASE,
        ),
        "oral evidence witness testimony",
    ),
    (
        "expert_opinion",
        re.compile(
            r"\b(?:expert\s+(?:opinion|evidence|witness|testimony)|forensic\s+(?:opinion|report|evidence)|handwriting\s+expert)\b",
            re.IGNORECASE,
        ),
        "expert opinion forensic evidence",
    ),
    (
        "primary_secondary_evidence",
        re.compile(
            r"\b(?:primary\s+evidence|secondary\s+evidence)\b",
            re.IGNORECASE,
        ),
        "primary evidence secondary evidence",
    ),
    (
        "admissibility_authentication",
        re.compile(
            r"\b(?:admissibility|inadmissible|relevance\s+of\s+facts|relevancy\s+of\s+facts|proof\s+and\s+authentication|authenticity\s+of\s+(?:record|document|evidence))\b",
            re.IGNORECASE,
        ),
        "admissibility relevance of facts authentication proof",
    ),
    (
        "presumptions_burden",
        re.compile(
            r"\b(?:burden\s+of\s+proof|onus\s+of\s+proof|statutory\s+presumption|presumption\s+as\s+to|rebuttable\s+presumption)\b",
            re.IGNORECASE,
        ),
        "burden of proof statutory presumption",
    ),
]


@dataclass(frozen=True)
class EvidenceQueryClassification:
    """Deterministic classification output for evidence-law queries."""

    is_evidence_query: bool
    statutory_acts: list[str] = field(default_factory=list)
    evidence_topics: list[str] = field(default_factory=list)
    has_electronic_evidence: bool = False
    has_historical_iea: bool = False
    has_bsa_reference: bool = False
    has_unverified_statutory_mapping: bool = False
    retrieval_focus_terms: list[str] = field(default_factory=list)


def classify_evidence_query(
    query: str,
    statutory_resolver_result: StatutoryResolverResult | None = None,
) -> EvidenceQueryClassification:
    """Classify BSA/IEA and evidentiary topics deterministically without mutating query."""
    text = (query or "").strip()
    if not text:
        return EvidenceQueryClassification(is_evidence_query=False)

    acts: list[str] = []
    if _BSA_MENTION_RE.search(text) or (
        statutory_resolver_result
        and any(cid.startswith("BSA_") for cid in statutory_resolver_result.normalized_ids)
    ):
        acts.append("BSA")

    if _IEA_MENTION_RE.search(text) or (
        statutory_resolver_result
        and any(cid.startswith("IEA_") for cid in statutory_resolver_result.normalized_ids)
    ):
        acts.append("IEA")

    topics: list[str] = []
    focus_terms: list[str] = []
    for topic_name, pattern, phrase in EVIDENCE_TOPIC_PATTERNS:
        if pattern.search(text):
            topics.append(topic_name)
            focus_terms.append(phrase)

    is_evidence = bool(acts or topics)
    has_unverified = False
    if statutory_resolver_result:
        evidence_unverified = [
            uid
            for uid in (
                *statutory_resolver_result.unverified_ids,
                *statutory_resolver_result.not_yet_effective_ids,
            )
            if uid.startswith("IEA_") or uid.startswith("BSA_")
        ]
        has_unverified = bool(evidence_unverified)

    return EvidenceQueryClassification(
        is_evidence_query=is_evidence,
        statutory_acts=acts,
        evidence_topics=topics,
        has_electronic_evidence="electronic_evidence" in topics,
        has_historical_iea="IEA" in acts,
        has_bsa_reference="BSA" in acts,
        has_unverified_statutory_mapping=has_unverified,
        retrieval_focus_terms=focus_terms,
    )
