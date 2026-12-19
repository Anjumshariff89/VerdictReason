"use client";

import { Activity, ChevronDown, ChevronUp, RefreshCw, ShieldCheck } from "lucide-react";
import { useState } from "react";
import type { AgentTrace } from "@/types/bail";

export function AgentTracePanel({ trace }: { trace?: AgentTrace | null }) {
  const [expanded, setExpanded] = useState(false);

  if (!trace) return null;

  const coverageTone =
    trace.coverage_status === "sufficient"
      ? "text-[#4ADE80] border-[#166534]/50 bg-[#166534]/20"
      : trace.coverage_status === "weak"
      ? "text-[#FBBF24] border-[#B45309]/60 bg-[#B45309]/20"
      : "text-[#FCA5A5] border-[#991B1B]/60 bg-[#991B1B]/20";

  const guardrailTone =
    trace.guardrail_status === "passed"
      ? "text-[#4ADE80]"
      : trace.guardrail_status === "redacted"
      ? "text-[#FBBF24]"
      : "text-[#FCA5A5]";

  return (
    <div className="mb-5 rounded-2xl border border-[#334155] bg-[#0F172A]/95 px-4 py-3 text-xs text-[#E2E8F0]">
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
          <span className="rounded-md border border-[#334155] bg-[#334155]/70 px-2 py-0.5 text-[11px] text-[#E2E8F0]">
            Cases: {trace.retrieved_case_count} · Verified Citations: {trace.verified_citation_count}
          </span>
          <span className={`inline-flex items-center gap-1 text-[11px] font-medium ${guardrailTone}`}>
            <ShieldCheck className="h-3.5 w-3.5" />
            Gate: {trace.guardrail_status}
          </span>
        </div>

        <button
          type="button"
          onClick={() => setExpanded((prev) => !prev)}
          aria-expanded={expanded}
          className="inline-flex min-h-[30px] items-center gap-1 rounded-lg border border-[#334155] bg-[#334155]/80 px-2.5 py-1 text-[11px] font-semibold text-[#FBBF24] transition-colors hover:border-[#F59E0B] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
        >
          <span>{expanded ? "Hide Trace" : "View Trace"}</span>
          {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
      </div>

      {expanded && (
        <div className="mt-3 space-y-2 border-t border-[#334155] pt-3 text-[11px] text-[#E2E8F0]">
          {trace.retry_reason && (
            <p>
              <span className="font-semibold text-[#FBBF24]">Retry Reason: </span>
              <span className="font-mono-code">{trace.retry_reason}</span>
            </p>
          )}
          <div>
            <p className="mb-1 font-semibold text-[#F8FAFC]">
              Sub-Queries Executed ({trace.sub_queries_executed.length}):
            </p>
            <ol className="list-decimal space-y-1 pl-5 text-[#E2E8F0]">
              {trace.sub_queries_executed.map((sq, idx) => (
                <li key={`${idx}-${sq}`} className="break-words font-mono-code text-[11px]">
                  {sq}
                </li>
              ))}
            </ol>
          </div>
        </div>
      )}
    </div>
  );
}
