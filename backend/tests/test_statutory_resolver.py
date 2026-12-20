"""Unit tests for the deterministic rule-based statutory_resolver module."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.constants import TRANSITION_NOTICE
from src.statutory_resolver import (
    DEFAULT_MAPPING_PATH,
    MappingTableFile,
    StatutoryMappingError,
    StatutoryResolver,
)

SYNTHETIC_PATH = Path(__file__).resolve().parent / "fixtures" / "synthetic_mappings.v1.json"


@pytest.fixture()
def synthetic_resolver() -> StatutoryResolver:
    return StatutoryResolver(mapping_path=SYNTHETIC_PATH)


def test_bidirectional_forward_and_reverse(synthetic_resolver: StatutoryResolver) -> None:
    ipc_res = synthetic_resolver.resolve(query_text="Bail under Section 420 IPC")
    assert ipc_res.status == "ok"
    assert ipc_res.normalized_ids == ["IPC_420"]
    assert ipc_res.mappings[0].direction == "forward"
    assert ipc_res.mappings[0].new_provision_ids == ["BNS_318"]
    assert ipc_res.mappings[0].status == "modified"
    assert ipc_res.transition_notice == TRANSITION_NOTICE

    bns_res = synthetic_resolver.resolve(query_text="Bail under BNS 318")
    assert bns_res.status == "ok"
    assert bns_res.normalized_ids == ["BNS_318"]
    assert bns_res.mappings[0].direction == "reverse"
    assert bns_res.mappings[0].old_provision_id == "IPC_420"
    assert bns_res.transition_notice == TRANSITION_NOTICE

    crpc_res = synthetic_resolver.resolve(query_text="Anticipatory bail u/s 438 Cr.P.C.")
    assert crpc_res.normalized_ids == ["CrPC_438"]
    assert crpc_res.mappings[0].new_provision_ids == ["BNSS_482"]

    bnss_res = synthetic_resolver.resolve(query_text="Section 482 of the Bharatiya Nagarik Suraksha Sanhita")
    assert bnss_res.normalized_ids == ["BNSS_482"]
    assert bnss_res.mappings[0].direction == "reverse"
    assert bnss_res.mappings[0].old_provision_id == "CrPC_438"


def test_normalization_forms_aliases_and_deduplication(synthetic_resolver: StatutoryResolver) -> None:
    raw = (
        "Sec. 420 IPC, IPC 420, s.420 IPC, u/s 420 IPC, "
        "Section 420 of IPC, Section 420 of the Indian Penal Code, "
        "Section 438 Code of Criminal Procedure, B.N.S. 318, B.N.S.S. 482, "
        "Bharatiya Nyaya Sanhita 103"
    )
    res = synthetic_resolver.resolve(query_text=raw)
    assert res.normalized_ids == ["IPC_420", "CrPC_438", "BNS_318", "BNSS_482", "BNS_103"]
    # Raw query string must never be mutated
    assert "Indian Penal Code" in raw


def test_bnss_does_not_collide_with_bns(synthetic_resolver: StatutoryResolver) -> None:
    res = synthetic_resolver.resolve(query_text="Section 482 BNSS")
    assert res.normalized_ids == ["BNSS_482"]
    assert all(not cid.startswith("BNS_") for cid in res.normalized_ids)


def test_subsections_and_parent_fallback(synthetic_resolver: StatutoryResolver) -> None:
    res = synthetic_resolver.resolve(query_text="Section 376(2)(a) IPC and 420A IPC")
    assert res.normalized_ids == ["IPC_376(2)(a)", "IPC_420A"]

    parent_hit = [m for m in res.mappings if m.query_id == "IPC_376(2)(a)"]
    assert len(parent_hit) == 1
    assert parent_hit[0].matched_id == "IPC_376"
    assert parent_hit[0].match_level == "parent"
    assert "IPC_420A" in res.unverified_ids
    assert res.resolution_statuses["IPC_420A"] == "not_in_table"


def test_lists_and_unexpanded_ranges(synthetic_resolver: StatutoryResolver) -> None:
    res = synthetic_resolver.resolve(
        query_text="Sections 406, 420 IPC, 420/120B IPC, 406 and 420 IPC, and 302-304 IPC"
    )
    assert "IPC_406" in res.normalized_ids
    assert "IPC_420" in res.normalized_ids
    assert "IPC_120B" in res.normalized_ids
    assert "IPC_302" in res.normalized_ids
    assert "IPC_304" in res.normalized_ids
    assert "IPC_303" not in res.normalized_ids
    assert len(res.unexpanded_ranges) == 1
    assert res.unexpanded_ranges[0].start == "302"
    assert res.unexpanded_ranges[0].end == "304"


def test_bare_section_ambiguous_and_non_target_acts_ignored(synthetic_resolver: StatutoryResolver) -> None:
    res = synthetic_resolver.resolve(
        query_text="Bail under Section 438, Section 138 NI Act, Article 21, Section 482 of the Companies Act"
    )
    assert res.status == "no_match"
    assert res.normalized_ids == []
    assert res.ambiguous_references == ["Section 438"]
    assert res.transition_notice is None


def test_split_and_merged_reverse_status_flip(synthetic_resolver: StatutoryResolver) -> None:
    forward_split = synthetic_resolver.resolve(query_text="Section 376 IPC")
    assert forward_split.mappings[0].status == "split"

    reverse_split_as_merged = synthetic_resolver.resolve(query_text="Section 64 BNS")
    assert reverse_split_as_merged.mappings[0].direction == "reverse"
    assert reverse_split_as_merged.mappings[0].status == "merged"

    reverse_merged_as_split = synthetic_resolver.resolve(query_text="Section 316 BNS")
    assert len(reverse_merged_as_split.mappings) == 2
    assert {m.old_provision_id for m in reverse_merged_as_split.mappings} == {"IPC_406", "IPC_409"}
    assert all(m.status == "split" for m in reverse_merged_as_split.mappings)


def test_pending_review_ignored_and_not_in_table(synthetic_resolver: StatutoryResolver) -> None:
    res = synthetic_resolver.resolve(query_text="Section 439 CrPC and Section 999 IPC")
    assert res.mappings == []
    assert res.unverified_ids == ["CrPC_439", "IPC_999"]
    assert res.resolution_statuses["CrPC_439"] == "not_in_table"
    assert res.resolution_statuses["IPC_999"] == "not_in_table"


def test_no_match_when_no_sections(synthetic_resolver: StatutoryResolver) -> None:
    res = synthetic_resolver.resolve(query_text="What factors do courts consider for bail?")
    assert res.status == "no_match"
    assert res.normalized_ids == []
    assert res.transition_notice is None


def test_production_mapping_table_guard_and_empty_behavior() -> None:
    import json

    raw = json.loads(DEFAULT_MAPPING_PATH.read_text(encoding="utf-8"))
    table = MappingTableFile.model_validate(raw)
    for entry in table.entries.values():
        assert entry.source_reference.strip()
        assert entry.verification_date.strip()
        assert entry.verification_status == "human_verified"

    prod_resolver = StatutoryResolver(mapping_path=DEFAULT_MAPPING_PATH)
    res = prod_resolver.resolve(query_text="Section 420 IPC and Section 438 CrPC")
    assert res.status == "ok"
    assert res.transition_notice == TRANSITION_NOTICE
    if not table.entries:
        assert res.mappings == []
        assert res.unverified_ids == ["IPC_420", "CrPC_438"]
        assert res.resolution_statuses == {
            "IPC_420": "not_in_table",
            "CrPC_438": "not_in_table",
        }


def test_missing_mapping_file_raises() -> None:
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=Path("does_not_exist.json"))


def _write_temp_table(tmp_path: Path, entries: dict | list, **overrides) -> Path:
    import json

    payload = {
        "schema_version": "1.0.0",
        "data_version": "0.0.1-test",
        "last_updated": "2026-12-19",
        "entries": entries,
        **overrides,
    }
    p = tmp_path / "mappings.json"
    p.write_text(json.dumps(payload), encoding="utf-8")
    return p


def test_schema_all_mapping_types_and_new_repealed_bsa(tmp_path: Path) -> None:
    path = _write_temp_table(
        tmp_path,
        {
            "M_REPEALED": {
                "mapping_id": "M_REPEALED",
                "source_act": "IPC",
                "source_provision": "124A",
                "mapping_type": "repealed",
                "source_reference": "TEST_SOURCE_REPEAL",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
                "verified_by": "legal-reviewer-1",
                "effective_date": "2024-07-01",
                "notes": "Synthetic repealed entry.",
            },
            "M_NEW_BSA": {
                "mapping_id": "M_NEW_BSA",
                "target_act": "BSA",
                "target_provision_ids": ["BSA_63"],
                "mapping_type": "new",
                "source_reference": "TEST_SOURCE_BSA_NEW",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
                "verified_by": "legal-reviewer-1",
                "effective_date": "2024-07-01",
                "notes": "Synthetic new BSA provision.",
            },
            "M_IEA_BSA": {
                "mapping_id": "M_IEA_BSA",
                "source_act": "IEA",
                "source_provision": "65B",
                "target_act": "BSA",
                "target_provision_ids": ["BSA_63"],
                "mapping_type": "modified",
                "source_reference": "TEST_SOURCE_IEA_65B",
                "verification_status": "rejected",
                "verification_date": "2026-12-19",
                "verified_by": "legal-reviewer-1",
                "effective_date": "2024-07-01",
                "notes": "Rejected entry must never enter indices.",
            },
        },
    )
    resolver = StatutoryResolver(mapping_path=path)

    rep = resolver.resolve(query_text="Section 124A IPC", as_of_date="2024-07-01")
    assert rep.historical_ids == ["IPC_124A"]
    assert rep.mappings[0].status == "repealed"
    assert rep.mappings[0].new_provision_ids == []

    new_bsa = resolver.resolve(
        query_text="Electronic evidence under Section 63 BSA and Section 65B Indian Evidence Act",
        as_of_date="2024-07-01",
    )
    assert new_bsa.current_ids == ["BSA_63"]
    assert new_bsa.historical_ids == ["IEA_65B"]
    assert len(new_bsa.mappings) == 1
    assert new_bsa.mappings[0].direction == "new"
    assert new_bsa.mappings[0].old_provision_id is None
    assert "IEA_65B" in new_bsa.unverified_ids


def test_verification_status_and_provenance_validation(tmp_path: Path) -> None:
    # Missing source_reference
    bad_source = _write_temp_table(
        tmp_path,
        {
            "M1": {
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "source_reference": "   ",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            }
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=bad_source)

    # Blank verified_by
    bad_reviewer = _write_temp_table(
        tmp_path,
        {
            "M1": {
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "source_reference": "REF",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
                "verified_by": "   ",
            }
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=bad_reviewer)

    # Invalid ISO calendar date (Feb 30)
    bad_date = _write_temp_table(
        tmp_path,
        {
            "M1": {
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "source_reference": "REF",
                "verification_status": "human_verified",
                "verification_date": "2026-02-30",
            }
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=bad_date)


def test_temporal_effective_date_and_as_of_date(tmp_path: Path) -> None:
    path = _write_temp_table(
        tmp_path,
        {
            "IPC_420": {
                "mapping_id": "M_420",
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "source_reference": "SYNTHETIC_REF",
                "verification_status": "human_verified",
                "verification_date": "2024-06-01",
                "verified_by": "reviewer",
                "effective_date": "2024-07-01",
            }
        },
    )
    resolver = StatutoryResolver(mapping_path=path)

    before = resolver.resolve(query_text="Section 420 IPC", as_of_date="2024-06-30")
    assert before.mappings == []
    assert before.not_yet_effective_ids == ["IPC_420"]
    assert before.resolution_statuses["IPC_420"] == "not_yet_effective"
    assert before.historical_ids == ["IPC_420"]

    on_date = resolver.resolve(query_text="Section 420 IPC", as_of_date="2024-07-01")
    assert len(on_date.mappings) == 1
    assert on_date.not_yet_effective_ids == []

    with pytest.raises(StatutoryMappingError):
        resolver.resolve(query_text="Section 420 IPC", as_of_date="not-a-date")


def test_conflict_detection_duplicate_ids_and_invalid_version(tmp_path: Path) -> None:
    dup_id = _write_temp_table(
        tmp_path,
        {
            "K1": {
                "mapping_id": "SAME_ID",
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "source_reference": "REF1",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
            "K2": {
                "mapping_id": "SAME_ID",
                "old_provision_id": "IPC_302",
                "new_provision_ids": ["BNS_103"],
                "mapping_type": "exact_match",
                "source_reference": "REF2",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=dup_id)

    dup_source = _write_temp_table(
        tmp_path,
        {
            "K1": {
                "mapping_id": "M1",
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "source_reference": "REF1",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
            "K2": {
                "mapping_id": "M2",
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_319"],
                "mapping_type": "modified",
                "source_reference": "REF2",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=dup_source)

    bad_version = _write_temp_table(tmp_path, {}, data_version="invalid_version")
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=bad_version)


def test_phase3a1_notes_sync_strict_dates_and_exact_reverse_conflict(tmp_path: Path) -> None:
    # 1. Conflicting non-empty notes and delta_notes rejected
    bad_notes = _write_temp_table(
        tmp_path,
        {
            "M1": {
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "notes": "First note",
                "delta_notes": "Different note",
                "source_reference": "REF",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            }
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=bad_notes)

    # 2. Compact date without hyphens rejected in schema and as_of_date
    compact_date = _write_temp_table(
        tmp_path,
        {
            "M1": {
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "notes": "Same note",
                "delta_notes": "Same note",
                "source_reference": "REF",
                "verification_status": "human_verified",
                "verification_date": "20261219",
            }
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=compact_date)

    valid_table = _write_temp_table(
        tmp_path,
        {
            "M1": {
                "old_provision_id": "IPC_420",
                "new_provision_ids": ["BNS_318"],
                "mapping_type": "modified",
                "notes": "Same note",
                "delta_notes": "Same note",
                "source_reference": "REF",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
                "effective_date": "2024-07-01",
            }
        },
    )
    resolver = StatutoryResolver(mapping_path=valid_table)
    with pytest.raises(StatutoryMappingError):
        resolver.resolve(query_text="Section 420 IPC", as_of_date="20240701")

    # 3. Duplicate human_verified exact_match reverse targets rejected
    dup_exact_target = _write_temp_table(
        tmp_path,
        {
            "K1": {
                "mapping_id": "M1",
                "old_provision_id": "IPC_302",
                "new_provision_ids": ["BNS_103"],
                "mapping_type": "exact_match",
                "source_reference": "REF1",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
            "K2": {
                "mapping_id": "M2",
                "old_provision_id": "IPC_304",
                "new_provision_ids": ["BNS_103"],
                "mapping_type": "exact_match",
                "source_reference": "REF2",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
        },
    )
    with pytest.raises(StatutoryMappingError):
        StatutoryResolver(mapping_path=dup_exact_target)

    # 4. Pending/rejected exact_match overlapping verified exact_match is ignored safely
    non_verified_overlap = _write_temp_table(
        tmp_path,
        {
            "K1": {
                "mapping_id": "M1",
                "old_provision_id": "IPC_302",
                "new_provision_ids": ["BNS_103"],
                "mapping_type": "exact_match",
                "source_reference": "REF1",
                "verification_status": "human_verified",
                "verification_date": "2026-12-19",
            },
            "K2": {
                "mapping_id": "M2",
                "old_provision_id": "IPC_304",
                "new_provision_ids": ["BNS_103"],
                "mapping_type": "exact_match",
                "source_reference": "REF2",
                "verification_status": "pending_review",
                "verification_date": "2026-12-19",
            },
        },
    )
    ok_res = StatutoryResolver(mapping_path=non_verified_overlap).resolve(query_text="Section 103 BNS")
    assert len(ok_res.mappings) == 1
    assert ok_res.mappings[0].old_provision_id == "IPC_302"
