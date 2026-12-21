# VerdictReason — BSA Fail-Closed Verification Report

**Date:** `2026-12-21`
**Status:** `BSA_FAIL_CLOSED_VERIFIED` (`LEGAL_REVIEW_PENDING`)

- **Gate Policy (`is_passage_verified()`, `filter_verified_statutory_results()`):** Requires `verification_status == "human_verified"`, strict Boolean `reviewer_sign_off is True`, and zero unresolved discrepancies (`BSA-DISC-001` or any unresolved ID).
- **Verified Rejections:** Missing status, `pending_review`, `rejected`, missing `reviewer_sign_off`, `False`, `"true"`, `1`, `None`, and `discrepancy_id="BSA-DISC-001"` all return `False`.
- **Adversarial Paths Tested:** Unverified BSA passages injected via `retrieve_judgments`, `merge_passages`, query reformulation, prompt injection, and `mappings.v1.json` (`0` entries) remain strictly blocked.
