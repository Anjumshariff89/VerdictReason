"use client";

import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  Activity,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Database,
  FileCheck2,
  RefreshCw,
  Scale,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { useState } from "react";
import { MACRO_SPRING, MICRO_SPRING, TimelineNode } from "@/components/motion/primitives";
import type { AgentTrace, TraceStage } from "@/types/bail";

function StageStatusBadge({ status }: { status: TraceStage["status"] }) {
  const styles: Record<TraceStage["status"], { label: string; cls: string }> = {
    completed: {
      label: "Completed",
      cls: "border-[#1E6F50]/45 bg-[#1E6F50]/20 text-[#4ADE80]",
    },
    running: {
      label: "Running",
      cls: "border-[#B4833E]/55 bg-[#B4833E]/20 text-[#FBBF24]",
    },
    failed: {
      label: "Failed",
      cls: "border-[#9B2C2C]/60 bg-[#9B2C2C]/25 text-[#FCA5A5]",
    },
    skipped: {
      label: "Skipped",
      cls: "border-[#475569] bg-[#334155]/70 text-[#CBD5E1]",
    },
    pending: {
      label: "Pending",
      cls: "border-[#334155] bg-[#1E293B] text-[#94A3B8]",
    },
  };
  const cfg = styles[status] || styles.pending;
  return (
    <span className={`font-mono-code rounded border px-1.5 py-0.5 text-[10px] font-medium ${cfg.cls}`}>
      {cfg.label}
    </span>
  );
}

function MetricRow({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="flex items-center justify-between gap-2 border-b border-[#1E293B] py-1 last:border-b-0">
      <span className="text-[#94A3B8]">{label}</span>
      <span className="font-mono-code text-right text-[#F8FAFC]">{value}</span>
    </div>
  );
}

