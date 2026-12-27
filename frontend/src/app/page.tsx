"use client";

import { useEffect, useRef, useState } from "react";
import { motion, useReducedMotion, useScroll, useSpring } from "framer-motion";
import {
  ArrowRight,
  Bookmark,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Compass,
  FileText,
  Gavel,
  GitCompare,
  History,
  Scale,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { WebGLFallbackBoundary } from "@/components/three/WebGLFallbackBoundary";
import { useLenisGsap } from "@/hooks/useLenisGsap";
import {
  MACRO_SPRING,
  MICRO_SPRING,
  StaggerContainer,
  StaggerItem,
} from "@/components/motion/primitives";
import { STARTER_PROMPTS } from "@/components/StarterPrompts";
import { useResearch } from "@/context/ResearchContext";
import { getApiBaseUrl } from "@/lib/api";
import { EASE_JUDICIAL, fadeUpVariant, floatingCardVariant, VIEWPORT_ONCE } from "@/lib/motion";

const INDICATIVE_MAPPINGS = [
  { legacy: "IPC 120B", current: "BNS 61" },
  { legacy: "IPC 121", current: "BNS 147" },
  { legacy: "CrPC 167(2)", current: "BNSS 187" },
  { legacy: "IPC 420", current: "BNS 318(4)" },
];

export default function DashboardPage() {
  const router = useRouter();
  const {
    response,
    history,
    savedAnalyses,
    savedCases,
    comparisonKeys,
    reportCaseKeys,
    setWorkspaceState,
  } = useResearch();

  const [heroQuery, setHeroQuery] = useState("");
  const [navigating, setNavigating] = useState(false);
  const [selectedChip, setSelectedChip] = useState<string | null>(null);
  const [previewTilt, setPreviewTilt] = useState<{ [key: string]: { rx: number; ry: number } }>({});
  const [pillarTilt, setPillarTilt] = useState<{ [key: string]: { rx: number; ry: number } }>({});
  const rawReduced = useReducedMotion();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const prefersReduced = mounted ? Boolean(rawReduced) : false;
  const wakePingSentRef = useRef(false);
  const pageContainerRef = useRef<HTMLDivElement | null>(null);
  const howItWorksRef = useRef<HTMLElement | null>(null);
  const scrollStateRef = useLenisGsap(pageContainerRef, prefersReduced);

  const { scrollYProgress: howItWorksScroll } = useScroll({
    target: howItWorksRef,
    offset: ["start 82%", "end 52%"],
  });
  const howItWorksProgress = useSpring(howItWorksScroll, {
    stiffness: 120,
    damping: 26,
    restDelta: 0.001,
  });

  const launchSearch = (q: string) => {
    const trimmed = q.trim();
    if (trimmed.length < 3 || navigating) return;
    setSelectedChip(trimmed);
    setNavigating(true);
    setWorkspaceState(trimmed, {}, null);
    router.push("/search?autorun=1");
  };

  useEffect(() => {
    if (wakePingSentRef.current) return;
    wakePingSentRef.current = true;
    fetch(`${getApiBaseUrl().replace(/\/$/, "")}/health`, {
      method: "GET",
    }).catch(() => {});
  }, []);

  const handleCardPointerTilt = (
    key: string,
    maxDeg: number,
    setter: React.Dispatch<React.SetStateAction<{ [key: string]: { rx: number; ry: number } }>>
  ) => (e: React.MouseEvent<HTMLDivElement>) => {
    if (prefersReduced) return;
    if (typeof window !== "undefined" && window.matchMedia("(pointer: coarse)").matches) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width - 0.5;
    const y = (e.clientY - rect.top) / rect.height - 0.5;
    setter((prev) => ({
      ...prev,
      [key]: { rx: Number((-y * maxDeg).toFixed(2)), ry: Number((x * maxDeg).toFixed(2)) },
    }));
  };

  const resetCardTilt = (
    key: string,
    setter: React.Dispatch<React.SetStateAction<{ [key: string]: { rx: number; ry: number } }>>
  ) => () => {
    setter((prev) => ({ ...prev, [key]: { rx: 0, ry: 0 } }));
  };

  const corePillars = [
    {
      num: "01.",
      icon: Search,
      title: "Targeted Judgment Retrieval",
      desc: "Search Supreme Court and High Court bail orders using plain-language questions alongside filters for court, offence category, bail type, and outcome.",
    },
    {
      num: "02.",
      icon: Sparkles,
      title: "Citation-Grounded Reasoning",
      desc: "Synthesises judicial reasoning into clear thematic points where every claim links directly to a verified court order—never fabricated or statistically extrapolated.",
    },
    {
      num: "03.",
      icon: Scale,
      title: "Case & Statute Breakdown",
      desc: "Inspect every order with structured excerpts, side-by-side comparison, and transparent Unknown markers for missing fields.",
    },
    {
      num: "04.",
      icon: BookOpen,
      title: "Statutory Transition Context",
      desc: "Automatically flags legacy IPC and CrPC sections cited in pre-July 2024 judgments with corresponding BNS and BNSS provisions.",
    },
  ];

  const corpusHighlights = [
    {
      value: "SC & HCs",
      label: "Supreme Court & High Court Bail Orders Indexed",
    },
    {
      value: "Chunk-Linked",
      label: "Every Claim Anchored to Verbatim Order Excerpts",
    },
    {
      value: "1 July 2024",
      label: "IPC / CrPC → BNS / BNSS Transition Context Active",
    },
  ];

  const quickAccessCards = [
    {
      title: "Search Judgments",
      description: "Query Supreme Court and High Court bail orders with API-backed metadata filters.",
      href: "/search",
      icon: Search,
      meta: response ? `${response.retrieved_cases.length} in session` : "Hybrid Search",
    },
    {
      title: "Analyse Bail Reasoning",
      description: "Inspect thematic judicial reasoning, outcome grouping, and case citations.",
      href: "/analysis",
      icon: Sparkles,
      meta: response ? `${response.cited_cases.length} cited` : "Reasoning Synthesis",
    },
    {
      title: "Saved Research",
      description: "Revisit bookmarked thematic analyses and individual court orders.",
      href: "/saved",
      icon: Bookmark,
      meta: `${savedAnalyses.length} analyses · ${savedCases.length} cases`,
    },
  ];

  const howItWorksSteps = [
    {
      step: "01",
      icon: Search,
      title: "Ask a Bail Question",
      desc: "Enter a plain-language bail question or choose an example query.",
    },
    {
      step: "02",
      icon: ShieldCheck,
      title: "Grounded Retrieval & Gate",
      desc: "Hybrid retrieval surfaces matching bail orders while statutory verification gates remain fail-closed.",
    },
    {
      step: "03",
      icon: FileText,
      title: "Traceable Case Citations",
      desc: "Review synthesised themes linked directly to verbatim court excerpts.",
    },
  ];

  const workspaceModules = [
    {
      title: "AI Legal Search",
      description: "Hybrid semantic & keyword retrieval across Indian bail judgments.",
      icon: Search,
      category: "Main Workspace",
      meta: response ? `${response.retrieved_cases.length} retrieved` : "Query & Filters",
    },
    {
      title: "Reasoning Analysis",
      description: "Grounded judicial reasoning themes and outcome distribution.",
      icon: Sparkles,
      category: "Main Workspace",
      meta: response ? `${response.retrieved_cases.length} cases` : "Themes & Breakdown",
    },
    {
      title: "Case Explorer",
      description: "Filter and inspect retrieved bail orders locally by metadata.",
      icon: Compass,
      category: "Main Workspace",
      meta: response ? `${response.retrieved_cases.length} in session` : "Local Filters",
    },
    {
      title: "Case Comparison",
      description: "Side-by-side comparison of retrieved or saved bail judgments.",
      icon: GitCompare,
      category: "Main Workspace",
      meta: `${comparisonKeys.length} selected`,
    },
    {
      title: "IPC / CrPC → BNS / BNSS",
      description: "Indicative statutory transition mappings effective 1 July 2024.",
      icon: BookOpen,
      category: "Legal Resources",
      meta: "Statutory Reference",
    },
    {
      title: "Research History",
      description: "Review recent queries and re-run prior searches.",
      icon: History,
      category: "My Research",
      meta: `${history.length} recent`,
    },
    {
      title: "Saved Research",
      description: "Access bookmarked thematic analyses and individual case orders.",
      icon: Bookmark,
      category: "My Research",
      meta: `${savedAnalyses.length} analyses · ${savedCases.length} cases`,
    },
    {
      title: "Reports",
      description: "Compile and print research briefs with traceable citations.",
      icon: FileText,
      category: "My Research",
      meta: `${reportCaseKeys.length} queued`,
    },
  ];

  return (
    <div ref={pageContainerRef} className="relative text-[#F8F4EC]">
      <WebGLFallbackBoundary scrollStateRef={scrollStateRef} />

      <div className="relative z-10 space-y-20 pb-8">
        {/* Stage 1: Cinematic Hero */}
        <motion.section
          initial={prefersReduced ? false : { opacity: 0, y: 18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: "easeOut" }}
          className="relative flex min-h-[78vh] flex-col items-center justify-center py-8 text-center"
        >
          <motion.span
            initial={prefersReduced ? false : { scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ ...MACRO_SPRING, delay: 0.15 }}
            className="inline-flex items-center gap-2 rounded-full border border-[#C59B43]/45 bg-[#1B1510]/80 px-4 py-1.5 text-xs font-medium tracking-wide text-[#E7C68E] "
          >
            <Scale className="h-3.5 w-3.5" />
            Indian Bail Jurisprudence · Grounded Research Platform
          </motion.span>

          <h1 className="font-serif-display mt-6 max-w-4xl text-4xl font-bold tracking-wide text-[#F8F4EC] drop-shadow-sm sm:text-5xl lg:text-6xl">
            {["Understand", "the", "Reasoning"].map((word, idx) => (
              <motion.span
                key={word}
                initial={prefersReduced ? false : { opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45, delay: 0.14 + idx * 0.06, ease: EASE_JUDICIAL }}
                className="inline-block"
              >
                {word}{idx < 2 ? "\u00A0" : ""}
              </motion.span>
            ))}
            <span className="relative mt-1 inline-block">
              <span className="block bg-gradient-to-r from-[#E7C68E] via-[#C59B43] to-[#E7C68E] bg-clip-text text-transparent">
                {["Behind", "Bail", "Decisions."].map((word, idx) => (
                  <motion.span
                    key={word}
                    initial={prefersReduced ? false : { opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.45, delay: 0.3 + idx * 0.06, ease: EASE_JUDICIAL }}
                    className="inline-block"
                  >
                    {word}{idx < 2 ? "\u00A0" : ""}
                  </motion.span>
                ))}
              </span>
              <motion.span
                aria-hidden="true"
                initial={prefersReduced ? false : { scaleX: 0, opacity: 0 }}
                animate={{ scaleX: 1, opacity: 1 }}
                transition={{ duration: 0.65, delay: 0.52, ease: EASE_JUDICIAL }}
                className="mt-1.5 block h-[3px] w-full origin-left rounded-full bg-gradient-to-r from-transparent via-[#E7C68E] to-[#C59B43] shadow-[0_0_12px_rgba(231,198,142,0.55)]"
              />
            </span>
          </h1>

          <motion.p
            initial={prefersReduced ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.46, ease: EASE_JUDICIAL }}
            className="mt-5 max-w-2xl text-sm leading-relaxed text-[#D6CEC0] sm:text-base"
          >
            An AI-assisted legal research platform that analyses Indian bail judgments,
            identifies recurring judicial reasoning and connects findings to supporting
            case references.
          </motion.p>

          {/* Prominent Hero Search Box with Animated Moving Gold Light */}
          <motion.form
            initial={prefersReduced ? false : { opacity: 0, y: 20, scale: 0.97 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ duration: 0.55, delay: 0.54, ease: EASE_JUDICIAL }}
            onSubmit={(e) => {
              e.preventDefault();
              launchSearch(heroQuery);
            }}
            className="relative mt-7 w-full max-w-2xl"
          >
            <div className="relative overflow-hidden rounded-2xl p-[1.5px] shadow-[0_12px_36px_rgba(0,0,0,0.45)]">
              <div
                aria-hidden="true"
                className="absolute inset-0 bg-[#C59B43]/35"
              />
              {!prefersReduced && (
                <motion.div
                  aria-hidden="true"
                  animate={{ x: ["-60%", "160%"] }}
                  transition={{ duration: 5.5, repeat: Infinity, ease: "easeInOut", repeatDelay: 1.5 }}
                  className="pointer-events-none absolute inset-y-0 w-1/2 bg-gradient-to-r from-transparent via-[#FDE68A]/80 to-transparent blur-[1px]"
                />
              )}
              <div className="relative flex flex-col gap-2.5 rounded-[14.5px] bg-[#1B1510]/95 p-2 sm:flex-row sm:items-center sm:bg-[#1B1510]/92">
                <div className="relative flex-1">
                  <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#E7C68E]" />
                  <input
                    type="text"
                    value={heroQuery}
                    onChange={(e) => setHeroQuery(e.target.value)}
                    disabled={navigating}
                    aria-label="Search bail judgments"
                    placeholder="Ask a bail reasoning question (e.g., Why was bail rejected in NDPS cases?)..."
                    className="h-11 w-full rounded-xl bg-transparent pl-10 pr-3 text-sm text-[#F8F4EC] placeholder:text-[#C8BEB0]/80 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E]/60"
                  />
                </div>
                <motion.button
                  type="submit"
                  disabled={navigating || heroQuery.trim().length < 3}
                  whileHover={prefersReduced || navigating || heroQuery.trim().length < 3 ? undefined : { scale: 1.02, y: -1 }}
                  whileTap={prefersReduced || navigating || heroQuery.trim().length < 3 ? undefined : { scale: 0.97 }}
                  transition={MICRO_SPRING}
                  className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#B88933] to-[#D4AF5A] px-5 text-sm font-semibold text-[#14100C] transition-all hover:brightness-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#FDE68A] disabled:cursor-not-allowed disabled:opacity-55"
                >
                  <span>{navigating ? "Opening..." : "Search Judgments"}</span>
                  <ArrowRight className="h-4 w-4" />
                </motion.button>
              </div>
            </div>
          </motion.form>

          {/* Example Queries with Staggered Entrance & Hover Response */}
          <div className="mt-4 flex max-w-3xl flex-wrap items-center justify-center gap-2">
            {STARTER_PROMPTS.map((item, idx) => {
              const isSelected = selectedChip === item.question;
              return (
                <motion.button
                  key={item.question}
                  type="button"
                  disabled={navigating}
                  initial={prefersReduced ? false : { opacity: 0, y: 12, scale: 0.96 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  transition={{ duration: 0.4, delay: 0.62 + idx * 0.06, ease: EASE_JUDICIAL }}
                  whileHover={prefersReduced || navigating ? undefined : { y: -2.5, scale: 1.03 }}
                  whileTap={prefersReduced || navigating ? undefined : { scale: 0.97 }}
                  onClick={() => launchSearch(item.question)}
                  className={`rounded-full border px-3.5 py-1.5 text-xs  transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E] disabled:opacity-55 ${
                    isSelected
                      ? "border-[#FDE68A] bg-[#C59B43]/25 text-[#FDE68A] shadow-[0_0_16px_rgba(231,198,142,0.35)]"
                      : "border-[#C59B43]/35 bg-[#1B1510]/75 text-[#E7C68E] hover:border-[#E7C68E] hover:bg-[#1B1510]/95"
                  }`}
                >
                  {isSelected && navigating ? `Opening: ${item.title}...` : item.question}
                </motion.button>
              );
            })}
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-center gap-3.5">
            <motion.div
              whileHover={prefersReduced ? undefined : { y: -2, scale: 1.015 }}
              whileTap={prefersReduced ? undefined : { scale: 0.97 }}
              transition={MICRO_SPRING}
              className="group"
            >
              <Link
                href="/search"
                className="inline-flex h-11 items-center gap-2 rounded-full border border-[#E7C68E]/60 bg-gradient-to-r from-[#B88933] to-[#D4AF5A] px-6 text-sm font-semibold text-[#14100C] shadow-[0_0_20px_rgba(197,155,67,0.25)] transition-shadow duration-200 hover:shadow-[0_0_28px_rgba(212,175,55,0.45)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E]"
              >
                <span>Open Reasoning Analyser</span>
                <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-[3px]" />
              </Link>
            </motion.div>
            <motion.a
              href="#explore-workspace"
              whileHover={prefersReduced ? undefined : { y: -2 }}
              whileTap={prefersReduced ? undefined : { scale: 0.97 }}
              transition={MICRO_SPRING}
              className="inline-flex h-11 items-center gap-2 rounded-full border border-[#C59B43]/40 bg-[#1B1510]/75 px-5 text-sm font-medium text-[#F8F4EC]  transition-colors hover:border-[#E7C68E] hover:text-[#E7C68E] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E]"
            >
              <span>Scroll to explore</span>
              <motion.span
                animate={prefersReduced ? undefined : { y: [0, 3, 0] }}
                transition={{ duration: 2.2, repeat: Infinity, ease: "easeInOut" }}
                className="inline-flex"
              >
                <ChevronDown className="h-4 w-4 text-[#E7C68E]" />
              </motion.span>
            </motion.a>
          </div>

          <StaggerContainer
            delay={0.5}
            className="mt-6 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-[#C8BEB0]"
          >
            <StaggerItem>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#4ADE80]" />
                Strict citation verification
              </span>
            </StaggerItem>
            <StaggerItem>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#4ADE80]" />
                IPC/CrPC → BNS/BNSS mapped
              </span>
            </StaggerItem>
            <StaggerItem>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#4ADE80]" />
                Non-predictive &amp; judge-free
              </span>
            </StaggerItem>
          </StaggerContainer>

          {/* Floating Glassmorphic Preview Cards */}
          <div className="mt-10 grid w-full max-w-4xl grid-cols-1 gap-4 text-left md:grid-cols-2">
            <motion.div
              initial={prefersReduced ? false : { opacity: 0, y: 26, scale: 0.97 }}
              whileInView={{ opacity: 1, y: 0, scale: 1 }}
              viewport={VIEWPORT_ONCE}
              transition={{ duration: 0.55, delay: 0.1, ease: EASE_JUDICIAL }}
              onMouseMove={handleCardPointerTilt("themes", 5, setPreviewTilt)}
              onMouseLeave={resetCardTilt("themes", setPreviewTilt)}
              whileHover={prefersReduced ? undefined : { y: -5, scale: 1.015 }}
              style={{ transformPerspective: 1000 }}
              className="group relative h-full"
            >
              <motion.div
                animate={
                  prefersReduced
                    ? undefined
                    : {
                        rotateX: previewTilt.themes?.rx ?? 0,
                        rotateY: previewTilt.themes?.ry ?? 0,
                      }
                }
                transition={{ type: "spring", stiffness: 220, damping: 22 }}
                style={{ transformPerspective: 1000 }}
                className="relative h-full overflow-hidden rounded-2xl border border-[#C59B43]/35 bg-[#1B1510]/82 p-5 shadow-xl  transition-colors duration-300 group-hover:border-[#E7C68E]/75 group-hover:shadow-[0_18px_38px_rgba(0,0,0,0.5),0_0_24px_rgba(212,175,55,0.16)]"
              >
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-x-0 top-0 h-[2px] origin-left scale-x-50 bg-gradient-to-r from-transparent via-[#E7C68E] to-transparent opacity-40 transition-all duration-300 group-hover:scale-x-100 group-hover:opacity-100"
                />
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <motion.span
                      whileHover={prefersReduced ? undefined : { rotate: 10, scale: 1.1 }}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#C59B43]/40 bg-[#C59B43]/15 text-[#E7C68E]"
                    >
                      <Sparkles className="h-4 w-4" />
                    </motion.span>
                    <span className="font-serif-display text-lg font-semibold text-[#E7C68E]">
                      01. Grounded Themes
                    </span>
                  </div>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#C59B43]/35 bg-[#C59B43]/15 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-[#E7C68E]">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#4ADE80]" />
                    Live Format
                  </span>
                </div>
                <motion.p
                  initial={prefersReduced ? false : { opacity: 0, y: 8 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={VIEWPORT_ONCE}
                  transition={{ duration: 0.45, delay: 0.24, ease: EASE_JUDICIAL }}
                  className="mt-3 text-xs leading-relaxed text-[#D6CEC0]"
                >
                  {response
                    ? `Latest session: "${response.query}" — ${response.retrieved_cases.length} cases retrieved.`
                    : 'Synthesises judicial reasoning framed as "Based on the cases retrieved..." with [Case Title, Court, Date] citations.'}
                </motion.p>
              </motion.div>
            </motion.div>

            <motion.div
              initial={prefersReduced ? false : { opacity: 0, y: 26, scale: 0.97 }}
              whileInView={{ opacity: 1, y: 0, scale: 1 }}
              viewport={VIEWPORT_ONCE}
              transition={{ duration: 0.55, delay: 0.22, ease: EASE_JUDICIAL }}
              onMouseMove={handleCardPointerTilt("bns", 5, setPreviewTilt)}
              onMouseLeave={resetCardTilt("bns", setPreviewTilt)}
              whileHover={prefersReduced ? undefined : { y: -5, scale: 1.015 }}
              style={{ transformPerspective: 1000 }}
              className="group relative h-full"
            >
              <motion.div
                animate={
                  prefersReduced
                    ? undefined
                    : {
                        rotateX: previewTilt.bns?.rx ?? 0,
                        rotateY: previewTilt.bns?.ry ?? 0,
                      }
                }
                transition={{ type: "spring", stiffness: 220, damping: 22 }}
                style={{ transformPerspective: 1000 }}
                className="relative h-full overflow-hidden rounded-2xl border border-[#C59B43]/35 bg-[#1B1510]/82 p-5 shadow-xl  transition-colors duration-300 group-hover:border-[#E7C68E]/75 group-hover:shadow-[0_18px_38px_rgba(0,0,0,0.5),0_0_24px_rgba(212,175,55,0.16)]"
              >
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-x-0 top-0 h-[2px] origin-left scale-x-50 bg-gradient-to-r from-transparent via-[#E7C68E] to-transparent opacity-40 transition-all duration-300 group-hover:scale-x-100 group-hover:opacity-100"
                />
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <motion.span
                      whileHover={prefersReduced ? undefined : { rotate: -8, scale: 1.1 }}
                      className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#C59B43]/40 bg-[#C59B43]/15 text-[#E7C68E]"
                    >
                      <BookOpen className="h-4 w-4" />
                    </motion.span>
                    <span className="font-serif-display text-lg font-semibold text-[#E7C68E]">
                      02. BNS / BNSS Map
                    </span>
                  </div>
                  <span className="font-mono-code text-[10px] text-[#C8BEB0]">
                    1 July 2024
                  </span>
                </div>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {INDICATIVE_MAPPINGS.map((m, mIdx) => (
                    <motion.span
                      key={m.legacy}
                      initial={prefersReduced ? false : { opacity: 0, y: 8 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={VIEWPORT_ONCE}
                      transition={{ duration: 0.35, delay: 0.28 + mIdx * 0.05, ease: EASE_JUDICIAL }}
                      className="font-mono-code inline-flex items-center gap-1 rounded-md border border-[#C59B43]/30 bg-[#14100C]/80 px-2 py-1 text-[11px] text-[#D6CEC0] transition-colors group-hover:border-[#C59B43]/55"
                    >
                      <span>{m.legacy}</span>
                      <span className="text-[#E7C68E]">→</span>
                      <strong className="text-[#F8F4EC]">{m.current}</strong>
                    </motion.span>
                  ))}
                </div>
              </motion.div>
            </motion.div>
          </div>
        </motion.section>

        {/* Stage 2: 2x2 Glassmorphic Pillars + Verified Corpus Metrics */}
        <motion.section
          id="explore-workspace"
          variants={fadeUpVariant}
          initial={prefersReduced ? false : "hidden"}
          whileInView="visible"
          viewport={VIEWPORT_ONCE}
          className="scroll-mt-24 grid grid-cols-1 items-center gap-8 lg:grid-cols-12"
        >
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:col-span-7">
            {corePillars.map((pillar, idx) => {
              const Icon = pillar.icon;
              const pTilt = pillarTilt[pillar.num] ?? { rx: 0, ry: 0 };
              return (
                <motion.div
                  key={pillar.num}
                  custom={idx}
                  variants={floatingCardVariant}
                  initial={prefersReduced ? false : "hidden"}
                  whileInView="visible"
                  viewport={VIEWPORT_ONCE}
                  onMouseMove={handleCardPointerTilt(pillar.num, 3.5, setPillarTilt)}
                  onMouseLeave={resetCardTilt(pillar.num, setPillarTilt)}
                  whileHover={prefersReduced ? undefined : { y: -4 }}
                  style={{ transformPerspective: 900 }}
                  className="group"
                >
                  <motion.div
                    animate={prefersReduced ? undefined : { rotateX: pTilt.rx, rotateY: pTilt.ry }}
                    transition={{ type: "spring", stiffness: 220, damping: 24 }}
                    style={{ transformPerspective: 900 }}
                    className="relative h-full overflow-hidden rounded-2xl border border-[#C59B43]/30 bg-[#1B1510]/80 p-5 shadow-lg  transition-colors duration-300 group-hover:border-[#E7C68E]/70 group-hover:shadow-[0_14px_30px_rgba(0,0,0,0.45),0_0_20px_rgba(212,175,55,0.12)]"
                  >
                    <span
                      aria-hidden="true"
                      className="pointer-events-none absolute right-0 top-0 h-14 w-14 bg-[radial-gradient(circle_at_top_right,rgba(231,198,142,0.18),transparent_70%)] opacity-0 transition-opacity duration-300 group-hover:opacity-100"
                    />
                    <div className="flex items-center justify-between">
                      <span className="font-serif-display text-2xl font-bold text-[#E7C68E]">
                        {pillar.num}
                      </span>
                      <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-[#C59B43]/35 bg-[#C59B43]/12 text-[#E7C68E] transition-transform duration-300 group-hover:scale-110 group-hover:border-[#E7C68E]/60">
                        <Icon className="h-4 w-4" />
                      </span>
                    </div>
                    <h2 className="mt-2 font-serif-display text-base font-semibold text-[#F8F4EC] transition-colors group-hover:text-[#E7C68E]">
                      {pillar.title}
                    </h2>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#C8BEB0]">
                      {pillar.desc}
                    </p>
                  </motion.div>
                </motion.div>
              );
            })}
          </div>

          <div className="space-y-6 lg:col-span-5 lg:pl-4">
            <motion.div
              initial={prefersReduced ? false : { opacity: 0, x: 18 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={VIEWPORT_ONCE}
              transition={{ duration: 0.5, ease: EASE_JUDICIAL }}
            >
              <p className="text-[11px] font-semibold uppercase tracking-widest text-[#E7C68E]">
                VERIFIED CORPUS SCOPE
              </p>
              <h2 className="font-serif-display mt-1 text-2xl font-bold text-[#F8F4EC]">
                Built for Structured Legal Research
              </h2>
            </motion.div>

            <div className="relative space-y-5 pl-5">
              <motion.span
                aria-hidden="true"
                initial={prefersReduced ? false : { scaleY: 0 }}
                whileInView={{ scaleY: 1 }}
                viewport={VIEWPORT_ONCE}
                transition={{ duration: 0.7, ease: EASE_JUDICIAL }}
                className="absolute bottom-0 left-0 top-0 w-[2px] origin-top bg-gradient-to-b from-[#E7C68E] via-[#C59B43]/60 to-transparent"
              />
              {corpusHighlights.map((stat, sIdx) => (
                <motion.div
                  key={stat.label}
                  initial={prefersReduced ? false : { opacity: 0, x: 14 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={VIEWPORT_ONCE}
                  transition={{ duration: 0.45, delay: 0.12 + sIdx * 0.1, ease: EASE_JUDICIAL }}
                >
                  <p className="font-serif-display text-2xl font-bold text-[#E7C68E]">
                    {stat.value}
                  </p>
                  <p className="mt-0.5 text-xs tracking-wide text-[#D6CEC0]">
                    {stat.label}
                  </p>
                </motion.div>
              ))}
            </div>
          </div>
        </motion.section>

        {/* How It Works + Quick-Access Cards */}
        <section ref={howItWorksRef} aria-label="How VerdictReason works" className="space-y-8">
          <div className="space-y-3">
            <div className="flex items-center justify-between gap-4">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-widest text-[#E7C68E]">
                  RESEARCH WORKFLOW
                </p>
                <h2 className="font-serif-display mt-1 text-2xl font-bold text-[#F8F4EC]">
                  How VerdictReason Works
                </h2>
              </div>
              <div className="hidden w-44 items-center gap-2 sm:flex" aria-hidden="true">
                <span className="font-mono-code text-[10px] uppercase tracking-wider text-[#C8BEB0]">
                  Flow
                </span>
                <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-[#C59B43]/20">
                  <motion.div
                    style={{ scaleX: prefersReduced ? 1 : howItWorksProgress }}
                    className="h-full w-full origin-left rounded-full bg-gradient-to-r from-[#B88933] to-[#FDE68A]"
                  />
                </div>
              </div>
            </div>

            <div className="relative grid grid-cols-1 gap-4 md:grid-cols-3">
              {/* Animated connecting line across steps on desktop */}
              <motion.div
                aria-hidden="true"
                initial={prefersReduced ? false : { scaleX: 0 }}
                whileInView={{ scaleX: 1 }}
                viewport={VIEWPORT_ONCE}
                transition={{ duration: 0.85, delay: 0.2, ease: EASE_JUDICIAL }}
                className="pointer-events-none absolute left-[16%] right-[16%] top-9 hidden h-[2px] origin-left bg-gradient-to-r from-[#C59B43]/30 via-[#E7C68E]/80 to-[#C59B43]/30 md:block"
              />
              {howItWorksSteps.map((s, idx) => {
                const Icon = s.icon;
                return (
                  <motion.div
                    key={s.step}
                    initial={prefersReduced ? false : { opacity: 0, y: 24 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={VIEWPORT_ONCE}
                    transition={{ duration: 0.5, delay: idx * 0.14, ease: EASE_JUDICIAL }}
                    whileHover={prefersReduced ? undefined : { y: -3 }}
                    className="group relative z-10 rounded-2xl border border-[#C59B43]/30 bg-[#1B1510]/85 p-5 shadow-lg  transition-colors hover:border-[#E7C68E]/65"
                  >
                    <motion.div
                      initial={prefersReduced ? false : { opacity: 0, scale: 0.9 }}
                      whileInView={{ opacity: 1, scale: 1 }}
                      viewport={VIEWPORT_ONCE}
                      transition={{ duration: 0.35, delay: idx * 0.14 + 0.08, ease: EASE_JUDICIAL }}
                      className="flex items-center justify-between"
                    >
                      <span className="font-mono-code rounded-md border border-[#C59B43]/35 bg-[#14100C]/90 px-2 py-0.5 text-xs font-semibold text-[#E7C68E]">
                        STEP {s.step}
                      </span>
                      <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#C59B43]/35 bg-[#C59B43]/15 text-[#E7C68E] transition-transform duration-200 group-hover:scale-110">
                        <Icon className="h-4 w-4" />
                      </span>
                    </motion.div>
                    <motion.h3
                      initial={prefersReduced ? false : { opacity: 0, y: 8 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={VIEWPORT_ONCE}
                      transition={{ duration: 0.4, delay: idx * 0.14 + 0.14, ease: EASE_JUDICIAL }}
                      className="mt-3 font-serif-display text-base font-semibold text-[#F8F4EC]"
                    >
                      {s.title}
                    </motion.h3>
                    <motion.p
                      initial={prefersReduced ? false : { opacity: 0, y: 8 }}
                      whileInView={{ opacity: 1, y: 0 }}
                      viewport={VIEWPORT_ONCE}
                      transition={{ duration: 0.4, delay: idx * 0.14 + 0.2, ease: EASE_JUDICIAL }}
                      className="mt-1 text-xs leading-relaxed text-[#C8BEB0]"
                    >
                      {s.desc}
                    </motion.p>
                  </motion.div>
                );
              })}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {quickAccessCards.map((card, idx) => {
              const Icon = card.icon;
              return (
                <motion.div
                  key={card.title}
                  initial={prefersReduced ? false : { opacity: 0, y: 24, scale: 0.98 }}
                  whileInView={{ opacity: 1, y: 0, scale: 1 }}
                  viewport={VIEWPORT_ONCE}
                  transition={{ duration: 0.48, delay: idx * 0.1, ease: EASE_JUDICIAL }}
                  whileHover={prefersReduced ? undefined : { y: -5 }}
                  whileTap={prefersReduced ? undefined : { scale: 0.99 }}
                >
                  <Link
                    href={card.href}
                    className="group flex h-full flex-col justify-between rounded-2xl border border-[#C59B43]/40 bg-[#1B1510]/85 p-5 shadow-lg  transition-all duration-300 hover:border-[#E7C68E] hover:shadow-[0_14px_30px_rgba(0,0,0,0.45),0_0_20px_rgba(212,175,55,0.16)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E]"
                  >
                    <div>
                      <div className="flex items-center justify-between">
                        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-[#C59B43]/40 bg-[#C59B43]/15 text-[#E7C68E] transition-transform duration-300 group-hover:scale-110 group-hover:-rotate-3 group-hover:border-[#E7C68E]/70">
                          <Icon className="h-5 w-5" />
                        </span>
                        <span className="font-mono-code text-[11px] text-[#E7C68E]">
                          {card.meta}
                        </span>
                      </div>
                      <h3 className="mt-3 font-serif-display text-lg font-semibold text-[#F8F4EC] transition-colors group-hover:text-[#E7C68E]">
                        {card.title}
                      </h3>
                      <p className="mt-1 text-xs leading-relaxed text-[#C8BEB0]">
                        {card.description}
                      </p>
                    </div>
                    <div className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[#E7C68E]">
                      <span>Open</span>
                      <ArrowRight className="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-1" />
                    </div>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        </section>

        {/* Stage 3: Workspace Modules (Non-Redirecting Descriptions, matching video 00:05-00:07) */}
        <motion.section
          aria-label="Workspace features"
          variants={fadeUpVariant}
          initial={prefersReduced ? false : "hidden"}
          whileInView="visible"
          viewport={VIEWPORT_ONCE}
          className="space-y-6"
        >
          <div className="text-center">
            <p className="text-[11px] font-semibold uppercase tracking-widest text-[#E7C68E]">
              WORKSPACE MODULES
            </p>
            <h2 className="font-serif-display mt-1 text-3xl font-bold text-[#F8F4EC]">
              Overview of VerdictReason Research Features
            </h2>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {workspaceModules.map((service, idx) => {
              const Icon = service.icon;
              return (
                <motion.div
                  key={service.title}
                  custom={idx}
                  variants={floatingCardVariant}
                  initial={prefersReduced ? false : "hidden"}
                  whileInView="visible"
                  viewport={VIEWPORT_ONCE}
                  style={{ transformPerspective: 900 }}
                  className="flex h-full flex-col justify-between rounded-2xl border border-[#C59B43]/30 bg-[#1B1510]/78 p-5 shadow-lg "
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-[#C59B43]/40 bg-[#C59B43]/15 text-[#E7C68E]">
                        <Icon className="h-5 w-5" />
                      </span>
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-[#C8BEB0]">
                        {service.category}
                      </span>
                    </div>
                    <h3 className="mt-4 font-serif-display text-base font-semibold text-[#F8F4EC]">
                      {service.title}
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#C8BEB0]">
                      {service.description}
                    </p>
                  </div>
                  <div className="mt-4 border-t border-[#C59B43]/20 pt-3 text-xs">
                    <span className="font-mono-code text-[11px] text-[#E7C68E]">
                      {service.meta}
                    </span>
                  </div>
                </motion.div>
              );
            })}
          </div>

          <div className="flex justify-center pt-2">
            <Link
              href="/search"
              className="inline-flex h-12 items-center gap-2 rounded-full border border-[#E7C68E]/60 bg-gradient-to-r from-[#B88933] to-[#D4AF5A] px-8 text-sm font-semibold text-[#14100C] shadow-lg transition-transform duration-200 hover:-translate-y-0.5 hover:brightness-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#E7C68E]"
            >
              <Gavel className="h-4 w-4" />
              <span>Launch AI Reasoning Analyser</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </motion.section>

        {/* Stage 4: Dark Judicial Disclaimer Footer */}
        <footer className="rounded-2xl border border-[#C59B43]/25 bg-[#120E0A]/90 px-6 py-5 text-center text-xs leading-relaxed text-[#C8BEB0] ">
          VerdictReason is a legal research assistance tool, not a substitute for
          professional legal advice. Analysis reflects retrieved cases from the
          indexed dataset; judgments prior to 1 July 2024 cite IPC/CrPC
          provisions, now replaced by BNS/BNSS.
        </footer>
      </div>
    </div>
  );
}
