# VerdictReason Phase 3D.3 — Security & Workflow Findings Register

| ID | Severity | Area | Finding | Status |
| :---: | :---: | :--- | :--- | :--- |
| `F-01` | **Medium** | Access Control | `bsa_workspace.py` has no authentication/RBAC; suitable only for controlled local offline use. | Open (Expected for offline CLI; required before web/API exposure) |
| `F-02` | **Low** | Dashboard | `get_progress_dashboard()["unresolved_discrepancies"]` counts only `section_143_package.discrepancy_record`, not new entry-level discrepancies. | Open (Confirmed; `discrepancy_entries` still tracks flagged entries) |
| `F-03` | **Medium** | Audit Trail | `audit_trail` is a plain JSON list in memory/file without hash-chaining or append-only storage enforcement. | Open (Technical immutability not claimed) |
| `F-04` | **Low** | Concurrency / I/O | No atomic `os.replace` session writer or file lock for concurrent multi-reviewer sessions. | Open |
| `F-05` | **Medium** | Decision Safety | `_to_human_review_record()` silently skipped duplicate `discrepancy_id`s in `entry["discrepancy_records"]` instead of letting `HumanReviewRecord` fail closed. | **Fixed & Tested** in `bsa_workspace.py` / `test_bsa_workspace.py` |
