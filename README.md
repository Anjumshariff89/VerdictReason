# VerdictReason

**VerdictReason** is a grounded legal research and judicial reasoning analyser for **Indian bail judgments**, built with **FastAPI**, **Supabase PostgreSQL (`pgvector` + Full-Text Search)**, **FastEmbed (`BAAI/bge-small-en-v1.5`)**, **Gemini Flash**, and a **Next.js 15** static frontend.

It retrieves relevant bail orders using Hybrid Search + Reciprocal Rank Fusion (RRF), evaluates evidence coverage with a bounded 1-retry critic, synthesizes structured judicial reasoning, and enforces strict fail-closed citation, statutory, and security guardrails.

> **Current Release Status:** `TECHNICALLY_COMPLETED_WITH_EXTERNAL_DEPENDENCIES` (`NOT_PRODUCTION_READY` for BSA statutory corpus retrieval — judicial bail-judgment search operates safely with fail-closed blocking of unverified statutory data; see [VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md](docs/VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md)).

---

## 1. What VerdictReason Does (End-to-End Architecture)

```text
User Query (Next.js UI / POST /api/analyze)
  │
  ├─► 1. Pre-Guardrails (backend/src/guardrails.py)
  │      Blocks unsafe/disallowed queries before retrieval.
  │
  ├─► 2. Statutory Resolver (backend/src/statutory_resolver/)
  │      Normalizes IPC/CrPC/IEA ↔ BNS/BNSS/BSA references & emits transition notices.
  │      (mappings.v1.json is intentionally empty / fail-closed pending legal sign-off.)
  │
  ├─► 3. Deterministic Query Planner (backend/src/query_planner/planner.py)
  │      Decomposes multi-angle legal queries & extracts metadata filters
  │      (crime_type, bail_outcome, bail_type, court, bail_cancellation_case).
  │
  ├─► 4. Hybrid Retrieval (backend/src/retriever.py)
  │      FastEmbed BAAI/bge-small-en-v1.5 (384-dim, ONNX threads=1)
  │      + Supabase pgvector (HNSW) + PostgreSQL FTS + Reciprocal Rank Fusion (RRF)
  │      with chunk-level deduplication & provenance preservation.
  │
  ├─► 5. Fail-Closed BSA Gate (backend/src/evidence_critic/critic.py)
  │      filter_verified_statutory_results() / is_passage_verified()
  │      Drops unverified statutory passages while preserving judicial_decision retrieval.
  │
  ├─► 6. Evidence Critic & Bounded 1-Retry (backend/src/evidence_critic/critic.py)
  │      Scores coverage (sufficient / weak / insufficient).
  │      If weak & within wall-clock budget, fires at most 1 reformulated retry & merges.
  │      If insufficient, abstains cleanly (no hallucinated synthesis).
  │
  ├─► 7. Single-Pass Synthesis (backend/src/generator.py)
  │      Single Gemini Flash synthesis call within REQUEST_TIMEOUT_SECONDS (25s).
  │
  └─► 8. Auditor Gate & Finalization (backend/src/auditor_gate/)
         finalize_response() verifies cited case IDs against retrieved chunks,
         attaches statutory_notice + disclaimer + compact AgentTrace.
```

---

## 2. Core Backend Modules (`backend/`)

| Module / Path | Responsibility |
| --- | --- |
| `backend/app.py` | FastAPI entrypoint serving `/health`, `/api/retrieve`, `/api/analyze`, `/api/auth/*`, and the static Next.js export (`frontend/out`). Enforces CORS (`ALLOWED_ORIGINS`), HMAC secret validation (`AUDIT_HMAC_SECRET >= 32` chars in staging/production), wall-clock budgets, and sanitized `503` error responses. |
| `backend/src/retriever.py` | Thread-safe lazy singleton FastEmbed loader (`BAAI/bge-small-en-v1.5`, `threads=1`) and Supabase hybrid semantic + FTS + RRF retrieval over `bail_judgment_chunks`, preserving unique `chunk_id` and `case_id` provenance. |
| `backend/src/query_planner/planner.py` | Deterministic, rule-based multi-angle query decomposition (`plan_queries`, `execute_query_plan`) and metadata filter extraction. |
| `backend/src/evidence_classifier.py` | Classifies evidence-related legal queries (BSA 2023 / IEA 1872 vs general bail queries) for query planning and coverage scoring. |
| `backend/src/evidence_critic/critic.py` | Coverage scoring (`evaluate_coverage`), 1-retry query reformulation (`reformulate_query`), passage merging (`merge_passages`), and fail-closed statutory passage gate (`is_passage_verified`, `filter_verified_statutory_results`). |
| `backend/src/statutory_resolver/` | Rule-based statutory normalization and mapping schema (`MappingTableFile`, `MappingEntry`). `mappings.v1.json` is kept at `0` entries until qualified human legal verification. |
| `backend/src/auditor_gate/` | `finalize_response()` enforces citation grounding (strips ungrounded/fabricated case citations), attaches statutory transition notices and disclaimers, and builds `AgentTrace`. |
| `backend/src/auth.py` | Ephemeral Supabase Auth client using `SUPABASE_ANON_KEY` (never `SUPABASE_SERVICE_ROLE_KEY`) with sanitized error handling. |
| `backend/src/schemas.py` | Pydantic v2 request/response contracts (`RetrieveRequest`, `RetrieveResponse`, `AnalyzeRequest`, `AnalyzeResponse`, `AgentTrace`). |

