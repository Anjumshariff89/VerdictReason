# VerdictReason — Final Open Issues Register

**Execution Date:** `2026-12-21`

| Issue ID | Category | Current Status | Blocker / Description | Responsible Role | Acceptance Condition |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `OPEN-01` | Statutory Currency | `ACCESS_BLOCKED` | Post-`2025-10-06` India Code, eGazette, & MHA verification blocked by sandbox DNS/DevTools isolation | Authoritative Source Owner | Authenticated post-`2025-10-06` PDFs & currency confirmation |
| `OPEN-02` | `icoming/` Provenance | `UNVERIFIED` | `BSA_Commencement_Notification_SO849E.pdf` & `THE BHARATIYA SAKSHYA ADHINIYAM, 2023.pdf` lack download manifests | Authoritative Source Owner | Complete `.manifest.json` files validated |
| `OPEN-03` | Legal Review (`172`/`184`) | `PENDING_HUMAN_REVIEW` | `0 / 172` entries and `0 / 184` chunks reviewed/signed off | Qualified Indian Legal Reviewers | `172/172` `human_verified` (`reviewer_sign_off=True`) |
| `OPEN-04` | `BSA-DISC-001` (Sec. 143(2)) | `AWAITING_LEGAL_REVIEW` | Line-wrap normalization (`examination -in-\nchief` -> `examination-in-chief`) awaits legal determination | Qualified Indian Legal Reviewer | Signed `DiscrepancyRecord` (`resolved=True`) |
| `OPEN-05` | Cross-Statute Mappings | `PENDING_HUMAN_REVIEW` | `mappings.v1.json` (`0` entries) & `MAPPING_APPROVAL_REGISTER.json` (`0` approved) | Qualified Legal Reviewer & Tech Owner | Approved mappings or confirmed disabled |
| `OPEN-06` | Human Evaluation (`10` queries) | `NOT_MEASURED` | `10 / 10` `PENDING_HUMAN_ANNOTATION` in `eval_queries.v2.jsonl` + live eval blocked | Qualified Legal Annotators & QA Owner | `10/10` `APPROVED` + `run_ablation.py --live` |
| `OPEN-07` | DB Migration & Prod Release | `NOT_DEPLOYED` | Migrations undeployed; production release not authorized | Authorized DBA, Security & Project Owners | DBA execution + post-deploy checks + sign-off |

---
*Note (`2026-12-21`): Backend test count updated to `210 passed` following `RetrievedCase` provenance schema fix (`backend/src/schemas.py`), pure-statutory `no_match` abstention fix (`backend/app.py`), `CoverageStateBanner.tsx` status-label update, and `test_query_modes_and_separation.py`.*
