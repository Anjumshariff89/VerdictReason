"""Legal-text-aware sentence splitter that preserves legal abbreviations."""

from __future__ import annotations

import re

# Abbreviations that never end a sentence before a following token
_NON_TERMINAL_ABBRS = (
    "Sec.",
    "s.",
    "v.",
    "vs.",
    "Crl.A.",
    "No.",
    "Dr.",
    "Mr.",
    "Mrs.",
    "Ms.",
    "Hon'ble",
    "Art.",
    "U.O.I.",
    "U.P.",
)

# Abbreviations whose internal dots should not split, though their final period can end a sentence
_DOTTED_ACT_ABBRS = (
    "Cr.P.C.",
    "I.P.C.",
    "B.N.S.S.",
    "B.N.S.",
)

_ABBR_PLACEHOLDER_PREFIX = "\x00ABBR"
_NON_TERM_SORTED = sorted(_NON_TERMINAL_ABBRS, key=len, reverse=True)
_NON_TERM_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(a) for a in _NON_TERM_SORTED) + r")",
    re.IGNORECASE,
)

_DOTTED_SORTED = sorted(_DOTTED_ACT_ABBRS, key=len, reverse=True)
_DOTTED_RE = re.compile(
    r"(?<![A-Za-z0-9])(" + "|".join(re.escape(a) for a in _DOTTED_SORTED) + r")",
    re.IGNORECASE,
)

# Split on sentence-ending punctuation followed by whitespace and a new sentence start
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


def split_legal_sentences(text: str) -> list[str]:
    """Split legal prose into sentences without breaking on common legal abbreviations."""
    if not text or not text.strip():
        return []

    replacements: list[tuple[str, str]] = []

    def _mask_non_term(match: re.Match[str]) -> str:
        token = f"{_ABBR_PLACEHOLDER_PREFIX}{len(replacements)}\x00"
        replacements.append((token, match.group(0)))
        return token

    def _mask_dotted(match: re.Match[str]) -> str:
        orig = match.group(0)
        # Keep the trailing period so a capitalized new sentence after it still splits
        stem = orig[:-1]
        token = f"{_ABBR_PLACEHOLDER_PREFIX}{len(replacements)}\x00"
        replacements.append((token, stem))
        return f"{token}."

    masked = _NON_TERM_RE.sub(_mask_non_term, text.strip())
    masked = _DOTTED_RE.sub(_mask_dotted, masked)
    raw_parts = _SENTENCE_SPLIT_RE.split(masked)

    sentences: list[str] = []
    for part in raw_parts:
        restored = part
        for token, orig in replacements:
            restored = restored.replace(token, orig)
        cleaned = restored.strip()
        if cleaned:
            sentences.append(cleaned)
    return sentences
