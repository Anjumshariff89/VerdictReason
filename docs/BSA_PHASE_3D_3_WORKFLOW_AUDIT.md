# VerdictReason Phase 3D.3 — Workflow & Dashboard Audit

- **Decision Safety:**
  - All approval, rejection, and correction transitions delegate to `bsa_review.transition_review_status()` and `resolve_discrepancy()`.
  - Missing/placeholder evidence, invalid/future dates, missing `reviewer_sign_off=True`, invalid state transitions, duplicate `discrepancy_id`s, and unresolved `BSA-DISC-001` all fail closed (`ValueError` / `ValidationError`).
- **Dashboard Accuracy:**
  - `pending_entries` (`172`), `approved_entries` (`0`), `rejected_entries` (`0`), `discrepancy_entries` (`0`), `unresolved_source_currency_entries` (`172`), and `production_status` (`NOT_PRODUCTION_READY`) match the underlying `172` records.
  - Unapproved transitions (`in_review`, `discrepancy_found`, `rejected`) do not increment `approved_entries`.
  - **Confirmed Defect (`F-02`):** `get_progress_dashboard()["unresolved_discrepancies"]` only inspects `section_143_package.discrepancy_record` and does not count newly logged unresolved `DiscrepancyRecord`s attached to other entries.
