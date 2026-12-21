"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { ChevronDown, ChevronUp, Loader2, Search, SlidersHorizontal, X } from "lucide-react";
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
    <Card className="border-[#E2E8F0] border-l-4 border-l-[#B4833E] bg-white p-5 md:p-6">
      <form onSubmit={handleSubmit(handleValidSubmit)} className="space-y-4">
        <div className="relative">
          <label
            htmlFor="bail-query"
            className="mb-2 block text-sm font-semibold text-[#102A43]"
          >
            Ask a Judicial Reasoning Question
          </label>
          <div className="flex flex-col gap-2.5 sm:flex-row sm:items-stretch">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3.5 top-4 h-4 w-4 text-[#334E68]" />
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
                onFocus={() => setAcOpen(true)}
                onBlur={(e) => {
                  rhfQueryBlur(e);
                  setTimeout(() => setAcOpen(false), 150);
                }}
                onKeyDown={handleKeyDown}
                className="min-h-[60px] w-full resize-y rounded-xl border border-[#E2E8F0] bg-[#FAF8F5] py-3 pl-10 pr-10 text-sm leading-relaxed text-[#102A43] placeholder:text-[#334E68]/65 focus:border-[#B4833E] focus:outline-none focus:ring-2 focus:ring-[#B4833E]/25 disabled:opacity-60"
                {...queryRegister}
              />
              {watchedQuery && !isPending && (
                <button
                  type="button"
                  onClick={() => setValue("query", "", { shouldValidate: false })}
                  aria-label="Clear query"
                  className="absolute right-2.5 top-3 inline-flex h-8 w-8 items-center justify-center rounded-lg text-[#334E68] hover:bg-[#E2E8F0]/60 hover:text-[#102A43]"
                >
                  <X className="h-4 w-4" />
                </button>
              )}

              {acOpen && suggestions.length > 0 && (
                <ul
                  id={listboxId}
                  role="listbox"
                  aria-label="Suggested legal research questions"
                  className="absolute left-0 right-0 top-[66px] z-30 max-h-60 overflow-auto rounded-xl border border-[#E2E8F0] bg-white p-1.5 shadow-lg"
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
                          ? "bg-[#102A43] text-white"
                          : "text-[#102A43] hover:bg-[#FAF8F5]"
                      }`}
                    >
                      {s}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <Button type="submit" disabled={isPending} className="min-h-[60px] shrink-0 px-6">
              {isPending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Analysing retrieved judgments...</span>
                </>
              ) : (
                <span>Analyse Judgments</span>
              )}
            </Button>
          </div>
          {errors.query && (
            <p className="mt-1.5 text-xs font-medium text-[#991B1B]">
              {errors.query.message}
            </p>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#E5E2DA] pt-3">
          <button
            type="button"
            onClick={() => setFiltersOpen((prev) => !prev)}
            aria-expanded={filtersOpen}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg px-2 text-xs font-semibold text-[#0F172A] hover:bg-[#FAF9F6] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B45309]"
          >
            <SlidersHorizontal className="h-3.5 w-3.5 text-[#B45309]" />
            <span>Filter</span>
            {activeChips.length > 0 && (
              <span className="rounded-full bg-[#FEF3E2] px-2 py-0.5 text-[11px] text-[#B45309]">
                {activeChips.length}
              </span>
            )}
            {filtersOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
          </button>

          {activeChips.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {activeChips.map((chip) => (
                <button
                  key={chip.key}
                  type="button"
                  onClick={() => setValue(chip.key, "All")}
                  className="inline-flex items-center gap-1 rounded-full border border-[#B45309]/35 bg-[#FEF3E2] px-2.5 py-1 text-[11px] font-medium text-[#0F172A]"
                >
                  <span>
                    {chip.label}: {chip.value}
                  </span>
                  <X className="h-3 w-3 text-[#B45309]" />
                </button>
              ))}
              <button
                type="button"
                onClick={clearAllFilters}
                className="px-2 py-1 text-xs font-semibold text-[#334E68] underline hover:text-[#102A43]"
              >
                Clear Filters
              </button>
            </div>
          )}
        </div>

        {filtersOpen && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-[#475569]">
                Crime Type
              </label>
              <select
                {...register("crime_type")}
                className="min-h-[44px] w-full rounded-xl border border-[#E5E2DA] bg-white px-3 py-2 text-xs text-[#0F172A] focus:border-[#B45309] focus:outline-none"
              >
                {CRIME_TYPES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-[#475569]">
                Bail Outcome
              </label>
              <select
                {...register("bail_outcome")}
                className="min-h-[44px] w-full rounded-xl border border-[#E5E2DA] bg-white px-3 py-2 text-xs text-[#0F172A] focus:border-[#B45309] focus:outline-none"
              >
                {BAIL_OUTCOMES.map((o) => (
                  <option key={o} value={o}>
                    {o}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-[#475569]">
                Bail Type
              </label>
              <select
                {...register("bail_type")}
                className="min-h-[44px] w-full rounded-xl border border-[#E5E2DA] bg-white px-3 py-2 text-xs text-[#0F172A] focus:border-[#B45309] focus:outline-none"
              >
                {BAIL_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-[#334E68]">
                Court
              </label>
              <select
                {...register("court")}
                className="min-h-[44px] w-full rounded-xl border border-[#E2E8F0] bg-white px-3 py-2 text-xs text-[#102A43] focus:border-[#B4833E] focus:outline-none"
              >
                {COURTS.map((ct) => (
                  <option key={ct} value={ct}>
                    {ct}
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2 lg:col-span-4">
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-dashed border-[#E2E8F0] bg-[#FAF8F5] px-3.5 py-2 text-xs text-[#334E68]">
                <span className="font-medium">
                  Date Range Filter: <span className="font-mono-code text-[11px]">Unavailable</span>
                </span>
                <span className="text-[11px] text-[#334E68]/80">
                  Server-side date-range filtering requires backend RetrievalFilters support; only API-supported filters are active above.
                </span>
              </div>
            </div>
          </div>
        )}
      </form>
    </Card>
  );
}
