# VerdictReason — Phase 13: Reviewer Sign-Off Template

```json
{
  "entry_id": "<BSA_CL_... | SCHEDULE_PART_A | SCHEDULE_PART_B>",
  "section_or_schedule": "<1..170 | SCHEDULE_PART_A | SCHEDULE_PART_B>",
  "reviewer_identity_or_role": "<Full Name / Bar Enrollment or Authorized Legal Role>",
  "qualification_evidence": "<Bar Council / Institutional Verification Reference>",
  "independence_declaration": "<Confirmed independent of engineering implementation>",
  "review_date": "<YYYY-MM-DD (non-future)>",
  "review_status": "<in_review | discrepancy_found | rejected | human_verified>",
  "verification_evidence": "<Official India Code / Gazette source, date, page, SHA-256>",
  "verification_notes": "<Comparison findings; >= 5 non-whitespace chars>",
  "reviewer_sign_off": false
}
```
*Note: `reviewer_sign_off` must be strict Boolean `true` only when `review_status` is `human_verified` and all linked discrepancies are `resolved`.*
