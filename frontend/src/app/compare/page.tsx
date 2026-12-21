"use client";

import { GitCompare, Trash2 } from "lucide-react";
import Link from "next/link";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { OutcomeBadge } from "@/components/ui/outcome-badge";
import { PageHeader } from "@/components/ui/page-header";
import { useResearch } from "@/context/ResearchContext";
import { getCaseKey } from "@/lib/caseKey";
import type { RetrievedCase } from "@/types/bail";

const ROWS: { label: string; getValue: (c: RetrievedCase) => string }[] = [
  { label: "Court", getValue: (c) => c.court || "Unknown" },
  { label: "Region", getValue: (c) => c.region || "Unknown" },
  { label: "Decision Date", getValue: (c) => c.date || "Unknown" },
  { label: "Crime Category", getValue: (c) => c.crime_type || "Unknown" },
  { label: "Bail Type", getValue: (c) => c.bail_type || "Unknown" },
  { label: "IPC Sections", getValue: (c) => c.ipc_sections || "Unknown" },
  { label: "BNS Mapped", getValue: (c) => c.bns_mapped_sections || "Unknown" },
  { label: "BNSS Mapped", getValue: (c) => c.bnss_mapped_sections || "Unknown" },
  { label: "Special Laws", getValue: (c) => c.special_laws || "Unknown" },
  { label: "Prior Cases", getValue: (c) => c.prior_cases || "Unknown" },
  { label: "Excerpt", getValue: (c) => c.chunk_text || "Unknown" },
];

