"use client";

import { motion, useReducedMotion } from "framer-motion";
import { CheckCircle2, Info, ShieldAlert } from "lucide-react";
import React from "react";
import { MACRO_SPRING } from "@/components/motion/primitives";
import type { AnalyzeResponse } from "@/types/bail";

export function CoverageStateBanner({
  data,
  surface = "light",
}: {
  data: AnalyzeResponse;
  surface?: "light" | "navy";
}) {
  const prefersReduced = useReducedMotion();
  const isNavy = surface === "navy";
  const noticeText = `${data.statutory_notice ?? ""} ${data.no_match_message ?? ""}`.toLowerCase();
  const isStatutoryFailClosed =
    noticeText.includes("statutory limitation:") ||
    noticeText.includes("authoritative statutory material") ||
    noticeText.includes("pending legal verification");

  const isRetrievalUnavailable = (data.status as string) === "error" || data.status === "fallback";

  const isJudicialInsufficient =
    !isStatutoryFailClosed &&
    !isRetrievalUnavailable &&
    (data.status === "abstained" ||
      data.status === "no_match" ||
      data.agent_trace?.coverage_status === "insufficient");

  const hasVerifiedEvidence =
    data.status === "ok" && (data.retrieved_cases?.length ?? 0) > 0;

  const judicialCount = (data.retrieved_cases || []).filter(
    (c) => !c.document_type || c.document_type === "judicial_decision"
  ).length;
  const statutoryVerifiedCount = (data.retrieved_cases || []).filter(
    (c) =>
      (c.document_type === "bsa_statutory_text" ||
        c.document_type === "historical_iea_statutory_text") &&
      c.verification_status === "human_verified"
  ).length;

  const isMixedPartial = hasVerifiedEvidence && isStatutoryFailClosed;

  return (
    <motion.div
      key={`${data.status}-${isMixedPartial}-${isStatutoryFailClosed}`}
      initial={prefersReduced ? false : { opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={MACRO_SPRING}
      className="space-y-2.5 transition-colors duration-300"
      aria-live="polite"
    >
      {hasVerifiedEvidence && (
        <motion.section
          initial={prefersReduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
          aria-label="Verified evidence available"
          className={
            isNavy
              ? "flex items-start gap-3 rounded-xl border border-[#166534]/50 bg-[#052E16]/40 px-4 py-3 text-xs text-[#DCFCE7]"
              : "flex items-start gap-3 rounded-xl border border-[#166534]/30 bg-[#ECFDF3] px-4 py-3 text-xs text-[#14532D]"
          }
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              Verified evidence available ({isMixedPartial ? "MIXED_RESPONSE_PARTIAL" : "JUDICIAL_RESULTS_AVAILABLE"})
            </p>
            <p className="mt-0.5 opacity-90">
              Showing {judicialCount} indexed judicial{" "}
              {judicialCount === 1 ? "order" : "orders"}
              {statutoryVerifiedCount > 0
                ? ` and ${statutoryVerifiedCount} human-verified statutory passage(s)`
                : ""}{" "}
              permitted by active verification gates.
            </p>
          </div>
        </motion.section>
      )}

      {isRetrievalUnavailable && (
        <motion.section
          initial={prefersReduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.05, ease: [0.22, 1, 0.36, 1] }}
          aria-label="Retrieval service unavailable"
          className={
            isNavy
              ? "flex items-start gap-3 rounded-xl border border-[#475569] bg-[#1E293B]/90 px-4 py-3 text-xs text-[#E2E8F0]"
              : "flex items-start gap-3 rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-4 py-3 text-xs text-[#334155]"
          }
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#64748B]" aria-hidden="true" />
          <div>
            <p className="font-semibold">Retrieval unavailable (RETRIEVAL_UNAVAILABLE)</p>
            <p className="mt-0.5 opacity-90">
              {data.no_match_message || "Retrieval or synthesis service is temporarily unavailable."}
            </p>
          </div>
        </motion.section>
      )}

      {isJudicialInsufficient && (
        <motion.section
          initial={prefersReduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.05, ease: [0.22, 1, 0.36, 1] }}
          aria-label="Judicial coverage insufficient"
          className={
            isNavy
              ? "flex items-start gap-3 rounded-xl border border-[#475569] bg-[#1E293B]/90 px-4 py-3 text-xs text-[#E2E8F0]"
              : "flex items-start gap-3 rounded-xl border border-[#CBD5E1] bg-[#F8FAFC] px-4 py-3 text-xs text-[#334155]"
          }
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#64748B]" aria-hidden="true" />
          <div>
            <p className="font-semibold">Judicial coverage insufficient (INSUFFICIENT_EVIDENCE)</p>
            <p className="mt-0.5 opacity-90">
              Retrieved bail orders did not meet the minimum evidence threshold to support grounded judicial synthesis. This reflects judicial corpus coverage only, not a statutory verification failure.
            </p>
          </div>
        </motion.section>
      )}

      {isStatutoryFailClosed && (
        <motion.section
          initial={prefersReduced ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, delay: 0.08, ease: [0.22, 1, 0.36, 1] }}
          aria-label="BSA statutory fail-closed"
          className={
            isNavy
              ? "flex items-start gap-3 rounded-xl border border-[#B45309]/50 bg-[#334155]/85 px-4 py-3 text-xs text-[#FEF3C7]"
              : "flex items-start gap-3 rounded-xl border border-[#F59E0B]/40 bg-[#FFFBEB] px-4 py-3 text-xs text-[#78350F]"
          }
        >
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div>
            <p className="font-semibold">
              BSA statutory fail-closed (STATUTORY_EVIDENCE_BLOCKED / STATUTORY_VERIFICATION_PENDING)
            </p>
            <p className="mt-0.5 opacity-90">
              Authoritative BSA/IEA statutory text is unavailable because required qualified legal verification and reviewer sign-off are pending. Unverified statutory content is never surfaced as authoritative law.
            </p>
          </div>
        </motion.section>
      )}
    </motion.div>
  );
}
