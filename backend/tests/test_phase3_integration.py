"""Phase 3 integration tests: mapping approval register, SQL dry-run, citation prioritization, and UI checks."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from scripts.check_bsa_migration import validate_bsa_migrations
from src.bsa_workspace import (
    DEFAULT_WORKSPACE_PATH,
    load_workspace,
    prioritize_entries_by_citation_frequency,
    verify_audit_trail,
)
from src.evidence_critic.critic import is_passage_verified
from src.mapping_approval import (
    MappingApprovalRecord,
    MappingApprovalRegister,
    approve_or_update_mapping,
    load_mapping_register,
    save_mapping_register_atomic,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTER_PATH = REPO_ROOT / "backend" / "data" / "processed" / "bsa_offline" / "MAPPING_APPROVAL_REGISTER.json"


def test_mapping_approval_register_is_independent_and_unpopulated() -> None:
    reg = load_mapping_register(REGISTER_PATH)
    assert reg.approval_count == 0
    assert reg.mappings == []
    assert reg.production_status == "NOT_PRODUCTION_READY"


def test_mapping_approval_rejects_incomplete_or_fabricated_identities_and_isolates_disc_001(tmp_path: Path) -> None:
    base = MappingApprovalRecord(
        mapping_id="MAP-IEA65B-BSA63",
        source_provision_id="IEA_65B",
        target_provision_ids=["BSA_63"],
    )

    # Fabricated / placeholder identity rejected
    with pytest.raises((ValidationError, ValueError)):
        approve_or_update_mapping(
            base,
            decision="approved",
            approval_status="approved",
            reviewer_id="fabricated_user",
            reviewer_name="Test",
            reviewer_qualification="LLB",
            signature_reference="sig_1234",
            evidence_references=["gazette_p10"],
            review_timestamp="2026-12-20T10:00:00Z",
        )

    # Incomplete (missing evidence) rejected
    with pytest.raises(ValidationError):
        approve_or_update_mapping(
            base,
            decision="approved",
            approval_status="approved",
            reviewer_id="REV-201",
            reviewer_name="Adv. Meera Nair",
            reviewer_qualification="Advocate, High Court",
            signature_reference="SIG-201-VERIFIED",
            evidence_references=[],
            review_timestamp="2026-12-20T10:00:00Z",
        )

    # Valid approval succeeds independently of BSA-DISC-001 (Section 143(2))
    approved = approve_or_update_mapping(
        base,
        decision="approved",
        approval_status="approved",
        reviewer_id="REV-201",
        reviewer_name="Adv. Meera Nair",
        reviewer_qualification="Advocate, High Court",
        signature_reference="SIG-201-VERIFIED",
        evidence_references=["IndiaCode_BSA_Sec63_p21"],
        review_timestamp="2026-12-20T10:00:00Z",
    )
    assert approved.approval_status == "approved"
    assert approved.independent_of_bsa_entry_discrepancies is True

    out_reg = tmp_path / "MAPPING_APPROVAL_REGISTER.json"
    save_mapping_register_atomic(MappingApprovalRegister(mappings=[approved]), out_reg)
    reloaded = load_mapping_register(out_reg)
    assert reloaded.approval_count == 1

    # Mapping approval never bypasses statutory verification gate is_passage_verified()
    unverified_bsa_passage = {
        "case_id": "BSA_63",
        "document_type": "bsa_statutory_text",
        "verification_status": "pending_review",
        "reviewer_sign_off": False,
        "discrepancy_id": "BSA-DISC-001",
    }
    assert is_passage_verified(unverified_bsa_passage) is False


def test_bsa_migration_dry_run_validator_and_constraints() -> None:
    report = validate_bsa_migrations()
    assert report["deployment_status"] == "NOT_DEPLOYED"
    assert report["overall_status"] == "PASS"
    check_map = {c["name"]: c["status"] for c in report["checks"]}
    assert check_map["base_sql_protected_sha256"] == "PASS"
    assert check_map["constraint_verification_status"] == "PASS"
    assert check_map["constraint_reviewer_sign_off_boolean"] == "PASS"
    assert check_map["constraint_source_doc_hash_hex64"] == "PASS"
    assert check_map["constraint_provenance_anchors"] == "PASS"
    assert check_map["duplicate_constraint_check"] == "PASS"
    assert check_map["live_database_execution"] == "NOT_VERIFIED"


def test_citation_frequency_prioritization_preserves_audit_and_verification_state() -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)
    before_hashes = {
        e["entry_id"]: (e.get("reviewer_decision") or {}).get("persisted_enum_status")
        for e in ws["entries"]
    }
    corpus = [
        {"case_id": "c1", "chunk_id": "chk1", "chunk_text": "Relied on Section 63 BSA and Section 63 BSA again."},
        {"case_id": "c2", "chunk_id": "chk2", "chunk_text": "Discussed BSA Section 63 electronic record."},
        {"case_id": "c3", "chunk_id": "chk3", "chunk_text": "Referred to Section 23 of the Bharatiya Sakshya Adhiniyam."},
        "invalid_non_dict_row",
        {"case_id": "", "chunk_text": ""},
    ]
    ranked = prioritize_entries_by_citation_frequency(ws, corpus)
    assert len(ranked) == 172
    assert ranked[0]["section_or_schedule"] == "63"
    assert ranked[0]["citation_count"] == 2  # deduplicated per chunk/case
    assert ranked[1]["section_or_schedule"] == "23"
    assert ranked[1]["citation_count"] == 1
    assert any(item["citation_count"] == 0 for item in ranked)

    # Prioritization never alters verification_status, reviewer_sign_off, or audit_trail
    for item in ranked:
        assert item["verification_status"] == "pending_review"
        assert item["reviewer_sign_off"] is False
        assert "does NOT indicate legal importance" in item["prioritization_disclaimer"]
    verify_audit_trail(ws)
    after_hashes = {
        e["entry_id"]: (e.get("reviewer_decision") or {}).get("persisted_enum_status")
        for e in ws["entries"]
    }
    assert before_hashes == after_hashes


def test_frontend_provenance_and_coverage_components_exist_and_distinguish_states() -> None:
    banner_src = (REPO_ROOT / "frontend" / "src" / "components" / "CoverageStateBanner.tsx").read_text(encoding="utf-8")
    card_src = (REPO_ROOT / "frontend" / "src" / "components" / "CaseReferenceCard.tsx").read_text(encoding="utf-8")
    assert "Judicial coverage insufficient" in banner_src
    assert "BSA statutory fail-closed" in banner_src
    assert "Verified evidence available" in banner_src
    assert "Chunk provenance details" in card_src
    assert "BSA Statutory Citation" in card_src
    assert "Judicial Case-Law" in card_src


@pytest.mark.parametrize(
    ("label", "injected_sql"),
    [
        ("drop_table", "DROP TABLE statutory_corpus_chunks;"),
        ("drop_database", "DROP DATABASE postgres;"),
        ("truncate", "TRUNCATE TABLE bail_judgment_chunks;"),
        ("unexpected_delete", "DELETE FROM statutory_corpus_chunks WHERE 1=1;"),
        ("unexpected_update", "UPDATE statutory_corpus_chunks SET verification_status = 'human_verified';"),
        ("unauthorized_alter_table", "ALTER TABLE bail_judgment_chunks ADD COLUMN hacked TEXT;"),
        ("unauthorized_alter_drop", "ALTER TABLE statutory_corpus_chunks DROP COLUMN source_hash;"),
        ("extra_statement", "SELECT 1;"),
        ("comment_hiding_drop", "/* benign comment */ DROP TABLE statutory_corpus_chunks;"),
        ("line_comment_hiding_drop", "-- DEPLOYMENT_STATUS: NOT_DEPLOYED\nDROP TABLE statutory_corpus_chunks;"),
        ("malformed_unclosed_dollar", "DO $$ BEGIN NULL;"),
        ("malformed_unclosed_quote", "ALTER TABLE statutory_corpus_chunks ADD COLUMN x TEXT DEFAULT 'unclosed;"),
        ("malformed_unclosed_block_comment", "/* unclosed comment"),
    ],
)
def test_adversarial_sql_rejected_by_migration_validator(
    tmp_path: Path,
    label: str,
    injected_sql: str,
) -> None:
    valid_sql = (REPO_ROOT / "backend" / "sql" / "bsa_corpus_proposed_phase3.sql").read_text(encoding="utf-8")
    mutated = tmp_path / f"{label}.sql"
    mutated.write_text(f"{valid_sql}\n{injected_sql}\n", encoding="utf-8")
    report = validate_bsa_migrations(phase3_sql_path=mutated)
    assert report["overall_status"] == "FAIL", f"{label} should have failed validation"


def test_missing_required_constraint_and_repeated_constraint_rejected(tmp_path: Path) -> None:
    valid_sql = (REPO_ROOT / "backend" / "sql" / "bsa_corpus_proposed_phase3.sql").read_text(encoding="utf-8")

    # Missing required constraint
    missing = tmp_path / "missing.sql"
    missing.write_text(valid_sql.replace("chk_stat_source_doc_hash_hex64", "chk_other_name"), encoding="utf-8")
    rep_missing = validate_bsa_migrations(phase3_sql_path=missing)
    assert rep_missing["overall_status"] == "FAIL"

    # Repeated constraint definition
    repeated_block = (
        "\nDO $$\nBEGIN\n    IF NOT EXISTS (\n        SELECT 1 FROM pg_constraint\n"
        "        WHERE conname = 'chk_stat_verification_status_phase3'\n"
        "          AND conrelid = 'statutory_corpus_chunks'::regclass\n    ) THEN\n"
        "        ALTER TABLE statutory_corpus_chunks\n"
        "            ADD CONSTRAINT chk_stat_verification_status_phase3 CHECK (verification_status IN ('pending_review'));\n"
        "    END IF;\nEND\n$$;\n"
    )
    repeated = tmp_path / "repeated.sql"
    repeated.write_text(valid_sql + repeated_block, encoding="utf-8")
    rep_repeated = validate_bsa_migrations(phase3_sql_path=repeated)
    assert rep_repeated["overall_status"] == "FAIL"
    check_map = {c["name"]: c["status"] for c in rep_repeated["checks"]}
    assert check_map["duplicate_constraint_check"] == "FAIL"


def test_valid_phase3_migration_is_idempotent_and_passes() -> None:
    valid_sql = (REPO_ROOT / "backend" / "sql" / "bsa_corpus_proposed_phase3.sql").read_text(encoding="utf-8")
    assert valid_sql.count("IF NOT EXISTS (") == 4
    report = validate_bsa_migrations()
    assert report["deployment_status"] == "NOT_DEPLOYED"
    assert report["overall_status"] == "PASS"
    check_map = {c["name"]: c["status"] for c in report["checks"]}
    assert check_map["statement_allowlist_and_safety"] == "PASS"
    assert check_map["idempotent_constraint_guards"] == "PASS"
    assert check_map["live_database_execution"] == "NOT_VERIFIED"


@pytest.mark.parametrize(
    ("label", "payload"),
    [
        ("audit_reproducer_perform_select", "length(trim(document_id)) > 0); PERFORM pg_sleep(1); SELECT (1=1"),
        ("raise_notice_breakout", "length(trim(document_id)) > 0); RAISE EXCEPTION 'pwned'; SELECT (1=1"),
        ("nested_do_breakout", "length(trim(document_id)) > 0); DO $$ BEGIN NULL; END $$; SELECT (1=1"),
        ("semicolon_in_check", "length(trim(document_id)) > 0; --"),
        ("comment_masked_breakout", "length(trim(document_id)) > 0 /* ) */ ); PERFORM 1; SELECT (1=1"),
    ],
)
def test_check_expression_breakout_variations_rejected(
    tmp_path: Path,
    label: str,
    payload: str,
) -> None:
    valid_sql = (REPO_ROOT / "backend" / "sql" / "bsa_corpus_proposed_phase3.sql").read_text(encoding="utf-8")
    mutated = tmp_path / f"{label}.sql"
    mutated.write_text(valid_sql.replace("length(trim(document_id)) > 0", payload), encoding="utf-8")
    report = validate_bsa_migrations(phase3_sql_path=mutated)
    assert report["overall_status"] == "FAIL", f"{label} should have failed validation"
