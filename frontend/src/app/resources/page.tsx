"use client";

import { BookOpen, Search } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { AnimatedCard } from "@/components/motion/primitives";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import { SectionChip } from "@/components/ui/section-chip";
import { useResearch } from "@/context/ResearchContext";

const BAIL_GLOSSARY = [
  {
    term: "Regular Bail",
    explanation: "Bail sought by an accused person who is already in judicial or police custody following arrest.",
    context: "Courts evaluate custody duration, stage of investigation/trial, gravity of offence, and personal roots.",
    statute: "Legacy CrPC Sections 437 / 439 (BNSS transition effective 1 July 2024; verify specific statutory text independently).",
  },
  {
    term: "Anticipatory Bail",
    explanation: "Pre-arrest bail direction sought by a person apprehending arrest on accusation of a non-bailable offence.",
    context: "Courts weigh cooperation with investigation, need for custodial interrogation, and risk of absconding.",
    statute: "Legacy CrPC Section 438 (BNSS transition effective 1 July 2024; verify specific statutory text independently).",
  },
  {
    term: "Default Bail",
    explanation: "Statutory right to release when the investigating agency fails to file the charge-sheet within the prescribed period.",
    context: "Triggered automatically upon expiry of the statutory custody window before charge-sheet filing.",
    statute: "Legacy CrPC Section 167(2) (BNSS transition effective 1 July 2024; verify specific statutory text independently).",
  },
  {
    term: "Bail Cancellation",
    explanation: "Revocation of bail already granted, typically due to misuse of liberty or supervening circumstances.",
    context: "Requires cogent grounds such as tampering with evidence, threatening witnesses, or evading trial.",
    statute: "Legacy CrPC Sections 437(5) / 439(2).",
  },
  {
    term: "Prima Facie",
    explanation: "A preliminary assessment of whether the prosecution material discloses a reasonable basis at first glance.",
    context: "Used at the bail stage without conducting a mini-trial on final guilt or innocence.",
    statute: "Judicial evidentiary threshold applied in bail orders.",
  },
  {
    term: "Custodial Interrogation",
    explanation: "Questioning of an accused while in police custody to recover material evidence or trace conspiracies.",
    context: "Often cited by courts when deciding whether pre-arrest protection should be refused.",
    statute: "Assessed in regular and anticipatory bail proceedings.",
  },
  {
    term: "Flight Risk",
    explanation: "The likelihood that an accused may abscond or evade judicial proceedings if released on bail.",
    context: "Evaluated using passport/travel history, prior absconding, and community/family ties.",
    statute: "Part of the judicial triple test for bail.",
  },
  {
    term: "Tampering with Evidence",
    explanation: "Risk that an accused may destroy, alter, or fabricate physical/digital records or influence witnesses.",
    context: "A primary ground for rejecting or cancelling bail.",
    statute: "Part of the judicial triple test for bail.",
  },
  {
    term: "Parity",
    explanation: "Principle that similarly situated co-accused with comparable roles should receive consistent bail treatment.",
    context: "Does not apply mechanically where roles, recoveries, or criminal antecedents differ materially.",
    statute: "Judicial consistency principle in multi-accused bail matters.",
  },
  {
    term: "Merits of the Case",
    explanation: "Substantive factual and legal strength of the prosecution and defence cases determined at trial.",
    context: "Bail orders generally note observations are confined to bail and do not prejudice trial merits.",
    statute: "Standard judicial caveat in bail orders.",
  },
];

