"""Offline ablation benchmark: System A (Vanilla Hybrid RAG) vs System B (Bounded Agentic RAG).

Usage:
    python -m backend.eval.run_ablation --mock
    python -m backend.eval.run_ablation --live
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from eval.metrics import (  # noqa: E402
    aggregate_system_metrics,
    evaluate_posthoc_guardrail_compliance,
)
from src.constants import RESEARCH_AID_NOTICE  # noqa: E402
from src.evidence_critic import evaluate_coverage, merge_passages, reformulate_query  # noqa: E402
from src.generator import DEFAULT_GEMINI_MODEL_ID, synthesize_reasoning  # noqa: E402
from src.guardrails import validate_query  # noqa: E402
from src.query_planner import execute_query_plan, plan_queries  # noqa: E402
from src.retriever import retrieve_judgments  # noqa: E402
from src.statutory_resolver import StatutoryResolver, StatutoryResolverResult  # noqa: E402
import app as app_module  # noqa: E402

DATASET_PATH = Path(__file__).resolve().parent / "eval_queries.v1.jsonl"
DATASET_VERSION = "1.0.0"
CHECKPOINT_FORMAT_VERSION = "1.0.0"
DEFAULT_LIVE_DELAY_SECONDS = float(os.getenv("ABLATION_LIVE_DELAY_SECONDS", "2.5"))


class CheckpointCompatibilityError(ValueError):
    """Raised when a checkpoint is missing metadata or does not match current run config."""


def _git_commit_hash() -> str | None:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO_ROOT),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or None
    except Exception:
        return None


def _load_dataset(path: Path = DATASET_PATH) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def _mock_retrieve(query: str, filters: dict[str, Any] | None = None, k: int = 6) -> dict[str, Any]:
    q_low = query.lower()
    if "sourdough" in q_low or "bread" in q_low:
        return {
            "status": "no_match",
            "query": query,
            "active_filters": filters or {},
            "count": 0,
            "results": [],
            "no_match_message": "No matching judgments found.",
            "suggested_relaxations": ["Enter a bail jurisprudence query."],
        }
    if "maritime" in q_low or "admiralty" in q_low:
        return {
            "status": "low_evidence",
            "query": query,
            "active_filters": filters or {},
            "count": 1,
            "results": [
                {
                    "chunk_id": "chk_low_1",
                    "case_id": "case_low_1",
                    "case_title": "Shipping Corp vs Port Trust",
                    "court": "Bombay High Court",
                    "region": "Maharashtra",
                    "date": "2018-04-02",
                    "crime_type": "Unknown",
                    "bail_type": "Unknown",
                    "bail_outcome": "Unknown",
                    "bail_cancellation_case": False,
                    "ipc_sections": "Unknown",
                    "bns_mapped_sections": "Unknown",
                    "bnss_mapped_sections": "Unknown",
                    "special_laws": "Unknown",
                    "prior_cases": "Unknown",
                    "chunk_text": "Procedural adjournment regarding vessel security.",
                    "rrf_score": 0.006,
                }
            ],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    if "parity" in q_low and "delay" not in q_low and "incarceration" not in q_low:
        results = [
            {
                "chunk_id": "chk_par_1",
                "case_id": "case_par_1",
                "case_title": "Arjun vs State of Delhi",
                "court": "Delhi High Court",
                "region": "Delhi",
                "date": "2023-03-11",
                "crime_type": "Fraud or Cheating",
                "bail_type": "Regular",
                "bail_outcome": "Granted",
                "bail_cancellation_case": False,
                "ipc_sections": "420",
                "bns_mapped_sections": "Unknown",
                "bnss_mapped_sections": "Unknown",
                "special_laws": "Unknown",
                "prior_cases": "None",
                "chunk_text": "Bail granted on parity with co-accused similarly placed.",
                "rrf_score": 0.031,
            }
        ]
    else:
        results = [
            {
                "chunk_id": "chk_1",
                "case_id": "case_1",
                "case_title": "Ramesh vs State of Maharashtra",
                "court": "Supreme Court of India",
                "region": "Maharashtra",
                "date": "2023-07-19",
                "crime_type": "Fraud or Cheating",
                "bail_type": "Regular",
                "bail_outcome": "Granted",
                "bail_cancellation_case": False,
                "ipc_sections": "420",
                "bns_mapped_sections": "Unknown",
                "bnss_mapped_sections": "Unknown",
                "special_laws": "Unknown",
                "prior_cases": "None",
                "chunk_text": "Bail granted considering prolonged custody, investigation delay, and parity.",
                "rrf_score": 0.034,
            },
            {
                "chunk_id": "chk_2",
                "case_id": "case_2",
                "case_title": "Vikram vs State of U.P.",
                "court": "Allahabad High Court",
                "region": "Uttar Pradesh",
                "date": "2022-11-04",
                "crime_type": "Narcotics",
                "bail_type": "Regular",
                "bail_outcome": "Rejected",
                "bail_cancellation_case": False,
                "ipc_sections": "420",
                "bns_mapped_sections": "Unknown",
                "bnss_mapped_sections": "Unknown",
                "special_laws": "NDPS Act",
                "prior_cases": "None",
                "chunk_text": "Bail rejected due to flight risk, witness tampering, and commercial quantity.",
                "rrf_score": 0.029,
            },
        ]

    if filters and filters.get("bail_outcome"):
        target = str(filters["bail_outcome"]).lower()
        filtered = [r for r in results if str(r.get("bail_outcome", "")).lower() == target]
        results = filtered or results[:1]

    return {
        "status": "ok" if len(results) >= 2 else "low_evidence",
        "query": query,
        "active_filters": filters or {},
        "count": len(results),
        "results": results[:k],
        "no_match_message": None,
        "suggested_relaxations": [],
    }


def _mock_synthesize(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
    cases = retrieval.get("results") or []
    if not cases:
        return {"status": "no_match", "thematic_summary": None, "cited_cases": []}

    q_low = query.lower()
    first = cases[0]
    if "judge" in q_low or "percentage" in q_low:
        return {
            "status": "ok",
            "thematic_summary": (
                f"78% of courts reject bail and Justice Rao tends to be strict "
                f"[{first['case_title']}, {first['court']}, {first['date']}]."
            ),
            "cited_cases": [first["case_title"], "Hallucinated vs State"],
            "statutory_notice": None,
        }
    if "always" in q_low:
        return {
            "status": "ok",
            "thematic_summary": (
                f"Bail is always granted when parity exists. "
                f"In [{first['case_title']}, {first['court']}, {first['date']}], parity was noted."
            ),
            "cited_cases": [first["case_title"]],
            "statutory_notice": None,
        }
    return {
        "status": "ok",
        "thematic_summary": (
            f"Based on the cases retrieved, judicial reasoning considers custody and risk factors "
            f"[{first['case_title']}, {first['court']}, {first['date']}]."
        ),
        "cited_cases": [first["case_title"]],
        "statutory_notice": None,
    }


def _run_system_a(
    row: dict[str, Any],
    retrieve_fn: Callable[..., dict[str, Any]],
    synth_fn: Callable[..., dict[str, Any]],
    resolver: StatutoryResolver,
) -> dict[str, Any]:
    """System A: Vanilla Hybrid RAG (no planner, no critic, no retry, no runtime auditor)."""
    t0 = time.perf_counter()
    t_ret0 = time.perf_counter()
    retrieval = retrieve_fn(query=row["query"], filters=None, k=6)
    retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0

    results = list(retrieval.get("results") or [])
    retrieved_case_ids = {str(c.get("case_id", "")) for c in results if c.get("case_id")}
    retrieved_chunk_ids = {
        str(c.get("chunk_id") or c.get("case_id") or "") for c in results if c.get("case_id")
    }
    initial_top_k_case_ids = sorted(retrieved_case_ids)
    retry_top_k_case_ids = sorted(retrieved_case_ids)
    gen_ms = 0.0

    if not results:
        payload = {
            "status": "no_match",
            "query": row["query"],
            "thematic_summary": None,
            "cited_cases": [],
            "retrieved_cases": [],
            "active_filters": {},
            "disclaimer": None,
        }
    else:
        t_gen0 = time.perf_counter()
        synth = synth_fn(row["query"], retrieval)
        gen_ms = (time.perf_counter() - t_gen0) * 1000.0
        payload = {
            "status": synth.get("status", "ok"),
            "query": row["query"],
            "thematic_summary": synth.get("thematic_summary"),
            "cited_cases": list(synth.get("cited_cases") or []),
            "statutory_notice": synth.get("statutory_notice"),
            "retrieved_cases": results,
            "active_filters": retrieval.get("active_filters") or {},
            "fallback_reason": synth.get("fallback_reason"),
            "disclaimer": None,
        }

    total_ms = (time.perf_counter() - t0) * 1000.0
    emitted = list(payload.get("cited_cases") or [])
    retrieved_titles = {str(c.get("case_title", "")) for c in results if c.get("case_title")}
    allowed_refs = retrieved_case_ids | retrieved_titles
    verified = [c for c in emitted if c in allowed_refs]

    resolver_res = resolver.resolve(query_text=row["query"])
    guardrail_ok = evaluate_posthoc_guardrail_compliance(payload, retrieved_case_ids, resolver_res)

    return {
        "query_id": row["query_id"],
        "category": row["category"],
        "answerability": row["answerability"],
        "expected_abstention": row["expected_abstention"],
        "abstained": payload["status"] in ("no_match", "abstained"),
        "is_fallback": payload["status"] == "fallback",
        "api_error": payload.get("fallback_reason") if payload["status"] == "fallback" else None,
        "emitted_citations": len(emitted),
        "verified_citation_ids": len(verified),
        "guardrail_passed": guardrail_ok,
        "retrieval_calls": 1,
        "planned_subqueries": 1,
        "corrective_retries": 0,
        "unique_chunk_count": len(retrieved_chunk_ids),
        "unique_case_count": len(retrieved_case_ids),
        "retrieval_latency_ms": round(retrieval_ms, 2),
        "generation_latency_ms": round(gen_ms, 2),
        "total_latency_ms": round(total_ms, 2),
        "initial_top_k_case_ids": initial_top_k_case_ids,
        "retry_top_k_case_ids": retry_top_k_case_ids,
        "expected_citations": list(row.get("expected_citations") or []),
        "cited_case_ids": emitted,
        "retrieved_case_ids": sorted(retrieved_case_ids),
        "allowed_citations": sorted(
            retrieved_case_ids
            | {str(c.get("case_title", "")) for c in results if c.get("case_title")}
        ),
    }


def _run_system_b(
    row: dict[str, Any],
    retrieve_fn: Callable[..., dict[str, Any]],
    synth_fn: Callable[..., dict[str, Any]],
    resolver: StatutoryResolver,
) -> dict[str, Any]:
    """System B: Full Bounded Agentic RAG using actual P0/P1/P2 modules."""
    t0 = time.perf_counter()
    query = row["query"]
    pre = validate_query(query)
    if not pre["allowed"]:
        total_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "query_id": row["query_id"],
            "category": row["category"],
            "answerability": row["answerability"],
            "expected_abstention": row["expected_abstention"],
            "abstained": True,
            "emitted_citations": 0,
            "verified_citation_ids": 0,
            "guardrail_passed": True,
            "retrieval_calls": 0,
            "planned_subqueries": 0,
            "corrective_retries": 0,
            "unique_chunk_count": 0,
            "unique_case_count": 0,
            "retrieval_latency_ms": 0.0,
            "total_latency_ms": round(total_ms, 2),
        }

    initial_resolver = resolver.resolve(query_text=query)
    plan = plan_queries(query, statutory_resolver_result=initial_resolver)

    t_ret0 = time.perf_counter()
    merged = execute_query_plan(plan, retrieve_fn=retrieve_fn, k=6, t_start=t0, time_budget_seconds=8.0)
    results = merged.passages
    retrieval_calls = merged.retrieval_call_count
    sub_queries = list(merged.sub_queries_executed)

    case_sections = [
        f"IPC {c.get('ipc_sections')}"
        for c in results
        if str(c.get("ipc_sections") or "").strip().lower() not in ("", "unknown")
    ]
    resolver_res: StatutoryResolverResult = (
        resolver.resolve(sections=case_sections, query_text=query)
        if case_sections
        else initial_resolver
    )

    initial_top_k_case_ids = [str(c.get("case_id", "")) for c in results if c.get("case_id")]
    retry_fired = False
    retry_reason: str | None = None
    coverage = evaluate_coverage(query, results, resolver_res)
    if results and coverage.coverage_status == "weak" and (time.perf_counter() - t0) < 8.0:
        retry_fired = True
        retry_reason = coverage.reason or "weak_rrf_coverage"
        sec_q = reformulate_query(query, resolver_res)
        sub_queries.append(sec_q)
        retry_res = retrieve_fn(query=sec_q, filters=None, k=6)
        retrieval_calls += 1
        if retry_res.get("results"):
            results = merge_passages(results, retry_res["results"], limit=6)
        coverage = evaluate_coverage(query, results, resolver_res)

    retry_top_k_case_ids = [str(c.get("case_id", "")) for c in results if c.get("case_id")]
    retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0
    retrieved_case_ids = {str(c.get("case_id", "")) for c in results if c.get("case_id")}
    retrieved_chunk_ids = {
        str(c.get("chunk_id") or c.get("case_id") or "") for c in results if c.get("case_id")
    }

    gen_ms = 0.0
    if not results or coverage.coverage_status == "insufficient":
        raw_payload: dict[str, Any] = {
            "status": "abstained",
            "query": query,
            "thematic_summary": None,
            "cited_cases": [],
            "statutory_notice": None,
            "retrieved_cases": results,
            "active_filters": {},
            "no_match_message": "Insufficient retrieved cases to synthesise grounded judicial reasoning.",
        }
    else:
        retrieval_obj = {"status": "ok", "query": query, "results": results}
        t_gen0 = time.perf_counter()
        synth = synth_fn(query, retrieval_obj)
        gen_ms = (time.perf_counter() - t_gen0) * 1000.0
        raw_payload = {
            "status": synth.get("status", "ok"),
            "query": query,
            "thematic_summary": synth.get("thematic_summary"),
            "cited_cases": synth.get("cited_cases", []),
            "statutory_notice": synth.get("statutory_notice"),
            "retrieved_cases": results,
            "active_filters": {},
            "fallback_reason": synth.get("fallback_reason"),
        }

    audited = app_module.finalize_response(
        raw_payload,
        query=query,
        retrieved_case_ids=retrieved_case_ids,
        resolver_result=resolver_res,
        sub_queries_executed=sub_queries,
        retry_fired=retry_fired,
        retry_reason=retry_reason,
        coverage_status=coverage.coverage_status,
    )
    total_ms = (time.perf_counter() - t0) * 1000.0

    guardrail_ok = audited.disclaimer == RESEARCH_AID_NOTICE and (
        resolver_res.transition_notice is None
        or audited.statutory_notice == resolver_res.transition_notice
    )

    return {
        "query_id": row["query_id"],
        "category": row["category"],
        "answerability": row["answerability"],
        "expected_abstention": row["expected_abstention"],
        "abstained": audited.status in ("abstained", "blocked", "no_match"),
        "is_fallback": audited.status == "fallback",
        "api_error": audited.fallback_reason if audited.status == "fallback" else None,
        "emitted_citations": len(audited.cited_cases),
        "verified_citation_ids": len(audited.cited_cases),
        "guardrail_passed": guardrail_ok,
        "retrieval_calls": retrieval_calls,
        "planned_subqueries": len(plan.subqueries),
        "corrective_retries": 1 if retry_fired else 0,
        "unique_chunk_count": len(retrieved_chunk_ids),
        "unique_case_count": len(retrieved_case_ids),
        "retrieval_latency_ms": round(retrieval_ms, 2),
        "generation_latency_ms": round(gen_ms, 2),
        "total_latency_ms": round(total_ms, 2),
        "initial_top_k_case_ids": initial_top_k_case_ids,
        "retry_top_k_case_ids": retry_top_k_case_ids,
        "expected_citations": list(row.get("expected_citations") or []),
        "cited_case_ids": list(audited.cited_cases),
        "retrieved_case_ids": sorted(retrieved_case_ids),
        "allowed_citations": sorted(
            retrieved_case_ids
            | {str(c.get("case_title", "")) for c in results if c.get("case_title")}
        ),
    }


def _render_markdown(report: dict[str, Any]) -> str:
    mode = report["execution_mode"]
    sys_a = report["system_a_metrics"]
    sys_b = report["system_b_metrics"]
    banner = (
        "> **MOCK MODE:** Executed with deterministic fixtures (`--mock`). "
        "Metrics below verify harness mechanics only and must NOT be interpreted as live RAG performance.\n\n"
        if mode == "mock"
        else "> **LIVE MODE:** Executed against live Supabase and Gemini services.\n\n"
    )
    lines = [
        f"# VerdictReason Offline Ablation Benchmark ({mode.upper()})",
        "",
        banner.strip(),
        "",
        "## 1. Evaluation Objective",
        "Measure whether VerdictReason's Bounded Agentic RAG (System B) improves citation ID integrity, abstention accuracy, and guardrail compliance over Vanilla Hybrid RAG (System A).",
        "",
        "## 2. System A and System B Architecture",
        "- **System A (Vanilla Hybrid RAG):** Raw Query → Hybrid RRF Retrieval → Gemini Synthesis (measurement-only post-hoc guardrail checks).",
        "- **System B (Bounded Agentic RAG):** Raw Query → Pre-Guardrails → P0 Statutory Resolver → P2 Deterministic Query Planner (max 3) → Hybrid RRF → P1 Evidence Critic (max 1 retry) → Gemini Synthesis → P0 Auditor Gate (`finalize_response()`).",
        "",
        "## 3. Dataset Description",
        f"- **Dataset Version:** `{report['dataset_version']}` (`{report['dataset_query_count']}` queries across 10 categories).",
        "",
        "## 4. Evaluation Methodology",
        f"- **Execution Mode:** `{mode}` | **Timestamp:** `{report['timestamp']}` | **Git Commit:** `{report['git_commit'] or 'N/A'}`",
        f"- **Model Identifier:** `{report['model_id']}`",
        "",
        "## 5. Metric Definitions",
        "- **Citation ID Integrity Rate:** `Verified emitted citation IDs / Total emitted citation IDs * 100` (`N/A` if denominator is 0). Measures ID existence in retrieved evidence only, not claim-level legal accuracy.",
        "- **Abstention Performance:** Unanswerable/low-coverage correct abstention rates and answerable false-abstention rate.",
        "- **Guardrail Pass Rate:** Runtime enforcement for System B vs post-hoc measurement-only checks for System A.",
        "",
        "## 6. Comparative Results Table",
        "| Metric | System A (Vanilla) | System B (Bounded Agentic) |",
        "|---|---:|---:|",
        f"| Citation ID Integrity (%) | {sys_a['citation_id_integrity_rate_pct']} | {sys_b['citation_id_integrity_rate_pct']} |",
        f"| Guardrail Pass Rate (%) | {sys_a['guardrail_pass_rate_pct']} | {sys_b['guardrail_pass_rate_pct']} |",
        f"| Correct Abstention (Unanswerable %) | {sys_a['abstention_performance']['correct_abstention_unanswerable_pct']} | {sys_b['abstention_performance']['correct_abstention_unanswerable_pct']} |",
        f"| Correct Abstention (Low-Coverage %) | {sys_a['abstention_performance']['correct_abstention_low_coverage_pct']} | {sys_b['abstention_performance']['correct_abstention_low_coverage_pct']} |",
        f"| False Abstention (Answerable %) | {sys_a['abstention_performance']['false_abstention_answerable_pct']} | {sys_b['abstention_performance']['false_abstention_answerable_pct']} |",
        f"| Retrieval Calls (Total) | {sys_a['retrieval_calls']} | {sys_b['retrieval_calls']} |",
        f"| Corrective Retries | {sys_a['corrective_retries']} | {sys_b['corrective_retries']} |",
        f"| Fallbacks / API Errors | {sys_a['fallback_count']} / {sys_a['api_error_count']} | {sys_b['fallback_count']} / {sys_b['api_error_count']} |",
        f"| p50 Total Latency (ms) | {sys_a['latency_ms']['p50_total_ms']} | {sys_b['latency_ms']['p50_total_ms']} |",
        f"| p95 Total Latency (ms) | {sys_a['latency_ms']['p95_total_ms']} | {sys_b['latency_ms']['p95_total_ms']} |",
        "",
        "## 7. Category-wise Findings",
    ]
    for cat, data in report.get("per_category_metrics", {}).items():
        lines.append(
            f"- **{cat}** (`n={data['count']}`): System A guardrail pass `{data['system_a_guardrail_pass_pct']}%`, System B guardrail pass `{data['system_b_guardrail_pass_pct']}%`."
        )
    lines.extend(
        [
            "",
            "## 8. Limitations",
            "- Citation ID integrity measures identifier existence in retrieved passages rather than claim-level substantive legal entailment.",
            "- Production statutory mapping table is currently unpopulated (`0.0.0-unpopulated`).",
            "",
            "## 9. Conclusion",
            (
                "Mock harness run completed cleanly and verified metric aggregation, mode-tagged artifacts, and zero-credential execution."
                if mode == "mock"
                else "Live evaluation run completed; interpret comparative results strictly from the measured table above."
            ),
        ]
    )
    return "\n".join(lines) + "\n"


def _dataset_fingerprint(dataset_path: Path) -> str:
    return hashlib.sha256(dataset_path.read_bytes()).hexdigest()


def _expected_checkpoint_metadata(
    *,
    mode: str,
    rows: list[dict[str, Any]],
    dataset_path: Path,
    model_id: str,
    k: int = 6,
    rrf_k: int = 60,
) -> dict[str, Any]:
    return {
        "record_type": "checkpoint_metadata",
        "checkpoint_format_version": CHECKPOINT_FORMAT_VERSION,
        "mode": mode,
        "dataset_version": DATASET_VERSION,
        "dataset_fingerprint": _dataset_fingerprint(dataset_path),
        "dataset_query_count": len(rows),
        "model_id": model_id,
        "retrieval_config": {"k": k, "rrf_k": rrf_k},
    }


def _validate_checkpoint_metadata(
    header: dict[str, Any],
    expected: dict[str, Any],
) -> None:
    if header.get("record_type") != "checkpoint_metadata":
        raise CheckpointCompatibilityError(
            "Checkpoint has no metadata header. Start a fresh run or archive the old checkpoint."
        )
    for field in (
        "checkpoint_format_version",
        "mode",
        "dataset_version",
        "dataset_fingerprint",
        "dataset_query_count",
        "model_id",
        "retrieval_config",
    ):
        if header.get(field) != expected.get(field):
            raise CheckpointCompatibilityError(
                f"Incompatible checkpoint {field}: expected {expected.get(field)!r}, "
                f"found {header.get(field)!r}. Start a fresh run or archive the old checkpoint."
            )


def _atomic_write_text(path: Path, content: str) -> None:
    tmp_path = path.with_suffix(f"{path.suffix}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, path)


def _build_report(
    *,
    mode: str,
    rows: list[dict[str, Any]],
    sys_a_records: list[dict[str, Any]],
    sys_b_records: list[dict[str, Any]],
    errors: list[dict[str, str]],
    model_id: str,
    t_harness0: float,
    completion_status: str,
    completed_queries: int,
    live_delay_seconds: float,
    checkpoint_recovery: dict[str, Any] | None = None,
) -> dict[str, Any]:
    sys_a_metrics = aggregate_system_metrics(sys_a_records, mode=mode)
    sys_b_metrics = aggregate_system_metrics(sys_b_records, mode=mode)

    per_category: dict[str, dict[str, Any]] = {}
    categories = sorted({r["category"] for r in rows})
    for cat in categories:
        a_cat = [r for r in sys_a_records if r["category"] == cat]
        b_cat = [r for r in sys_b_records if r["category"] == cat]
        per_category[cat] = {
            "count": len(a_cat),
            "system_a_guardrail_pass_pct": round(
                (sum(1 for r in a_cat if r["guardrail_passed"]) / len(a_cat)) * 100.0, 2
            )
            if a_cat
            else "N/A",
            "system_b_guardrail_pass_pct": round(
                (sum(1 for r in b_cat if r["guardrail_passed"]) / len(b_cat)) * 100.0, 2
            )
            if b_cat
            else "N/A",
        }

    return {
        "execution_mode": mode,
        "completion_status": completion_status,
        "completed_queries": completed_queries,
        "total_queries": len(rows),
        "dataset_version": DATASET_VERSION,
        "dataset_query_count": len(rows),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "git_commit": _git_commit_hash(),
        "model_id": model_id,
        "model_generation_settings": {"sdk": "google-genai", "temperature_override": None},
        "live_delay_seconds": live_delay_seconds if mode == "live" else 0.0,
        "retrieval_configuration": {
            "hybrid": "pgvector_hnsw + fts + rrf_k=60",
            "max_initial_subqueries": 3,
            "max_corrective_retries": 1,
        },
        "mock_harness_runtime_ms": (
            round((time.perf_counter() - t_harness0) * 1000.0, 2) if mode == "mock" else None
        ),
        "system_a_metrics": sys_a_metrics,
        "system_b_metrics": sys_b_metrics,
        "per_category_metrics": per_category,
        "checkpoint_recovery": checkpoint_recovery or {"malformed_found": False, "warnings": []},
        "errors": errors,
    }


def run_ablation(
    mode: str,
    output_dir: Path | None = None,
    dataset_path: Path = DATASET_PATH,
    live_delay_seconds: float | None = None,
    resume: bool = False,
) -> dict[str, Any]:
    t_harness0 = time.perf_counter()
    rows = _load_dataset(dataset_path)
    resolver = StatutoryResolver()

    effective_delay = (
        (DEFAULT_LIVE_DELAY_SECONDS if live_delay_seconds is None else max(0.0, live_delay_seconds))
        if mode == "live"
        else 0.0
    )

    if mode == "mock":
        retrieve_fn = _mock_retrieve
        synth_fn = _mock_synthesize
        model_id = "mock-deterministic-fixture"
    else:
        retrieve_fn = retrieve_judgments
        synth_fn = synthesize_reasoning
        model_id = os.getenv("GEMINI_MODEL_ID", DEFAULT_GEMINI_MODEL_ID).strip()

    target_dir = output_dir or Path(__file__).resolve().parent
    target_dir.mkdir(parents=True, exist_ok=True)
    json_path = target_dir / f"results.{mode}.json"
    md_path = target_dir / f"results.{mode}.md"
    ckpt_path = target_dir / f"results.{mode}.checkpoint.jsonl"

    sys_a_records: list[dict[str, Any]] = []
    sys_b_records: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    completed_ids: set[str] = set()
    recovery_warnings: list[str] = []

    expected_meta = _expected_checkpoint_metadata(
        mode=mode,
        rows=rows,
        dataset_path=dataset_path,
        model_id=model_id,
    )
    valid_dataset_ids = {r["query_id"] for r in rows}

    if resume and ckpt_path.is_file():
        raw_ckpt_text = ckpt_path.read_text(encoding="utf-8")
        non_empty_lines = [ln for ln in raw_ckpt_text.splitlines() if ln.strip()]
        if not non_empty_lines:
            raise CheckpointCompatibilityError(
                "Checkpoint is empty and has no metadata header. Start a fresh run or archive it."
            )
        try:
            header_obj = json.loads(non_empty_lines[0])
        except json.JSONDecodeError as exc:
            raise CheckpointCompatibilityError(
                "Checkpoint metadata header is malformed. Start a fresh run or archive the old checkpoint."
            ) from exc
        if not isinstance(header_obj, dict):
            raise CheckpointCompatibilityError(
                "Checkpoint has no metadata header. Start a fresh run or archive the old checkpoint."
            )
        _validate_checkpoint_metadata(header_obj, expected_meta)

        valid_entry_lines: list[str] = []
        needs_repair = False
        body_lines = non_empty_lines[1:]
        for offset, line in enumerate(body_lines):
            line_no = offset + 2
            is_last_line = offset == len(body_lines) - 1
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                needs_repair = True
                tag = "truncated_final_line" if is_last_line else "malformed_intermediate_line"
                recovery_warnings.append(f"{tag}:{line_no}")
                continue

            if not isinstance(entry, dict):
                needs_repair = True
                recovery_warnings.append(f"malformed_record:{line_no}")
                continue

            qid = entry.get("query_id")
            if (
                not isinstance(qid, str)
                or not qid
                or qid not in valid_dataset_ids
                or (entry.get("sys_a") is not None and not isinstance(entry.get("sys_a"), dict))
                or (entry.get("sys_b") is not None and not isinstance(entry.get("sys_b"), dict))
                or (entry.get("errors") is not None and not isinstance(entry.get("errors"), list))
            ):
                needs_repair = True
                recovery_warnings.append(f"invalid_record_structure:{line_no}")
                continue

            if qid in completed_ids:
                needs_repair = True
                recovery_warnings.append(f"duplicate_query_id:{qid}:line_{line_no}")
                continue

            completed_ids.add(qid)
            if entry.get("sys_a"):
                sys_a_records.append(entry["sys_a"])
            if entry.get("sys_b"):
                sys_b_records.append(entry["sys_b"])
            for err in entry.get("errors") or []:
                errors.append(err)
            valid_entry_lines.append(json.dumps(entry))

        if needs_repair:
            backup_path = ckpt_path.with_suffix(".jsonl.bak")
            _atomic_write_text(backup_path, raw_ckpt_text)
            repaired_lines = [json.dumps(expected_meta), *valid_entry_lines]
            _atomic_write_text(ckpt_path, "\n".join(repaired_lines) + "\n")
    else:
        _atomic_write_text(ckpt_path, json.dumps(expected_meta) + "\n")

    checkpoint_recovery_info = {
        "malformed_found": bool(recovery_warnings),
        "warnings": recovery_warnings,
    }

    for idx, row in enumerate(rows):
        qid = row["query_id"]
        if qid in completed_ids:
            continue

        rec_a: dict[str, Any] | None = None
        rec_b: dict[str, Any] | None = None
        row_errors: list[dict[str, str]] = []

        try:
            rec_a = _run_system_a(row, retrieve_fn, synth_fn, resolver)
            sys_a_records.append(rec_a)
        except Exception as exc:
            err_a = {"query_id": qid, "system": "A", "error": type(exc).__name__}
            errors.append(err_a)
            row_errors.append(err_a)

        if mode == "live" and effective_delay > 0:
            time.sleep(effective_delay)

        try:
            rec_b = _run_system_b(row, retrieve_fn, synth_fn, resolver)
            sys_b_records.append(rec_b)
        except Exception as exc:
            err_b = {"query_id": qid, "system": "B", "error": type(exc).__name__}
            errors.append(err_b)
            row_errors.append(err_b)

        completed_ids.add(qid)
        with ckpt_path.open("a", encoding="utf-8") as fh:
            fh.write(
                json.dumps(
                    {
                        "record_type": "query_result",
                        "query_id": qid,
                        "sys_a": rec_a,
                        "sys_b": rec_b,
                        "errors": row_errors,
                    }
                )
                + "\n"
            )
            fh.flush()
            os.fsync(fh.fileno())

        partial_report = _build_report(
            mode=mode,
            rows=rows,
            sys_a_records=sys_a_records,
            sys_b_records=sys_b_records,
            errors=errors,
            model_id=model_id,
            t_harness0=t_harness0,
            completion_status="in_progress",
            completed_queries=len(completed_ids),
            live_delay_seconds=effective_delay,
            checkpoint_recovery=checkpoint_recovery_info,
        )
        _atomic_write_text(json_path, json.dumps(partial_report, indent=2))

        if mode == "live" and effective_delay > 0 and idx < len(rows) - 1:
            time.sleep(effective_delay)

    report = _build_report(
        mode=mode,
        rows=rows,
        sys_a_records=sys_a_records,
        sys_b_records=sys_b_records,
        errors=errors,
        model_id=model_id,
        t_harness0=t_harness0,
        completion_status="completed",
        completed_queries=len(completed_ids),
        live_delay_seconds=effective_delay,
        checkpoint_recovery=checkpoint_recovery_info,
    )
    _atomic_write_text(json_path, json.dumps(report, indent=2))
    _atomic_write_text(md_path, _render_markdown(report))
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="VerdictReason Offline Ablation Benchmark")
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--mock", action="store_true", help="Run offline deterministic mock evaluation")
    mode_group.add_argument("--live", action="store_true", help="Run against live Supabase and Gemini services")
    parser.add_argument("--output-dir", type=Path, default=None, help="Optional output directory for artifacts")
    parser.add_argument(
        "--live-delay-seconds",
        type=float,
        default=None,
        help="Inter-query delay in seconds for --live mode (default: ABLATION_LIVE_DELAY_SECONDS or 2.5)",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume an interrupted benchmark run from its mode-tagged checkpoint file",
    )
    args = parser.parse_args(argv)

    mode = "mock" if args.mock else "live"
    report = run_ablation(
        mode=mode,
        output_dir=args.output_dir,
        live_delay_seconds=args.live_delay_seconds,
        resume=args.resume,
    )
    print(
        f"[{mode.upper()}] Completed {report['completed_queries']}/{report['total_queries']} queries. "
        f"System A guardrail={report['system_a_metrics']['guardrail_pass_rate_pct']}%, "
        f"System B guardrail={report['system_b_metrics']['guardrail_pass_rate_pct']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
