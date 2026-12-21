# VerdictReason — Final Evidence Index

**Execution Date:** `2026-12-21`

| Evidence ID | Path / Official URL | Date | SHA-256 (where applicable) | Authority | Status | Proves / Does Not Prove |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `EV-01` | `backend/data/raw/bsa/a2023-47.pdf` | `2026-12-19` | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` | India Code (`as_on_2025-10-06`) | `VERIFIED` (baseline) | Proves `2025-10-06` baseline bytes; does NOT prove post-`2025-10-06` currency |
| `EV-02` | `backend/data/raw/bsa/intake_phase_4_3/a2023-47.pdf` | `2026-12-19` | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` | India Code (`as_on_2025-10-06`) | `VERIFIED` (intake) | Proves byte-identical intake file; does NOT prove newer consolidation |
| `EV-03` | `backend/data/raw/bsa/icoming/BSA_2023_Original_Gazette.pdf` | `2026-12-20` | `31ee68ea57b5303bf6697b5d8cb2004b9eb9180d7e9cbcbbdbf5bccab7cda5c1` | `meglaw.gov.in` mirror | `VERIFIED_WITH_LIMITATIONS` | Proves original 2023 Gazette text; does NOT prove central eGazette currency |
| `EV-04` | `backend/data/processed/bsa_phase4/preliminary_review_batches.json` | `2026-12-20` | `N/A` | VerdictReason Automation | `VERIFIED` | Proves `171` eligible + `1` blocked mapping; does NOT prove legal approval |
| `EV-05` | `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json` | `2026-12-20` | `4e9b58c853839731fd210d9637a0780e70e762d36b3fac152cc037505e756df3` | VerdictReason Governance | `VERIFIED` | Proves `BSA-DISC-001` is open; does NOT resolve legal question |
| `EV-06` | `backend/eval/eval_queries.v2.jsonl` | `2026-12-20` | `N/A` | VerdictReason QA | `PENDING_HUMAN_REVIEW` | Proves `10/10` queries ready for annotation; does NOT provide ground truth |
| `EV-07` | `backend/sql/bsa_corpus_proposed.sql` & `bsa_corpus_proposed_phase3.sql` | `2026-12-20` | `580cdb43...` (base) | VerdictReason DB Eng | `DRY_RUN_PASSED` | Proves offline SQL syntax/safety; does NOT prove live DB deployment |
