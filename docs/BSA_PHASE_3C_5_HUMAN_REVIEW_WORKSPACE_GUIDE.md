# Phase 3C.5 — Human Review Workspace Guide

- **Workspace Artifact:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` (`172` entries, `184` chunks; `BSA_HUMAN_REVIEW_MATRIX.json` preserved unmodified).
- **Governance Enforcement:** `backend/src/bsa_review.py` (`validate_review_record()`, `transition_review_status()`, `resolve_discrepancy()`).

## Display Label to Persisted Enum Mapping
| Reviewer Workspace Display Label | Persisted `bsa_review.py` Enum |
| :--- | :--- |
| `Not yet reviewed` | `pending_review` |
| `Under review` | `in_review` |
| `Verified by qualified reviewer` | `human_verified` |
| `Rejected` | `rejected` |
| `Requires clarification` | `discrepancy_found` |
| `Blocked by source uncertainty` | `awaiting_legal_confirmation` |

## Section 143 (`BSA-DISC-001`) Dedicated Evidence Package
- **PDF Page `46` / `operative.txt`:** `"...testified on his examination -in-\nchief."`
- **Processed Chunk (`sec_143__part_0`):** `"...testified on his examination-in-chief."`
- **Status:** `awaiting_legal_confirmation` (`resolved: false`). Resolve only via `resolve_discrepancy()` with `resolution_notes`, `resolved_by_role`, and `resolved_date`.