export default function ComparePage() {
  const {
    comparisonKeys,
    findCaseByKey,
    toggleCompareCase,
    clearCompare,
    highlightedCaseKey,
    selectCaseCitation,
  } = useResearch();

  const cases = comparisonKeys
    .map((k) => findCaseByKey(k))
    .filter((c): c is RetrievedCase => c !== null);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Case Comparison"
        subtitle="Side-by-side metadata and reasoning excerpt comparison of retrieved or saved cases."
        action={
          cases.length > 0 ? (
            <Button type="button" variant="outline" onClick={clearCompare}>
              <Trash2 className="h-4 w-4" />
              <span>Clear Comparison</span>
            </Button>
          ) : undefined
        }
      />

      {cases.length < 2 ? (
        <EmptyState
          icon={GitCompare}
          title="Select at least 2 cases to compare"
          description={`You currently have ${cases.length} valid case selected. Use the "Compare" button on Case Reference Cards from Search or Saved Research (up to 3 cases).`}
          action={
            <Link href="/search">
              <Button type="button">Browse Search Results</Button>
            </Link>
          }
        />
      ) : (
        <>
          <Card className="border-[#E2E8F0] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-serif-display text-base font-semibold text-[#102A43]">
                Deterministic Metadata Comparison
              </h2>
              <span className="font-mono-code rounded border border-[#E2E8F0] bg-[#FAF8F5] px-2 py-0.5 text-[10px] uppercase tracking-wider text-[#334E68]">
                Structured Fields Only · No AI Extrapolation
              </span>
            </div>
            <div className="mt-3 grid grid-cols-1 gap-3 text-xs sm:grid-cols-2">
              <div className="rounded-xl border border-[#1E6F50]/25 bg-[#ECFDF5]/60 p-3.5">
                <p className="font-semibold text-[#1E6F50]">Observed Similarities</p>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[#102A43]">
                  {(() => {
                    const sims: string[] = [];
                    const outcomes = new Set(cases.map((c) => c.bail_outcome || "Unknown"));
                    const courts = new Set(cases.map((c) => c.court || "Unknown"));
                    const crimes = new Set(cases.map((c) => c.crime_type || "Unknown"));
                    const types = new Set(cases.map((c) => c.bail_type || "Unknown"));
                    if (outcomes.size === 1) sims.push(`Same bail outcome: ${Array.from(outcomes)[0]}`);
                    if (courts.size === 1) sims.push(`Same court: ${Array.from(courts)[0]}`);
                    if (crimes.size === 1) sims.push(`Same crime category: ${Array.from(crimes)[0]}`);
                    if (types.size === 1) sims.push(`Same bail type: ${Array.from(types)[0]}`);
                    if (sims.length === 0) sims.push("No identical top-level outcome, court, or category fields across selected orders.");
                    return sims.map((s) => <li key={s}>{s}</li>);
                  })()}
                </ul>
              </div>
              <div className="rounded-xl border border-[#B4833E]/30 bg-[#FEF3E2]/50 p-3.5">
                <p className="font-semibold text-[#92400E]">Observed Differences</p>
                <ul className="mt-1.5 list-disc space-y-1 pl-4 text-[#102A43]">
                  {(() => {
                    const diffs: string[] = [];
                    const outcomes = new Set(cases.map((c) => c.bail_outcome || "Unknown"));
                    const courts = new Set(cases.map((c) => c.court || "Unknown"));
                    const dates = new Set(cases.map((c) => c.date || "Unknown"));
                    const ipcs = new Set(cases.map((c) => c.ipc_sections || "Unknown"));
                    if (outcomes.size > 1) diffs.push(`Outcomes differ: ${Array.from(outcomes).join(" vs ")}`);
                    if (courts.size > 1) diffs.push(`Courts differ: ${Array.from(courts).join(" vs ")}`);
                    if (dates.size > 1) diffs.push(`Decision dates differ: ${Array.from(dates).join(" vs ")}`);
                    if (ipcs.size > 1) diffs.push(`IPC sections differ: ${Array.from(ipcs).join(" vs ")}`);
                    if (diffs.length === 0) diffs.push("Selected metadata fields are identical; inspect verbatim excerpts below.");
                    return diffs.map((d) => <li key={d}>{d}</li>);
                  })()}
                </ul>
              </div>
            </div>
          </Card>

          <Card className="overflow-x-auto">
          <table className="w-full min-w-[680px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#E5E2DA] bg-[#FAF9F6]">
                <th className="w-40 p-4 font-semibold text-[#475569]">Field</th>
                {cases.map((c) => {
                  const key = getCaseKey(c);
                  const isHighlighted = highlightedCaseKey === key;
                  return (
                  <th
                    key={key}
                    className={`p-4 align-top transition-colors duration-300 ${
                      isHighlighted
                        ? "border-b-2 border-b-[#B45309] bg-[#FEF3C7]/45"
                        : ""
                    }`}
                  >
                    <div className="space-y-2">
                      <button
                        type="button"
                        onClick={() => selectCaseCitation(key, { expand: false })}
                        className="font-serif-display text-left text-sm font-semibold text-[#0F172A] transition-colors hover:text-[#B45309] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309] rounded"
                      >
                        {c.case_title}
                      </button>
                      <div className="flex items-center justify-between gap-2">
                        <OutcomeBadge outcome={c.bail_outcome} />
                        <button
                          type="button"
                          onClick={() => toggleCompareCase(c)}
                          className="text-[11px] font-medium text-[#475569] underline hover:text-[#991B1B]"
                        >
                          Remove
                        </button>
                      </div>
                    </div>
                  </th>
                  );
                })}
              </tr>
            </thead>
            <tbody>
              {ROWS.map((row) => (
                <tr key={row.label} className="border-b border-[#E5E2DA] last:border-b-0">
                  <td className="p-4 align-top font-semibold text-[#475569]">
                    {row.label}
                  </td>
                  {cases.map((c) => {
                    const key = getCaseKey(c);
                    const isHighlighted = highlightedCaseKey === key;
                    return (
                    <td
                      key={`${key}-${row.label}`}
                      className={`p-4 align-top leading-relaxed transition-colors duration-300 ${
                        isHighlighted
                          ? "border-l-2 border-l-[#B45309] bg-[#FEF3C7]/45"
                          : c.bail_outcome === "Granted"
                          ? "bg-[#ECFDF3]/35"
                          : c.bail_outcome === "Rejected"
                          ? "bg-[#FEF2F2]/35"
                          : ""
                      }`}
                    >
                      {row.getValue(c)}
                    </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        </>
      )}

      <DisclaimerFooter />
    </div>
  );
}
