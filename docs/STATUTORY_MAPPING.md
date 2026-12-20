# VerdictReason Statutory Mapping Architecture

> **Warning:** Statutory mappings are not authoritative until verified against applicable official legal sources and approved through the human verification process.

The production mapping table (`backend/src/statutory_resolver/data/mappings.v1.json`) is currently **unpopulated** (`data_version: "0.0.0-unpopulated"`, `entries: {}`). It must only be populated with entries verified against official Gazette / statutory texts.

---

## 1. Mapping Schema (`MappingEntry` & `MappingTableFile`)

Defined in `backend/src/statutory_resolver/schemas.py`:

- `mapping_id`: Unique identifier for the mapping record.
- `source_act`: `IPC`, `CrPC`, or `IEA` (omitted/`null` when `mapping_type == "new"`).
- `source_provision`: Provision identifier in the legacy act (e.g., `"420"` or `"IPC_420"`).
- `target_act`: `BNS`, `BNSS`, or `BSA` (omitted/`null` when `mapping_type == "repealed"`).
- `target_provision_ids` (alias `new_provision_ids`): List of canonical target IDs (e.g., `["BNS_318"]`).
- `mapping_type`: One of `exact_match`, `modified`, `repealed`, `split`, `merged`, `new`.
- `source_reference`: Non-blank authoritative legal citation / Gazette reference.
- `verification_status`: `pending_review`, `human_verified`, or `rejected`.
- `verification_date`: Strict ISO 8601 `YYYY-MM-DD`.
- `verified_by`: Non-blank reviewer identifier when supplied.
- `effective_date`: Strict ISO 8601 `YYYY-MM-DD` (e.g., `2024-07-01`).
- `notes` (alias `delta_notes`): Substantive legal scope differences or notes.

## 2. Supported Mapping Types

- **`exact_match`**: 1-to-1 correspondence (requires exactly 1 target provision; does not imply identical judicial interpretation without reading the statute).
- **`modified`**: Legacy provision carried forward with substantive wording, ingredient, or sentencing changes.
- **`split`**: One legacy provision divided across `>= 2` target provisions (`target_provision_ids` list on a single record).
- **`merged`**: Multiple legacy provisions consolidated into a shared target provision (separate records per legacy source pointing to the same target).
- **`repealed`**: Legacy provision omitted/repealed without replacement (`target_provision_ids` must be empty).
- **`new`**: Newly introduced BNS/BNSS/BSA provision with no legacy predecessor (`source_act` / `source_provision` / `old_provision_id` must be omitted).

## 3. Human Verification Workflow

- Only entries with `verification_status == "human_verified"` are indexed into `_forward_index`, `_reverse_index`, and `_new_index`.
- `pending_review` and `rejected` entries are excluded from authoritative resolution and treated as `not_in_table`.

## 4. Source Provenance Requirements

- Every record requires a non-blank `source_reference` and valid ISO `verification_date`.
- `verified_by` must be non-blank whenever provided.
- Invalid `schema_version` / `data_version` values fail validation (`StatutoryMappingError`).

## 5. Effective-Date Handling (`as_of_date`)

- `StatutoryResolver.resolve(..., as_of_date=...)` accepts an optional `date | str` (`YYYY-MM-DD`), defaulting to the current UTC date.
- When a verified mapping has `effective_date > as_of_date`, it is **not** returned in `mappings`; instead the provision is recorded in `not_yet_effective_ids` with status `not_yet_effective`.
- Historical citations (`IPC_*`, `CrPC_*`, `IEA_*`) are preserved in `historical_ids` and never silently overwritten.

## 6. BSA Architectural Support

- The generic resolver supports `IEA` (Indian Evidence Act) -> `BSA` (Bharatiya Sakshya Adhiniyam), including electronic-evidence and general evidentiary section references, using the same `MappingTableFile` schema and validation rules.
- No IEA -> BSA mappings are fabricated or populated without authoritative verification.

## 7. Adding Authoritative Mappings

1. Verify the exact section text, effective date, and substantive delta against official Gazette / Bare Act publications.
2. Add the entry to `mappings.v1.json` with `source_reference`, `verified_by`, `verification_date`, `effective_date`, and `verification_status: "human_verified"`.
3. Increment `data_version` and update `last_updated`, then run `pytest` to confirm schema and conflict validation pass.

## 8. Conflict Detection

- Duplicate `mapping_id` values across entries fail validation.
- Duplicate `human_verified` entries for the same `(source_act, source_provision)` fail validation rather than silently overwriting.
- Conflicting `new` vs `merged` target provisions fail index construction (`StatutoryMappingError`).
