import { getApiBaseUrl } from "@/lib/api";
import { getStoredAuthSession } from "@/lib/auth";
import type { AnalyzeResponse, RetrievalFilters } from "@/types/bail";

export interface CloudSavedResearchItem {
  id: string;
  user_id: string;
  query: string;
  filters: RetrievalFilters;
  response: AnalyzeResponse;
  created_at: string;
}

export interface CloudHistoryItem {
  id: string;
  user_id: string;
  query: string;
  filters: RetrievalFilters;
  result_count: number;
  status: string;
  created_at: string;
}

export interface CloudCollectionItem {
  id: string;
  user_id: string;
  name: string;
  created_at: string;
  saved_ids: string[];
}

export class ResearchApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const session = getStoredAuthSession();
  const token = session?.access_token;
  if (!token) {
    throw new ResearchApiError(401, "Authentication required.");
  }

  const res = await fetch(`${getApiBaseUrl()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(init.headers || {}),
    },
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ResearchApiError(
      res.status,
      typeof data?.detail === "string"
        ? data.detail
        : `Request failed with HTTP ${res.status}`
    );
  }
  return data as T;
}

export async function fetchSavedResearch(): Promise<CloudSavedResearchItem[]> {
  const data = await apiFetch<{ items: CloudSavedResearchItem[] }>("/api/saved");
  return data.items || [];
}

export async function createSavedResearchRemote(
  query: string,
  filters: RetrievalFilters,
  response: AnalyzeResponse
): Promise<CloudSavedResearchItem> {
  const data = await apiFetch<{ item: CloudSavedResearchItem }>("/api/saved", {
    method: "POST",
    body: JSON.stringify({ query, filters, response }),
  });
  return data.item;
}

export async function deleteSavedResearchRemote(id: string): Promise<void> {
  await apiFetch(`/api/saved/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function fetchResearchHistory(): Promise<CloudHistoryItem[]> {
  const data = await apiFetch<{ items: CloudHistoryItem[] }>("/api/history");
  return data.items || [];
}

export async function createResearchHistoryRemote(
  query: string,
  filters: RetrievalFilters,
  result_count: number,
  status: string
): Promise<CloudHistoryItem> {
  const data = await apiFetch<{ item: CloudHistoryItem }>("/api/history", {
    method: "POST",
    body: JSON.stringify({ query, filters, result_count, status }),
  });
  return data.item;
}

export async function deleteResearchHistoryRemote(id: string): Promise<void> {
  await apiFetch(`/api/history/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function clearResearchHistoryRemote(): Promise<void> {
  await apiFetch("/api/history", { method: "DELETE" });
}

export async function fetchCollections(): Promise<CloudCollectionItem[]> {
  const data = await apiFetch<{ items: CloudCollectionItem[] }>("/api/collections");
  return data.items || [];
}

export async function createCollectionRemote(name: string): Promise<CloudCollectionItem> {
  const data = await apiFetch<{ item: CloudCollectionItem }>("/api/collections", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
  return data.item;
}

export async function renameCollectionRemote(
  id: string,
  name: string
): Promise<CloudCollectionItem> {
  const data = await apiFetch<{ item: CloudCollectionItem }>(
    `/api/collections/${encodeURIComponent(id)}`,
    {
      method: "PATCH",
      body: JSON.stringify({ name }),
    }
  );
  return data.item;
}

export async function deleteCollectionRemote(id: string): Promise<void> {
  await apiFetch(`/api/collections/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export async function addCollectionItemRemote(
  collectionId: string,
  savedId: string
): Promise<void> {
  await apiFetch(`/api/collections/${encodeURIComponent(collectionId)}/items`, {
    method: "POST",
    body: JSON.stringify({ saved_id: savedId }),
  });
}

export async function removeCollectionItemRemote(
  collectionId: string,
  savedId: string
): Promise<void> {
  await apiFetch(
    `/api/collections/${encodeURIComponent(collectionId)}/items/${encodeURIComponent(savedId)}`,
    { method: "DELETE" }
  );
}
