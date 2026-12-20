"""Strictly rule-based, zero-LLM statutory resolver (IPC <-> BNS, CrPC <-> BNSS, IEA <-> BSA)."""

from __future__ import annotations

from datetime import date, datetime, timezone
import json
import re
from pathlib import Path
from typing import Iterable

from pydantic import ValidationError

from src.constants import TRANSITION_NOTICE
from src.statutory_resolver.schemas import (
    MappingEntry,
    MappingTableFile,
    ResolvedMapping,
    StatutoryResolverResult,
    UnexpandedRange,
)

DEFAULT_MAPPING_PATH = Path(__file__).resolve().parent / "data" / "mappings.v1.json"

_LEGACY_ACTS = {"IPC", "CrPC", "IEA"}
_CURRENT_ACTS = {"BNS", "BNSS", "BSA"}

_ACT_ALIASES: list[tuple[str, str]] = [
    ("bharatiya nagarik suraksha sanhita", "BNSS"),
    ("b.n.s.s.", "BNSS"),
    ("bnss", "BNSS"),
    ("code of criminal procedure", "CrPC"),
    ("cr.p.c.", "CrPC"),
    ("crpc", "CrPC"),
    ("bharatiya nyaya sanhita", "BNS"),
    ("b.n.s.", "BNS"),
    ("bns", "BNS"),
    ("indian penal code", "IPC"),
    ("i.p.c.", "IPC"),
    ("ipc", "IPC"),
    ("bharatiya sakshya adhiniyam", "BSA"),
    ("b.s.a.", "BSA"),
    ("bsa", "BSA"),
    ("indian evidence act", "IEA"),
    ("i.e.a.", "IEA"),
    ("evidence act", "IEA"),
    ("iea", "IEA"),
]

_ACT_PATTERN = "|".join(re.escape(alias) for alias, _ in _ACT_ALIASES)
_ACT_BOUNDED = rf"(?<![A-Za-z0-9])({_ACT_PATTERN})(?![A-Za-z0-9])"

_SEC_SINGLE = r"\d+[A-Za-z]?(?:\([0-9A-Za-z]+\))*"
_SEC_ITEM = rf"(?:{_SEC_SINGLE}(?:\s*[-–—]\s*{_SEC_SINGLE})?)"
_SEC_LIST = rf"({_SEC_ITEM}(?:\s*(?:,|/|\band\b)\s*{_SEC_ITEM})*)"

_PREFIX_SEC_ACT_RE = re.compile(
    rf"(?:(?:sections?|secs?\.?|u/s|s\.)\s*)?{_SEC_LIST}\s*(?:of\s+(?:the\s+)?)?{_ACT_BOUNDED}",
    re.IGNORECASE,
)

_ACT_LEADING_SEC_RE = re.compile(
    rf"{_ACT_BOUNDED}\s*(?:sections?|secs?\.?|s\.)?\s*{_SEC_LIST}",
    re.IGNORECASE,
)

_BARE_SECTION_RE = re.compile(
    rf"\b(sections?|secs?\.?|u/s|s\.)\s*({_SEC_SINGLE})(?![0-9A-Za-z(])"
    rf"(?!\s*(?:of\s+(?:the\s+)?[A-Z]|(?:[A-Z][A-Za-z.]*\s+)*(?:Act|Code|Rules|Sanhita|Adhiniyam)\b|[A-Z]{{2,}}\b))",
    re.IGNORECASE,
)

