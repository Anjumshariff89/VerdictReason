# Phase 3C.4B & 3C.4C — Version Comparison & Section 143 Discrepancy Report

- **Version Comparison Verdict:** **Partial** (Complete offline against `2025-10-06` PDF; blocked for post-`2025-10-06` live comparison)
- **Differences Register:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_4_VERSION_DIFFERENCES.json`

## 1. Baseline-to-Corpus Comparison (`172` Entries / `184` Chunks)
- `44 / 44` operative PDF pages (`Pages 10–53`) match `a2023-47.operative.txt`.
- **`171` entries:** `no_difference` (verbatim match against `2025-10-06` India Code PDF).
- **`1` entry (`Section 143`):** `formatting_difference` (`BSA-DISC-001`).
- **`0` substantive amendments or corrigenda** detected offline; post-`2025-10-06` currency remains `currency_unconfirmed`.

## 2. Section 143 (`BSA-DISC-001`) Authoritative Package
- **Authoritative Record (`BSA_DISCREPANCY_REGISTER.json`):** `BSA-DISC-001`, category `incorrect_punctuation`, status `awaiting_legal_confirmation`, `resolved: false`.
- **PDF Page 46 / `operative.txt`:** `"...testified on his examination -in-\nchief."`
- **Chunk `sec_143__part_0`:** `"...testified on his examination-in-chief."`
- **Verdict:** **Unresolved** — line-wrap normalization of PDF break; awaits qualified human confirmation and `resolve_discrepancy()`.