export function AgentTracePanel({ trace }: { trace?: AgentTrace | null }) {
  const [expanded, setExpanded] = useState(false);
  const prefersReduced = useReducedMotion();

  if (!trace) return null;

  const coverageTone =
    trace.coverage_status === "sufficient"
      ? "text-[#4ADE80] border-[#1E6F50]/50 bg-[#1E6F50]/20"
      : trace.coverage_status === "weak"
      ? "text-[#FBBF24] border-[#B4833E]/60 bg-[#B4833E]/20"
      : "text-[#FCA5A5] border-[#9B2C2C]/60 bg-[#9B2C2C]/20";

  const guardrailTone =
    trace.guardrail_status === "passed"
      ? "text-[#4ADE80]"
      : trace.guardrail_status === "redacted"
      ? "text-[#FBBF24]"
      : "text-[#FCA5A5]";

  const stages = Array.isArray(trace.stages) ? trace.stages : [];
  const retrieval = trace.retrieval_info;
  const evidence = trace.evidence_info;
  const audit = trace.citation_audit;
  const subQueries = Array.isArray(trace.sub_queries_executed) ? trace.sub_queries_executed : [];

  const filtersEntries = Object.entries(retrieval?.filters_applied || {}).filter(
    ([, v]) => v !== undefined && v !== null && String(v).trim() !== ""
  );
  const filtersSummary =
    filtersEntries.length > 0
      ? filtersEntries.map(([k, v]) => `${k}: ${String(v)}`).join(", ")
      : "None";

  return (
    <section
      aria-label="Agent Trace and Pipeline Diagnostics"
      className="mb-5 rounded-2xl border border-[#334155] bg-[#0F172A]/95 px-4 py-3 text-xs text-[#E2E8F0]"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="inline-flex items-center gap-1.5 font-semibold text-[#F8FAFC]">
            <Activity className="h-3.5 w-3.5 text-[#FBBF24]" />
            Agent Trace
          </span>
          <span
            className={`font-mono-code rounded-md border px-2 py-0.5 text-[11px] font-medium ${coverageTone}`}
          >
            Coverage: {trace.coverage_status}
          </span>
          <span className="inline-flex items-center gap-1 rounded-md border border-[#334155] bg-[#334155]/70 px-2 py-0.5 text-[11px] text-[#E2E8F0]">
            <RefreshCw className="h-3 w-3 text-[#FBBF24]" />
            Retry: {trace.retry_fired ? "1" : "0"}
          </span>
          <span className="font-mono-code rounded-md border border-[#334155] bg-[#334155]/70 px-2 py-0.5 text-[11px] text-[#E2E8F0]">
            Cases: {trace.retrieved_case_count} · Verified Citations: {trace.verified_citation_count}
          </span>
          <span className={`inline-flex items-center gap-1 text-[11px] font-medium ${guardrailTone}`}>
            <ShieldCheck className="h-3.5 w-3.5" />
            Gate: {trace.guardrail_status}
          </span>
        </div>

        <motion.button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          whileHover={prefersReduced ? undefined : { scale: 1.02 }}
          whileTap={prefersReduced ? undefined : { scale: 0.97 }}
          transition={MICRO_SPRING}
          className="inline-flex min-h-[30px] items-center gap-1 rounded-lg border border-[#334155] bg-[#334155]/80 px-2.5 py-1 text-[11px] font-semibold text-[#FBBF24] transition-colors hover:border-[#F59E0B] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
        >
          <span>{expanded ? "Hide Trace" : "View Trace"}</span>
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </motion.button>
      </div>

      {trace.user_message && (
        <div
          role="status"
          className="mt-3 flex items-start gap-2 rounded-xl border border-[#B4833E]/45 bg-[#1E293B]/90 px-3 py-2 text-[11px] text-[#F8FAFC]"
        >
          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#FBBF24]" />
          <span>{trace.user_message}</span>
        </div>
      )}

      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            initial={prefersReduced ? { opacity: 1 } : { opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={prefersReduced ? { opacity: 0 } : { opacity: 0, height: 0 }}
            transition={MACRO_SPRING}
            className="mt-3 space-y-4 overflow-hidden border-t border-[#334155] pt-4 text-[11px] text-[#E2E8F0]"
          >
            {/* Vertical Processing Timeline */}
            <div>
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <p className="flex items-center gap-1.5 font-semibold uppercase tracking-wider text-[#FBBF24]">
                  <Scale className="h-3.5 w-3.5" />
                  Processing Timeline
                </p>
                {stages.length > 0 && (
                  <span className="font-mono-code rounded border border-[#334155] bg-[#1E293B] px-2 py-0.5 text-[10px] text-[#CBD5E1]">
                    {stages.filter((s) => s.status === "completed").length}/{stages.length} completed
                  </span>
                )}
              </div>
              {stages.length > 0 ? (
                <ol className="space-y-0">
                  {stages.map((stage, idx) => (
                    <TimelineNode
                      key={`${stage.id}-${idx}`}
                      label={stage.label}
                      status={stage.status}
                      detail={stage.detail}
                      index={idx}
                      isLast={idx === stages.length - 1}
                      badge={<StageStatusBadge status={stage.status} />}
                    />
                  ))}
                </ol>
              ) : (
                <p className="rounded-xl border border-[#334155] bg-[#1E293B]/60 px-3 py-2 text-[#94A3B8]">
                  Stage-by-stage timeline details: Not available
                </p>
              )}
            </div>

          {/* 3-Column Diagnostics Grid: Retrieval, Evidence Critic, Auditor Gate */}
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-3">
            {/* Retrieval Summary */}
            <motion.div
              initial={prefersReduced ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.06, ease: [0.22, 1, 0.36, 1] }}
              className="rounded-xl border border-[#334155] bg-[#1E293B]/55 p-3"
            >
              <p className="mb-2 flex items-center gap-1.5 font-semibold text-[#F8FAFC]">
                <Database className="h-3.5 w-3.5 text-[#FBBF24]" />
                Retrieval Summary
              </p>
              <MetricRow
                label="Total passages"
                value={retrieval?.total_passages ?? "Not available"}
              />
              <MetricRow
                label="Unique cases"
                value={retrieval?.unique_cases ?? "Not available"}
              />
              <MetricRow
                label="Semantic retrieval"
                value={retrieval?.semantic_status || "Not available"}
              />
              <MetricRow
                label="Keyword retrieval"
                value={retrieval?.keyword_status || "Not available"}
              />
              <MetricRow label="Filters applied" value={filtersSummary} />
              <MetricRow
                label="Reformulated retry"
                value={
                  retrieval?.retry_attempted ?? trace.retry_fired ? "Yes" : "No"
                }
              />
              <MetricRow
                label="After deduplication"
                value={retrieval?.deduplicated_passages ?? trace.retrieved_case_count}
              />
            </motion.div>

            {/* Evidence Evaluation */}
            <motion.div
              initial={prefersReduced ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.12, ease: [0.22, 1, 0.36, 1] }}
              className="rounded-xl border border-[#334155] bg-[#1E293B]/55 p-3"
            >
              <p className="mb-2 flex items-center gap-1.5 font-semibold text-[#F8FAFC]">
                <FileCheck2 className="h-3.5 w-3.5 text-[#FBBF24]" />
                Evidence Evaluation
              </p>
              <MetricRow
                label="Evidence status"
                value={(evidence?.status || trace.coverage_status).toUpperCase()}
              />
              <MetricRow
                label="Retry attempted"
                value={
                  (evidence?.retry_attempted ?? trace.retry_fired) ? "Yes" : "No"
                }
              />
              <MetricRow
                label="Proceeded to generation"
                value={
                  evidence?.proceeded_to_generation === undefined
                    ? "Not available"
                    : evidence.proceeded_to_generation
                    ? "Yes"
                    : "No"
                }
              />
              <MetricRow
                label="Abstained"
                value={
                  evidence?.abstained === undefined
                    ? trace.guardrail_status === "abstained"
                      ? "Yes"
                      : "No"
                    : evidence.abstained
                    ? "Yes"
                    : "No"
                }
              />
              <p className="mt-2 rounded-lg border border-[#334155] bg-[#0F172A]/70 p-2 text-[11px] leading-relaxed text-[#CBD5E1]">
                {evidence?.explanation ||
                  (trace.coverage_status === "insufficient"
                    ? "The retrieved judgments did not provide enough supporting material to generate a reliable answer."
                    : "Not available")}
              </p>
            </motion.div>

            {/* Citation Audit Information */}
            <motion.div
              initial={prefersReduced ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, delay: 0.18, ease: [0.22, 1, 0.36, 1] }}
              className="rounded-xl border border-[#334155] bg-[#1E293B]/55 p-3"
            >
              <p className="mb-2 flex items-center gap-1.5 font-semibold text-[#F8FAFC]">
                <ShieldAlert className="h-3.5 w-3.5 text-[#FBBF24]" />
                Citation Audit (Auditor Gate)
              </p>
              <MetricRow
                label="References checked"
                value={audit?.references_checked ?? "Not available"}
              />
              <MetricRow
                label="Matched to retrieved"
                value={audit?.references_matched ?? trace.verified_citation_count}
              />
              <MetricRow
                label="Unsupported removed"
                value={audit?.unsupported_removed ?? "Not available"}
              />
              <MetricRow
                label="Audit status"
                value={audit?.audit_status || trace.guardrail_status}
              />
              {audit?.failure_explanation && (
                <p className="mt-2 rounded-lg border border-[#9B2C2C]/50 bg-[#9B2C2C]/15 p-2 text-[11px] text-[#FCA5A5]">
                  {audit.failure_explanation}
                </p>
              )}
              <p className="mt-2 text-[10px] leading-relaxed text-[#94A3B8]">
                Reference matching verifies that cited case IDs appear in retrieved excerpts; it does not certify legal correctness or original judgment authenticity.
              </p>
            </motion.div>
          </div>

          {trace.retry_reason && (
            <p>
              <span className="font-semibold text-[#FBBF24]">Retry Reason: </span>
              <span className="font-mono-code">{trace.retry_reason}</span>
            </p>
          )}

          {subQueries.length > 0 && (
            <div>
              <p className="mb-1 font-semibold text-[#F8FAFC]">
                Sub-Queries Executed ({subQueries.length}):
              </p>
              <ol className="list-decimal space-y-1 pl-5 text-[#E2E8F0]">
                {subQueries.map((sq, idx) => (
                  <li key={`${idx}-${sq}`} className="break-words font-mono-code text-[11px]">
                    {sq}
                  </li>
                ))}
              </ol>
            </div>
          )}
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  );
}
