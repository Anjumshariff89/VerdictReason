"use client";

import { AnimatePresence, motion } from "framer-motion";
import { Bookmark, BookmarkCheck, Check, ChevronDown, ChevronUp, Copy, ExternalLink, FilePlus2, GitCompare } from "lucide-react";
import Link from "next/link";
import React, { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { OutcomeBadge } from "@/components/ui/outcome-badge";
import { SectionChip } from "@/components/ui/section-chip";
import { useResearch } from "@/context/ResearchContext";
import { getCaseKey } from "@/lib/caseKey";
import { EASE_JUDICIAL, floatingCardVariant } from "@/lib/motion";
import type { RetrievedCase } from "@/types/bail";

export function toCaseDomId(caseKey: string): string {
  return `case-${caseKey.replace(/[^a-zA-Z0-9_-]/g, "-")}`;
}

export function CaseReferenceCard({
  item,
  index,
  isHighlighted = false,
  expandNonce,
  surface = "light",
}: {
  item: RetrievedCase;
  index: number;
  isHighlighted?: boolean;
  expandNonce?: number;
  surface?: "light" | "navy";
}) {
  const isNavy = surface === "navy";
  const {
    savedCases,
    comparisonKeys,
    reportCaseKeys,
    saveCase,
    removeSavedCase,
    toggleCompareCase,
    toggleReportCase,
    highlightedCaseKey,
    expandRequest,
    selectCaseCitation,
  } = useResearch();

  const [open, setOpen] = useState(index === 0);
  const [provenanceOpen, setProvenanceOpen] = useState(false);
  const [mappingsExpanded, setMappingsExpanded] = useState(false);
  const [copied, setCopied] = useState(false);
  const [compareNotice, setCompareNotice] = useState<string | null>(null);

  const key = getCaseKey(item);
  const domId = toCaseDomId(key);
  const isHighlightedActive = isHighlighted || highlightedCaseKey === key;

  useEffect(() => {
    if (
      (expandNonce !== undefined && expandNonce > 0) ||
      (expandRequest?.key === key && expandRequest.nonce > 0)
    ) {
      setOpen(true);
    }
  }, [expandNonce, expandRequest, key]);
  const isSaved = savedCases.some((c) => c.caseKey === key);
  const isCompared = comparisonKeys.includes(key);
  const isInReport = reportCaseKeys.includes(key);

  const handleCopyCitation = async () => {
    const citation = `${item.case_title || "Unknown"}, ${item.court || "Unknown"} (${item.date || "Unknown"}) — ${item.bail_outcome || "Unknown"}`;
    try {
      await navigator.clipboard.writeText(citation);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  };

  const handleToggleCompare = () => {
    const res = toggleCompareCase(item);
    if (!res.ok && res.reason) {
      setCompareNotice(res.reason);
      setTimeout(() => setCompareNotice(null), 2500);
    }
  };

  const cleanMeta = (raw?: string | null): string | null => {
    const val = (raw ?? "").trim();
    const lower = val.toLowerCase();
    if (
      !val ||
      lower === "unknown" ||
      lower === "unknown special laws" ||
      lower === "null" ||
      lower === "undefined" ||
      lower === "n/a" ||
      lower === "none"
    ) {
      return null;
    }
    return val;
  };

  const metadataParts = [
    cleanMeta(item.court),
    cleanMeta(item.date),
    cleanMeta(item.region),
  ].filter((v): v is string => Boolean(v));

  const crimeType = cleanMeta(item.crime_type);
  const bailType = cleanMeta(item.bail_type);
  const specialLaws = cleanMeta(item.special_laws);

  const statutoryEntries = (() => {
    const splitItems = (raw?: string | null) =>
      (raw ?? "")
        .split(",")
        .map((s) => s.trim())
        .filter((s) => cleanMeta(s) !== null);

    const ipcList = splitItems(item.ipc_sections);
    const bnsList = splitItems(item.bns_mapped_sections);

    if (ipcList.length === 0 && bnsList.length === 0) {
      return [];
    }
    if (ipcList.length > 0 && ipcList.length === bnsList.length) {
      return ipcList.map((sec, idx) => `IPC ${sec} → ${bnsList[idx]}`);
    }
    return [...ipcList.map((sec) => `IPC ${sec}`), ...bnsList];
  })();

  const remainingMappingsCount = Math.max(0, statutoryEntries.length - 3);
  const visibleMappings = mappingsExpanded
    ? statutoryEntries
    : statutoryEntries.slice(0, 3);

  return (
    <motion.div
      id={domId}
      custom={index}
      variants={floatingCardVariant}
      initial="hidden"
      animate="visible"
      whileHover={{ y: -6, transition: { type: "spring", stiffness: 300, damping: 24 } }}
      className="scroll-mt-24"
    >
    <Card
      className={`overflow-hidden transition-all duration-300 ease-out ${
        isNavy
          ? isHighlightedActive
            ? "border-[#D4AF37] border-l-4 border-l-[#D4AF37] bg-[#0F172A] text-[#F8FAFC] ring-2 ring-[#D4AF37]/70 shadow-[0_0_24px_rgba(212,175,55,0.28)]"
            : "border-[#334155] bg-[#0F172A] text-[#F8FAFC] shadow-sm hover:border-[#D4AF37]/75 hover:shadow-[0_12px_28px_rgba(212,175,55,0.16)]"
          : isHighlightedActive
          ? "border-[#B4833E] border-l-4 border-l-[#B4833E] bg-[#FEF3C7]/35 ring-2 ring-[#B4833E]/70 shadow-[0_0_20px_rgba(180,131,62,0.22)]"
          : "hover:border-[#B4833E]/75 hover:shadow-[0_10px_24px_rgba(180,131,62,0.14)]"
      }`}
    >
      <div className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 space-y-1">
            <h3
              className={`font-serif-display text-base font-semibold md:text-lg ${
                isNavy ? "text-[#F8FAFC]" : "text-[#0F172A]"
              }`}
            >
              <button
                type="button"
                onClick={() => selectCaseCitation(key, { expand: false })}
                aria-label={`Highlight references for ${cleanMeta(item.case_title) || "Untitled Judgment"}`}
                className={`text-left transition-colors focus-visible:outline-none focus-visible:ring-2 rounded ${
                  isNavy
                    ? "hover:text-[#FBBF24] focus-visible:ring-[#FBBF24]"
                    : "hover:text-[#B45309] focus-visible:ring-[#B45309]"
                }`}
              >
                {index + 1}. {cleanMeta(item.case_title) || "Untitled Judgment"}
              </button>
            </h3>
            {metadataParts.length > 0 && (
              <p
                className={
                  isNavy
                    ? "text-[12.5px] leading-snug tracking-[0.01em] text-[#E2E8F0]/90"
                    : "text-xs text-[#475569]"
                }
              >
                {metadataParts.join(" • ")}
              </p>
            )}
            <div className="flex flex-wrap items-center gap-2 pt-0.5">
              <Badge
                className={
                  item.document_type === "bsa_statutory_text"
                    ? "border-[#B45309]/50 bg-[#FEF3C7] text-[#78350F]"
                    : isNavy
                    ? "border-[#475569] bg-[#1E293B] text-[#CBD5E1]"
                    : "border-[#CBD5E1] bg-[#F8FAFC] text-[#334155]"
                }
              >
                {item.document_type === "bsa_statutory_text"
                  ? "BSA Statutory Citation"
                  : item.document_type === "historical_iea_statutory_text"
                  ? "Historical IEA Citation"
                  : "Judicial Case-Law"}
              </Badge>
              <button
                type="button"
                onClick={() => setProvenanceOpen((prev) => !prev)}
                aria-expanded={provenanceOpen}
                aria-label={`Inspect provenance for chunk ${item.chunk_id || item.case_id || "record"}`}
                className={`inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-[11px] transition-colors focus-visible:outline-none focus-visible:ring-2 ${
                  isNavy
                    ? "border-[#475569] bg-[#1E293B] text-[#FBBF24] hover:border-[#FBBF24] focus-visible:ring-[#FBBF24]"
                    : "border-[#CBD5E1] bg-[#F8FAFC] text-[#0F172A] hover:border-[#B45309] focus-visible:ring-[#B45309]"
                }`}
              >
                chunk: {item.chunk_id || item.case_id || "unassigned"}
              </button>
            </div>
            <AnimatePresence initial={false}>
              {provenanceOpen && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.22, ease: EASE_JUDICIAL }}
                  className="overflow-hidden"
                >
                  <div
                    role="region"
                    aria-label="Chunk provenance details"
                    className={`mt-2 rounded-lg border p-3 text-xs space-y-1 ${
                      isNavy
                        ? "border-[#475569] bg-[#1E293B]/90 text-[#E2E8F0]"
                        : "border-[#E2E8F0] bg-[#F8FAFC] text-[#334155]"
                    }`}
                  >
                    <p><span className="font-semibold">Chunk ID:</span> {item.chunk_id || "Not available in response"}</p>
                    <p><span className="font-semibold">Case / Entry ID:</span> {item.case_id || "Not available in response"}</p>
                    <p><span className="font-semibold">Source Document:</span> {item.source_authority || cleanMeta(item.case_title) || "Not available in response"}</p>
                    <p>
                      <span className="font-semibold">Page Anchor:</span>{" "}
                      {item.page_start != null
                        ? item.page_end != null && item.page_end !== item.page_start
                          ? `Pages ${item.page_start}–${item.page_end}`
                          : `Page ${item.page_start}`
                        : "Not available in response"}
                    </p>
                    <p className="break-all">
                      <span className="font-semibold">Source Hash:</span>{" "}
                      {item.source_doc_hash || item.source_hash || "Not available in response"}
                    </p>
                    <p>
                      <span className="font-semibold">Verification Status:</span>{" "}
                      {item.verification_status ||
                        (item.document_type === "bsa_statutory_text"
                          ? "pending_review"
                          : "Judicial Order (Indexed)")}
                    </p>
                  </div>
                </motion.div>
              )}
            </AnimatePresence>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {isNavy && isHighlightedActive && (
              <Badge className="border-[#F59E0B]/70 bg-[#F59E0B]/20 text-[#FDE68A]">
                Selected
              </Badge>
            )}
            {cleanMeta(item.bail_outcome) && (
              <OutcomeBadge outcome={item.bail_outcome} />
            )}
            {crimeType && (
              <Badge
                variant="gold"
                className={
                  isNavy
                    ? "border-[#B45309]/60 bg-[#334155] text-[#FBBF24]"
                    : undefined
                }
              >
                {crimeType}
              </Badge>
            )}
            {bailType && (
              <Badge
                className={
                  isNavy
                    ? "border-[#334155] bg-[#334155] text-[#E2E8F0]"
                    : undefined
                }
              >
                {bailType} Bail
              </Badge>
            )}
          </div>
        </div>

        {(visibleMappings.length > 0 || specialLaws) && (
          <div
            className={`mt-3 flex flex-wrap items-center gap-1.5 ${
              isNavy ? "border-t border-[#334155]/60 pt-3" : ""
            }`}
          >
            {visibleMappings.map((entry, idx) => (
              <SectionChip
                key={`${key}-map-${idx}`}
                label={entry}
                className={
                  isNavy
                    ? "border-[#334155] bg-[#334155] text-[#E2E8F0]"
                    : undefined
                }
              />
            ))}
            {remainingMappingsCount > 0 && (
              <button
                type="button"
                onClick={() => setMappingsExpanded((prev) => !prev)}
                aria-expanded={mappingsExpanded}
                className={
                  isNavy
                    ? "font-mono-code inline-flex items-center rounded-md border border-[#B45309]/60 bg-[#334155] px-2 py-0.5 text-[11px] font-medium text-[#FBBF24] transition-colors hover:border-[#F59E0B] hover:bg-[#334155]/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                    : "font-mono-code inline-flex items-center rounded-md border border-[#B45309]/40 bg-[#FEF3E2] px-2 py-0.5 text-[11px] font-medium text-[#B45309] transition-colors hover:border-[#B45309] hover:bg-[#FDE68A]/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309]"
                }
              >
                {mappingsExpanded ? "Show less" : `+${remainingMappingsCount} more`}
              </button>
            )}
            {specialLaws && (
              <SectionChip
                label={`Special Laws: ${specialLaws}`}
                className={
                  isNavy
                    ? "border-[#334155] bg-[#334155] text-[#E2E8F0]"
                    : undefined
                }
              />
            )}
          </div>
        )}

        <div
          className={`mt-4 flex flex-wrap items-center justify-between gap-2 border-t pt-3 ${
            isNavy ? "border-[#334155]" : "border-[#E5E2DA]"
          }`}
        >
          <button
            type="button"
            onClick={() => setOpen((prev) => !prev)}
            aria-expanded={open}
            className={
              isNavy
                ? "inline-flex min-h-[36px] items-center gap-1.5 rounded-lg px-2.5 text-xs font-semibold text-[#F8FAFC] transition-colors hover:bg-[#334155] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                : "inline-flex min-h-[36px] items-center gap-1.5 rounded-lg px-2.5 text-xs font-semibold text-[#0F172A] hover:bg-[#FAF9F6] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309]"
            }
          >
            {open ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            <span>{open ? "Hide Excerpt" : "Show Excerpt"}</span>
          </button>

          <div className="flex flex-wrap items-center gap-1.5">
            <button
              type="button"
              onClick={handleCopyCitation}
              aria-label={copied ? "Citation copied" : "Copy citation"}
              title={copied ? "Copied" : "Copy Citation"}
              className={`inline-flex h-9 w-9 items-center justify-center rounded-lg border transition-colors focus-visible:outline-none focus-visible:ring-2 ${
                isNavy ? "focus-visible:ring-[#FBBF24]" : "focus-visible:ring-[#B45309]"
              } ${
                copied
                  ? isNavy
                    ? "border-[#4ADE80]/40 bg-[#166534]/30 text-[#4ADE80]"
                    : "border-[#166534]/35 bg-[#ECFDF3] text-[#166534]"
                  : isNavy
                  ? "border-[#334155] bg-[#334155]/70 text-[#E2E8F0] hover:border-[#F59E0B]/60 hover:text-[#F8FAFC]"
                  : "border-[#E5E2DA] bg-white text-[#475569] hover:border-[#B45309]/50 hover:bg-[#FAF9F6] hover:text-[#0F172A]"
              }`}
            >
              {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={handleToggleCompare}
              aria-label={isCompared ? "Remove from comparison" : "Add to comparison"}
              aria-pressed={isCompared}
              title={isCompared ? "In Compare" : "Compare"}
              className={`inline-flex h-9 w-9 items-center justify-center rounded-lg border transition-colors focus-visible:outline-none focus-visible:ring-2 ${
                isNavy ? "focus-visible:ring-[#FBBF24]" : "focus-visible:ring-[#B45309]"
              } ${
                isCompared
                  ? isNavy
                    ? "border-[#F59E0B] bg-[#F59E0B] text-[#0F172A]"
                    : "border-[#0F172A] bg-[#0F172A] text-white"
                  : isNavy
                  ? "border-[#334155] bg-[#334155]/70 text-[#E2E8F0] hover:border-[#F59E0B]/60 hover:text-[#F8FAFC]"
                  : "border-[#E5E2DA] bg-white text-[#475569] hover:border-[#B45309]/50 hover:bg-[#FAF9F6] hover:text-[#0F172A]"
              }`}
            >
              <GitCompare className="h-4 w-4" />
            </button>

            <button
              type="button"
              onClick={() => (isSaved ? removeSavedCase(key) : saveCase(item))}
              aria-label={isSaved ? "Remove from saved cases" : "Save case"}
              aria-pressed={isSaved}
              title={isSaved ? "Saved" : "Save"}
              className={`inline-flex h-9 w-9 items-center justify-center rounded-lg border transition-colors focus-visible:outline-none focus-visible:ring-2 ${
                isNavy ? "focus-visible:ring-[#FBBF24]" : "focus-visible:ring-[#B45309]"
              } ${
                isSaved
                  ? isNavy
                    ? "border-[#4ADE80]/40 bg-[#166534]/30 text-[#4ADE80]"
                    : "border-[#166534]/35 bg-[#ECFDF3] text-[#166534]"
                  : isNavy
                  ? "border-[#334155] bg-[#334155]/70 text-[#E2E8F0] hover:border-[#F59E0B]/60 hover:text-[#F8FAFC]"
                  : "border-[#E5E2DA] bg-white text-[#475569] hover:border-[#B45309]/50 hover:bg-[#FAF9F6] hover:text-[#0F172A]"
              }`}
            >
              {isSaved ? <BookmarkCheck className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={() => toggleReportCase(item)}
              aria-label={isInReport ? "Remove from report" : "Add to report"}
              aria-pressed={isInReport}
              title={isInReport ? "In Report" : "Add to Report"}
              className={`inline-flex h-9 w-9 items-center justify-center rounded-lg border transition-colors focus-visible:outline-none focus-visible:ring-2 ${
                isNavy ? "focus-visible:ring-[#FBBF24]" : "focus-visible:ring-[#B45309]"
              } ${
                isInReport
                  ? isNavy
                    ? "border-[#F59E0B]/60 bg-[#334155] text-[#FBBF24]"
                    : "border-[#B45309]/40 bg-[#FEF3E2] text-[#B45309]"
                  : isNavy
                  ? "border-[#334155] bg-[#334155]/70 text-[#E2E8F0] hover:border-[#F59E0B]/60 hover:text-[#F8FAFC]"
                  : "border-[#E5E2DA] bg-white text-[#475569] hover:border-[#B45309]/50 hover:bg-[#FAF9F6] hover:text-[#0F172A]"
              }`}
            >
              <FilePlus2 className="h-4 w-4" />
            </button>

            <Link
              href={`/case?ref=${encodeURIComponent(key)}`}
              className={
                isNavy
                  ? "inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-[#F59E0B]/60 bg-[#334155] px-3 text-xs font-semibold text-[#F8FAFC] transition-colors hover:border-[#FBBF24] hover:text-[#FBBF24] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24]"
                  : "inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-[#0F233A]/25 bg-[#FAF8F3] px-3 text-xs font-semibold text-[#0F172A] transition-colors hover:border-[#B45309] hover:text-[#B45309] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309]"
              }
            >
              <ExternalLink className="h-3.5 w-3.5" />
              <span>View Details</span>
            </Link>
          </div>
        </div>

        {compareNotice && (
          <p className={`mt-2 text-xs font-medium ${isNavy ? "text-[#FBBF24]" : "text-[#B45309]"}`}>
            {compareNotice}
          </p>
        )}
      </div>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.36, ease: EASE_JUDICIAL }}
            className={`overflow-hidden border-t transition-colors duration-300 ${
              isNavy
                ? isHighlightedActive
                  ? "border-[#F59E0B]/50 border-l-2 border-l-[#F59E0B] bg-[#F59E0B]/10"
                  : "border-[#334155] bg-[#334155]/45"
                : isHighlightedActive
                ? "border-[#B45309]/40 border-l-2 border-l-[#B45309] bg-[#FEF3C7]/45"
                : "border-[#E5E2DA] bg-[#FAF9F6]"
            }`}
          >
            <div className={isNavy ? "px-5 py-4 sm:px-6" : "px-5 py-4"}>
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <p
                  className={`text-[11px] font-semibold uppercase tracking-wider ${
                    isNavy ? "text-[#FBBF24]" : "text-[#475569]"
                  }`}
                >
                  Original Judgment Excerpt
                </p>
                {isNavy && (
                  <span className="font-mono-code rounded border border-[#334155] bg-[#0F172A] px-2 py-0.5 text-[10px] font-medium uppercase tracking-wider text-[#E2E8F0]">
                    Verbatim Court Record
                  </span>
                )}
              </div>
              {isNavy ? (
                <div className="max-w-[65ch] space-y-2.5 text-[13.5px] leading-[1.7] text-[#E2E8F0] selection:bg-[#B4833E]/35 selection:text-[#F8FAFC]">
                  {(item.chunk_text || "Excerpt unavailable")
                    .split(/\n{2,}/)
                    .map((para, pIdx) => (
                      <p key={pIdx} className="whitespace-pre-line">
                        {para}
                      </p>
                    ))}
                </div>
              ) : (
                <p className="whitespace-pre-line text-xs leading-relaxed text-[#102A43] selection:bg-[#B4833E]/25 selection:text-[#102A43]">
                  {item.chunk_text || "Excerpt unavailable"}
                </p>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </Card>
    </motion.div>
  );
}
