"use client";

import { Check, Copy, Download, FileText, Printer, Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { OutcomeBadge } from "@/components/ui/outcome-badge";
import { PageHeader } from "@/components/ui/page-header";
import { useResearch } from "@/context/ResearchContext";
import { formatSummary } from "@/lib/formatSummary";
import type { RetrievedCase } from "@/types/bail";

const REPORT_NOTICE =
  "Thematic synthesis is AI-generated strictly from the retrieved cases listed above. This report is for legal research and educational purposes only and does not constitute legal advice.";

const REPORT_DISCLAIMER =
  "For legal research and educational purposes only. Analysis reflects retrieved cases from the indexed dataset and does not constitute legal advice. Judgments prior to 1 July 2024 cite IPC/CrPC provisions, now replaced by BNS/BNSS.";

async function copyTextToClipboard(text: string): Promise<boolean> {
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Fall back to hidden textarea copy below
    }
  }

  if (typeof document === "undefined") return false;
  let textarea: HTMLTextAreaElement | null = null;
  try {
    textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.top = "-9999px";
    textarea.style.left = "-9999px";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    textarea.setSelectionRange(0, text.length);
    return document.execCommand("copy");
  } catch {
    return false;
  } finally {
    if (textarea && textarea.parentNode) {
      textarea.parentNode.removeChild(textarea);
    }
  }
}

