"use client";

import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, Bookmark, BookmarkCheck, BookOpen, ChevronDown, ChevronUp, ShieldAlert, Sparkles } from "lucide-react";
import React, { useMemo, useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { useResearch } from "@/context/ResearchContext";
import { getCaseKey } from "@/lib/caseKey";
import { formatSummary } from "@/lib/formatSummary";
import { EASE_JUDICIAL, fadeUpVariant } from "@/lib/motion";
import type { AnalyzeResponse, RetrievalFilters, RetrievedCase } from "@/types/bail";

export function ThematicSummary({
  data,
  query,
  filters,
  onRelaxFilter,
  onCitationSelect,
  onRefineSearch,
  surface = "light",
}: {
  data: AnalyzeResponse;
  query: string;
  filters: RetrievalFilters;
  onRelaxFilter?: () => void;
  onCitationSelect?: (caseKey: string) => void;
  onRefineSearch?: () => void;
  surface?: "light" | "navy";
}) {
  const isNavy = surface === "navy";
  const { saveAnalysis, highlightedCaseKey, selectCaseCitation } = useResearch();
  const [saveFeedback, setSaveFeedback] = useState<string | null>(null);
  const [mappingExpanded, setMappingExpanded] = useState(false);

  const parseStatutoryNotice = (notice: string) => {
    const marker = "Corresponding mappings:";
    const idx = notice.indexOf(marker);
    if (idx === -1) {
      return { summaryText: notice, mappings: [] as string[] };
    }
    const summaryText = notice.slice(0, idx).trim();
    const rawMappings = notice.slice(idx + marker.length).trim().replace(/\.$/, "");
    const mappings = rawMappings
      .split(";")
      .map((item) => item.trim())
      .filter(Boolean);
    return { summaryText, mappings };
  };

  if (data.status === "blocked") {
    return (
      <Alert
        variant="warning"
        className={
          isNavy
            ? "flex items-start gap-3 border-[#B45309]/50 bg-[#334155]/85 text-[#F8FAFC]"
            : "flex items-start gap-3"
        }
      >
        <ShieldAlert className={`mt-0.5 h-5 w-5 shrink-0 ${isNavy ? "text-[#FBBF24]" : "text-[#B45309]"}`} />
        <div className="space-y-2">
          <p className={`font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
            Query Guardrail Notice
          </p>
          <p className={`text-sm ${isNavy ? "text-[#E2E8F0]" : "text-[#475569]"}`}>
            {data.no_match_message}
          </p>
          {onRefineSearch && (
            <button
              type="button"
              onClick={onRefineSearch}
              className={
                isNavy
                  ? "inline-flex min-h-[34px] items-center rounded-lg border border-[#F59E0B]/60 bg-[#0F172A] px-3 py-1 text-xs font-semibold text-[#FBBF24] transition-colors hover:border-[#FBBF24] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                  : "inline-flex min-h-[34px] items-center rounded-lg border border-[#0F233A]/20 bg-white px-3 py-1 text-xs font-semibold text-[#0F172A] transition-colors hover:border-[#B45309]"
              }
            >
              Refine Search
            </button>
          )}
        </div>
      </Alert>
    );
  }

  if (data.status === "no_match" || data.status === "abstained") {
    const isAbstained = data.status === "abstained";
    return (
      <div className="space-y-4">
        <Alert
          variant="warning"
          className={
            isNavy
              ? "space-y-3 border-[#B45309]/50 bg-[#334155]/85 text-[#F8FAFC]"
              : "space-y-3"
          }
        >
          <div className={`flex items-center gap-2 font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
            <AlertTriangle className={`h-4 w-4 ${isNavy ? "text-[#FBBF24]" : "text-[#B45309]"}`} />
            <span>{isAbstained ? "Insufficient Retrieved Cases" : "No Matching Judgments Found"}</span>
          </div>
          <p className={`text-sm ${isNavy ? "text-[#E2E8F0]" : "text-[#334E68]"}`}>
            {data.no_match_message ||
              (isAbstained
                ? "Insufficient retrieved cases to synthesise grounded judicial reasoning."
                : "No relevant judgments found for this query.")}
          </p>
          <div className="flex flex-wrap items-center gap-2">
            {data.suggested_relaxations.map((tip) => (
              <button
                key={tip}
                type="button"
                onClick={onRelaxFilter}
                className={
                  isNavy
                    ? "rounded-full border border-[#F59E0B]/50 bg-[#0F172A] px-3 py-1 text-xs font-medium text-[#FBBF24] transition-colors hover:border-[#FBBF24] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                    : "rounded-full border border-[#B45309]/40 bg-white px-3 py-1 text-xs font-medium text-[#0F172A] hover:bg-[#FEF3E2]"
                }
              >
                {tip}
              </button>
            ))}
            {onRefineSearch && (
              <button
                type="button"
                onClick={onRefineSearch}
                className={
                  isNavy
                    ? "rounded-full border border-[#334155] bg-[#0F172A] px-3 py-1 text-xs font-semibold text-[#F8FAFC] transition-colors hover:border-[#F59E0B] hover:text-[#FBBF24] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                    : "rounded-full border border-[#0F233A]/20 bg-white px-3 py-1 text-xs font-semibold text-[#0F172A] hover:border-[#B45309]"
                }
              >
                Refine Search
              </button>
            )}
          </div>
        </Alert>
        {data.statutory_notice && (
          <div
            className={
              isNavy
                ? "rounded-2xl border border-[#B45309]/50 bg-[#334155]/75 px-4 py-3 text-xs text-[#E2E8F0]"
                : "rounded-2xl border border-[#C59B43]/40 bg-[#141D2F]/95 px-4 py-3 text-xs text-[#F8F4EC]"
            }
          >
            {data.statutory_notice}
          </div>
        )}
      </div>
    );
  }

  const cleanedSummary = data.thematic_summary
    ? data.thematic_summary
        .replace(
          /(?:^|\n)\s*\*?\(Note:\s*Several retrieved judgments cite legacy[^)]*\)\*?\s*(?=\n|$)/gim,
          "\n"
        )
        .replace(/\n{3,}/g, "\n\n")
        .trim()
    : "";

  const parsed = cleanedSummary ? formatSummary(cleanedSummary) : null;

  const normText = (s: string): string =>
    s
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, " ")
      .replace(/\s+/g, " ")
      .trim();

  const matchBracketCitation = (rawBracket: string): { caseKey: string; title: string } | null => {
    const inner = rawBracket.slice(1, -1).trim();
    const lastComma = inner.lastIndexOf(",");
    if (lastComma <= 0) return null;
    const datePart = inner.slice(lastComma + 1).trim();
    const beforeDate = inner.slice(0, lastComma);
    const secondLastComma = beforeDate.lastIndexOf(",");
    if (secondLastComma <= 0) return null;

    const courtPart = beforeDate.slice(secondLastComma + 1).trim();
    const titlePart = beforeDate.slice(0, secondLastComma).trim();
    const normTitle = normText(titlePart);
    const normCourt = normText(courtPart);
    if (!normTitle) return null;

    const strictMatches = data.retrieved_cases.filter((c) => {
      const cTitle = normText(c.case_title || "");
      const cCourt = normText(c.court || "");
      const cDate = (c.date || "").trim();
      const titleOk = cTitle === normTitle;
      const courtOk = !normCourt || cCourt === normCourt;
      const dateOk = !datePart || cDate === datePart;
      return titleOk && courtOk && dateOk;
    });

    if (strictMatches.length === 1) {
      return { caseKey: getCaseKey(strictMatches[0]), title: strictMatches[0].case_title };
    }
    if (strictMatches.length > 1) return null;

    const titleOnlyMatches = data.retrieved_cases.filter(
      (c) => normText(c.case_title || "") === normTitle
    );
    if (titleOnlyMatches.length === 1) {
      return {
        caseKey: getCaseKey(titleOnlyMatches[0]),
        title: titleOnlyMatches[0].case_title,
      };
    }
    return null;
  };

  const handleCitationClick = (caseKey: string) => {
    selectCaseCitation(caseKey);
    if (onCitationSelect) {
      onCitationSelect(caseKey);
      return;
    }
    window.requestAnimationFrame(() => {
      const targetEl = document.getElementById(
        `case-${caseKey.replace(/[^a-zA-Z0-9_-]/g, "-")}`
      );
      if (!targetEl) return;
      const rect = targetEl.getBoundingClientRect();
      const inView = rect.top >= 80 && rect.bottom <= window.innerHeight - 24;
      if (!inView) {
        const prefersReducedMotion = window.matchMedia(
          "(prefers-reduced-motion: reduce)"
        ).matches;
        targetEl.scrollIntoView({
          behavior: prefersReducedMotion ? "auto" : "smooth",
          block: "center",
        });
      }
    });
  };

  const bulletMatchesHighlighted = (bullet: string): boolean => {
    if (!highlightedCaseKey) return false;
    const parts = bullet.split(/(\[[^\[\]]+?,\s*[^\[\]]+?,\s*[^\[\]]+?\])/g);
    return parts.some((part) => {
      if (!part.startsWith("[") || !part.endsWith("]")) return false;
      const matched = matchBracketCitation(part);
      return matched?.caseKey === highlightedCaseKey;
    });
  };

  const renderBulletWithCitations = (bullet: string): React.ReactNode => {
    const parts = bullet.split(/(\[[^\[\]]+?,\s*[^\[\]]+?,\s*[^\[\]]+?\])/g);
    if (parts.length === 1) return bullet;
    const seenKeys = new Set<string>();
    return parts.map((part, i) => {
      if (part.startsWith("[") && part.endsWith("]")) {
        const matched = matchBracketCitation(part);
        if (matched && !seenKeys.has(matched.caseKey)) {
          seenKeys.add(matched.caseKey);
          const isActive = highlightedCaseKey === matched.caseKey;
          return (
            <button
              key={`cite-${i}-${matched.caseKey}`}
              type="button"
              onClick={() => handleCitationClick(matched.caseKey)}
              aria-label={`Jump to case ${matched.title}`}
              aria-pressed={isActive}
              className={
                isNavy
                  ? `mx-0.5 inline rounded border px-1.5 py-0.5 text-[13.5px] font-medium underline underline-offset-2 transition-all duration-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24] ${
                      isActive
                        ? "border-[#F59E0B]/80 bg-[#F59E0B]/20 text-[#FDE68A] decoration-[#FBBF24] ring-1 ring-[#FBBF24]"
                        : "border-[#F59E0B]/35 bg-[#334155]/75 text-[#FBBF24] decoration-[#F59E0B]/60 hover:border-[#F59E0B]/70 hover:bg-[#334155] hover:text-[#F8FAFC]"
                    }`
                  : `inline rounded px-1 py-0.5 font-medium underline underline-offset-2 transition-all duration-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309] ${
                      isActive
                        ? "border border-[#B45309]/45 bg-[#FEF3C7] text-[#0F172A] decoration-[#B45309] ring-1 ring-[#B45309]/70"
                        : "text-[#B45309] decoration-[#B45309]/55 hover:bg-[#FEF3E2] hover:text-[#0F172A]"
                    }`
              }
            >
              {part}
            </button>
          );
        }
      }
      return <React.Fragment key={`txt-${i}`}>{part}</React.Fragment>;
    });
  };

  const snapshot = useMemo(() => {
    const dedupMap = new Map<string, RetrievedCase>();
    for (const c of data.retrieved_cases || []) {
      const k = getCaseKey(c);
      if (!dedupMap.has(k)) dedupMap.set(k, c);
    }
    const uniqueCases = Array.from(dedupMap.values());

    let granted = 0;
    let rejected = 0;
    let cancelled = 0;
    let supremeCourt = 0;
    let highCourt = 0;
    let otherCourt = 0;
    let minYear: number | null = null;
    let maxYear: number | null = null;

    const isInvalidText = (val?: string | null) => {
      const t = (val || "").trim().toLowerCase();
      return !t || t === "unknown" || t === "null" || t === "undefined" || t === "n/a";
    };

    for (const c of uniqueCases) {
      const outcome = (c.bail_outcome || "").trim().toLowerCase();
      if (outcome === "granted") granted += 1;
      else if (outcome === "rejected") rejected += 1;
      else if (outcome === "cancelled" || outcome === "canceled") cancelled += 1;

      if (!isInvalidText(c.court)) {
        const court = (c.court || "").trim().toLowerCase();
        if (court.includes("supreme court")) supremeCourt += 1;
        else if (court.includes("high court")) highCourt += 1;
        else otherCourt += 1;
      }

      const rawDate = (c.date || "").trim();
      const yearMatch = rawDate.match(/\b(19\d{2}|20\d{2})\b/);
      if (yearMatch) {
        const y = Number(yearMatch[1]);
        if (Number.isFinite(y)) {
          minYear = minYear === null ? y : Math.min(minYear, y);
          maxYear = maxYear === null ? y : Math.max(maxYear, y);
        }
      }
    }

    const dateSpan =
      minYear === null
        ? null
        : minYear === maxYear
        ? String(minYear)
        : `${minYear}–${maxYear}`;

    const knownOutcomeTotal = granted + rejected + cancelled;
    const knownCourtTotal = supremeCourt + highCourt + otherCourt;

    return {
      total: uniqueCases.length,
      granted,
      rejected,
      cancelled,
      knownOutcomeTotal,
      supremeCourt,
      highCourt,
      otherCourt,
      knownCourtTotal,
      dateSpan,
    };
  }, [data.retrieved_cases]);

  const activeQueryText = (data.query || query || "").trim();

  const handleSaveAnalysis = () => {
    const res = saveAnalysis(query, filters, data);
    setSaveFeedback(res.ok ? "Saved" : res.error || "Could not save");
  };

  return (
    <motion.div
      variants={fadeUpVariant}
      initial="hidden"
      animate="visible"
      className="space-y-4"
    >
      <div
        className={
          isNavy
            ? "space-y-2.5 rounded-2xl border border-[#334155] bg-[#0F172A] px-5 py-3.5 text-[#E2E8F0] shadow-sm"
            : "space-y-2.5 rounded-2xl border border-[#E5E2DA] bg-white px-5 py-3.5"
        }
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div
            className={`flex flex-wrap items-center gap-2 text-xs ${
              isNavy ? "text-[#E2E8F0]" : "text-[#475569]"
            }`}
          >
            <span className={`font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
              {snapshot.total} {snapshot.total === 1 ? "case" : "cases"} retrieved
            </span>
            <span>·</span>
            <span>Based on the cases retrieved from the indexed corpus</span>
          </div>
          <div className="flex items-center gap-2">
            <Badge
              variant="gold"
              className={
                isNavy
                  ? "gap-1 border-[#B45309]/60 bg-[#334155] text-[#FBBF24]"
                  : "gap-1"
              }
            >
              <Sparkles className="h-3 w-3" />
              AI-generated synthesis
            </Badge>
            <Button
              type="button"
              variant="outline"
              onClick={handleSaveAnalysis}
              className={
                isNavy
                  ? "h-9 min-h-[36px] border-[#334155] bg-[#334155] px-3 text-xs text-[#F8FAFC] hover:border-[#F59E0B] hover:bg-[#334155]/80 hover:text-[#FBBF24] focus-visible:ring-[#FBBF24]"
                  : "h-9 min-h-[36px] px-3 text-xs"
              }
            >
              {saveFeedback === "Saved" ? (
                <>
                  <BookmarkCheck className={`h-3.5 w-3.5 ${isNavy ? "text-[#4ADE80]" : "text-[#166534]"}`} />
                  <span>Saved</span>
                </>
              ) : (
                <>
                  <Bookmark className="h-3.5 w-3.5" />
                  <span>{saveFeedback || "Save Analysis"}</span>
                </>
              )}
            </Button>
          </div>
        </div>

        {(activeQueryText || onRefineSearch) && (
          <div
            className={`flex flex-wrap items-center justify-between gap-2 border-t pt-2.5 ${
              isNavy ? "border-[#334155]" : "border-[#E5E2DA]/80"
            }`}
          >
            {activeQueryText ? (
              <p className={`min-w-0 break-words text-xs ${isNavy ? "text-[#E2E8F0]" : "text-[#475569]"}`}>
                <span
                  className={`font-semibold uppercase tracking-wider text-[10px] ${
                    isNavy ? "text-[#FBBF24]" : "text-[#B45309]"
                  }`}
                >
                  Active Query:{" "}
                </span>
                <span className={`font-medium ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
                  &ldquo;{activeQueryText}&rdquo;
                </span>
              </p>
            ) : (
              <span />
            )}
            {onRefineSearch && (
              <button
                type="button"
                onClick={onRefineSearch}
                className={
                  isNavy
                    ? "inline-flex min-h-[32px] shrink-0 items-center rounded-lg border border-[#B45309]/60 bg-[#334155] px-2.5 py-1 text-[11px] font-semibold text-[#F8FAFC] transition-colors hover:border-[#F59E0B] hover:text-[#FBBF24] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                    : "inline-flex min-h-[30px] shrink-0 items-center rounded-lg border border-[#0F233A]/20 bg-[#FAF8F3] px-2.5 py-1 text-[11px] font-semibold text-[#0F233A] transition-colors hover:border-[#B45309] hover:text-[#B45309] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309]"
                }
              >
                Refine Search
              </button>
            )}
          </div>
        )}

        {snapshot.total > 0 &&
          (snapshot.knownOutcomeTotal > 0 ||
            snapshot.knownCourtTotal > 0 ||
            snapshot.dateSpan !== null) && (
            <div
              className={`flex flex-wrap items-center gap-x-4 gap-y-2 border-t pt-2 text-[11px] ${
                isNavy
                  ? "border-[#334155]/80 text-[#E2E8F0]"
                  : "border-[#E5E2DA]/70 text-[#475569]"
              }`}
            >
              {snapshot.knownOutcomeTotal > 0 && (
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
                    Outcomes:
                  </span>
                  {snapshot.granted > 0 && (
                    <span className={`font-medium ${isNavy ? "text-[#4ADE80]" : "text-[#166534]"}`}>
                      Granted {snapshot.granted}
                    </span>
                  )}
                  {snapshot.granted > 0 && snapshot.rejected > 0 && <span>·</span>}
                  {snapshot.rejected > 0 && (
                    <span className={`font-medium ${isNavy ? "text-[#FCA5A5]" : "text-[#991B1B]"}`}>
                      Rejected {snapshot.rejected}
                    </span>
                  )}
                  {snapshot.cancelled > 0 && (
                    <>
                      {(snapshot.granted > 0 || snapshot.rejected > 0) && <span>·</span>}
                      <span className={`font-medium ${isNavy ? "text-[#FBBF24]" : "text-[#92400E]"}`}>
                        Cancelled {snapshot.cancelled}
                      </span>
                    </>
                  )}
                  <div
                    aria-hidden="true"
                    className={`flex h-1.5 w-20 overflow-hidden rounded-full ${
                      isNavy ? "bg-[#334155]" : "bg-[#E5E2DA]"
                    }`}
                  >
                    {snapshot.granted > 0 && (
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{
                          width: `${(snapshot.granted / snapshot.knownOutcomeTotal) * 100}%`,
                        }}
                        transition={{ duration: 0.55, ease: EASE_JUDICIAL }}
                        className="h-full bg-[#166534]"
                      />
                    )}
                    {snapshot.rejected > 0 && (
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{
                          width: `${(snapshot.rejected / snapshot.knownOutcomeTotal) * 100}%`,
                        }}
                        transition={{ duration: 0.55, delay: 0.08, ease: EASE_JUDICIAL }}
                        className="h-full bg-[#991B1B]"
                      />
                    )}
                    {snapshot.cancelled > 0 && (
                      <motion.div
                        initial={{ width: 0 }}
                        animate={{
                          width: `${(snapshot.cancelled / snapshot.knownOutcomeTotal) * 100}%`,
                        }}
                        transition={{ duration: 0.55, delay: 0.16, ease: EASE_JUDICIAL }}
                        className="h-full bg-[#F59E0B]"
                      />
                    )}
                  </div>
                </div>
              )}

              {snapshot.knownOutcomeTotal > 0 && snapshot.knownCourtTotal > 0 && (
                <span
                  aria-hidden="true"
                  className={`hidden h-3 w-px sm:inline-block ${
                    isNavy ? "bg-[#334155]" : "bg-[#E5E2DA]"
                  }`}
                />
              )}

              {snapshot.knownCourtTotal > 0 && (
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className={`font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
                    Courts:
                  </span>
                  {snapshot.supremeCourt > 0 && (
                    <span>Supreme Court {snapshot.supremeCourt}</span>
                  )}
                  {snapshot.supremeCourt > 0 && snapshot.highCourt > 0 && <span>·</span>}
                  {snapshot.highCourt > 0 && (
                    <span>High Court {snapshot.highCourt}</span>
                  )}
                  {snapshot.otherCourt > 0 && (
                    <>
                      {(snapshot.supremeCourt > 0 || snapshot.highCourt > 0) && <span>·</span>}
                      <span>Other {snapshot.otherCourt}</span>
                    </>
                  )}
                </div>
              )}

              {(snapshot.knownOutcomeTotal > 0 || snapshot.knownCourtTotal > 0) &&
                snapshot.dateSpan !== null && (
                  <span
                    aria-hidden="true"
                    className={`hidden h-3 w-px sm:inline-block ${
                      isNavy ? "bg-[#334155]" : "bg-[#E5E2DA]"
                    }`}
                  />
                )}

              {snapshot.dateSpan !== null && (
                <div className="flex items-center gap-1.5">
                  <span className={`font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
                    Date Span:
                  </span>
                  <span className={`font-mono-code ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
                    {snapshot.dateSpan}
                  </span>
                </div>
              )}
            </div>
          )}
      </div>

      {data.statutory_notice && (() => {
        const { summaryText, mappings } = parseStatutoryNotice(data.statutory_notice);
        return (
          <div
            className={
              isNavy
                ? "overflow-hidden rounded-2xl border border-[#B45309]/50 bg-[#334155]/75 text-[#F8FAFC] shadow-md"
                : "overflow-hidden rounded-2xl border border-[#C59B43]/40 bg-[#141D2F]/95 text-[#F8F4EC] shadow-md"
            }
          >
            <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
              <div className="flex min-w-0 items-center gap-2.5">
                <BookOpen className={`h-4 w-4 shrink-0 ${isNavy ? "text-[#FBBF24]" : "text-[#E7C68E]"}`} />
                <p className={`text-xs font-medium leading-snug ${isNavy ? "text-[#F8FAFC]" : "text-[#F8F4EC]"}`}>
                  Statutory Transition Notice · Legacy IPC/CrPC provisions mapped to BNS/BNSS (effective 1 July 2024)
                </p>
              </div>
              <button
                type="button"
                onClick={() => setMappingExpanded((prev) => !prev)}
                aria-expanded={mappingExpanded}
                className={
                  isNavy
                    ? "inline-flex min-h-[34px] shrink-0 items-center gap-1.5 rounded-xl border border-[#B45309]/60 bg-[#0F172A] px-3 py-1 text-xs font-semibold text-[#FBBF24] transition-colors hover:border-[#F59E0B] hover:bg-[#0F172A]/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                    : "inline-flex min-h-[34px] shrink-0 items-center gap-1.5 rounded-xl border border-[#C59B43]/45 bg-[#0B111E] px-3 py-1 text-xs font-semibold text-[#E7C68E] transition-colors hover:border-[#E7C68E] hover:bg-[#1B2740] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E]"
                }
              >
                <span>{mappingExpanded ? "Hide Mapping" : "View Mapping"}</span>
                {mappingExpanded ? (
                  <ChevronUp className="h-3.5 w-3.5" />
                ) : (
                  <ChevronDown className="h-3.5 w-3.5" />
                )}
              </button>
            </div>

            <AnimatePresence initial={false}>
              {mappingExpanded && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.22, ease: EASE_JUDICIAL }}
                  className={
                    isNavy
                      ? "overflow-hidden border-t border-[#B45309]/35 bg-[#0F172A]/85"
                      : "overflow-hidden border-t border-[#C59B43]/25 bg-[#0B111E]/75"
                  }
                >
                  <div className="space-y-3 px-4 py-3.5">
                    {summaryText && (
                      <p className={`text-xs leading-relaxed ${isNavy ? "text-[#E2E8F0]" : "text-[#D6CEC0]"}`}>
                        {summaryText}
                      </p>
                    )}
                    {mappings.length > 0 && (
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                        {mappings.map((entry) => (
                          <div
                            key={entry}
                            className={
                              isNavy
                                ? "font-mono-code rounded-lg border border-[#B45309]/40 bg-[#334155]/80 px-3 py-1.5 text-[11px] text-[#FBBF24]"
                                : "font-mono-code rounded-lg border border-[#C59B43]/30 bg-[#141D2F]/90 px-3 py-1.5 text-[11px] text-[#E7C68E]"
                            }
                          >
                            {entry}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        );
      })()}

      <Card className={isNavy ? "border-[#334155] bg-[#0F172A] text-[#F8FAFC] shadow-sm" : ""}>
        <CardHeader className={isNavy ? "border-b border-[#334155]" : "border-b border-[#E5E2DA]"}>
          <h2 className={`font-serif-display text-xl font-semibold ${isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"}`}>
            Thematic Reasoning Summary
          </h2>
          <p className={`text-xs ${isNavy ? "text-[#E2E8F0]" : "text-[#475569]"}`}>
            Grounded strictly in the retrieved judgments below — verify each point against original case excerpts.
          </p>
        </CardHeader>
        <CardContent className={isNavy ? "px-6 py-5 sm:px-7 sm:py-6" : "pt-5"}>
          {data.status === "ok" && parsed ? (
            <div
              className={`max-w-[68ch] ${
                isNavy
                  ? "space-y-6 text-[15px] leading-[1.72] text-[#E2E8F0]"
                  : "space-y-5 text-sm leading-relaxed text-[#0F172A]"
              }`}
            >
              {parsed.intro && (
                <p
                  className={
                    isNavy
                      ? "border-l-2 border-[#B45309]/80 pl-3.5 font-medium leading-[1.68] text-[#F8FAFC]"
                      : "font-medium text-[#0F172A]"
                  }
                >
                  {parsed.intro}
                </p>
              )}
              {parsed.themes.map((theme, themeIdx) => (
                <motion.div
                  key={theme.heading}
                  initial={{ opacity: 0, y: 28 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.48, delay: Math.min(themeIdx * 0.1, 0.4), ease: EASE_JUDICIAL }}
                  className={
                    isNavy
                      ? `space-y-3 ${themeIdx > 0 ? "border-t border-[#334155]/75 pt-5" : ""}`
                      : "space-y-2"
                  }
                >
                  <div className="flex flex-wrap items-baseline gap-2">
                    {!/^theme\s+\d+/i.test(theme.heading) && (
                      <span
                        className={`font-mono-code rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${
                          isNavy
                            ? "border border-[#B45309]/50 bg-[#334155] text-[#FBBF24]"
                            : "border border-[#E5E2DA] bg-[#FAF9F6] text-[#B45309]"
                        }`}
                      >
                        Theme {themeIdx + 1}
                      </span>
                    )}
                    <h3
                      className={`font-serif-display text-base font-semibold tracking-tight ${
                        isNavy ? "text-[17px] text-[#F8FAFC]" : "text-[#0F172A]"
                      }`}
                    >
                      {theme.heading}
                    </h3>
                  </div>
                  <ul
                    className={`list-disc pl-5 ${
                      isNavy ? "space-y-3 text-[#E2E8F0]" : "space-y-2 text-[#475569]"
                    }`}
                  >
                    {theme.bullets.map((bullet, idx) => {
                      const isBulletHighlighted = bulletMatchesHighlighted(bullet);
                      return (
                        <li
                          key={idx}
                          className={`rounded-r transition-colors duration-300 ${
                            isBulletHighlighted
                              ? isNavy
                                ? "border-l-2 border-[#F59E0B] bg-[#F59E0B]/10 py-1 pl-3 pr-2"
                                : "border-l-2 border-[#B45309] bg-[#FEF3C7]/45 py-1 pl-3 pr-2"
                              : ""
                          }`}
                        >
                          <span className={isNavy ? "text-[#E2E8F0]" : "text-[#0F172A]"}>
                            {renderBulletWithCitations(bullet)}
                          </span>
                        </li>
                      );
                    })}
                  </ul>
                </motion.div>
              ))}
            </div>
          ) : (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35, ease: EASE_JUDICIAL }}
            >
              <Alert
                variant="info"
                className={
                  isNavy
                    ? "border-[#B45309]/45 bg-[#1E293B]/90 text-[#E2E8F0]"
                    : undefined
                }
              >
                {data.fallback_reason ||
                  "AI synthesis is temporarily unavailable. Displaying the retrieved Case Reference Cards below."}
              </Alert>
            </motion.div>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
