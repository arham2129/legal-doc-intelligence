"use client";

import React, { useState } from "react";
import { Bug, Search, ChevronDown, ChevronRight } from "lucide-react";
import { api, type ApiError } from "@/lib/api";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { cn } from "@/lib/utils";

interface DebugData {
  query_id: string;
  original_query: string;
  query_variants: string[];
  stages: Record<string, unknown>;
  timings: Record<string, unknown>;
  cost: Record<string, unknown>;
}

export default function AdminDebugPage() {
  const [queryId, setQueryId] = useState("");
  const [debug, setDebug] = useState<DebugData | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedKeys, setExpandedKeys] = useState<Set<string>>(new Set());

  const handleSearch = async () => {
    if (!queryId.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.get<DebugData>(`/query/debug/${queryId}`);
      setDebug(data);
    } catch (err) {
      setError((err as ApiError).detail || "Debug lookup failed");
    } finally {
      setLoading(false);
    }
  };

  const toggleKey = (key: string) => {
    const next = new Set(expandedKeys);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    setExpandedKeys(next);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Pipeline Debug</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Inspect full pipeline trace for any query by ID
        </p>
      </div>

      <div className="rounded-xl border border-border bg-card p-1.5">
        <div className="flex items-center gap-2">
          <Bug className="ml-3 h-5 w-5 text-muted-foreground" />
          <input
            type="text"
            value={queryId}
            onChange={(e) => setQueryId(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSearch()}
            placeholder="Enter query ID to inspect..."
            className="flex-1 bg-transparent px-2 py-3 text-sm text-foreground placeholder:text-muted-foreground focus:outline-none font-mono"
          />
          <button
            onClick={handleSearch}
            disabled={loading}
            className="flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 disabled:opacity-50"
          >
            {loading ? (
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent" />
            ) : (
              <Search className="h-4 w-4" />
            )}
            Inspect
          </button>
        </div>
      </div>

      {error && <ErrorCard message={error} />}

      {debug && (
        <div className="space-y-4">
          {/* Query info */}
          <div className="rounded-xl border border-border bg-card p-6">
            <h3 className="text-sm font-semibold text-foreground mb-3">Query Details</h3>
            <div className="space-y-2">
              <div className="flex gap-3">
                <span className="text-xs font-medium text-muted-foreground w-24">Query ID</span>
                <span className="text-xs font-mono text-foreground">{debug.query_id}</span>
              </div>
              <div className="flex gap-3">
                <span className="text-xs font-medium text-muted-foreground w-24">Original</span>
                <span className="text-sm text-foreground">{debug.original_query}</span>
              </div>
              <div className="flex gap-3">
                <span className="text-xs font-medium text-muted-foreground w-24">Variants</span>
                <div className="flex flex-wrap gap-1.5">
                  {debug.query_variants.map((v, i) => (
                    <span key={i} className="rounded-full bg-primary/10 px-2.5 py-0.5 text-xs text-primary">
                      {v}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Pipeline stages as expandable JSON */}
          {["stages", "timings", "cost"].map((section) => {
            const data = debug[section as keyof DebugData] as Record<string, unknown>;
            if (!data || typeof data !== "object") return null;
            return (
              <div key={section} className="rounded-xl border border-border bg-card overflow-hidden">
                <button
                  onClick={() => toggleKey(section)}
                  className="flex w-full items-center gap-3 px-6 py-4 text-left hover:bg-muted/20 transition-colors"
                >
                  {expandedKeys.has(section) ? (
                    <ChevronDown className="h-4 w-4 text-muted-foreground" />
                  ) : (
                    <ChevronRight className="h-4 w-4 text-muted-foreground" />
                  )}
                  <span className="text-sm font-semibold text-foreground capitalize">{section}</span>
                  <span className="text-xs text-muted-foreground">
                    ({Object.keys(data).length} entries)
                  </span>
                </button>
                {expandedKeys.has(section) && (
                  <div className="border-t border-border bg-muted/10 px-6 py-4">
                    <pre className="text-xs font-mono text-foreground/80 overflow-x-auto whitespace-pre-wrap">
                      {JSON.stringify(data, null, 2)}
                    </pre>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
