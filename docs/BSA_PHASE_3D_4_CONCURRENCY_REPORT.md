# VerdictReason Phase 3D.4 — Concurrency & Atomic Persistence Report

- **Atomic Write (`save_workspace_session`):** Writes to a same-directory temporary file, flushes + `os.fsync()`, and atomically swaps via `os.replace()`, cleaning up the `.tmp` file on failure.
- **Cross-Process Lock (`_cross_process_lock`):** Acquires `<session>.lock` using `os.O_CREAT | os.O_EXCL` with bounded timeout (`TimeoutError` on contention) and `finally` release.
- **Optimistic Concurrency Check:** Optional `expected_prev_event_count` detects concurrent updates (`RuntimeError`) before overwriting.
- **Baseline Protection:** Explicitly refuses to overwrite `DEFAULT_WORKSPACE_PATH` or `DEFAULT_CHUNKS_PATH`.
