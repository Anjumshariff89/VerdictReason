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
