# VerdictReason — Phase 4.5 Preliminary Legal Review Batch Package

**Machine-Readable Batch Package:** `backend/data/processed/bsa_phase4/preliminary_review_batches.json`
**Eligible for Preliminary Baseline Review (vs. `2025-10-06` PDF):** `171` entries / `183` chunks
**Blocked Separately (`BSA-DISC-001`):** `1` entry (`BSA_CL_143`) / `1` chunk (`bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`)

---

## 1. Included Fields per Entry in `preliminary_review_batches.json`
Every entry includes: `entry_id`, `section_number`, `chunk_ids`, `baseline_source_reference` (`BSA-SRC-001`), `page_references`, `text_hash`, `provenance_status` (`BASELINE_2025_10_06_ONLY_CURRENCY_UNVERIFIED`), `review_decision` (`pending_review`), `reviewer_identity` (`null`), `review_date` (`null`), and `approval_status` (`false`).

## 2. Batch Breakdown
| Batch | Scope | Entry Count |
| :--- | :--- | :---: |
| `Batch_1_Bail_And_Electronic` | Sections `2, 22–24, 39, 57, 61–63` | `9` (excludes `BSA_CL_143` blocked separately) |
| `Batch_2_Documentary_Oral` | Sections `54–56, 58–60, 64–103` | `46` |
| `Batch_3_Burden_Presumptions` | Sections `104–123` | `20` |
| `Batch_4_Remaining_And_Schedule` | Sections `1, 3–21, 25–38, 40–53, 124–142, 144–170` & Schedule (`Part A`, `Part B`) | `96` |

## 3. Safeguards
- Distinguishes **preliminary review** (vs. `2025-10-06` baseline), **qualified reviewer review**, **reviewer approval** (`reviewer_sign_off=True`), and **final statutory verification** (post-`2025-10-06` currency).
- Final `human_verified` sign-off remains blocked for all `172` entries until post-`2025-10-06` currency is verified and an actual qualified human reviewer submits decisions via `bsa_workspace.py`.
