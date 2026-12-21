"use client";

import { motion } from "framer-motion";
import { CheckCircle2, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { EASE_JUDICIAL } from "@/lib/motion";

const STAGES = [
  "Waking server…",
  "Finding relevant bail orders…",
  "Synthesising judicial themes…",
  "Verifying citations & guardrails…",
];

export function SearchLoadingTracker() {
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

  const progressPct = ((stageIdx + 1) / STAGES.length) * 100;

  return (
    <motion.div
      aria-live="polite"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: EASE_JUDICIAL }}
      className="space-y-4"
    >
      <Card className="overflow-hidden border border-[#334155] border-l-4 border-l-[#B4833E] bg-[#102A43] p-5 text-[#F8FAFC]">
        <div className="mb-3 flex items-center justify-between gap-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#E2E8F0]">
            Analysing retrieved judgments...
          </p>
          <span className="font-mono-code text-[11px] text-[#FBBF24]">
            Step {stageIdx + 1} / {STAGES.length}
          </span>
        </div>

        <div className="mb-4 h-1.5 w-full overflow-hidden rounded-full bg-[#334155]">
          <motion.div
            initial={{ width: "15%" }}
            animate={{ width: `${progressPct}%` }}
            transition={{ duration: 0.5, ease: EASE_JUDICIAL }}
            className="h-full rounded-full bg-[#F59E0B]"
          />
        </div>

        <ul className="space-y-2.5">
          {STAGES.map((label, idx) => {
            const done = idx < stageIdx;
            const active = idx === stageIdx;
            return (
              <motion.li
                key={label}
                initial={{ opacity: 0.5 }}
                animate={{ opacity: done || active ? 1 : 0.55, x: active ? 2 : 0 }}
                transition={{ duration: 0.25 }}
                className="flex items-center gap-2.5 text-sm"
              >
                {done ? (
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-[#4ADE80]" />
                ) : active ? (
                  <Loader2 className="h-4 w-4 shrink-0 animate-spin text-[#FBBF24]" />
                ) : (
                  <span className="h-4 w-4 shrink-0 rounded-full border border-[#334155]" />
                )}
                <span className={active ? "font-medium text-[#F8FAFC]" : "text-[#E2E8F0]/75"}>
                  {label}
                </span>
              </motion.li>
            );
          })}
        </ul>
        {elapsedSec >= 10 && (
          <motion.p
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="mt-3 rounded-xl border border-[#B45309]/50 bg-[#334155] px-3 py-2 text-xs text-[#FBBF24]"
          >
            Render free-tier cold start in progress ({elapsedSec}s) — initial model warm-up may take up to 20 seconds.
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
