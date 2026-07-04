/**
 * Typed fetch wrapper for backend API.
 *
 * Handles JWT headers, token refresh, and structured error responses.
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface ApiError {
  detail: string;
  code?: string;
}

class ApiClient {
  private refreshTokenPromise: Promise<boolean> | null = null;
  private getToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem("access_token");
  }

  private getHeaders(): HeadersInit {
    const headers: HeadersInit = {
      "Content-Type": "application/json",
    };
    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }
    return headers;
  }

  async request<T>(
    path: string,
    options: RequestInit = {}
  ): Promise<T> {
    // ── DEMO MODE INTERCEPTOR ──
    if (typeof window !== "undefined" && window.localStorage.getItem("LEGAL_RAG_DEMO") === "true") {
      const { handleMockRoute } = await import("./mock-data");
      const mockResult = handleMockRoute(path, options);
      if (mockResult) {
        // Simulate network delay
        await new Promise((r) => setTimeout(r, 600));
        return mockResult as T;
      }
      // Mock successful empty responses for actions in demo mode
      if (options.method === "POST" || options.method === "DELETE" || options.method === "PATCH") {
        await new Promise((r) => setTimeout(r, 600));
        return {} as T;
      }
    }

    const url = `${API_URL}${path}`;
    const response = await fetch(url, {
      ...options,
      headers: {
        ...this.getHeaders(),
        ...options.headers,
      },
      credentials: "include",
    });

    if (!response.ok) {
      let errorData: any;
      try {
        errorData = await response.json();
      } catch {
        errorData = { detail: `HTTP ${response.status}`, code: "UNKNOWN_ERROR" };
      }

      // FastAPI validation errors return detail as an array
      let detailMsg = "Unknown error";
      if (typeof errorData.detail === "string") {
        detailMsg = errorData.detail;
      } else if (Array.isArray(errorData.detail)) {
        detailMsg = errorData.detail
          .map((e: any) => `${e.loc?.slice(-1)?.[0] || 'Field'}: ${e.msg}`)
          .join(", ");
      }

      const error: ApiError = {
        detail: detailMsg,
        code: errorData.code || "API_ERROR",
      };

      // If 401, try refresh
      if (response.status === 401 && path !== "/auth/refresh") {
        if (!this.refreshTokenPromise) {
          this.refreshTokenPromise = this.refreshToken();
        }
        const refreshed = await this.refreshTokenPromise;
        if (refreshed) {
          return this.request(path, options);
        }
      }

      throw error;
    }

    return response.json();
  }

  async get<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "GET" });
  }

  async post<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async patch<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "PATCH",
      body: body ? JSON.stringify(body) : undefined,
    });
  }

  async delete<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "DELETE" });
  }

  async upload<T>(path: string, file: File): Promise<T> {
    // ── DEMO MODE INTERCEPTOR ──
    if (typeof window !== "undefined" && window.localStorage.getItem("LEGAL_RAG_DEMO") === "true") {
      await new Promise((r) => setTimeout(r, 800)); // Simulate upload
      return { document_id: `mock-uploaded-${Date.now()}` } as T;
    }

    const formData = new FormData();
    formData.append("file", file);

    const url = `${API_URL}${path}`;
    const token = this.getToken();
    const headers: HeadersInit = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(url, {
      method: "POST",
      headers,
      body: formData,
      credentials: "include",
    });

    if (!response.ok) {
      const error: ApiError = await response.json().catch(() => ({
        detail: `Upload failed: HTTP ${response.status}`,
        code: "UPLOAD_ERROR",
      }));
      throw error;
    }

    return response.json();
  }

  private async refreshToken(): Promise<boolean> {
    try {
      const response = await fetch(`${API_URL}/auth/refresh`, {
        method: "POST",
        credentials: "include",
      });

      if (!response.ok) return false;

      const data = await response.json();
      if (data.access_token) {
        localStorage.setItem("access_token", data.access_token);
        return true;
      }
      return false;
    } catch {
      return false;
    } finally {
      this.refreshTokenPromise = null;
    }
  }
}

export const api = new ApiClient();

// Common API types
export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface DocumentResponse {
  id: string;
  title: string;
  filename_original: string;
  page_count: number | null;
  status: string;
  error_message: string | null;
  file_size_bytes: number | null;
  mime_type: string | null;
  created_at: string;
  updated_at: string;
  chunk_count: number;
}

export interface DocumentListResponse {
  documents: DocumentResponse[];
  total: number;
}

export interface QueryResponse {
  query_id: string;
  answer: string;
  sources: SourceInfo[];
  query_variants: string[];
  timings: TimingsInfo;
  cost: CostInfo;
  cached: boolean;
}

export interface SourceInfo {
  index: number;
  chunk_id: string;
  document_id: string;
  document_title: string;
  section_heading: string | null;
  page_numbers: number[] | null;
  text_excerpt: string;
  relevance_score: number;
}

export interface TimingsInfo {
  query_rewrite_ms: number;
  faiss_search_ms: number;
  bm25_search_ms: number;
  rrf_merge_ms: number;
  rerank_ms: number;
  generation_ms: number;
  total_ms: number;
}

export interface CostInfo {
  embedding_usd: number;
  generation_usd: number;
  total_usd: number;
}

export interface AdminStatsResponse {
  total_documents: number;
  total_chunks: number;
  documents_processing: number;
  documents_failed: number;
  total_queries: number;
  total_users: number;
}

export interface CostSummaryResponse {
  period: string;
  ocr_cost_usd: number;
  embedding_cost_usd: number;
  generation_cost_usd: number;
  total_cost_usd: number;
  avg_cost_per_document_usd: number;
  avg_cost_per_query_usd: number;
  documents_processed: number;
  queries_served: number;
}

export interface UserSettingsResponse {
  default_max_sources: number;
  theme: string;
  notify_ingestion_complete: boolean;
}

export interface SystemSettingsResponse {
  chunking_target_tokens: number;
  chunking_max_tokens: number;
  chunking_overlap_tokens: number;
  retrieval_top_k: number;
  rerank_top_n: number;
  max_sources: number;
  enable_query_rewriting: boolean;
  enable_reranker: boolean;
  cache_ttl_seconds: number;
  embedding_batch_size: number;
  cost_limit_usd: number | null;
  max_upload_size_mb: number;
  allowed_mime_types: string[];
}
