# VerdictReason BSA Human Legal Review Governance & Source Currency

> **Status:** All `184` offline BSA chunks and `172` checklist entries remain `pending_review`. The BSA corpus is **NOT legally verified** and **NOT production-ready**. Software schema validation enforces governance invariants only and **does not constitute legal verification**.

---

## 1. Authoritative Source Currency Record

| Item | Details |
| :--- | :--- |
| **Principal Act** | *The Bharatiya Sakshya Adhiniyam, 2023* (Act No. 47 of 2023) |
| **Issuing Authority** | Parliament of India / Ministry of Law and Justice (Legislative Department), hosted on India Code |
| **Enactment / Assent Date** | `2023-12-25` |
| **Commencement Notification** | Ministry of Home Affairs (Judicial Cell-I) Notification **S.O. 849(E)**, dated `2024-02-23`, appointing `2024-07-01` under section 1(3) |
| **Effective Date** | `2024-07-01` |
| **Official URLs** | India Code portal: `https://www.indiacode.nic.in/handle/123456789/21494` ; PDF bitstream recorded in metadata: `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` |
| **Local Source Artifact** | `backend/data/raw/bsa/a2023-47.pdf` (marked *"As on the 6th October, 2025"*, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`) |
| **Currency After 2025-10-06** | **NOT VERIFIED** — Automated search did not surface amending Acts or corrigenda on `egazette.gov.in` or `indiacode.nic.in`, but absence of search results is not proof that no amendments or corrigenda exist. Human reviewers must verify against live India Code / eGazette before sign-off. |

---

## 2. Record-Level Invariants (`HumanReviewRecord`)

`HumanReviewRecord` (`backend/src/bsa_review.py`) is configured with `ConfigDict(frozen=True)`, immutable `tuple` collections (`chunk_ids`, `discrepancy_records`), whitespace-trimming validators, and an `@model_validator(mode="after")` enforcing:
- Non-empty, non-whitespace `section_identifier`, `source_page_references`, and `chunk_ids` (no duplicates).
- Strict 64-character lowercase SHA-256 `source_document_hash` and strict ISO `YYYY-MM-DD` calendar dates.
- Unique `discrepancy_id` values within a review record.
- `review_status == "human_verified"` strictly requires:
  - Non-empty `reviewer_identity_or_role`
  - Valid `review_date`
  - Non-empty `verification_evidence`
  - `reviewer_sign_off=True`
  - Zero unresolved `discrepancy_records`
- `reviewer_sign_off=True` is rejected on any status other than `human_verified`.
- `review_status == "discrepancy_found"` requires at least one `DiscrepancyRecord`.

---

## 3. Discrepancy Lifecycle (`DiscrepancyRecord`)

Discrepancies are logged separately from statutory text (never rewriting chunk text) with 8 categories:
`extraction_error`, `missing_statutory_text`, `incorrect_punctuation`, `incorrect_section_title`, `page_provenance_discrepancy`, `amendment_related_difference`, `schedule_certificate_discrepancy`, `unresolved_legal_interpretation_issue`.

Explicit lifecycle states (`DiscrepancyStatus`):
- `open`
- `awaiting_legal_confirmation`
- `requires_source_correction`
- `resolved`

Governance & compatibility rules:
- `status == "resolved"` and `resolved == True` must agree; flipping `resolved=True` alone is rejected.
- Resolving via `resolve_discrepancy()` requires non-empty `resolution_notes`, `resolved_by_role`, and valid `resolved_date` (`YYYY-MM-DD`).
- Unresolved discrepancies cannot carry completed resolution metadata (`resolution_notes`, `resolved_by_role`, `resolved_date`).

---

## 4. Transition Matrix & Reopen Requirements

| Current Status | Permitted Next Statuses |
| :--- | :--- |
| `pending_review` | `in_review`, `rejected` |
| `in_review` | `discrepancy_found`, `awaiting_legal_confirmation`, `human_verified`, `rejected` |
| `discrepancy_found` | `awaiting_legal_confirmation`, `in_review`, `rejected` |
| `awaiting_legal_confirmation` | `in_review`, `discrepancy_found`, `human_verified`, `rejected` |
| `human_verified` | `discrepancy_found`, `rejected` |
| `rejected` | `in_review` |

- **Reopen rule (`rejected -> in_review`):** Requires an explicit non-empty `reopen_reason` and `reviewer_identity_or_role`.
- **Material reset rule (`human_verified -> discrepancy_found | rejected`):** Automatically clears `reviewer_sign_off=False` and clears prior `verification_evidence` unless explicitly supplied, preventing stale sign-off retention.

---

## 5. Pydantic Immutability, `model_copy()` Limitations & Validation Boundaries

- In Pydantic v2, `ConfigDict(frozen=True)` blocks direct attribute assignment (`rec.review_status = ...`), **but `model_copy(update=...)` bypasses Pydantic field and model validators by design**.
- To close this bypass at workflow boundaries, `validate_review_record(record)` reconstructs and revalidates the record via `HumanReviewRecord.model_validate(record.model_dump(mode="python"))` at the start of `transition_review_status()`, and `transition_review_status()` also revalidates the returned record.
- **Residual limitation:** Any external caller that constructs a `model_copy(update=...)` object and reads it *without* passing it through `validate_review_record()` or `transition_review_status()` could still hold an unvalidated in-memory object until boundary validation runs.

---

## 6. Human-Review Responsibilities

1. Verify currency of the 6 October 2025 India Code PDF against live India Code / eGazette.
2. Compare all `172` entries (`170` sections + `SCHEDULE_PART_A` + `SCHEDULE_PART_B`) against the official text.
3. Log any discrepancies separately without modifying source content.
4. Provide authentic reviewer identity, date, and verification evidence before signing off.
5. **Software validation does not constitute legal verification.**