---

## 3. BSA Statutory Governance & Fail-Closed Safeguards

VerdictReason includes a standalone, provenance-first **Bharatiya Sakshya Adhiniyam, 2023 (BSA)** offline ingestion and human-review governance pipeline:

- **Offline Extraction & Chunking (`backend/src/bsa_corpus.py`, `backend/src/bsa_ingest.py`):** Extracted `172` statutory/schedule entries (Sections `1`–`170`, `SCHEDULE_PART_A`, `SCHEDULE_PART_B`) into `184` deterministic chunks from `backend/data/raw/bsa/a2023-47.pdf` (`as_on_2025-10-06`).
- **Strict Review State Machine (`backend/src/bsa_review.py`):** `HumanReviewRecord` and `DiscrepancyRecord` enforce `extra="forbid"`, strict Boolean `reviewer_sign_off` / `resolved`, non-future ISO dates, non-placeholder reviewer identities and evidence (`>= 5` chars), and block direct `pending_review -> human_verified` transitions.
- **Offline Reviewer Workspace (`backend/src/bsa_workspace.py`):** Provides single-entry inspection (`get_entry_view()`), dedicated Section 143(2) discrepancy screen (`get_section_143_screen()`), gated lookup (`lookup_verified_bsa_section()`), atomic session writes with cross-process locking, and a SHA-256 hash-chained `audit_trail` (`verify_audit_trail()`).
- **Runtime Gate (`is_passage_verified()` & `filter_verified_statutory_results()`):** Rejects any statutory passage (`bsa_statutory_text`, `historical_iea_statutory_text`) unless:
  1. `verification_status == "human_verified"`, AND
  2. `reviewer_sign_off is True` (strict Boolean identity; missing, `False`, `None`, `"true"`, `1`, `0` all fail closed), AND
  3. Zero unresolved discrepancies (`unresolved_discrepancies`, any non-empty `discrepancy_id` including `BSA-DISC-001`, or `discrepancy_records`).
- **Proposed Schema (`backend/sql/bsa_corpus_proposed.sql`):** Defines `statutory_corpus_chunks` (`VECTOR(384)`, HNSW + GIN indexes, `verification_status` `CHECK` constraint) — currently **`NOT_DEPLOYED`**.

---

## 4. Frontend (`frontend/`)

Built with **Next.js 15 (`next build` static export)**, React 19, Tailwind CSS, and TypeScript (`frontend/src/`):

- **Routes:** `/` (Home), `/search` (Split-pane search, `ThematicSummary`, `CaseReferenceCard`, `AgentTracePanel`), `/analysis`, `/case`, `/compare`, `/explorer`, `/history`, `/login`, `/reports`, `/resources`, `/saved`.
- **Single-Origin Serving:** `npm --prefix frontend run build` exports static assets that `backend/app.py` serves directly alongside `/api/*` on `http://127.0.0.1:8000`.

---

## 5. Running Locally (Single Localhost)

### Prerequisites
- Python 3.12 virtual environment (`.venv`) with `requirements.txt` / `backend/requirements.txt` installed
- Node.js + npm (for rebuilding `frontend/`)
- Configured `backend/.env` (see `backend/.env.example`)

### Build Frontend & Start Single-Host Server
```powershell
# 1. Build static Next.js frontend
npm --prefix frontend run build

# 2. Start FastAPI (serves both frontend UI and /api/* endpoints on port 8000)
Set-Location backend
..\.venv\Scripts\uvicorn.exe app:app --host 127.0.0.1 --port 8000
```

- **Application & API:** `http://127.0.0.1:8000`
- **Health Check:** `http://127.0.0.1:8000/health`

---

## 6. Verification & Current Status

- **Backend Test Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`161 passed, 0 failed, 0 skipped`**
- **Frontend Production Build:** `Set-Location frontend; npm run build` -> **exited `0`** (`15/15` static pages exported)
- **Offline Ablation Harness (`backend/eval/run_ablation.py`):** Compares Vanilla Hybrid RAG vs Bounded Agentic RAG with atomic JSON/Markdown reports and checkpoint integrity validation.

### Remaining External Blockers (Before Full BSA Production Activation)
1. **Official Statutory Currency (`STATUTORY_CURRENCY_UNVERIFIED`):** Interactive browser acquisition of post-`2025-10-06` India Code consolidated BSA PDF, eGazette amendment/corrigendum check, and provenance manifests for `backend/data/raw/bsa/icoming/`.
2. **Qualified Human Legal Review (`0 / 172` entries, `0 / 184` chunks):** Review and sign off all `172` entries via `bsa_workspace.py`.
3. **`BSA-DISC-001` Adjudication:** Formal legal determination for Section 143(2) (`OPEN_PENDING_AUTHORITATIVE_OR_LEGAL_EVIDENCE`).
4. **Statutory Mappings (`mappings.v1.json` = `0` entries):** Legal approval if cross-statute mapping is enabled in production.
5. **Database Deployment (`NOT_DEPLOYED`):** Explicit operator authorization to apply `backend/sql/bsa_corpus_proposed.sql` and run verified-only ingestion.
