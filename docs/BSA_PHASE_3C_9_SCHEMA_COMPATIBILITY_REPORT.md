# VerdictReason Phase 3C.9 — Schema Compatibility Report

- **Template File:** `docs/BSA_REVIEW_PACKET_TEMPLATE.json` (`template_version: "2.0"`)
- **Backend Models:** `HumanReviewRecord` & `DiscrepancyRecord` (`backend/src/bsa_review.py`)

| Legacy Template Field | Aligned Backend Field | Target Model |
| :--- | :--- | :--- |
| `reviewer_id` | `reviewer_identity_or_role` / `resolved_by_role` | `HumanReviewRecord` / `DiscrepancyRecord` |
| `reviewed_at` | `review_date` / `resolved_date` (`YYYY-MM-DD`) | `HumanReviewRecord` / `DiscrepancyRecord` |
| `evidence_ref` | `verification_evidence` / `resolution_notes` | `HumanReviewRecord` / `DiscrepancyRecord` |
| `status` (entry) | `review_status` | `HumanReviewRecord` |
| `disposition_options` | `disposition_guidance` (non-persisted guidance) | Documentation / Workflow |
| *(missing)* | `source_page_references`, `source_document_hash`, `discrepancy_records` | `HumanReviewRecord` |

- **Direct Validation Confirmed:** `DiscrepancyRecord.model_validate(tpl["discrepancy_adjudication_template"])` and `HumanReviewRecord.model_validate(entry_payload)` pass directly in `test_review_packet_template_direct_model_compatibility`.
