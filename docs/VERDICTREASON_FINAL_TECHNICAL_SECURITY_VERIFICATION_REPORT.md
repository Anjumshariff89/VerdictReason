# VerdictReason — Final Technical & Security Verification Report

**Execution Date:** `2026-12-21`

## 1. Verified Controls & Probes
- **Adversarial SQL Validator Probes (`check_bsa_migration.py`):**
  - `perform_in_check`: `FAIL` (rejected)
  - `raise_in_check`: `FAIL` (rejected)
  - `named_dollar`: `FAIL` (rejected)
  - `quoted_literal_safe`: `PASS` (accepted)
- **Runtime & API Security:** Pure-ASGI rate limiting + `TRUSTED_PROXY_IPS`, request body size limit (`413`), `sanitize_trace()`, `<retrieved_judgment>` delimiter isolation & attribute escaping, strict planner/retriever metadata filter allowlist (`FilterValidationError` -> HTTP `400`), strict Boolean `reviewer_sign_off is True`, unresolved discrepancy blocking, and `mapping_approval.py` safeguards.
- **Local Secret & Vulnerability Scan:**
  - Local regex secret-exposure scan across `backend/src`, `backend/scripts`, `backend/eval`, and `frontend/src`: `0` hits (`secret_pattern_hits: 0`).
  - Unavailable local scanners: `pip-audit`, `safety`, `bandit`, `gitleaks`, `trufflehog` (not installed in environment).

## 2. Commands & Results (Recorded Below After Final Run)
- **Backend Pytest:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> `206 passed in 19.51s` (exit `0`).
- **Frontend Build:** `npm --prefix frontend run build` -> exited `0` (`15/15` static pages, `2/2` exported).
- **Migration Dry-Run:** `scripts/check_bsa_migration.py --dry-run` -> exited `0` (`OVERALL_STATUS: PASS`, `DEPLOYMENT_STATUS: NOT_DEPLOYED`).
- **Intake Validator:** `scripts/validate_bsa_intake.py` -> exited `0` (`status: "PASS"`, `pdf_count: 1`).
- **Release Sync & Git Diff:** `check_release_sync.py` -> exited `0` (`RELEASE_SYNC_OK`); `git diff --check` -> exited `0`.
- **Protected Hashes:** `7/7` match baseline SHA-256 values.
