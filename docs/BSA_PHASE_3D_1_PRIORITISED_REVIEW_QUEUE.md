# VerdictReason Phase 3D.1 — Prioritised Human Legal Review Queue

| Priority | Queue Item | Entries / Chunks | Rationale & Required Action |
| :---: | :--- | :---: | :--- |
| **P0** | **Post-`2025-10-06` Official Source-Currency Verification** | All `172` entries (`currency_unconfirmed`) | Interactively download live India Code consolidated BSA PDF, eGazette amendments/corrigenda (`2025-10-06` to present), and MHA `S.O. 849(E)`; record SHA-256 hashes. |
| **P1** | **`BSA-DISC-001` — Section `143(2)`** | `1` entry (`BSA_CL_143` / `sec_143__part_0`, Page `46`) | Confirm `"examination-in-chief"` vs. raw PDF `"examination -in-\nchief"` against official Gazette print and adjudicate via `resolve_discrepancy()` + second-reviewer confirmation. |
| **P2** | **High-Risk Electronic & Evidentiary Provisions** | `6` entries (`Sec. 2`, `23`, `39`, `63` [5 chunks], `SCHEDULE_PART_A`, `SCHEDULE_PART_B`) | Verify electronic-record admissibility, multi-chunk continuation boundaries, and Schedule Certificate Parts A & B against official PDF (`Pages 10–12, 19–20, 22, 26–28, 52–53`). |
| **P3** | **Remaining Statutory Sections (`Chapters I–XII`)** | `165` remaining entries | Review chapter-by-chapter against `a2023-47.pdf` and live official sources; record individual sign-offs via `transition_review_status()`. |
