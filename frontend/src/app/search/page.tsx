"use client";

import { useMutation } from "@tanstack/react-query";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { ChevronDown, ChevronUp } from "lucide-react";
import { MACRO_SPRING, StaggerContainer, StaggerItem } from "@/components/motion/primitives";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { AgentTracePanel } from "@/components/AgentTracePanel";
import { CaseReferenceCard, toCaseDomId } from "@/components/CaseReferenceCard";
import { CoverageStateBanner } from "@/components/CoverageStateBanner";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { QueryFilterForm } from "@/components/QueryFilterForm";
import { SearchLoadingTracker } from "@/components/SearchLoadingTracker";
import { StarterPrompts } from "@/components/StarterPrompts";
import { ThematicSummary } from "@/components/ThematicSummary";
import { ErrorState } from "@/components/ui/error-state";
import { PageHeader } from "@/components/ui/page-header";
import { useResearch } from "@/context/ResearchContext";
import { analyzeBailReasoning } from "@/lib/api";
import { getCaseKey } from "@/lib/caseKey";
import type { RetrievalFilters } from "@/types/bail";

function toFriendlySearchError(err: unknown): string {
  const msg = err instanceof Error ? err.message.toLowerCase() : "";
  if (msg.includes("abort") || msg.includes("timeout")) {
    return "The search request timed out while warming up the server. Please try again in a few seconds.";
  }
  if (msg.includes("failed to fetch") || msg.includes("network")) {
    return "Could not connect to the VerdictReason search service. Please check your connection and retry.";
  }
  if (msg.includes("429") || msg.includes("rate")) {
    return "The analysis service is currently busy. Please wait a moment and try again.";
  }
  return "We could not complete this legal search right now. Please refine your query or retry in a moment.";
}

