# VerdictReason — Final Legal Review Guidelines (Phase 2)

- **Scope:** `172` statutory/schedule entries and `184` corpus chunks of *The Bharatiya Sakshya Adhiniyam, 2023* (`as_on_2025-10-06`).
- **Independence & Qualification:** Reviewers must be qualified Indian legal professionals (Advocate / Legal Researcher) independent of automated pipeline engineering, with documented authorization.
- **No Fictional or Automated Approvals:** Creating `BSA_FINAL_LEGAL_REVIEW_REGISTER.csv` does **not** constitute legal review. All `172` entries and `184` chunks remain **`PENDING_EXTERNAL_HUMAN_REVIEW`**.
- **Workflow Rules:** Follow `docs/BSA_HUMAN_LEGAL_REVIEW_EXECUTION_GUIDE.md`; use `backend/src/bsa_workspace.py` (`record_entry_decision()`, `adjudicate_section_143_discrepancy()`); never approve continuation chunks in isolation; keep `BSA-DISC-001` blocked until adjudicated.
