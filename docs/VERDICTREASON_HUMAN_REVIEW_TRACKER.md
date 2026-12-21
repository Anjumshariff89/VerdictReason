# VerdictReason — Human Review & Release Dependency Tracker

**Last Updated:** `2026-12-20T20:48:00+05:30`
**Overall Production Status:** `NOT_PRODUCTION_READY`

| # | Dependency / Workstream | Scope / Count | Current Status | Blocking Reason / Next Action | Responsible Owner |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | BSA Statutory Entries Review | `172` entries (`0/172` approved) | `Not started` | All `172` entries remain `pending_review` (`reviewer_sign_off=False`) in `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`. | Qualified Indian Legal Reviewers |
| 2 | BSA Corpus Chunks Verification | `184` chunks (`0/184` verified) | `Not started` | All `184` chunks remain `pending_review`; blocked on entry-level legal sign-off. | Qualified Indian Legal Reviewers |
| 3 | `BSA-DISC-001` (Section 143(2)) | `1` open discrepancy | `Awaiting legal decision` | Line-wrap normalization (`examination -in-\nchief` -> `examination-in-chief`, page 46) requires adjudication via `adjudicate_section_143_discrepancy()`. | Qualified Indian Legal Reviewer |
| 4 | Incoming PDF Authentication & Post-`2025-10-06` Currency | `backend/data/raw/bsa/icoming/` & India Code / eGazette | `Awaiting evidence` | Sandbox DNS isolation prevented live government portal fetch; requires networked browser download + SHA-256 provenance manifests. | Authoritative Source Owner |
| 5 | Evaluation Ground-Truth Annotations | `10` queries (`eval_queries.v2.jsonl`) | `Not started` | All `10/10` entries remain `PENDING_HUMAN_ANNOTATION`; annotate via `backend/eval/annotation_workflow.py`. | Qualified Legal Annotators |
| 6 | Live Retrieval & Generation Evaluation | `run_ablation.py --live` | `Blocked` | Blocked on (a) `10/10` `PENDING_HUMAN_ANNOTATION` and (b) sandbox DNS isolation (`getaddrinfo failed`). | QA / Evaluation Owner (Networked Env) |
| 7 | Database Deployment Authorization | `backend/sql/bsa_corpus_proposed.sql` | `Blocked` | Blocked on Items 1–4 (`human_verified` BSA corpus + `BSA-DISC-001` resolution + DBA authorization). | Authorized DBA / Operator |
| 8 | Final Production Release Authorization | Production launch | `Blocked` | Blocked on Items 1–7 and production env config (`ENVIRONMENT=production`, `AUDIT_HMAC_SECRET`, `ALLOWED_ORIGINS`, `SUPABASE_ANON_KEY`). | Project / Legal / Security Owners |