_RANGE_SPLIT_RE = re.compile(r"\s*[-–—]\s*")
_LIST_SPLIT_RE = re.compile(r"\s*(?:,|/|\band\b)\s*", re.IGNORECASE)
_SUBCLAUSE_STRIP_RE = re.compile(r"(?:\([^)]*\))+$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class StatutoryMappingError(RuntimeError):
    """Raised when the statutory mapping table cannot be loaded or fails validation."""


def _canonical_act(raw_act: str) -> str:
    lowered = raw_act.strip().lower()
    for alias, canonical in _ACT_ALIASES:
        if lowered == alias:
            return canonical
    raise ValueError(f"Unrecognized act alias: {raw_act!r}")


def _reverse_status(mapping_type: str) -> str:
    if mapping_type == "split":
        return "merged"
    if mapping_type == "merged":
        return "split"
    return mapping_type


def _parent_provision_id(canonical_id: str) -> str | None:
    if "_" not in canonical_id:
        return None
    act, sec = canonical_id.split("_", 1)
    stripped = _SUBCLAUSE_STRIP_RE.sub("", sec)
    if stripped and stripped != sec:
        return f"{act}_{stripped}"
    return None


def _parse_as_of_date(as_of_date: date | str | None) -> date:
    if as_of_date is None:
        return datetime.now(timezone.utc).date()
    if isinstance(as_of_date, datetime):
        return as_of_date.date()
    if isinstance(as_of_date, date):
        return as_of_date
    raw = str(as_of_date).strip()
    if not _ISO_DATE_RE.match(raw):
        raise StatutoryMappingError(
            f"Invalid as_of_date {as_of_date!r}; expected ISO 8601 YYYY-MM-DD."
        )
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise StatutoryMappingError(
            f"Invalid as_of_date {as_of_date!r}; expected ISO 8601 YYYY-MM-DD."
        ) from exc


def _is_effective(entry: MappingEntry, as_of: date) -> bool:
    if not entry.effective_date:
        return True
    return date.fromisoformat(entry.effective_date) <= as_of


class StatutoryResolver:
    """Deterministic forward and reverse statutory resolver backed by versioned JSON."""

    def __init__(self, mapping_path: Path | str | None = None) -> None:
        self.mapping_path = Path(mapping_path) if mapping_path else DEFAULT_MAPPING_PATH
        self._table: MappingTableFile = self._load_table(self.mapping_path)
        self._forward_index: dict[str, MappingEntry] = {}
        self._reverse_index: dict[str, list[MappingEntry]] = {}
        self._new_index: dict[str, MappingEntry] = {}
        self._build_indices()

    @staticmethod
    def _load_table(path: Path) -> MappingTableFile:
        if not path.is_file():
            raise StatutoryMappingError(f"Statutory mapping file not found: {path}")
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise StatutoryMappingError(f"Failed to parse statutory mapping JSON at {path}: {exc}") from exc
        try:
            return MappingTableFile.model_validate(raw)
        except ValidationError as exc:
            raise StatutoryMappingError(f"Invalid statutory mapping schema at {path}: {exc}") from exc

    def _iter_entries(self) -> list[tuple[str, MappingEntry]]:
        if isinstance(self._table.entries, dict):
            return list(self._table.entries.items())
        return [(e.mapping_id or f"idx_{i}", e) for i, e in enumerate(self._table.entries)]

    def _build_indices(self) -> None:
        self._forward_index.clear()
        self._reverse_index.clear()
        self._new_index.clear()
        for key, entry in self._iter_entries():
            if entry.verification_status != "human_verified":
                continue
            if entry.mapping_type == "new":
                for new_id in entry.target_provision_ids:
                    if new_id in self._new_index or new_id in self._reverse_index:
                        raise StatutoryMappingError(
                            f"Conflicting human_verified mappings for target provision {new_id!r}"
                        )
                    self._new_index[new_id] = entry
                continue

            source_key = entry.old_provision_id or key
            self._forward_index[source_key] = entry
            for new_id in entry.target_provision_ids:
                if new_id in self._new_index:
                    raise StatutoryMappingError(
                        f"Conflicting human_verified mappings for target provision {new_id!r}"
                    )
                existing = self._reverse_index.get(new_id, [])
                if entry.mapping_type == "exact_match" and any(
                    e.mapping_type == "exact_match" for e in existing
                ):
                    raise StatutoryMappingError(
                        f"Conflicting human_verified exact_match mappings for target provision {new_id!r}"
                    )
                self._reverse_index.setdefault(new_id, []).append(entry)

    @property
    def data_version(self) -> str:
        return self._table.data_version

    def _lookup_id(
        self,
        canonical_id: str,
        as_of: date,
    ) -> tuple[list[ResolvedMapping], str]:
        """Look up full canonical_id first, then parent section if sub-clauses exist."""
        act = canonical_id.split("_", 1)[0]
        is_old_act = act in _LEGACY_ACTS

        candidates: list[tuple[str, str]] = [(canonical_id, "exact")]
        parent = _parent_provision_id(canonical_id)
        if parent:
            candidates.append((parent, "parent"))

        for cand_id, level in candidates:
            if is_old_act and cand_id in self._forward_index:
                entry = self._forward_index[cand_id]
                if not _is_effective(entry, as_of):
                    return [], "not_yet_effective"
                return (
                    [
                        ResolvedMapping(
                            query_id=canonical_id,
                            matched_id=cand_id,
                            match_level=level,  # type: ignore[arg-type]
                            direction="forward",
                            old_provision_id=entry.old_provision_id,
                            new_provision_ids=list(entry.target_provision_ids),
                            status=entry.mapping_type,
                            delta_notes=entry.delta_notes,
                            source_reference=entry.source_reference,
                            verification_date=entry.verification_date,
                            verified_by=entry.verified_by,
                            effective_date=entry.effective_date,
                            verification_status="human_verified",
                        )
                    ],
                    entry.mapping_type,
                )

            if not is_old_act and cand_id in self._new_index:
                entry = self._new_index[cand_id]
                if not _is_effective(entry, as_of):
                    return [], "not_yet_effective"
                return (
                    [
                        ResolvedMapping(
                            query_id=canonical_id,
                            matched_id=cand_id,
                            match_level=level,  # type: ignore[arg-type]
                            direction="new",
                            old_provision_id=None,
                            new_provision_ids=list(entry.target_provision_ids),
                            status="new",
                            delta_notes=entry.delta_notes,
                            source_reference=entry.source_reference,
                            verification_date=entry.verification_date,
                            verified_by=entry.verified_by,
                            effective_date=entry.effective_date,
                            verification_status="human_verified",
                        )
                    ],
                    "new",
                )

            if not is_old_act and cand_id in self._reverse_index:
                entries = self._reverse_index[cand_id]
                effective_entries = [e for e in entries if _is_effective(e, as_of)]
                if not effective_entries:
                    return [], "not_yet_effective"
                resolved = [
                    ResolvedMapping(
                        query_id=canonical_id,
                        matched_id=cand_id,
                        match_level=level,  # type: ignore[arg-type]
                        direction="reverse",
                        old_provision_id=entry.old_provision_id,
                        new_provision_ids=list(entry.target_provision_ids),
                        status=_reverse_status(entry.mapping_type),  # type: ignore[arg-type]
                        delta_notes=entry.delta_notes,
                        source_reference=entry.source_reference,
                        verification_date=entry.verification_date,
                        verified_by=entry.verified_by,
                        effective_date=entry.effective_date,
                        verification_status="human_verified",
                    )
                    for entry in effective_entries
                ]
                return resolved, resolved[0].status

        return [], "not_in_table"

    def resolve(
        self,
        sections: Iterable[str] | None = None,
        query_text: str | None = None,
        as_of_date: date | str | None = None,
    ) -> StatutoryResolverResult:
        """Normalize and resolve statutory references without mutating inputs."""
        effective_as_of = _parse_as_of_date(as_of_date)

        inputs: list[str] = []
        if sections:
            inputs.extend(str(s) for s in sections if s and str(s).strip())
        if query_text and query_text.strip():
            inputs.append(query_text)

        detected_sections: list[str] = []
        normalized_ids: list[str] = []
        historical_ids: list[str] = []
        current_ids: list[str] = []
        ambiguous_references: list[str] = []
        unexpanded_ranges: list[UnexpandedRange] = []

        seen_detected: set[str] = set()
        seen_normalized: set[str] = set()
        seen_ambiguous: set[str] = set()
        seen_ranges: set[str] = set()

        def add_section_token(act: str, raw_item: str) -> None:
            item = raw_item.strip()
            if not item:
                return
            if re.search(r"[-–—]", item):
                parts = _RANGE_SPLIT_RE.split(item, maxsplit=1)
                if len(parts) == 2 and parts[0] and parts[1]:
                    start, end = parts[0].strip(), parts[1].strip()
                    if item not in seen_ranges:
                        seen_ranges.add(item)
                        unexpanded_ranges.append(
                            UnexpandedRange(raw=f"{item} {act}", act=act, start=start, end=end)
                        )
                    for endpoint in (start, end):
                        det = f"{act} {endpoint}"
                        cid = f"{act}_{endpoint}"
                        if det not in seen_detected:
                            seen_detected.add(det)
                            detected_sections.append(det)
                        if cid not in seen_normalized:
                            seen_normalized.add(cid)
                            normalized_ids.append(cid)
                            if act in _LEGACY_ACTS:
                                historical_ids.append(cid)
                            elif act in _CURRENT_ACTS:
                                current_ids.append(cid)
                    return

            det = f"{act} {item}"
            cid = f"{act}_{item}"
            if det not in seen_detected:
                seen_detected.add(det)
                detected_sections.append(det)
            if cid not in seen_normalized:
                seen_normalized.add(cid)
                normalized_ids.append(cid)
                if act in _LEGACY_ACTS:
                    historical_ids.append(cid)
                elif act in _CURRENT_ACTS:
                    current_ids.append(cid)

        for text in inputs:
            matched_spans: list[tuple[int, int, str, str]] = []

            for m in _PREFIX_SEC_ACT_RE.finditer(text):
                matched_spans.append((m.start(), m.end(), m.group(2), m.group(1)))

            for m in _ACT_LEADING_SEC_RE.finditer(text):
                s, e = m.start(), m.end()
                overlaps = any(not (e <= ms or s >= me) for ms, me, _, _ in matched_spans)
                if not overlaps:
                    matched_spans.append((s, e, m.group(1), m.group(2)))

            matched_spans.sort(key=lambda item: item[0])

            for _, _, raw_act, raw_list in matched_spans:
                act = _canonical_act(raw_act)
                for item in _LIST_SPLIT_RE.split(raw_list):
                    add_section_token(act, item)

            # Mask matched spans before checking bare section references
            chars = list(text)
            for s, e, _, _ in matched_spans:
                for idx in range(s, e):
                    chars[idx] = " "
            masked = "".join(chars)

            for m in _BARE_SECTION_RE.finditer(masked):
                bare_raw = m.group(0).strip()
                if bare_raw not in seen_ambiguous:
                    seen_ambiguous.add(bare_raw)
                    ambiguous_references.append(bare_raw)

        mappings: list[ResolvedMapping] = []
        unverified_ids: list[str] = []
        not_yet_effective_ids: list[str] = []
        resolution_statuses: dict[str, str] = {}

        for cid in normalized_ids:
            resolved, status = self._lookup_id(cid, effective_as_of)
            resolution_statuses[cid] = status
            if status == "not_in_table":
                unverified_ids.append(cid)
            elif status == "not_yet_effective":
                not_yet_effective_ids.append(cid)
            else:
                mappings.extend(resolved)

        has_target_act = len(normalized_ids) > 0
        return StatutoryResolverResult(
            detected_sections=detected_sections,
            normalized_ids=normalized_ids,
            historical_ids=historical_ids,
            current_ids=current_ids,
            mappings=mappings,
            unverified_ids=unverified_ids,
            not_yet_effective_ids=not_yet_effective_ids,
            resolution_statuses=resolution_statuses,
            ambiguous_references=ambiguous_references,
            unexpanded_ranges=unexpanded_ranges,
            transition_notice=TRANSITION_NOTICE if has_target_act else None,
            status="ok" if has_target_act else "no_match",
            data_version=self.data_version,
        )


def resolve_statutes(
    sections: Iterable[str] | None = None,
    query_text: str | None = None,
    mapping_path: Path | str | None = None,
    as_of_date: date | str | None = None,
) -> StatutoryResolverResult:
    """Convenience function to instantiate StatutoryResolver and resolve references."""
    return StatutoryResolver(mapping_path=mapping_path).resolve(
        sections=sections,
        query_text=query_text,
        as_of_date=as_of_date,
    )
