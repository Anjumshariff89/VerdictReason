# Phase 4.3 External BSA Evidence Intake Directory

Place newly downloaded official BSA PDFs and their sidecar `<stored_filename>.manifest.json` files here.
Do not overwrite `../a2023-47.pdf` or `../icoming/`.
Run `Set-Location backend; ..\.venv\Scripts\python.exe scripts/validate_bsa_intake.py` to validate incoming files without modifying original bytes.
