# VerdictReason Phase 3C.7 — External Qualified Legal Review Handoff Package

> **Document Purpose:** Self-contained handoff for an external qualified Indian legal reviewer. You do **not** need to inspect the software codebase to perform this review.
> **Current Status:** `0 / 172` entries reviewed | `0 / 184` chunks verified | `1` unresolved formatting issue (`BSA-DISC-001`) | **Production Status:** **`NOT_PRODUCTION_READY`**

---

## 1. Project Overview & Scope of Legal Review
- **System:** VerdictReason (AI-assisted Indian criminal & bail legal research system).
- **Review Scope:** Verify the offline corpus of *The Bharatiya Sakshya Adhiniyam, 2023* (Act No. 47 of 2023, effective `2024-07-01` via MHA Notification `S.O. 849(E)` dated `2024-02-23`) across **`172`** entries (**`170`** statutory sections `1`–`170` + **`2`** Schedule parts: `SCHEDULE_PART_A` and `SCHEDULE_PART_B`), mapped to **`184`** text chunks.
- **Production Restriction:** None of the `184` BSA chunks are connected to live search, Supabase, or user-facing APIs. Automated text matching (`171 / 172`) is a technical check only and is **not** legal verification.

## 2. Official Baseline Source & Currency Limitations
- **Baseline Document:** `backend/data/raw/bsa/a2023-47.pdf` (India Code PDF watermarked *"As on the 6th October, 2025"*, `54` pages, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`).
- **Currency Limitation:** Automated checks could not retrieve live post-`2025-10-06` consolidated text from India Code or eGazette. Post-`2025-10-06` statutory currency is **`currency_unconfirmed`**.

## 3. Section, Schedule & Chunk Inventory
- **`163` entries** map 1-to-1 to a single chunk.
- **`9` long sections** split cleanly at subsection boundaries into multiple chunks (`+12` continuation chunks = `184` total): Sections `2`, `6`, `19`, `39`, `52`, `119`, `132`, `141` (`2` chunks each) and Section `63` (`5` chunks).
- **Outstanding Discrepancy:** `BSA-DISC-001` (Section `143(2)`, Page `46`, line-wrap normalization `examination -in-\nchief` → `examination-in-chief`, currently `awaiting_legal_confirmation`).

## 4. Reviewer Qualifications, Evidence & Sign-Off Procedure
- **Required Reviewer Qualification:** Qualified Indian legal professional (e.g., Advocate enrolled with a Bar Council or statutory legal researcher) independent of automated extraction.
- **Required Evidence Per Approval:**
  1. Reviewer identity or role (no unnecessary personal data) and ISO `YYYY-MM-DD` review date.
  2. Confirmation of post-`2025-10-06` official source currency from India Code / eGazette.
  3. Verification of statutory wording, subsections, provisos, explanations, illustrations, and Schedule forms across all mapped `chunk_ids`.
  4. Explicit resolution of `BSA-DISC-001` before approving Section `143`.
  5. Explicit sign-off (`reviewer_sign_off = True`).
