# VerdictReason Phase 3D.4 — Audit Trail Integrity Specification

> **Terminology Rule:** A JSON-backed audit trail is **tamper-evident** (not immutable). Modification, deletion, or reordering is cryptographically detected by `verify_audit_trail()`.

- **Genesis Hash:** `"0" * 64`
- **Canonical Event Hash:** `SHA-256(json.dumps({"prev_hash": prev_hash, "event": event_body}, sort_keys=True, separators=(",", ":"), ensure_ascii=False))`
- **Chained Fields Per Event:** `seq` (`1..N`), `prev_hash`, and `event_hash`.
- **Verification Gate:** `verify_audit_trail()` runs before appending new events in `record_entry_decision()` and `adjudicate_section_143_discrepancy()`, and before saving in `save_workspace_session()`.
