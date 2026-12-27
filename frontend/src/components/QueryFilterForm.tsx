"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, ChevronUp, Loader2, Search, SlidersHorizontal, X } from "lucide-react";
import { MICRO_SPRING } from "@/components/motion/primitives";
import React, { useEffect, useId, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { STARTER_PROMPTS } from "@/components/StarterPrompts";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useResearch } from "@/context/ResearchContext";
import type { RetrievalFilters } from "@/types/bail";

export const CRIME_TYPES = [
  "All",
  "Narcotics",
  "Murder",
  "Fraud or Cheating",
  "Dowry Harassment",
  "Sexual Offense",
  "Theft or Robbery",
  "Cyber Crime",
  "Extortion",
  "Kidnapping",
  "Domestic Violence",
  "Attempt to Murder",
  "Others",
];

export const BAIL_OUTCOMES = ["All", "Granted", "Rejected", "Cancelled"];
export const BAIL_TYPES = ["All", "Regular", "Anticipatory", "Interim"];
export const COURTS = [
  "All",
  "Supreme Court of India",
  "Allahabad High Court",
  "Bombay High Court",
  "Delhi High Court",
  "Gujarat High Court",
  "Jharkhand High Court",
  "Karnataka High Court",
  "Madhya Pradesh High Court",
  "Madras High Court",
  "Patna High Court",
  "Punjab and Haryana High Court",
];

const formSchema = z.object({
  query: z
    .string()
    .trim()
    .min(3, "Please enter a bail jurisprudence question (at least 3 characters)."),
  crime_type: z.string(),
  bail_outcome: z.string(),
  bail_type: z.string(),
  court: z.string(),
});

export type QueryFormValues = z.infer<typeof formSchema>;

