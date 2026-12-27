"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Bookmark, FolderOpen, FolderPlus, Loader2, Pencil, Plus, Search, Trash2 } from "lucide-react";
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
import { OutcomeBadge } from "@/components/ui/outcome-badge";
import { PageHeader } from "@/components/ui/page-header";
import { useAuth } from "@/context/AuthContext";
import { useResearch } from "@/context/ResearchContext";
import {
  addCollectionItemRemote,
  createCollectionRemote,
  deleteCollectionRemote,
  deleteSavedResearchRemote,
  fetchCollections,
  fetchSavedResearch,
  removeCollectionItemRemote,
  renameCollectionRemote,
  ResearchApiError,
  type CloudCollectionItem,
  type CloudSavedResearchItem,
} from "@/lib/researchApi";

export default function SavedPage() {
  const router = useRouter();
  const { session } = useAuth();
  const { savedCases, removeSavedCase, setWorkspaceState } = useResearch();

  const [tab, setTab] = useState<"analyses" | "cases" | "collections">("analyses");
  const [searchTerm, setSearchTerm] = useState("");
  const [sortOrder, setSortOrder] = useState<"newest" | "oldest">("newest");
  const [pendingDeleteId, setPendingDeleteId] = useState<string | null>(null);

  const [cloudSaved, setCloudSaved] = useState<CloudSavedResearchItem[]>([]);
  const [collections, setCollections] = useState<CloudCollectionItem[]>([]);
  const [loadingCloud, setLoadingCloud] = useState(false);
  const [cloudError, setCloudError] = useState<{ status: number; message: string } | null>(null);

  const [newCollectionName, setNewCollectionName] = useState("");
  const [activeCollectionId, setActiveCollectionId] = useState<string | null>(null);
  const [renamingId, setRenamingId] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [actionNotice, setActionNotice] = useState<string | null>(null);

  const loadCloudData = useCallback(async () => {
    if (!session) return;
    setLoadingCloud(true);
    setCloudError(null);
    try {
      const [savedRows, colRows] = await Promise.all([
        fetchSavedResearch(),
        fetchCollections(),
      ]);
      setCloudSaved(savedRows);
      setCollections(colRows);
    } catch (err) {
      if (err instanceof ResearchApiError) {
        setCloudError({ status: err.status, message: err.message });
      } else {
        setCloudError({ status: 500, message: "Could not load saved research." });
      }
    } finally {
      setLoadingCloud(false);
    }
  }, [session]);

  useEffect(() => {
    void loadCloudData();
  }, [loadCloudData]);

  const filteredAnalyses = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    const list = cloudSaved.filter(
      (a) =>
        !q ||
        a.query.toLowerCase().includes(q) ||
        (a.response.thematic_summary || "").toLowerCase().includes(q)
    );
    return [...list].sort((a, b) =>
      sortOrder === "newest"
        ? b.created_at.localeCompare(a.created_at)
        : a.created_at.localeCompare(b.created_at)
    );
  }, [cloudSaved, searchTerm, sortOrder]);

  const filteredCases = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    const list = savedCases.filter(
      (sc) =>
        !q ||
        sc.item.case_title.toLowerCase().includes(q) ||
        sc.item.court.toLowerCase().includes(q) ||
        sc.item.crime_type.toLowerCase().includes(q)
    );
    return [...list].sort((a, b) =>
      sortOrder === "newest"
        ? b.savedAt.localeCompare(a.savedAt)
        : a.savedAt.localeCompare(b.savedAt)
    );
  }, [savedCases, searchTerm, sortOrder]);

  const activeCollection = collections.find((c) => c.id === activeCollectionId) || null;

  const handleCreateCollection = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = newCollectionName.trim();
    if (!trimmed) return;
    setActionNotice(null);
    try {
      const created = await createCollectionRemote(trimmed);
      setCollections((prev) => [created, ...prev]);
      setNewCollectionName("");
      setActionNotice(`Collection "${created.name}" created.`);
    } catch (err) {
      setActionNotice(err instanceof Error ? err.message : "Failed to create collection.");
    }
  };

  const handleRenameCollection = async (id: string) => {
    const trimmed = renameValue.trim();
    if (!trimmed) return;
    try {
      const updated = await renameCollectionRemote(id, trimmed);
      setCollections((prev) =>
        prev.map((c) => (c.id === id ? { ...c, name: updated.name } : c))
      );
      setRenamingId(null);
      setRenameValue("");
    } catch (err) {
      setActionNotice(err instanceof Error ? err.message : "Failed to rename collection.");
    }
  };

  const handleDeleteCollection = async (id: string) => {
    try {
      await deleteCollectionRemote(id);
      setCollections((prev) => prev.filter((c) => c.id !== id));
      if (activeCollectionId === id) setActiveCollectionId(null);
      setPendingDeleteId(null);
    } catch (err) {
      setActionNotice(err instanceof Error ? err.message : "Failed to delete collection.");
    }
  };

  const handleDeleteSaved = async (id: string) => {
    try {
      await deleteSavedResearchRemote(id);
      setCloudSaved((prev) => prev.filter((item) => item.id !== id));
      setCollections((prev) =>
        prev.map((c) => ({ ...c, saved_ids: c.saved_ids.filter((sid) => sid !== id) }))
      );
      setPendingDeleteId(null);
    } catch (err) {
      setActionNotice(err instanceof Error ? err.message : "Failed to delete saved research.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Saved Research"
        subtitle="User-isolated Supabase analyses, collections, and bookmarked bail precedents."
      />

      {cloudError && (
        <Alert variant={cloudError.status === 503 ? "gold" : "warning"} className="text-xs leading-relaxed">
          <strong>{cloudError.status === 503 ? "Database Migration Required (503):" : "Sync Error:"}</strong>{" "}
          {cloudError.message}
        </Alert>
      )}

      {actionNotice && (
        <Alert variant="gold" className="text-xs">
          {actionNotice}
        </Alert>
      )}

      <div className="flex flex-wrap gap-2">
        <Button
          type="button"
          variant={tab === "analyses" ? "primary" : "outline"}
          onClick={() => {
            setTab("analyses");
            setPendingDeleteId(null);
          }}
        >
          Saved Analyses ({cloudSaved.length})
        </Button>
        <Button
          type="button"
          variant={tab === "collections" ? "primary" : "outline"}
          onClick={() => {
            setTab("collections");
            setPendingDeleteId(null);
          }}
        >
          Collections ({collections.length})
        </Button>
        <Button
          type="button"
          variant={tab === "cases" ? "primary" : "outline"}
          onClick={() => {
            setTab("cases");
            setPendingDeleteId(null);
          }}
        >
          Saved Cases ({savedCases.length})
        </Button>
      </div>

      {tab !== "collections" && (
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#334E68]" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              aria-label="Filter saved research"
              placeholder="Search saved queries, summaries, or case titles..."
              className="min-h-[44px] w-full rounded-xl border border-[#E2E8F0] bg-white pl-9 pr-3 text-sm text-[#102A43] focus:border-[#B4833E] focus:outline-none"
            />
          </div>
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value as "newest" | "oldest")}
            aria-label="Sort saved research"
            className="min-h-[44px] rounded-xl border border-[#E2E8F0] bg-white px-3 text-xs font-medium text-[#102A43]"
          >
            <option value="newest">Recent first</option>
            <option value="oldest">Oldest first</option>
          </select>
        </div>
      )}

      {loadingCloud && tab !== "cases" ? (
        <Card className="flex items-center gap-2 p-6 text-sm text-[#334E68]">
          <Loader2 className="h-4 w-4 animate-spin text-[#B4833E]" />
          <span>Loading saved research from Supabase...</span>
        </Card>
      ) : tab === "collections" ? (
        <div className="space-y-4">
          <form onSubmit={handleCreateCollection} className="flex flex-col gap-2 sm:flex-row">
            <input
              type="text"
              value={newCollectionName}
              onChange={(e) => setNewCollectionName(e.target.value)}
              aria-label="New collection name"
              placeholder="e.g., NDPS Bail Research, Anticipatory Bail..."
              className="min-h-[44px] flex-1 rounded-xl border border-[#E2E8F0] bg-white px-3 text-sm text-[#102A43] focus:border-[#B4833E] focus:outline-none"
            />
            <Button type="submit" disabled={!newCollectionName.trim() || cloudError?.status === 503}>
              <FolderPlus className="h-4 w-4" />
              <span>Create Collection</span>
            </Button>
          </form>

          {collections.length === 0 ? (
            <EmptyState
              icon={FolderOpen}
              title="No collections yet"
              description="Create a collection above to organize your saved bail research."
            />
          ) : (
            <div className="space-y-3">
              {collections.map((col) => (
                <Card key={col.id} className="space-y-3 border-[#E2E8F0] p-5">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      {renamingId === col.id ? (
                        <div className="flex items-center gap-2">
                          <input
                            type="text"
                            value={renameValue}
                            onChange={(e) => setRenameValue(e.target.value)}
                            className="min-h-[36px] rounded-lg border border-[#E2E8F0] px-2.5 text-sm text-[#102A43]"
                          />
                          <Button type="button" variant="outline" onClick={() => void handleRenameCollection(col.id)}>
                            Save
                          </Button>
                          <Button type="button" variant="ghost" onClick={() => setRenamingId(null)}>
                            Cancel
                          </Button>
                        </div>
                      ) : (
                        <p className="font-serif-display text-base font-semibold text-[#102A43]">
                          {col.name}
                        </p>
                      )}
                      <p className="font-mono-code text-xs text-[#334E68]">
                        {col.saved_ids.length} item(s) • Created {new Date(col.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() =>
                          setActiveCollectionId((prev) => (prev === col.id ? null : col.id))
                        }
                      >
                        <FolderOpen className="h-3.5 w-3.5" />
                        <span>{activeCollectionId === col.id ? "Close" : "Open"}</span>
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        aria-label={`Rename ${col.name}`}
                        onClick={() => {
                          setRenamingId(col.id);
                          setRenameValue(col.name);
                        }}
                      >
                        <Pencil className="h-4 w-4 text-[#334E68]" />
                      </Button>
                      {pendingDeleteId === col.id ? (
                        <>
                          <Button
                            type="button"
                            variant="outline"
                            onClick={() => void handleDeleteCollection(col.id)}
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
                          aria-label={`Delete ${col.name}`}
                          onClick={() => setPendingDeleteId(col.id)}
                        >
                          <Trash2 className="h-4 w-4 text-[#9B2C2C]" />
                        </Button>
                      )}
                    </div>
                  </div>

                  {activeCollection?.id === col.id && (
                    <div className="border-t border-[#E2E8F0] pt-3 space-y-2">
                      {col.saved_ids.length === 0 ? (
                        <p className="text-xs text-[#334E68]">
                          No saved research in this collection yet. Use &ldquo;Add to Collection&rdquo; on the Saved Analyses tab.
                        </p>
                      ) : (
                        col.saved_ids.map((sid) => {
                          const item = cloudSaved.find((s) => s.id === sid);
                          if (!item) return null;
                          return (
                            <div
                              key={sid}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E2E8F0] bg-[#FAF8F5] px-3 py-2 text-xs"
                            >
                              <span className="font-medium text-[#102A43]">{item.query}</span>
                              <div className="flex items-center gap-2">
                                <Button
                                  type="button"
                                  variant="outline"
                                  onClick={() => {
                                    setWorkspaceState(item.query, item.filters, item.response);
                                    router.push("/analysis");
                                  }}
                                >
                                  Open
                                </Button>
                                <Button
                                  type="button"
                                  variant="ghost"
                                  onClick={async () => {
                                    await removeCollectionItemRemote(col.id, sid);
                                    setCollections((prev) =>
                                      prev.map((c) =>
                                        c.id === col.id
                                          ? { ...c, saved_ids: c.saved_ids.filter((x) => x !== sid) }
                                          : c
                                      )
                                    );
                                  }}
                                >
                                  Remove
                                </Button>
                              </div>
                            </div>
                          );
                        })
                      )}
                    </div>
                  )}
                </Card>
              ))}
            </div>
          )}
        </div>
      ) : tab === "analyses" ? (
        filteredAnalyses.length === 0 ? (
          <EmptyState
            icon={Bookmark}
            title={cloudSaved.length === 0 ? "No saved analyses yet" : "No matching saved analyses"}
            description="Click 'Save Analysis' on any search result to store it in your Supabase account."
            action={
              <Link href="/search">
                <Button type="button">Go to AI Legal Search</Button>
              </Link>
            }
          />
        ) : (
          <div className="space-y-3">
            <AnimatePresence initial={false}>
              {filteredAnalyses.map((item) => (
                <motion.div
                  key={item.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, height: 0, overflow: "hidden" }}
                  transition={MACRO_SPRING}
                >
                  <AnimatedCard>
                    <Card
                      className="flex flex-col gap-3 border-[#E2E8F0] p-5 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="space-y-1">
                        <p className="font-serif-display text-base font-semibold text-[#102A43]">
                          {item.query}
                        </p>
                        <div className="flex flex-wrap items-center gap-2 text-xs text-[#334E68]">
                          <span className="font-mono-code">Saved {new Date(item.created_at).toLocaleString()}</span>
                          <Badge>{(item.response.retrieved_cases || []).length} cases</Badge>
                        </div>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        {collections.length > 0 && (
                          <select
                            aria-label={`Add ${item.query} to collection`}
                            defaultValue=""
                            onChange={async (e) => {
                              const colId = e.target.value;
                              e.target.value = "";
                              if (!colId) return;
                              try {
                                await addCollectionItemRemote(colId, item.id);
                                setCollections((prev) =>
                                  prev.map((c) =>
                                    c.id === colId && !c.saved_ids.includes(item.id)
                                      ? { ...c, saved_ids: [...c.saved_ids, item.id] }
                                      : c
                                  )
                                );
                                setActionNotice("Added saved analysis to collection.");
                              } catch (err) {
                                setActionNotice(
                                  err instanceof Error ? err.message : "Could not add to collection."
                                );
                              }
                            }}
                            className="min-h-[38px] rounded-xl border border-[#E2E8F0] bg-white px-2.5 text-xs text-[#102A43]"
                          >
                            <option value="">+ Add to Collection</option>
                            {collections.map((c) => (
                              <option key={c.id} value={c.id} disabled={c.saved_ids.includes(item.id)}>
                                {c.name} {c.saved_ids.includes(item.id) ? "(Added)" : ""}
                              </option>
                            ))}
                          </select>
                        )}
                        <Button
                          type="button"
                          variant="outline"
                          onClick={() => {
                            setWorkspaceState(item.query, item.filters, item.response);
                            router.push("/analysis");
                          }}
                        >
                          <span>Open</span>
                          <ArrowRight className="h-3.5 w-3.5" />
                        </Button>
                        {pendingDeleteId === item.id ? (
                          <>
                            <Button
                              type="button"
                              variant="outline"
                              onClick={() => void handleDeleteSaved(item.id)}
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
                            aria-label={`Remove ${item.query}`}
                            onClick={() => setPendingDeleteId(item.id)}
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
        )
      ) : filteredCases.length === 0 ? (
        <EmptyState
          icon={Bookmark}
          title={savedCases.length === 0 ? "No saved cases yet" : "No matching saved cases"}
          description="Click 'Save' on any Case Reference Card to bookmark it for comparison or reports."
          action={
            <Link href="/search">
              <Button type="button">Go to AI Legal Search</Button>
            </Link>
          }
        />
      ) : (
        <div className="space-y-3">
          {filteredCases.map((sc) => (
            <Card
              key={sc.caseKey}
              className="flex flex-col gap-3 border-[#E2E8F0] p-5 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="space-y-1">
                <p className="font-serif-display text-base font-semibold text-[#102A43]">
                  {sc.item.case_title}
                </p>
                <div className="flex flex-wrap items-center gap-2 text-xs text-[#334E68]">
                  <span className="font-mono-code">
                    {sc.item.court} • {sc.item.date}
                  </span>
                  <OutcomeBadge outcome={sc.item.bail_outcome} />
                  <Badge variant="gold">{sc.item.crime_type}</Badge>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <Link href={`/case?ref=${encodeURIComponent(sc.caseKey)}`}>
                  <Button type="button" variant="outline">
                    <span>Open</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
                {pendingDeleteId === sc.caseKey ? (
                  <>
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => {
                        removeSavedCase(sc.caseKey);
                        setPendingDeleteId(null);
                      }}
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
                    aria-label={`Remove ${sc.item.case_title}`}
                    onClick={() => setPendingDeleteId(sc.caseKey)}
                  >
                    <Trash2 className="h-4 w-4 text-[#9B2C2C]" />
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      <DisclaimerFooter />
    </div>
  );
}
