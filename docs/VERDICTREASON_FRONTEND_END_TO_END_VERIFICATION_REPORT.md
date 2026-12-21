# VerdictReason — Frontend End-to-End Verification Report

**Date:** `2026-12-21`
**Build Status:** `PASSED` (`npm --prefix frontend run build`, `15/15` static pages, `2/2` exported, Next.js `15.5.29`)
**Browser E2E Status:** `BROWSER_E2E_VERIFIED` (Playwright MCP against live `frontend/out` on `http://localhost:3000` + live `uvicorn` on `http://127.0.0.1:8000`)

## 1. Real-Browser E2E Scenarios Verified (Playwright MCP)
- **Homepage & Public Pages (`/`, `/resources`):** Loaded cleanly with `0` console errors and `0` failed network requests.
- **Authentication & Authorization Gate (`AUTHENTICATION_VERIFIED`):**
  - Unauthenticated access to `/analysis` and `/search` enforced `"Sign In Required"` (`AppShell.tsx`) and opened `"Sign In to VerdictReason"` (`LoginModal`).
  - Invalid login attempts returned `POST http://127.0.0.1:8000/api/auth/login => [401] Unauthorized`; invalid registration returned `POST http://127.0.0.1:8000/api/auth/register => [400] Bad Request` with clean UI error banners.
  - Authenticated session (`anjumshariff892006@gmail.com`, `POST /api/auth/login => [200] OK`) unlocked `/search`, `/case`, and `/history`.
- **Mode A — Pure Judicial Query (`http://localhost:3000/search`):**
  - Query: `"Regular bail under Section 439 CrPC when investigation is complete and accused has deep roots in society"`
  - `POST http://127.0.0.1:8000/api/analyze => [200] OK`
  - UI rendered `Agent Trace` (`Coverage: sufficient`, `Retry: 0`, `Cases: 6 · Verified Citations: 2`, `Gate: passed`), banner `Verified evidence available (JUDICIAL_RESULTS_AVAILABLE)`, `Thematic Reasoning Summary`, clickable citations `[Aslam Babalal Desai vs State Of Maharashtra, Supreme Court of India, 1992-09-15]` and `[Santosh Rawat vs State Of U.P., Allahabad High Court, 2022-05-27]`, and `Retrieved Case Reference Cards (6)`.
- **Mode B — Pure BSA Statutory Query (`http://localhost:3000/search`):**
  - Query: `"What does Section 63 of the Bharatiya Sakshya Adhiniyam 2023 say about admissibility of electronic records?"`
  - UI rendered `Agent Trace` (`Coverage: insufficient`, `Retry: 1`, `Cases: 6 · Verified Citations: 0`, `Gate: abstained`), banner `BSA statutory fail-closed (STATUTORY_EVIDENCE_BLOCKED / STATUTORY_VERIFICATION_PENDING)`, and `Insufficient Retrieved Cases` abstention alert (`Authoritative statutory material for the requested BSA/IEA provision is currently unavailable or pending legal verification; abstaining from statutory conclusions.`). Zero unverified BSA text rendered.
- **Mode C — Mixed Judicial + Statutory Query (`http://localhost:3000/search`):**
  - Query: `"Analyze bail conditions on parity and Section 63 BSA electronic evidence requirements for WhatsApp chats"`
  - UI rendered `Agent Trace` (`Coverage: sufficient`, `Retry: 0`, `Cases: 6 · Verified Citations: 5`, `Gate: passed`), dual banners (`Verified evidence available (MIXED_RESPONSE_PARTIAL)` + `BSA statutory fail-closed (STATUTORY_EVIDENCE_BLOCKED / STATUTORY_VERIFICATION_PENDING)`), grounded judicial synthesis (`5` verified citations), and explicit note that Section 63 BSA was not evaluated.
- **Provenance Drawer, Case Detail & History:**
  - Clicking `Inspect provenance for chunk 0151__chunk_0` opened `Chunk provenance details` (`Chunk ID: 0151__chunk_0`, `Case / Entry ID: 0151`, `Source Document: K Channabasappa Aliyas Channabasawa vs The State Of Karnataka`, `Verification Status: Judicial Order (Indexed)`).
  - Clicking `View Details` navigated cleanly to `/case?ref=0151-5e4f5v`; `/history` loaded cleanly.
- **CORS & Static Export Hosting Notes:**
  - `backend/.env` sets `ALLOWED_ORIGINS=http://localhost:3000`, so `http://localhost:3000` succeeds without CORS errors while `http://127.0.0.1:3000` is intentionally blocked by `CORSMiddleware`.
  - Next.js `output: "export"` requires a clean-URL static host (or `.html` suffix) rather than `next start`.
