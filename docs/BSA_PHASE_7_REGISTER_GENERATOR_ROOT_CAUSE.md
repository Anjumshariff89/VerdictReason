# VerdictReason — Phase 7: Review Register Generator Root Cause

- **Incident:** The initial inline PowerShell invocation `python.exe -c "..."` exited with code `1` (`ParameterBindingException: ScriptBlock should only be specified as a value of the Command parameter`) due to PowerShell multiline string/quote parsing.
- **Resolution:** Moved generation logic into a clean standalone Python script (`generate_bsa_matrices.py` in scratch storage) and executed it directly via `.venv\Scripts\python.exe`, exiting with code `0` and writing `docs/BSA_FINAL_LEGAL_REVIEW_REGISTER.csv` (`172` rows, `184` chunk references).
- **Protected Files:** Zero protected files were modified.
