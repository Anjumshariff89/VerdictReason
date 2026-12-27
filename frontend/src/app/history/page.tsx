"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Clock, History, Loader2, RotateCw, Search, Trash2 } from "lucide-react";
import { AnimatedCard, MACRO_SPRING } from "@/components/motion/primitives";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { DisclaimerFooter } from "@/components/DisclaimerFooter";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { PageHeader } from "@/components/ui/page-header";
import { useAuth } from "@/context/AuthContext";
import { useResearch } from "@/context/ResearchContext";
import {
  clearResearchHistoryRemote,
  deleteResearchHistoryRemote,
  fetchResearchHistory,
  ResearchApiError,
  type CloudHistoryItem,
} from "@/lib/researchApi";

interface RecentCaseItem {
  caseKey: string;
  case_title: string;
  court: string;
  date: string;
  viewedAt: string;
}

export default function HistoryPage() {
  const router = useRouter();
  const { session } = useAuth();
  const { setWorkspaceState } = useResearch();

  const [cloudHistory, setCloudHistory] = useState<CloudHistoryItem[]>([]);
  const [loadingCloud, setLoadingCloud] = useState(false);
  const [cloudError, setCloudError] = useState<{ status: number; message: string } | null>(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [sortOrder, setSortOrder] = useState<"newest" | "oldest">("newest");
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);
  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const [recentCases, setRecentCases] = useState<RecentCaseItem[]>([]);

  const loadHistory = useCallback(async () => {
    if (!session) return;
    setLoadingCloud(true);
    setCloudError(null);
    try {
      const rows = await fetchResearchHistory();
      setCloudHistory(rows);
    } catch (err) {
      if (err instanceof ResearchApiError) {
        setCloudError({ status: err.status, message: err.message });
      } else {
        setCloudError({ status: 500, message: "Could not load research history." });
      }
    } finally {
      setLoadingCloud(false);
    }
  }, [session]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    try {
      const raw = window.sessionStorage.getItem("vr_recent_cases_v1");
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) setRecentCases(parsed);
      }
    } catch {
      // Ignore sessionStorage errors
    }
  }, []);

  const items = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    const filtered = cloudHistory.filter((h) => !q || h.query.toLowerCase().includes(q));
    return [...filtered].sort((a, b) =>
      sortOrder === "newest"
        ? b.created_at.localeCompare(a.created_at)
        : a.created_at.localeCompare(b.created_at)
    );
  }, [cloudHistory, searchTerm, sortOrder]);

  const handleDeleteOne = async (id: string) => {
    try {
      await deleteResearchHistoryRemote(id);
      setCloudHistory((prev) => prev.filter((h) => h.id !== id));
      setPendingDeleteId(null);
    } catch (err) {
      setCloudError({
        status: 500,
        message: err instanceof Error ? err.message : "Failed to delete history entry.",
      });
    }
  };

  const handleClearAll = async () => {
    try {
      await clearResearchHistoryRemote();
      setCloudHistory([]);
      setConfirmClearAll(false);
    } catch (err) {
      setCloudError({
        status: 500,
        message: err instanceof Error ? err.message : "Failed to clear history.",
      });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Research History"
        subtitle="User-isolated query history and recently viewed cases."
        action={
          cloudHistory.length > 0 ? (
            confirmClearAll ? (
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  onClick={() => void handleClearAll()}
                  className="border-[#9B2C2C] text-[#9B2C2C]"
                >
                  Confirm Clear All
                </Button>
                <Button type="button" variant="ghost" onClick={() => setConfirmClearAll(false)}>
                  Cancel
                </Button>
              </div>
            ) : (
              <Button type="button" variant="outline" onClick={() => setConfirmClearAll(true)}>
                <Trash2 className="h-4 w-4 text-[#9B2C2C]" />
                <span>Clear All</span>
              </Button>
            )
          ) : undefined
        }
      />

      {cloudError && (
        <Alert variant={cloudError.status === 503 ? "gold" : "warning"} className="text-xs leading-relaxed">
          <strong>{cloudError.status === 503 ? "Database Migration Required (503):" : "Sync Error:"}</strong>{" "}
          {cloudError.message}
        </Alert>
      )}

      {recentCases.length > 0 && (
        <Card className="space-y-3 border-[#E2E8F0] p-5">
          <div className="flex items-center gap-2">
            <Clock className="h-4 w-4 text-[#B4833E]" />
            <h2 className="font-serif-display text-base font-semibold text-[#102A43]">
              Recently Viewed Cases ({recentCases.length})
            </h2>
          </div>
          <div className="divide-y divide-[#E2E8F0]">
            {recentCases.map((rc) => (
              <div
                key={rc.caseKey}
                className="flex flex-col gap-2 py-2.5 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="text-sm font-semibold text-[#102A43]">{rc.case_title}</p>
                  <p className="font-mono-code text-[11px] text-[#334E68]">
                    {rc.court} • {rc.date} • Viewed {new Date(rc.viewedAt).toLocaleString()}
                  </p>
                </div>
                <Link href={`/case?ref=${encodeURIComponent(rc.caseKey)}`}>
                  <Button type="button" variant="outline">
                    <span>Reopen</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            ))}
          </div>
        </Card>
      )}

      {loadingCloud ? (
        <Card className="flex items-center gap-2 p-6 text-sm text-[#334E68]">
          <Loader2 className="h-4 w-4 animate-spin text-[#B4833E]" />
          <span>Loading research history from Supabase...</span>
        </Card>
      ) : cloudHistory.length === 0 ? (
        <EmptyState
          icon={History}
          title="No search history yet"
          description="Queries you run in AI Legal Search will be recorded here."
          action={
            <Link href="/search">
              <Button type="button">Start Research</Button>
            </Link>
          }
        />
      ) : (
        <>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#334E68]" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                aria-label="Filter history"
                placeholder="Filter history..."
                className="min-h-[44px] w-full rounded-xl border border-[#E2E8F0] bg-white pl-9 pr-3 text-sm text-[#102A43]"
              />
            </div>
            <select
              value={sortOrder}
              onChange={(e) => setSortOrder(e.target.value as "newest" | "oldest")}
              aria-label="Sort history"
              className="min-h-[44px] rounded-xl border border-[#E2E8F0] bg-white px-3 text-xs font-medium text-[#102A43]"
            >
              <option value="newest">Newest first</option>
              <option value="oldest">Oldest first</option>
            </select>
          </div>

          <div className="space-y-3">
            <AnimatePresence initial={false}>
              {items.map((entry) => (
                <motion.div
                  key={entry.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, height: 0, overflow: "hidden" }}
                  transition={MACRO_SPRING}
                >
                  <AnimatedCard>
                    <Card className="flex flex-col gap-3 border-[#E2E8F0] p-5 sm:flex-row sm:items-center sm:justify-between">
                      <div className="space-y-1">
                        <p className="font-serif-display text-base font-semibold text-[#102A43]">
                          {entry.query}
                        </p>
                        <div className="flex flex-wrap items-center gap-2 text-xs text-[#334E68]">
                          <span className="font-mono-code">{new Date(entry.created_at).toLocaleString()}</span>
                          <Badge>{entry.result_count} cases</Badge>
                          <Badge variant="gold">{entry.status}</Badge>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Button
                          type="button"
                          variant="outline"
                          onClick={() => {
                            setWorkspaceState(entry.query, entry.filters, null);
                            router.push("/search?autorun=1");
                          }}
                        >
                          <RotateCw className="h-3.5 w-3.5" />
                          <span>Re-run</span>
                        </Button>
                        {pendingDeleteId === entry.id ? (
                          <>
                            <Button
                              type="button"
                              variant="outline"
                              onClick={() => void handleDeleteOne(entry.id)}
                              className="border-[#9B2C2C] text-[#9B2C2C]"
                            >
                              Confirm Delete
                            </Button>
                            <Button type="button" variant="ghost" onClick={() => setPendingDeleteId(null)}>
                              Cancel
                            </Button>
                          </>
                        ) : (
                          <Button
                            type="button"
                            variant="ghost"
                            aria-label={`Delete ${entry.query}`}
                            onClick={() => setPendingDeleteId(entry.id)}
                          >
                            <Trash2 className="h-4 w-4 text-[#9B2C2C]" />
                          </Button>
                        )}
                      </div>
                    </Card>
                  </AnimatedCard>
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        </>
      )}

      <DisclaimerFooter />
    </div>
  );
}
