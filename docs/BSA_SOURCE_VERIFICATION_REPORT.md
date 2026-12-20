# VerdictReason BSA Source Verification & Comparison Report (Phase 3C.3)

> **Distinction of Statuses:**
> 1. **Technical corpus integrity:** Verified (`184/184` chunks, `172/172` checklist entries, `0` hash/mapping errors).
> 2. **Offline PDF comparison (vs. India Code PDF "As on 6th October, 2025"):** Completed programmatically across all `172` entries.
> 3. **Post-`2025-10-06` amendment/corrigendum currency:** **`currency_unconfirmed`** (live eGazette/India Code verification by a qualified human reviewer required).
> 4. **Qualified human legal verification & production readiness:** **NOT legally verified** and **NOT production-ready**.

---

## 1. Authoritative Source Provenance

| Attribute | Recorded Value |
| :--- | :--- |
| **Act Title** | *The Bharatiya Sakshya Adhiniyam, 2023* (Act No. 47 of 2023) |
| **Official Portal URL** | `https://www.indiacode.nic.in/handle/123456789/21494` |
| **Official PDF Bitstream (local copy)** | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` (`backend/data/raw/bsa/a2023-47.pdf`) |
| **PDF Consolidation Watermark** | *"As on the 6th October, 2025"* (`source_version: "as_on_2025-10-06"`) |
| **PDF SHA-256** | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` |
| **Enactment Date** | `2023-12-25` |
| **Commencement Notification** | Ministry of Home Affairs (Judicial Cell-I) **S.O. 849(E)**, dated `2024-02-23`, appointing `2024-07-01` |
| **Post-`2025-10-06` Currency Status** | **`currency_unconfirmed`** (absence of search results is not proof that no amendments or corrigenda exist) |

---

## 2. Automated Section-Level Comparison Outcomes (`172` Entries)

| Outcome Classification | Entry Count | Details |
| :--- | :---: | :--- |
| `verified_match` (against 2025-10-06 India Code PDF) | `171` | Exact verbatim match after stripping synthetic continuation/schedule header tags and PDF page/watermark markers. |
| `text_mismatch` | `1` | **Section 143** (`BSA-DISC-001`): intentional Phase 3C.2A.6 join of PDF line-wrap `examination -in-\nchief` → `examination-in-chief`. Logged in `BSA_DISCREPANCY_REGISTER.json` as `awaiting_legal_confirmation`. |
| `missing_text` / `extra_text` / `numbering_mismatch` / `heading_mismatch` / `cross_reference_mismatch` | `0` | None detected against the 2025-10-06 PDF. |
| `currency_unconfirmed` (amendment currency flag) | `172` | All `172` entries carry `currency_status: "currency_unconfirmed"` for changes after `2025-10-06`. |

- **Entries flagged for specialized legal interpretation attention (`outstanding_questions`):** `Section 63`, `SCHEDULE_PART_A`, and `SCHEDULE_PART_B` (electronic record admissibility & certificate layout), in addition to `Section 143` (`BSA-DISC-001`).
- **Artifacts generated:**
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`
  - `backend/data/processed/bsa_offline/BSA_HUMAN_REVIEW_STATUS.json`
