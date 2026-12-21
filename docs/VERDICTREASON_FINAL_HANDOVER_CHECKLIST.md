# VerdictReason — Final Handover Checklist (By Responsible Role)

**Execution Date:** `2026-12-21`
**Technical Baseline:** `210 passed` (`pytest`), `15/15` pages (`npm --prefix frontend run build`), `LIVE_SUPABASE_VERIFIED`, `LIVE_GEMINI_VERIFIED`, `LIVE_HTTP_VERIFIED`, `BROWSER_E2E_VERIFIED`, `AUTHENTICATION_VERIFIED`, `RELEASE_SYNC_OK`
**Status:** `LEGAL_REVIEW_PENDING`, `DEPLOYMENT_APPROVAL_PENDING`, **`PRODUCTION_NOT_READY`**

---

## 1. Authoritative Official-Source Verification Owner (`OPEN-01`, `OPEN-02`)
- [ ] Acquire post-`2025-10-06` India Code consolidated BSA PDF (`https://www.indiacode.nic.in/handle/123456789/21494`) and check `https://egazette.gov.in/` & `https://www.mha.gov.in/` for amendments/corrigenda.
- [ ] Place acquired files and 14-field `.manifest.json` sidecars in `backend/data/raw/bsa/intake_phase_4_3/`.
- [ ] Supply `.manifest.json` files for `backend/data/raw/bsa/icoming/BSA_Commencement_Notification_SO849E.pdf` and `THE BHARATIYA SAKSHYA ADHINIYAM, 2023.pdf`.
- [ ] Verify intake passes: `Set-Location backend; ..\.venv\Scripts\python.exe scripts/validate_bsa_intake.py` (exit `0`, `PASS`).

## 2. Qualified Indian Legal Reviewers (`OPEN-03`, `OPEN-04`, `OPEN-05`)
- [ ] Declare reviewer identity and absence of conflict of interest.
- [ ] Adjudicate `BSA-DISC-001` (Section `143(2)`) via `adjudicate_section_143_discrepancy()` in `backend/src/bsa_workspace.py` (`resolved=True`).
- [ ] Review and sign off all `172` entries and `184` chunks in `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` (`verification_status="human_verified"`, strict Boolean `reviewer_sign_off=True`).
- [ ] Verify audit chain integrity via `verify_audit_trail()`.
- [ ] Review cross-statute mappings in `MAPPING_APPROVAL_REGISTER.json` (`backend/src/mapping_approval.py`) or formally confirm disabled.

## 3. Qualified Legal Evaluation Annotators & QA Owner (`OPEN-06`)
- [ ] Annotate all `10` queries in `backend/eval/eval_queries.v2.jsonl` using `backend/eval/annotation_workflow.py` (`10/10` `APPROVED`).
- [ ] Execute live evaluation in a networked environment: `Set-Location backend; ..\.venv\Scripts\python.exe eval/run_ablation.py --live`.

## 4. Authorized DBA, Security & Project Owners (`OPEN-07`)
- [ ] Confirm `OPEN-01` through `OPEN-06` are closed and `7/7` protected SHA-256 hashes match.
- [ ] Run dry-run validator: `Set-Location backend; ..\.venv\Scripts\python.exe scripts/check_bsa_migration.py --dry-run` (`PASS`).
- [ ] Take a full Supabase database backup.
- [ ] Apply `backend/sql/bsa_corpus_proposed.sql` followed by `backend/sql/bsa_corpus_proposed_phase3.sql`.
- [ ] Run verified-only ingestion (`backend/src/bsa_ingest.py`) and verify post-deployment row counts and constraints.
- [ ] Audit production secrets (`ALLOWED_ORIGINS`, `ENVIRONMENT`, `SUPABASE_*`, `GEMINI_API_KEY`) and issue written release authorization.

---

## Reference Documents
- [VERDICTREASON_EXTERNAL_HANDOVER_GUIDE.md](file:///c:/Users/Kulsu/VerdictReason/docs/VERDICTREASON_EXTERNAL_HANDOVER_GUIDE.md)
- [VERDICTREASON_RESPONSIBILITY_AND_ACCEPTANCE_MATRIX.md](file:///c:/Users/Kulsu/VerdictReason/docs/VERDICTREASON_RESPONSIBILITY_AND_ACCEPTANCE_MATRIX.md)
- [VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md](file:///c:/Users/Kulsu/VerdictReason/docs/VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md)
- [VERDICTREASON_FINAL_OPEN_ISSUES_REGISTER.md](file:///c:/Users/Kulsu/VerdictReason/docs/VERDICTREASON_FINAL_OPEN_ISSUES_REGISTER.md)