function SearchWorkspaceInner() {
  const prefersReduced = useReducedMotion();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { query, filters, response, recordSearchResult } = useResearch();
  const autorunDoneRef = useRef(false);
  const rightPaneRef = useRef<HTMLDivElement | null>(null);
  const [mobileCasesOpen, setMobileCasesOpen] = useState(true);

  const handleCitationSelect = useCallback((caseKey: string) => {
    setMobileCasesOpen(true);
    window.requestAnimationFrame(() => {
      const targetEl = document.getElementById(toCaseDomId(caseKey));
      if (!targetEl) return;

      const pane = rightPaneRef.current;
      const isDesktop = window.matchMedia("(min-width: 1024px)").matches;
      const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      const scrollBehavior: ScrollBehavior = prefersReducedMotion ? "auto" : "smooth";

      if (isDesktop && pane && pane.contains(targetEl) && pane.scrollHeight > pane.clientHeight) {
        const paneRect = pane.getBoundingClientRect();
        const elRect = targetEl.getBoundingClientRect();
        const alreadyVisible =
          elRect.top >= paneRect.top + 8 && elRect.bottom <= paneRect.bottom - 8;
        if (!alreadyVisible) {
          const targetTop = pane.scrollTop + (elRect.top - paneRect.top) - 12;
          pane.scrollTo({ top: Math.max(0, targetTop), behavior: scrollBehavior });
        }
      } else {
        const elRect = targetEl.getBoundingClientRect();
        const alreadyVisible =
          elRect.top >= 80 && elRect.bottom <= window.innerHeight - 24;
        if (!alreadyVisible) {
          targetEl.scrollIntoView({ behavior: scrollBehavior, block: "center" });
        }
      }
    });
  }, []);

  const handleRefineSearch = useCallback(() => {
    const input = document.getElementById("bail-query") as HTMLInputElement | null;
    if (!input) return;
    const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    input.scrollIntoView({
      behavior: prefersReducedMotion ? "auto" : "smooth",
      block: "center",
    });
    window.requestAnimationFrame(() => {
      input.focus({ preventScroll: true });
    });
  }, []);

  const mutation = useMutation({
    mutationFn: ({
      q,
      f,
    }: {
      q: string;
      f: RetrievalFilters;
    }) => analyzeBailReasoning({ query: q, filters: f, k: 6 }),
    onSuccess: (data, variables) => {
      recordSearchResult(variables.q, variables.f, data);
    },
  });

  useEffect(() => {
    const autorun = searchParams.get("autorun");
    if (autorun === "1" && query.trim().length >= 3 && !autorunDoneRef.current) {
      autorunDoneRef.current = true;
      mutation.mutate({ q: query, f: filters });
      router.replace("/search");
    }
  }, [searchParams, query, filters, mutation, router]);

  const activeData = mutation.data || response;

  return (
    <motion.div
      initial={prefersReduced ? false : { opacity: 0, x: -20, y: 32 }}
      animate={{ opacity: 1, x: 0, y: 0 }}
      transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
      className="space-y-6"
    >
      <PageHeader
        title="AI Legal Search"
        subtitle="Hybrid semantic & keyword retrieval grounded in the indexed Indian bail corpus."
      />

      <motion.div
        initial={prefersReduced ? false : { opacity: 0, y: 28 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.12, ease: [0.22, 1, 0.36, 1] }}
      >
        <QueryFilterForm
          externalQuery={query}
          externalFilters={filters}
          isPending={mutation.isPending}
          onSubmitQuery={(q, f) => mutation.mutate({ q, f })}
        />
      </motion.div>

      <AnimatePresence mode="wait">
        {!activeData && !mutation.isPending && !mutation.isError && (
          <motion.div
            key="starter"
            initial={prefersReduced ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={prefersReduced ? undefined : { opacity: 0, y: -6 }}
            transition={MACRO_SPRING}
          >
            <StarterPrompts
              disabled={mutation.isPending}
              onSelect={(prompt) => mutation.mutate({ q: prompt, f: {} })}
            />
          </motion.div>
        )}

        {mutation.isPending && (
          <motion.div
            key="loading"
            initial={prefersReduced ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={prefersReduced ? undefined : { opacity: 0 }}
            transition={MACRO_SPRING}
          >
            <SearchLoadingTracker />
          </motion.div>
        )}

        {mutation.isError && (
          <motion.div
            key="error"
            initial={prefersReduced ? false : { opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={prefersReduced ? undefined : { opacity: 0 }}
            transition={MACRO_SPRING}
          >
            <ErrorState
              title="Unable to complete legal search"
              message={toFriendlySearchError(mutation.error)}
              onRetry={() => {
                if (query.trim().length >= 3) {
                  mutation.mutate({ q: query, f: filters });
                }
              }}
            />
          </motion.div>
        )}

        {!mutation.isPending && activeData && (
          <motion.section
            key={`results-${activeData.query}-${activeData.status}`}
            initial={prefersReduced ? false : { opacity: 0, y: 36 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            className="relative overflow-visible rounded-3xl border border-[#B45309]/35 bg-[#0F172A] p-5 shadow-xl md:p-6"
          >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 overflow-hidden rounded-3xl bg-[radial-gradient(ellipse_at_top_right,rgba(180,83,9,0.12),transparent_60%)]"
          />
          <div className="relative z-10 space-y-3">
            <AgentTracePanel trace={activeData.agent_trace} />
            <CoverageStateBanner data={activeData} surface="navy" />
          </div>
          <div className="relative z-10 grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
            <div
              className={
                activeData.retrieved_cases.length > 0
                  ? "min-w-0 lg:col-span-7"
                  : "min-w-0 lg:col-span-12"
              }
            >
              <ThematicSummary
                data={activeData}
                query={activeData.query || query}
                filters={filters}
                surface="navy"
                onCitationSelect={handleCitationSelect}
                onRefineSearch={handleRefineSearch}
                onRelaxFilter={() => {
                  if (query.trim().length >= 3) {
                    mutation.mutate({ q: query, f: {} });
                  }
                }}
              />
            </div>

            {activeData.retrieved_cases.length > 0 && (
              <div
                ref={rightPaneRef}
                className="space-y-3 lg:col-span-5 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto lg:pr-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-serif-display text-lg font-semibold text-[#F8FAFC]">
                    Retrieved Case Reference Cards ({activeData.retrieved_cases.length})
                  </h2>
                  <button
                    type="button"
                    onClick={() => setMobileCasesOpen((prev) => !prev)}
                    aria-expanded={mobileCasesOpen}
                    className="inline-flex min-h-[34px] items-center gap-1 rounded-lg border border-[#334155] bg-[#334155]/80 px-2.5 py-1 text-xs font-medium text-[#FBBF24] transition-colors hover:border-[#F59E0B] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FBBF24] lg:hidden"
                  >
                    <span>{mobileCasesOpen ? "Collapse" : "Expand"}</span>
                    {mobileCasesOpen ? (
                      <ChevronUp className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronDown className="h-3.5 w-3.5" />
                    )}
                  </button>
                </div>
                <StaggerContainer className={mobileCasesOpen ? "space-y-3" : "hidden space-y-3 lg:block"}>
                  {activeData.retrieved_cases.map((item, idx) => {
                    const caseKey = getCaseKey(item);
                    return (
                      <StaggerItem key={caseKey}>
                        <CaseReferenceCard
                          item={item}
                          index={idx}
                          surface="navy"
                        />
                      </StaggerItem>
                    );
                  })}
                </StaggerContainer>
              </div>
            )}
          </div>
        </motion.section>
        )}
      </AnimatePresence>

      <DisclaimerFooter />
    </motion.div>
  );
}

export default function SearchPage() {
  return (
    <Suspense fallback={<SearchLoadingTracker />}>
      <SearchWorkspaceInner />
    </Suspense>
  );
}