export default function ResourcesPage() {
  const { response, savedCases } = useResearch();
  const [tab, setTab] = useState<"glossary" | "ipc" | "crpc">("glossary");
  const [glossaryQuery, setGlossaryQuery] = useState("");

  const allCases = useMemo(() => {
    const map = new Map<string, (typeof savedCases)[number]["item"]>();
    for (const c of response?.retrieved_cases || []) map.set(c.case_id, c);
    for (const s of savedCases) map.set(s.item.case_id, s.item);
    return Array.from(map.values());
  }, [response, savedCases]);

  const ipcRows = useMemo(() => {
    const seen = new Set<string>();
    const rows: { source: string; mapped: string; caseTitle: string }[] = [];
    for (const c of allCases) {
      if (
        c.ipc_sections &&
        c.ipc_sections !== "Unknown" &&
        c.bns_mapped_sections &&
        c.bns_mapped_sections !== "Unknown"
      ) {
        const key = `${c.ipc_sections}=>${c.bns_mapped_sections}`;
        if (!seen.has(key)) {
          seen.add(key);
          rows.push({
            source: c.ipc_sections,
            mapped: c.bns_mapped_sections,
            caseTitle: c.case_title,
          });
        }
      }
    }
    return rows;
  }, [allCases]);

  const crpcRows = useMemo(() => {
    const seen = new Set<string>();
    const rows: { mapping: string; caseTitle: string }[] = [];
    for (const c of allCases) {
      if (c.bnss_mapped_sections && c.bnss_mapped_sections !== "Unknown") {
        if (!seen.has(c.bnss_mapped_sections)) {
          seen.add(c.bnss_mapped_sections);
          rows.push({
            mapping: c.bnss_mapped_sections,
            caseTitle: c.case_title,
          });
        }
      }
    }
    return rows;
  }, [allCases]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="IPC / CrPC → BNS / BNSS"
        subtitle="Indicative statutory mappings observed in your retrieved or saved judgments."
      />

      <Alert variant="gold" className="text-xs leading-relaxed">
        <strong>Historical Legislation Notice:</strong> Judgments delivered before{" "}
        <strong>1 July 2024</strong> (or trials arising from earlier FIRs) cite legacy
        IPC and CrPC provisions, which were replaced by the Bharatiya Nyaya Sanhita (BNS)
        and Bharatiya Nagarik Suraksha Sanhita (BNSS). Mappings shown below are indicative
        references extracted strictly from retrieved/saved case metadata.
      </Alert>

      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant={tab === "glossary" ? "primary" : "outline"}
          onClick={() => setTab("glossary")}
        >
          Bail Legal Glossary ({BAIL_GLOSSARY.length})
        </Button>
        <Button
          type="button"
          variant={tab === "ipc" ? "primary" : "outline"}
          onClick={() => setTab("ipc")}
        >
          IPC → BNS ({ipcRows.length})
        </Button>
        <Button
          type="button"
          variant={tab === "crpc" ? "primary" : "outline"}
          onClick={() => setTab("crpc")}
        >
          CrPC → BNSS ({crpcRows.length})
        </Button>
      </div>

      {tab === "glossary" ? (
        <div className="space-y-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#334E68]" />
            <input
              type="text"
              value={glossaryQuery}
              onChange={(e) => setGlossaryQuery(e.target.value)}
              aria-label="Search bail legal glossary"
              placeholder="Search Indian bail terms (e.g., Default Bail, Parity, Flight Risk)..."
              className="min-h-[44px] w-full rounded-xl border border-[#E2E8F0] bg-white pl-9 pr-3 text-sm text-[#102A43] focus:border-[#B4833E] focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {BAIL_GLOSSARY.filter((g) => {
              const q = glossaryQuery.trim().toLowerCase();
              return (
                !q ||
                g.term.toLowerCase().includes(q) ||
                g.explanation.toLowerCase().includes(q) ||
                g.context.toLowerCase().includes(q)
              );
            }).map((g, idx) => (
              <AnimatedCard key={g.term} delay={Math.min(idx * 0.03, 0.2)}>
                <Card className="h-full space-y-2 border-[#E2E8F0] p-4 transition-colors hover:border-[#B4833E]/60">
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="font-serif-display text-base font-semibold text-[#102A43]">
                      {g.term}
                    </h2>
                    <Badge variant="gold">Bail Concept</Badge>
                  </div>
                  <p className="text-xs leading-relaxed text-[#102A43]">{g.explanation}</p>
                  <p className="text-xs leading-relaxed text-[#334E68]">
                    <strong className="text-[#102A43]">Bail Context:</strong> {g.context}
                  </p>
                  <p className="font-mono-code text-[11px] text-[#334E68]">{g.statute}</p>
                </Card>
              </AnimatedCard>
            ))}
          </div>
          <p className="text-[11px] text-[#334E68]">
            Simplified-Explanation Disclaimer: Glossary entries summarize recurring Indian bail terminology for educational reference only and are not authoritative statutory text or legal advice.
          </p>
        </div>
      ) : tab === "ipc" ? (
        ipcRows.length === 0 ? (
          <EmptyState
            icon={BookOpen}
            title="Coming soon — needs backend support"
            description="No corpus-wide statutory directory endpoint is exposed yet, and no IPC → BNS mappings are present in your current retrieved or saved cases."
            action={
              <Link href="/search">
                <Button type="button">Search Judgments</Button>
              </Link>
            }
          />
        ) : (
          <Card className="divide-y divide-[#E5E2DA]">
            {ipcRows.map((row) => (
              <div
                key={`${row.source}-${row.mapped}`}
                className="flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <SectionChip label={`IPC: ${row.source}`} />
                    <span className="text-xs text-[#475569]">→</span>
                    <SectionChip label={row.mapped} />
                  </div>
                  <p className="text-xs text-[#475569]">Observed in: {row.caseTitle}</p>
                </div>
                <Badge variant="gold">Indicative</Badge>
              </div>
            ))}
          </Card>
        )
      ) : crpcRows.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="Coming soon — needs backend support"
          description="No corpus-wide CrPC → BNSS directory endpoint is exposed yet, and no CrPC → BNSS mappings are present in your current retrieved or saved cases."
          action={
            <Link href="/search">
              <Button type="button">Search Judgments</Button>
            </Link>
          }
        />
      ) : (
        <Card className="divide-y divide-[#E5E2DA]">
          {crpcRows.map((row) => (
            <div
              key={row.mapping}
              className="flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1">
                <SectionChip label={row.mapping} />
                <p className="text-xs text-[#475569]">Observed in: {row.caseTitle}</p>
              </div>
              <Badge variant="gold">Indicative</Badge>
            </div>
          ))}
        </Card>
      )}

      <DisclaimerFooter />
    </div>
  );
}