export function QueryFilterForm({
  externalQuery,
  externalFilters,
  isPending,
  onSubmitQuery,
}: {
  externalQuery: string;
  externalFilters?: RetrievalFilters;
  isPending: boolean;
  onSubmitQuery: (query: string, filters: RetrievalFilters) => void;
}) {
  const { history } = useResearch();
  const [filtersOpen, setFiltersOpen] = useState(true);
  const [isQueryFocused, setIsQueryFocused] = useState(false);
  const [acOpen, setAcOpen] = useState(false);
  const [activeIdx, setActiveIdx] = useState(-1);
  const listboxId = useId();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<QueryFormValues>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      query: externalQuery || "",
      crime_type: externalFilters?.crime_type || "All",
      bail_outcome: externalFilters?.bail_outcome || "All",
      bail_type: externalFilters?.bail_type || "All",
      court: externalFilters?.court || "All",
    },
  });

  const watchedQuery = watch("query");
  const watchedCrime = watch("crime_type");
  const watchedOutcome = watch("bail_outcome");
  const watchedType = watch("bail_type");
  const watchedCourt = watch("court");

  useEffect(() => {
    if (externalQuery) {
      setValue("query", externalQuery, { shouldValidate: true });
    }
  }, [externalQuery, setValue]);

  useEffect(() => {
    if (!externalFilters) return;
    setValue("crime_type", externalFilters.crime_type || "All");
    setValue("bail_outcome", externalFilters.bail_outcome || "All");
    setValue("bail_type", externalFilters.bail_type || "All");
    setValue("court", externalFilters.court || "All");
  }, [externalFilters, setValue]);

  const suggestions = useMemo(() => {
    const pool = new Map<string, string>();
    for (const p of STARTER_PROMPTS) {
      pool.set(p.question.toLowerCase(), p.question);
    }
    for (const h of history) {
      if (h.query) pool.set(h.query.toLowerCase(), h.query);
    }
    const q = (watchedQuery || "").trim().toLowerCase();
    return Array.from(pool.values())
      .filter((s) => !q || s.toLowerCase().includes(q))
      .slice(0, 6);
  }, [history, watchedQuery]);

  const activeChips = useMemo(() => {
    const list: { key: keyof QueryFormValues; label: string; value: string }[] = [];
    if (watchedCrime !== "All") list.push({ key: "crime_type", label: "Crime", value: watchedCrime });
    if (watchedOutcome !== "All") list.push({ key: "bail_outcome", label: "Outcome", value: watchedOutcome });
    if (watchedType !== "All") list.push({ key: "bail_type", label: "Bail Type", value: watchedType });
    if (watchedCourt !== "All") list.push({ key: "court", label: "Court", value: watchedCourt });
    return list;
  }, [watchedCrime, watchedOutcome, watchedType, watchedCourt]);

  const clearAllFilters = () => {
    setValue("crime_type", "All");
    setValue("bail_outcome", "All");
    setValue("bail_type", "All");
    setValue("court", "All");
  };

  const handleValidSubmit = (values: QueryFormValues) => {
    setAcOpen(false);
    const filters: RetrievalFilters = {};
    if (values.crime_type !== "All") filters.crime_type = values.crime_type;
    if (values.bail_outcome !== "All") filters.bail_outcome = values.bail_outcome;
    if (values.bail_type !== "All") filters.bail_type = values.bail_type;
    if (values.court !== "All") filters.court = values.court;
    onSubmitQuery(values.query.trim(), filters);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && (!acOpen || activeIdx < 0)) {
      e.preventDefault();
      if (!isPending) {
        void handleSubmit(handleValidSubmit)();
      }
      return;
    }
    if (!acOpen || suggestions.length === 0) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIdx((prev) => (prev + 1) % suggestions.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIdx((prev) => (prev <= 0 ? suggestions.length - 1 : prev - 1));
    } else if (e.key === "Enter" && activeIdx >= 0) {
      e.preventDefault();
      const chosen = suggestions[activeIdx];
      setValue("query", chosen, { shouldValidate: true });
      setAcOpen(false);
      setActiveIdx(-1);
    } else if (e.key === "Escape") {
      setAcOpen(false);
      setActiveIdx(-1);
    }
  };

  const { onBlur: rhfQueryBlur, ...queryRegister } = register("query");

  return (
    <Card
      className={`relative overflow-hidden border-l-4 border-l-[#D4AF37] bg-[#0F172A]/95 p-5 text-[#F8FAFC] shadow-xl transition-all duration-300 md:p-6 ${
        isQueryFocused
          ? "border-[#D4AF37]/75 ring-1 ring-[#D4AF37]/30 shadow-[0_14px_34px_rgba(0,0,0,0.5),0_0_24px_rgba(212,175,55,0.14)]"
          : "border-[#334155]"
      }`}
    >
      <form onSubmit={handleSubmit(handleValidSubmit)} className="space-y-4">
        <div className="relative">
          <label
            htmlFor="bail-query"
            className="mb-2 block text-sm font-semibold text-[#F8FAFC]"
          >
            Ask a Judicial Reasoning Question
          </label>
          <div className="flex flex-col gap-2.5 sm:flex-row sm:items-stretch">
            <div className="relative flex-1">
              <Search
                className={`pointer-events-none absolute left-3.5 top-4 h-4 w-4 transition-colors duration-200 ${
                  isQueryFocused ? "text-[#FBBF24]" : "text-[#94A3B8]"
                }`}
              />
              <textarea
                id="bail-query"
                rows={2}
                role="combobox"
                aria-expanded={acOpen && suggestions.length > 0}
                aria-controls={listboxId}
                aria-activedescendant={activeIdx >= 0 ? `${listboxId}-${activeIdx}` : undefined}
                autoComplete="off"
                disabled={isPending}
                placeholder="e.g., Why was bail rejected in NDPS cases?"
                onFocus={() => {
                  setIsQueryFocused(true);
                  setAcOpen(true);
                }}
                onBlur={(e) => {
                  setIsQueryFocused(false);
                  rhfQueryBlur(e);
                  setTimeout(() => setAcOpen(false), 150);
                }}
                onKeyDown={handleKeyDown}
                className="min-h-[60px] w-full resize-y rounded-xl border border-[#334155] bg-[#1E293B]/85 py-3 pl-10 pr-10 text-sm leading-relaxed text-[#F8FAFC] placeholder:text-[#94A3B8] focus:border-[#D4AF37] focus:outline-none focus:ring-2 focus:ring-[#D4AF37]/25 disabled:opacity-60"
                {...queryRegister}
              />
              {watchedQuery && !isPending && (
                <button
                  type="button"
                  onClick={() => setValue("query", "", { shouldValidate: false })}
                  aria-label="Clear query"
                  className="absolute right-2.5 top-3 inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#94A3B8] hover:bg-[#334155]/70 hover:text-[#F8FAFC]"
                >
                  <X className="h-4 w-4" />
                </button>
              )}

              <AnimatePresence>
                {acOpen && suggestions.length > 0 && (
                  <motion.ul
                    id={listboxId}
                    role="listbox"
                    aria-label="Suggested legal research questions"
                    initial={{ opacity: 0, y: -4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -4 }}
                    transition={MICRO_SPRING}
                    className="absolute left-0 right-0 top-[66px] z-30 max-h-60 overflow-auto rounded-xl border border-[#334155] bg-[#0F172A] p-1.5 shadow-2xl"
                  >
                    {suggestions.map((s, idx) => (
                      <li
                        key={s}
                        id={`${listboxId}-${idx}`}
                        role="option"
                        aria-selected={idx === activeIdx}
                        onMouseDown={() => {
                          setValue("query", s, { shouldValidate: true });
                          setAcOpen(false);
                          setActiveIdx(-1);
                        }}
                        className={`cursor-pointer rounded-lg px-3 py-2 text-xs leading-relaxed ${
                          idx === activeIdx
                            ? "bg-[#D4AF37]/20 text-[#FDE68A]"
                            : "text-[#E2E8F0] hover:bg-[#1E293B]"
                        }`}
                      >
                        {s}
                      </li>
                    ))}
                  </motion.ul>
                )}
              </AnimatePresence>
            </div>

            <motion.div
              whileHover={isPending ? undefined : { y: -3.5, scale: 1.02 }}
              whileTap={isPending ? undefined : { scale: 0.97 }}
              transition={MICRO_SPRING}
              className="shrink-0"
            >
              <Button
                type="submit"
                disabled={isPending}
                className="min-h-[60px] w-full px-6 transition-shadow duration-300 hover:shadow-[0_8px_24px_rgba(212,175,55,0.4)] sm:w-auto"
              >
              {isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Analysing retrieved judgments...</span>
                </>
              ) : (
                <span>Analyse Judgments</span>
              )}
              </Button>
            </motion.div>
          </div>
          {errors.query && (
            <p className="mt-1.5 text-xs font-medium text-[#FCA5A5]">
              {errors.query.message}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#334155] pt-3">
          <button
            type="button"
            onClick={() => setFiltersOpen((prev) => !prev)}
            aria-expanded={filtersOpen}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg px-2 text-xs font-semibold text-[#F8FAFC] hover:bg-[#1E293B]/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D4AF37]"
          >
            <SlidersHorizontal className="h-3.5 w-3.5 text-[#D4AF37]" />
            <span>Filter</span>
            {activeChips.length > 0 && (
              <span className="rounded-full border border-[#D4AF37]/30 bg-[#D4AF37]/15 px-2 py-0.5 text-[11px] text-[#FBBF24]">
                {activeChips.length}
              </span>
            )}
            {filtersOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>

          {activeChips.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <AnimatePresence initial={false}>
                {activeChips.map((chip) => (
                  <motion.button
                    key={chip.key}
                    type="button"
                    initial={{ opacity: 0, scale: 0.92 }}
                    animate={{ opacity: 1, scale: 1 }}
                    exit={{ opacity: 0, scale: 0.92 }}
                    whileTap={{ scale: 0.97 }}
                    transition={MICRO_SPRING}
                    onClick={() => setValue(chip.key, "All")}
                    className="inline-flex items-center gap-1 rounded-full border border-[#D4AF37]/40 bg-[#1E293B] px-2.5 py-1 text-[11px] font-medium text-[#F8FAFC]"
                  >
                    <span>
                      {chip.label}: {chip.value}
                    </span>
                    <X className="h-3 w-3 text-[#FBBF24]" />
                  </motion.button>
                ))}
              </AnimatePresence>
              <button
                type="button"
                onClick={clearAllFilters}
                className="px-2 py-1 text-xs font-semibold text-[#94A3B8] underline hover:text-[#F8FAFC]"
              >
                Clear Filters
              </button>
            </div>
          )}
        </div>

        <AnimatePresence initial={false}>
          {filtersOpen && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.24, ease: [0.22, 1, 0.36, 1] }}
              className="overflow-hidden"
            >
              <div className="grid grid-cols-1 gap-3 pt-1 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#CBD5E1]">
                    Crime Type
                  </label>
                  <select
                    {...register("crime_type")}
                    className="min-h-[44px] w-full rounded-xl border border-[#334155] bg-[#1E293B]/90 px-3 py-2 text-xs text-[#F8FAFC] transition-colors hover:border-[#D4AF37]/50 focus:border-[#D4AF37] focus:outline-none"
                  >
                    {CRIME_TYPES.map((c) => (
                      <option key={c} value={c} className="bg-[#0F172A] text-[#F8FAFC]">
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#CBD5E1]">
                    Bail Outcome
                  </label>
                  <select
                    {...register("bail_outcome")}
                    className="min-h-[44px] w-full rounded-xl border border-[#334155] bg-[#1E293B]/90 px-3 py-2 text-xs text-[#F8FAFC] transition-colors hover:border-[#D4AF37]/50 focus:border-[#D4AF37] focus:outline-none"
                  >
                    {BAIL_OUTCOMES.map((o) => (
                      <option key={o} value={o} className="bg-[#0F172A] text-[#F8FAFC]">
                        {o}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#CBD5E1]">
                    Bail Type
                  </label>
                  <select
                    {...register("bail_type")}
                    className="min-h-[44px] w-full rounded-xl border border-[#334155] bg-[#1E293B]/90 px-3 py-2 text-xs text-[#F8FAFC] transition-colors hover:border-[#D4AF37]/50 focus:border-[#D4AF37] focus:outline-none"
                  >
                    {BAIL_TYPES.map((t) => (
                      <option key={t} value={t} className="bg-[#0F172A] text-[#F8FAFC]">
                        {t}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#CBD5E1]">
                    Court
                  </label>
                  <select
                    {...register("court")}
                    className="min-h-[44px] w-full rounded-xl border border-[#334155] bg-[#1E293B]/90 px-3 py-2 text-xs text-[#F8FAFC] transition-colors hover:border-[#D4AF37]/50 focus:border-[#D4AF37] focus:outline-none"
                  >
                    {COURTS.map((ct) => (
                      <option key={ct} value={ct} className="bg-[#0F172A] text-[#F8FAFC]">
                        {ct}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </form>
    </Card>
  );
}
