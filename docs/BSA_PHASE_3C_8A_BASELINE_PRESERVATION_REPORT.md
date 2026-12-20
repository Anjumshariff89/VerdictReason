# VerdictReason Phase 3C.8A — BSA Baseline Preservation & Integrity Report

> **Milestone:** Phase 3C.8A (Source Acquisition Preparation Only) | **Legal Status:** **NOT LEGALLY VERIFIED** | **Production Status:** **`NOT_PRODUCTION_READY`**

---

## 1. Baseline Artifact & Hash Verification
- **Baseline PDF:** `backend/data/raw/bsa/a2023-47.pdf` (Exists: `True`)
- **Measured SHA-256:** `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` (Matches expected: `True`)
- **Baseline Currency Watermark:** *"As on the 6th October, 2025"* (post-`2025-10-06` currency remains `currency_unconfirmed`).
- **Out-of-Repo Backup Status:** No out-of-repo backup copy was created by automation; manual creation of an external read-only backup of `backend/data/raw/bsa/a2023-47.pdf` and `backend/data/processed/bsa_offline/` is recommended prior to external review.

## 2. Corpus, Workspace & Discrepancy Integrity
- **Review Workspace (`BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`):** `172` entries (`172` unique), `172/172` `pending_review`, `172/172` `sign_off: false`.
- **Corpus Chunks (`bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`):** `184` chunks (`184` unique), `184/184` `pending_review`, `184/184` mapped (`0` duplicates, `0` orphans).
- **Discrepancy Register (`BSA_DISCREPANCY_REGISTER.json`):** `BSA-DISC-001` (Section `143(2)`) remains `awaiting_legal_confirmation` (`resolved: false`).

## 3. Preserved Git Working Tree
All pre-existing modified tracked files (`11` files, including `backend/src/retriever.py`, `backend/app.py`, `backend/src/auth.py`, `backend/src/evidence_critic/critic.py`, `backend/src/guardrails.py`, `backend/src/query_planner/planner.py`, `backend/src/statutory_resolver/resolver.py`, `backend/src/statutory_resolver/schemas.py`, `backend/.env.example`, `backend/tests/test_api.py`, `backend/tests/test_statutory_resolver.py`) and untracked Phase 3C files (`backend/data/`, `backend/src/bsa_*.py`, `docs/BSA_*.md`, etc.) remain preserved without staging, commits, pushes, or deployments.
