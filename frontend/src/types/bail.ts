export interface RetrievalFilters {
  crime_type?: string;
  bail_outcome?: string;
  bail_type?: string;
  court?: string;
}

export interface AnalyzeRequest {
  query: string;
  filters?: RetrievalFilters;
  k?: number;
}

export interface RetrievedCase {
  case_id: string;
  chunk_id?: string;
  case_title: string;
  court: string;
  region: string;
  date: string;
  crime_type: string;
  bail_type: string;
  bail_outcome: string;
  bail_cancellation_case: boolean;
  ipc_sections: string;
  bns_mapped_sections: string;
  bnss_mapped_sections: string;
  special_laws: string;
  prior_cases: string;
  chunk_text: string;
  rrf_score: number;
  document_type?: string;
  source_url?: string | null;
  source_authority?: string | null;
  page_start?: number | null;
  page_end?: number | null;
  source_hash?: string | null;
  source_doc_hash?: string | null;
  verification_status?: string | null;
}

export interface TraceStage {
  id: string;
  label: string;
  status: "completed" | "running" | "failed" | "skipped" | "pending";
  detail?: string | null;
}

export interface RetrievalTraceInfo {
  total_passages?: number | null;
  unique_cases?: number | null;
  semantic_status?: string | null;
  keyword_status?: string | null;
  filters_applied?: Record<string, unknown>;
  retry_attempted?: boolean;
  deduplicated_passages?: number | null;
}

export interface EvidenceTraceInfo {
  status: "sufficient" | "weak" | "insufficient";
  explanation?: string | null;
  retry_attempted?: boolean;
  proceeded_to_generation?: boolean;
  abstained?: boolean;
}

export interface CitationAuditTraceInfo {
  references_checked?: number | null;
  references_matched?: number | null;
  unsupported_removed?: number | null;
  audit_status?: string | null;
  failure_explanation?: string | null;
}

export interface AgentTrace {
  sub_queries_executed: string[];
  retry_fired: boolean;
  retry_reason?: string | null;
  coverage_status: "sufficient" | "weak" | "insufficient";
  retrieved_case_count: number;
  verified_citation_count: number;
  guardrail_status: "passed" | "redacted" | "fallback" | "abstained";
  stages?: TraceStage[] | null;
  retrieval_info?: RetrievalTraceInfo | null;
  evidence_info?: EvidenceTraceInfo | null;
  citation_audit?: CitationAuditTraceInfo | null;
  user_message?: string | null;
}

export interface AnalyzeResponse {
  status: "ok" | "fallback" | "no_match" | "blocked" | "abstained";
  query: string;
  block_reason?: string | null;
  thematic_summary?: string | null;
  cited_cases: string[];
  statutory_notice?: string | null;
  retrieved_cases: RetrievedCase[];
  active_filters: Record<string, unknown>;
  no_match_message?: string | null;
  suggested_relaxations: string[];
  fallback_reason?: string | null;
  guardrail_audit?: {
    removed_citations: string[];
    statistical_sanitized: boolean;
    judge_commentary_suppressed: boolean;
  } | null;
  disclaimer?: string | null;
  agent_trace?: AgentTrace | null;
}
