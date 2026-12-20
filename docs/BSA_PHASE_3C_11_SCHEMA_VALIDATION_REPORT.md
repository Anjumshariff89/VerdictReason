# VerdictReason Phase 3C.11 — Schema Validation Report

| Model | `frozen` | `extra` | Strict Booleans | Evidence Min Length | Placeholder & Future-Date Rejection |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `DiscrepancyRecord` | `True` | `"forbid"` | `resolved: StrictBool` | `resolution_notes >= 5` | `reported_by_role`, `resolved_by_role`, `resolution_notes`; `reported_date`, `resolved_date` |
| `HumanReviewRecord` | `True` | `"forbid"` | `reviewer_sign_off: StrictBool` | `verification_evidence >= 5` | `reviewer_identity_or_role`, `verification_evidence`, `reopen_reason`; `review_date` |
