"use client";

import React, { useEffect, useState } from "react";
import { FileCheck2, GitCompare, Play, Scale, Search } from "lucide-react";
import { cn } from "@/lib/utils";

export interface StarterPromptItem {
  title: string;
  question: string;
  icon: React.ComponentType<{ className?: string }>;
}

export const STARTER_PROMPTS: StarterPromptItem[] = [
  {
    title: "NDPS Bail Rejection Factors",
    question: "Why was bail rejected in NDPS cases?",
    icon: Scale,
  },
  {
    title: "Anticipatory Bail Considerations",
    question: "What factors influence anticipatory bail decisions?",
    icon: Search,
  },
  {
    title: "Economic Offence Reasoning",
    question: "What reasons are considered in economic offence cases?",
    icon: FileCheck2,
  },
  {
    title: "Regular Bail Grant Factors",
    question: "What factors are considered when granting regular bail?",
    icon: GitCompare,
  },
];

export function StarterPrompts({
  onSelect,
  onFill,
  disabled,
}: {
  onSelect: (prompt: string) => void;
  onFill?: (prompt: string) => void;
  disabled?: boolean;
}) {
  const [allowTilt, setAllowTilt] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const fine = window.matchMedia("(pointer: fine)").matches;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    setAllowTilt(fine && !reduced);
  }, []);

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!allowTilt) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    e.currentTarget.style.transform = `perspective(700px) rotateX(${(-y * 4).toFixed(2)}deg) rotateY(${(x * 4).toFixed(2)}deg) translateY(-2px)`;
  };

  const handleMouseLeave = (e: React.MouseEvent<HTMLDivElement>) => {
    e.currentTarget.style.transform = "";
  };

  return (
    <section aria-label="Example research questions" className="space-y-3">
      <div>
        <h2 className="text-xs font-semibold uppercase tracking-wider text-[#E7C68E]">
          EXPLORE LEGAL REASONING
        </h2>
        <p className="mt-1 text-xs text-[#D6CEC0]">
          Start with a research question or explore patterns in judicial bail decisions.
        </p>
      </div>
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {STARTER_PROMPTS.map((item) => {
          const Icon = item.icon;
          return (
            <div
              key={item.title}
              onMouseMove={handleMouseMove}
              onMouseLeave={handleMouseLeave}
              className="group flex items-stretch justify-between gap-3 rounded-2xl border border-[#334155] bg-[#0F172A]/90 p-4 transition-all duration-200 hover:border-[#D4AF37]/55 hover:shadow-lg"
            >
              <button
                type="button"
                disabled={disabled}
                onClick={() => (onFill ? onFill(item.question) : onSelect(item.question))}
                className="flex flex-1 items-start gap-3 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D4AF37] rounded-xl disabled:opacity-55"
              >
                <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-[#D4AF37]/30 bg-[#1E293B] text-[#FBBF24]">
                  <Icon className="h-4 w-4" />
                </div>
                <div>
                  <span className="block text-sm font-semibold text-[#F8FAFC]">
                    {item.title}
                  </span>
                  <span className="mt-0.5 block text-xs leading-relaxed text-[#CBD5E1]">
                    &ldquo;{item.question}&rdquo;
                  </span>
                </div>
              </button>

              <button
                type="button"
                disabled={disabled}
                onClick={() => onSelect(item.question)}
                aria-label={`Run query: ${item.title}`}
                title="Run query"
                className={cn(
                  "inline-flex h-11 w-11 shrink-0 items-center justify-center self-center rounded-xl border border-[#334155] bg-[#1E293B] text-[#FBBF24] transition-colors hover:border-[#D4AF37] hover:bg-[#D4AF37] hover:text-[#0F172A] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D4AF37] disabled:opacity-55"
                )}
              >
                <Play className="h-4 w-4" />
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}
