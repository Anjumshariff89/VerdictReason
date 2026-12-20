# VerdictReason BSA Evidence Intelligence & Retrieval Architecture

> **Notice:** VerdictReason's BSA retrieval support does not establish that a statutory mapping or legal interpretation is authoritative unless supported by verified legal sources.

---

## 1. BSA and IEA Reference Handling
- `StatutoryResolver` (`backend/src/statutory_resolver/resolver.py`) recognizes `BSA` (`Bharatiya Sakshya Adhiniyam`, `B.S.A.`, `BSA`) and historical `IEA` (`Indian Evidence Act`, `I.E.A.`, `Evidence Act`, `IEA`) references.
- Historical `IEA_*` citations are preserved in `historical_ids` and `normalized_ids` and are never replaced with unverified BSA section numbers.

## 2. Evidence-Related Query Classification
- `classify_evidence_query()` in `backend/src/evidence_classifier.py` performs deterministic, zero-LLM multi-label classification across:
  - `electronic_evidence` (electronic records, digital evidence/recordings, authentication, certification)
  - `documentary_evidence`, `oral_evidence`, `expert_opinion`, `primary_secondary_evidence`, `admissibility_authentication`, `presumptions_burden`
- Non-evidence bail/criminal-law queries are not misclassified as evidence queries.
- `validate_query()` (`backend/src/guardrails.py`) permits BSA/IEA evidence-law terms while continuing to block off-topic, judge-bias, statistical, and prompt-injection queries.

## 3. Retrieval Enhancements
- `plan_queries()` (`backend/src/query_planner/planner.py`) adds `Rule G` (`evidence_multi_issue`), decomposing multi-issue evidence queries or dual `IEA`+`BSA` queries into up to `MAX_INITIAL_SUBQUERIES` (`3`) focused subqueries while preserving `raw_query` and existing hybrid RRF + chunk-level deduplication.

## 4. Electronic Evidence Query Coverage
- Electronic-record, digital-recording, authentication, and certification queries receive dedicated focus terms in both multi-issue planning and `reformulate_query()` without assuming admissibility or certificate equivalence across fact patterns.

## 5. Statutory Grounding
- Only `human_verified` entries in `StatutoryResolver` enter authoritative indices.
- `backend/src/statutory_resolver/data/mappings.v1.json` remains unpopulated (`entries: {}`) until official Gazette/Bare Act sources are verified; absent mappings report `not_in_table` (`unverified_ids`) rather than fabricating equivalences.

## 6. Evidence Critic Integration
- `evaluate_coverage()` (`backend/src/evidence_critic/critic.py`) checks whether retrieved passages contain topic-specific evidence terms rather than generic words such as `"evidence"` or `"court"`.
- Generic-only hits trigger `"weak"` (allowing at most `1` corrective retry) or `"insufficient"` (clean abstention) without lowering RRF thresholds.

## 7. Citation Provenance
- Every passage retains `chunk_id`, `case_id`, `case_title`, `court`, `date`, and `rrf_score`, compatible with `getCaseKey()` and `finalize_response()`.

## 8. Evaluation Dataset Structure
- `backend/eval/eval_bsa_queries.v1.jsonl` adds `14` synthetic evaluation queries (`BSA01`–`BSA14`) covering BSA references, historical IEA references, electronic/digital evidence, certification, documentary/oral/expert/burden topics, multi-issue queries, insufficient-evidence abstention, and ambiguous section references, while keeping `eval_queries.v1.jsonl` unchanged.

## 9. Known Limitations
- The indexed bail judgment corpus primarily reflects historical Indian bail orders citing IPC/CrPC/IEA; authoritative BSA 2023 statutory text and verified IEA–BSA mappings are not yet populated in `mappings.v1.json`.

## 10. Human Verification Requirements
- Any IEA -> BSA mapping added to `mappings.v1.json` must carry `source_reference`, `verified_by`, `verification_date`, `effective_date`, and `verification_status: "human_verified"`.
