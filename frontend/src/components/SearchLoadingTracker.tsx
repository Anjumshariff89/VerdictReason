"use client";

import { motion, useReducedMotion } from "framer-motion";
import { CheckCircle2, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EASE_JUDICIAL } from "@/lib/motion";

const STAGES = [
  "Sending query to VerdictReason backend…",
  "Running hybrid judicial retrieval…",
  "Evaluating evidence & statutory gates…",
  "Verifying grounded citations…",
];

export function SearchLoadingTracker() {
  const prefersReduced = useReducedMotion();
  const [stageIdx, setStageIdx] = useState(0);
  const [elapsedSec, setElapsedSec] = useState(0);

  useEffect(() => {
    const stageTimer = setInterval(() => {
      setStageIdx((prev) => (prev < STAGES.length - 1 ? prev + 1 : prev));
    }, 1800);
    const secTimer = setInterval(() => {
      setElapsedSec((prev) => prev + 1);
    }, 1000);
    return () => {
      clearInterval(stageTimer);
      clearInterval(secTimer);
    };
  }, []);

  return (
    <motion.div
      aria-live="polite"
      initial={prefersReduced ? false : { opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45, ease: EASE_JUDICIAL }}
      className="space-y-4"
    >
      <Card className="overflow-hidden border border-[#334155] border-l-4 border-l-[#D4AF37] bg-[#0F172A] p-5 text-[#F8FAFC] shadow-xl">
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-[#FBBF24]" />
            <p className="text-xs font-semibold uppercase tracking-wider text-[#E2E8F0]">
              Processing Legal Research Request
            </p>
          </div>
          <span className="font-mono-code rounded-md border border-[#334155] bg-[#1E293B] px-2 py-0.5 text-[11px] text-[#FBBF24]">
            Elapsed: {elapsedSec}s
          </span>
        </div>

        {/* Indeterminate gold shimmer bar (no fabricated completion percentage) */}
        <div className="relative mb-5 h-1.5 w-full overflow-hidden rounded-full bg-[#1E293B]">
          {prefersReduced ? (
            <div className="h-full w-1/2 rounded-full bg-[#D4AF37]/70" />
          ) : (
            <motion.div
              animate={{ x: ["-45%", "145%"] }}
              transition={{ duration: 1.6, repeat: Infinity, ease: "easeInOut" }}
              className="h-full w-1/3 rounded-full bg-gradient-to-r from-transparent via-[#FBBF24] to-transparent"
            />
          )}
        </div>

        <ul className="relative space-y-3">
          {STAGES.map((label, idx) => {
            const done = idx < stageIdx;
            const active = idx === stageIdx;
            const isLast = idx === STAGES.length - 1;
            return (
              <motion.li
                key={label}
                initial={prefersReduced ? false : { opacity: 0.45, y: 6 }}
                animate={{ opacity: done || active ? 1 : 0.5, y: 0, x: active && !prefersReduced ? 3 : 0 }}
                transition={{ duration: 0.3, ease: EASE_JUDICIAL }}
                className="relative flex items-start gap-3 text-sm"
              >
                {!isLast && (
                  <span
                    aria-hidden="true"
                    className={`absolute left-[7.5px] top-5 h-4 w-[1.5px] transition-colors duration-300 ${
                      done ? "bg-[#4ADE80]/60" : "bg-[#334155]"
                    }`}
                  />
                )}
                {done ? (
                  <motion.span
                    initial={prefersReduced ? false : { scale: 0.6, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    transition={{ type: "spring", stiffness: 320, damping: 20 }}
                    className="mt-0.5 inline-flex"
                  >
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-[#4ADE80]" />
                  </motion.span>
                ) : active ? (
                  <span className="relative mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center">
                    {!prefersReduced && (
                      <motion.span
                        animate={{ scale: [1, 1.5, 1], opacity: [0.6, 0, 0.6] }}
                        transition={{ duration: 1.5, repeat: Infinity, ease: "easeInOut" }}
                        className="absolute inset-0 rounded-full bg-[#D4AF37]/40"
                      />
                    )}
                    <span
                      aria-hidden="true"
                      className="inline-block h-3.5 w-3.5 animate-spin rounded-full border-2 border-[#D4AF37] border-t-transparent"
                    />
                  </span>
                ) : (
                  <span className="mt-0.5 h-4 w-4 shrink-0 rounded-full border border-[#334155] bg-[#1E293B]" />
                )}
                <span
                  className={
                    active
                      ? "font-medium text-[#F8FAFC]"
                      : done
                      ? "text-[#CBD5E1]"
                      : "text-[#94A3B8]"
                  }
                >
                  {label}
                </span>
              </motion.li>
            );
          })}
        </ul>
        {elapsedSec >= 10 && (
          <motion.p
            initial={prefersReduced ? false : { opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-4 rounded-xl border border-[#B45309]/50 bg-[#1E293B] px-3 py-2 text-xs text-[#FBBF24]"
          >
            Backend response in progress ({elapsedSec}s) — initial model or embedding warm-up may take a few seconds.
          </motion.p>
        )}
      </Card>

      <div className="grid grid-cols-1 gap-6 rounded-3xl border border-[#B45309]/30 bg-[#0F172A] p-5 lg:grid-cols-12 md:p-6">
        <div className="space-y-3 lg:col-span-7">
          <Skeleton className="h-16 w-full bg-[#334155]/70" />
          <Skeleton className="h-56 w-full bg-[#334155]/60" />
        </div>
        <div className="space-y-3 lg:col-span-5">
          <Skeleton className="h-28 w-full bg-[#334155]/70" />
          <Skeleton className="h-28 w-full bg-[#334155]/60" />
          <Skeleton className="h-24 w-full bg-[#334155]/50" />
        </div>
      </div>
    </motion.div>
  );
}
