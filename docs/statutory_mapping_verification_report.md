# Statutory Mapping Verification Report (Evaluation Dataset)

## 1. Current Production Mapping Table Status
- **File:** `backend/src/statutory_resolver/data/mappings.v1.json`
- **Current `data_version`:** `0.0.0-unpopulated`
- **Current `entries`:** `{}` (intentionally empty; no unverified mappings are stored).
- **Schema & Validation Mechanism:** Enforced by `MappingTableFile` and `MappingEntry` in `backend/src/statutory_resolver/schemas.py`. Every entry requires `old_provision_id`, `new_provision_ids`, `mapping_type`, non-blank `source_reference`, ISO `verification_date` (`YYYY-MM-DD`), and `verification_status == "human_verified"` to be indexed.

## 2. Provisions in `backend/eval/eval_queries.v1.jsonl` Requiring Authoritative Verification
| Canonical ID | Dataset Queries | Direction | Current Status | Verification Needed |
|---|---|---|---|---|
| `IPC_420` | `Q02`, `Q03`, `Q08` | Forward (`IPC -> BNS`) | `not_in_table` | Verify corresponding BNS provision(s), `mapping_type`, and `delta_notes` against official Gazette / BNS comparative table. |
| `CrPC_438` | `Q09` | Forward (`CrPC -> BNSS`) | `not_in_table` | Verify corresponding BNSS anticipatory bail provision(s), `mapping_type`, and `delta_notes` against official Gazette / BNSS comparative table. |
| `BNSS_482` | `Q09` | Reverse (`BNSS -> CrPC`) | `not_in_table` | Derived automatically at load time once its corresponding `CrPC_*` forward entry is human-verified. |

## 3. Governance Rule
Do **not** populate `mappings.v1.json` from memory or LLM recall. Follow the human-verification procedure in `docs/p0_backend_modules.md` before bumping `data_version`.
