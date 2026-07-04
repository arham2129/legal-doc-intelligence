"use client";

import React, { useState } from "react";
import { Search, Send, FileText, Clock, DollarSign, Zap, ChevronRight, Sparkles } from "lucide-react";
import { api, type QueryResponse, type ApiError } from "@/lib/api";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { cn } from "@/lib/utils";

const SUGGESTIONS = [
  "What are the payment terms for TechCorp?",
  "Can the agreement be terminated if they don't pay?",
  "What are the indemnification provisions?",
  "What are the confidentiality obligations?",
];

export default function QueryPage() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [errorCode, setErrorCode] = useState<string | null>(null);

  const handleQuery = async (q?: string) => {
    const queryText = q || question;
    if (!queryText.trim()) return;

    setLoading(true);
    setError(null);
    setErrorCode(null);

    try {
      const data = await api.post<QueryResponse>("/query", {
        question: queryText,
        max_sources: 10,
      });
      setResult(data);
    } catch (err) {
      const e = err as ApiError;
      setError(e.detail || "Query failed");
      setErrorCode(e.code || null);
    } finally {
      setLoading(false);
    }
  };

  const isNotConfigured = errorCode === "LLM_NOT_CONFIGURED";

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Query</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Ask questions about your legal documents and get cited answers
        </p>
      </div>

      {/* Not configured banner */}
      {isNotConfigured && (
        <div className="rounded-xl border border-warning/30 bg-warning/5 px-6 py-4 flex items-start gap-3">
          <Sparkles className="h-5 w-5 text-warning mt-0.5" />
          <div>
            <p className="text-sm font-medium text-foreground">AI features not configured</p>
            <p className="text-sm text-muted-foreground">
              To use AI-powered search, configure your Gemini API key in environment variables.
            </p>
          </div>
        </div>
      )}

      {/* Query input */}
      <div className="rounded-xl border border-border bg-card p-1.5 shadow-sm focus-within:ring-2 focus-within:ring-primary/20 focus-within:border-primary transition-all">
        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
          <div className="flex items-center flex-1 px-2">
            <Search className="h-5 w-5 shrink-0 text-muted-foreground mr-2" />
            <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleQuery()}
            placeholder="Ask a question about your documents..."
            className="w-full bg-transparent py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none"
          />
          </div>
          <button
            onClick={() => handleQuery()}
            disabled={loading || !question.trim()}
            className="flex items-center justify-center shrink-0 w-full sm:w-auto gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 active:scale-[0.98] disabled:opacity-50 disabled:cursor-not-allowed disabled:active:scale-100"
          >
            {loading ? (
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
            ) : (
              <Send className="h-4 w-4" />
            )}
            Ask
          </button>
        </div>
      </div>

      {/* Suggestions */}
      {!result && !loading && (
        <div className="text-center py-8">
          <p className="text-sm font-medium text-muted-foreground mb-4">Try asking:</p>
          <div className="flex flex-wrap justify-center gap-2">
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => { setQuestion(s); handleQuery(s); }}
                className="rounded-full border border-border bg-card px-4 py-2 text-sm text-foreground transition-all hover:border-primary/50 hover:bg-primary/5 active:scale-[0.98]"
              >
                {s}
              </button>
            ))}
          </div>
        </div>
      )}

      {error && !isNotConfigured && <ErrorCard message={error} code={errorCode || undefined} />}

      {/* Results */}
      {result && (
        <div className="space-y-6 animate-slide-in-left">
          {/* Answer */}
          <div className="rounded-xl border border-border bg-card p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-foreground">Answer</h3>
              <div className="flex items-center gap-3">
                {result.cached && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-blue-500/10 px-2.5 py-0.5 text-xs font-medium text-blue-500">
                    <Zap className="h-3 w-3" /> Cached
                  </span>
                )}
                <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium text-muted-foreground">
                  <DollarSign className="h-3 w-3" /> ${result.cost.total_usd.toFixed(4)}
                </span>
              </div>
            </div>
            <div className="prose prose-sm max-w-none text-foreground/90 dark:prose-invert">
              {result.answer.split(/(\[Source \d+\])/).map((part, i) => {
                const match = part.match(/\[Source (\d+)\]/);
                if (match) {
                  return (
                    <span
                      key={i}
                      className="inline-flex items-center rounded bg-primary/10 px-1.5 py-0.5 text-xs font-medium text-primary cursor-pointer hover:bg-primary/20 transition-colors mx-0.5"
                    >
                      {match[1]}
                    </span>
                  );
                }
                return <span key={i}>{part}</span>;
              })}
            </div>
          </div>

          {/* Timing bar */}
          <div className="rounded-xl border border-border bg-card p-6">
            <h3 className="text-sm font-semibold text-foreground mb-3">Pipeline Timing</h3>
            <div className="flex items-center gap-1 overflow-hidden rounded-lg h-8">
              {[
                { label: "Rewrite", ms: result.timings.query_rewrite_ms, color: "bg-blue-500" },
                { label: "FAISS", ms: result.timings.faiss_search_ms, color: "bg-emerald-500" },
                { label: "BM25", ms: result.timings.bm25_search_ms, color: "bg-amber-500" },
                { label: "Rerank", ms: result.timings.rerank_ms, color: "bg-purple-500" },
                { label: "Generate", ms: result.timings.generation_ms, color: "bg-rose-500" },
              ].filter(s => s.ms > 0).map((stage) => {
                const pct = Math.max((stage.ms / result.timings.total_ms) * 100, 3);
                return (
                  <div
                    key={stage.label}
                    className={cn("relative h-full flex items-center justify-center text-[10px] font-medium text-white overflow-hidden whitespace-nowrap text-ellipsis px-1", stage.color)}
                    style={{ width: `${pct}%` }}
                    title={`${stage.label}: ${stage.ms}ms`}
                  >
                    <span className="truncate">{pct > 8 && `${stage.label} ${stage.ms}ms`}</span>
                  </div>
                );
              })}
            </div>
            <p className="mt-2 text-xs text-muted-foreground text-right">
              Total: {result.timings.total_ms}ms
            </p>
          </div>

          {/* Sources */}
          <div>
            <h3 className="text-sm font-semibold text-foreground mb-3">
              Sources ({result.sources.length})
            </h3>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {result.sources.map((source) => (
                <div
                  key={source.chunk_id}
                  className="rounded-xl border border-border bg-card p-4 transition-all hover:shadow-sm hover:border-primary/30"
                >
                  <div className="flex items-start gap-3">
                    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-primary text-xs font-bold text-primary-foreground">
                      {source.index}
                    </span>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-foreground truncate">
                        {source.document_title}
                      </p>
                      {source.section_heading && (
                        <p className="text-xs text-primary mt-0.5">{source.section_heading}</p>
                      )}
                      <div className="flex items-center gap-2 mt-1 text-xs text-muted-foreground">
                        {source.page_numbers?.length && (
                          <span>Pages {source.page_numbers.join(", ")}</span>
                        )}
                        <span className="inline-flex items-center gap-1">
                          Score: {(source.relevance_score * 100).toFixed(0)}%
                        </span>
                      </div>
                      <p className="mt-2 text-xs text-muted-foreground line-clamp-3">
                        {source.text_excerpt}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