export default function ReportsPage() {
  const { response, reportCaseKeys, findCaseByKey, clearReportCases } = useResearch();
  const [mdStatus, setMdStatus] = useState<"idle" | "copied" | "failed">("idle");
  const [txtStatus, setTxtStatus] = useState<"idle" | "copied" | "failed">("idle");
  const mdTimerRef = useRef<number | null>(null);
  const txtTimerRef = useRef<number | null>(null);

  useEffect(() => {
    const handleDownloadMarkdown = () => {
    const content = buildMarkdownBrief();
    const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "verdictreason-research-brief.md";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return () => {
      if (mdTimerRef.current !== null) window.clearTimeout(mdTimerRef.current);
      if (txtTimerRef.current !== null) window.clearTimeout(txtTimerRef.current);
    };
  }, []);

  const queuedCases = reportCaseKeys
    .map((k) => findCaseByKey(k))
    .filter((c): c is RetrievedCase => c !== null);

  const reportCases =
    queuedCases.length > 0 ? queuedCases : response?.retrieved_cases || [];

  const hasReportContent = Boolean(response) || reportCases.length > 0;
  const parsed = response?.thematic_summary
    ? formatSummary(response.thematic_summary)
    : null;

  const briefTitle = response?.query || "Selected Bail Jurisprudence Precedents";

  const buildMarkdownBrief = (): string => {
    const lines: string[] = [
      "# VerdictReason Research Brief",
      "",
      `## ${briefTitle}`,
      "",
    ];

    if (response?.statutory_notice) {
      lines.push(`> ${response.statutory_notice}`, "");
    }

    if (parsed) {
      lines.push("## Thematic Reasoning Summary", "");
      if (parsed.intro) {
        lines.push(parsed.intro, "");
      }
      for (const theme of parsed.themes) {
        lines.push(`### ${theme.heading}`, "");
        for (const bullet of theme.bullets) {
          lines.push(`- ${bullet}`);
        }
        lines.push("");
      }
    }

    lines.push(`## Traceable Case References (${reportCases.length})`, "");
    reportCases.forEach((c, idx) => {
      const ipc = c.ipc_sections || "Unknown";
      const bns = c.bns_mapped_sections || "Unknown";
      lines.push(`### ${idx + 1}. ${c.case_title} (${c.bail_outcome})`);
      lines.push(`${c.court} | ${c.date} | ${c.crime_type} | ${c.bail_type} Bail`);
      lines.push(`IPC: ${ipc} | BNS: ${bns}`);
      if (c.chunk_text) {
        lines.push("", c.chunk_text);
      }
      lines.push("");
    });

    lines.push(`**Notice:** ${REPORT_NOTICE}`, "", REPORT_DISCLAIMER);
    return lines.join("\n").trim();
  };

  const buildPlainTextBrief = (): string => {
    const lines: string[] = [
      "VERDICTREASON RESEARCH BRIEF",
      briefTitle,
      "",
    ];

    if (response?.statutory_notice) {
      lines.push(response.statutory_notice, "");
    }

    if (parsed) {
      lines.push("THEMATIC REASONING SUMMARY", "");
      if (parsed.intro) {
        lines.push(parsed.intro, "");
      }
      for (const theme of parsed.themes) {
        lines.push(theme.heading);
        for (const bullet of theme.bullets) {
          lines.push(`  • ${bullet}`);
        }
        lines.push("");
      }
    }

    lines.push(`TRACEABLE CASE REFERENCES (${reportCases.length})`, "");
    reportCases.forEach((c, idx) => {
      const ipc = c.ipc_sections || "Unknown";
      const bns = c.bns_mapped_sections || "Unknown";
      lines.push(`${idx + 1}. ${c.case_title} (${c.bail_outcome})`);
      lines.push(`${c.court} | ${c.date} | ${c.crime_type} | ${c.bail_type} Bail`);
      lines.push(`IPC: ${ipc} | BNS: ${bns}`);
      if (c.chunk_text) {
        lines.push(c.chunk_text);
      }
      lines.push("");
    });

    lines.push(`Notice: ${REPORT_NOTICE}`, "", REPORT_DISCLAIMER);
    return lines.join("\n").trim();
  };

  const handleCopy = async (format: "markdown" | "text") => {
    const content =
      format === "markdown" ? buildMarkdownBrief() : buildPlainTextBrief();
    const ok = await copyTextToClipboard(content);
    const timerRef = format === "markdown" ? mdTimerRef : txtTimerRef;
    const setStatus = format === "markdown" ? setMdStatus : setTxtStatus;

    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
    }
    setStatus(ok ? "copied" : "failed");
    timerRef.current = window.setTimeout(() => {
      setStatus("idle");
      timerRef.current = null;
    }, 2000);
  };

  const handleDownloadMarkdown = () => {
    const content = buildMarkdownBrief();
    const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "verdictreason-research-brief.md";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Research Brief Report"
        subtitle="Print-ready summary of retrieved bail judgments and statutory context."
        action={
          hasReportContent ? (
            <div className="no-print flex flex-wrap items-center gap-2">
              {queuedCases.length > 0 && (
                <Button type="button" variant="outline" onClick={clearReportCases}>
                  <Trash2 className="h-4 w-4" />
                  <span>Clear Selected ({queuedCases.length})</span>
                </Button>
              )}
              <Button
                type="button"
                variant="outline"
                onClick={() => void handleCopy("markdown")}
                aria-label="Copy research brief as Markdown"
              >
                {mdStatus === "copied" ? (
                  <Check className="h-4 w-4 text-[#166534]" />
                ) : (
                  <Copy className="h-4 w-4 text-[#B45309]" />
                )}
                <span>
                  {mdStatus === "copied"
                    ? "Copied"
                    : mdStatus === "failed"
                    ? "Copy failed"
                    : "Copy as Markdown"}
                </span>
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => void handleCopy("text")}
                aria-label="Copy research brief as Plain Text"
              >
                {txtStatus === "copied" ? (
                  <Check className="h-4 w-4 text-[#166534]" />
                ) : (
                  <Copy className="h-4 w-4 text-[#B45309]" />
                )}
                <span>
                  {txtStatus === "copied"
                    ? "Copied"
                    : txtStatus === "failed"
                    ? "Copy failed"
                    : "Copy as Plain Text"}
                </span>
              </Button>
              <Button type="button" variant="outline" onClick={handleDownloadMarkdown}>
                <Download className="h-4 w-4 text-[#B4833E]" />
                <span>Download .md</span>
              </Button>
              <Button type="button" onClick={() => window.print()}>
                <Printer className="h-4 w-4" />
                <span>Print / Save as PDF</span>
              </Button>
            </div>
          ) : undefined
        }
      />

      {!hasReportContent ? (
        <EmptyState
          icon={FileText}
          title="No report data ready"
          description="Run an AI Legal Search or add Case Reference Cards using 'Add to Report' to generate a printable brief."
          action={
            <Link href="/search">
              <Button type="button">Go to AI Legal Search</Button>
            </Link>
          }
        />
      ) : (
        <div className="space-y-6">
          <Card className="space-y-4 p-6">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E2E8F0] pb-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-[#334E68]">
                  VerdictReason Research Brief
                </p>
                <h2 className="font-serif-display text-xl font-semibold text-[#102A43]">
                  {response?.query || "Selected Bail Jurisprudence Precedents"}
                </h2>
                <p className="font-mono-code mt-1 text-[11px] text-[#334E68]">
                  Generated: {new Date().toISOString().slice(0, 10)} · Cases Referenced: {reportCases.length}
                </p>
              </div>
              <Badge variant="gold">AI-Assisted Synthesis</Badge>
            </div>

            <div className="rounded-xl border border-[#E2E8F0] bg-[#FAF8F5] px-4 py-3 text-xs text-[#334E68]">
              <strong className="text-[#102A43]">Evidence &amp; Scope Limitations: </strong>
              {response?.agent_trace?.coverage_status
                ? `Judicial coverage evaluated as "${response.agent_trace.coverage_status}". `
                : ""}
              {response?.fallback_reason
                ? `Synthesis fallback: ${response.fallback_reason}. `
                : ""}
              BSA statutory corpus retrieval remains fail-closed pending qualified human legal verification.
            </div>

            {response?.statutory_notice && (
              <Alert variant="gold" className="text-xs leading-relaxed">
                {response.statutory_notice}
              </Alert>
            )}

            {parsed && (
              <div className="space-y-3 text-sm leading-relaxed text-[#0F172A]">
                {parsed.intro && <p className="font-medium">{parsed.intro}</p>}
                {parsed.themes.map((t) => (
                  <div key={t.heading} className="space-y-1.5">
                    <h3 className="font-serif-display text-base font-semibold">
                      {t.heading}
                    </h3>
                    <ul className="list-disc space-y-1 pl-5 text-[#475569]">
                      {t.bullets.map((b, i) => (
                        <li key={i} className="text-[#0F172A]">
                          {b}
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="space-y-4 p-6">
            <h2 className="font-serif-display text-lg font-semibold text-[#0F172A]">
              Traceable Case References ({reportCases.length})
            </h2>
            <div className="divide-y divide-[#E5E2DA]">
              {reportCases.map((c, idx) => (
                <div key={c.case_id} className="py-4 first:pt-0 last:pb-0">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="font-serif-display text-sm font-semibold text-[#0F172A]">
                      {idx + 1}. {c.case_title}
                    </p>
                    <OutcomeBadge outcome={c.bail_outcome} />
                  </div>
                  <p className="mt-0.5 text-xs text-[#475569]">
                    {c.court} • {c.date} • {c.crime_type} • {c.bail_type} Bail
                  </p>
                  <p className="mt-1 text-xs text-[#475569]">
                    IPC: {c.ipc_sections || "Unknown"} | BNS: {c.bns_mapped_sections || "Unknown"}
                  </p>
                  <p className="mt-2 whitespace-pre-line text-xs leading-relaxed text-[#0F172A]">
                    {c.chunk_text}
                  </p>
                </div>
              ))}
            </div>
          </Card>

          <Alert variant="info" className="text-xs leading-relaxed">
            <strong>Notice:</strong> Thematic synthesis is AI-generated strictly from the
            retrieved cases listed above. This report is for legal research and educational
            purposes only and does not constitute legal advice.
          </Alert>
        </div>
      )}

      <DisclaimerFooter />
    </div>
  );
}
