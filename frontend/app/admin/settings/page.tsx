"use client";

import React, { useEffect, useState } from "react";
import { Save, Loader2, SlidersHorizontal } from "lucide-react";
import { api, type SystemSettingsResponse, type ApiError } from "@/lib/api";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { cn } from "@/lib/utils";

export default function AdminSettingsPage() {
  const [settings, setSettings] = useState<SystemSettingsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  // Editable fields
  const [chunkingTarget, setChunkingTarget] = useState(400);
  const [chunkingMax, setChunkingMax] = useState(600);
  const [chunkingOverlap, setChunkingOverlap] = useState(60);
  const [retrievalTopK, setRetrievalTopK] = useState(50);
  const [rerankTopN, setRerankTopN] = useState(10);
  const [maxSources, setMaxSources] = useState(10);
  const [queryRewriting, setQueryRewriting] = useState(true);
  const [reranker, setReranker] = useState(true);
  const [cacheTtl, setCacheTtl] = useState(86400);
  const [embeddingBatch, setEmbeddingBatch] = useState(100);
  const [costLimit, setCostLimit] = useState<number | null>(null);
  const [maxUploadSize, setMaxUploadSize] = useState(100);

  useEffect(() => {
    async function load() {
      try {
        const data = await api.get<SystemSettingsResponse>("/admin/settings");
        setSettings(data);
        setChunkingTarget(data.chunking_target_tokens);
        setChunkingMax(data.chunking_max_tokens);
        setChunkingOverlap(data.chunking_overlap_tokens);
        setRetrievalTopK(data.retrieval_top_k);
        setRerankTopN(data.rerank_top_n);
        setMaxSources(data.max_sources);
        setQueryRewriting(data.enable_query_rewriting);
        setReranker(data.enable_reranker);
        setCacheTtl(data.cache_ttl_seconds);
        setEmbeddingBatch(data.embedding_batch_size);
        setCostLimit(data.cost_limit_usd);
        setMaxUploadSize(data.max_upload_size_mb);
      } catch (err) {
        setError((err as ApiError).detail || "Failed to load system settings");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    setSuccess(false);
    try {
      await api.patch("/admin/settings", {
        chunking_target_tokens: chunkingTarget,
        chunking_max_tokens: chunkingMax,
        chunking_overlap_tokens: chunkingOverlap,
        retrieval_top_k: retrievalTopK,
        rerank_top_n: rerankTopN,
        max_sources: maxSources,
        enable_query_rewriting: queryRewriting,
        enable_reranker: reranker,
        cache_ttl_seconds: cacheTtl,
        embedding_batch_size: embeddingBatch,
        cost_limit_usd: costLimit,
        max_upload_size_mb: maxUploadSize,
      });
      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setError((err as ApiError).detail || "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSkeleton variant="card" count={4} />;

  const settingGroups = [
    {
      title: "Chunking",
      description: "Configure how documents are split into chunks",
      fields: [
        { label: "Target Tokens", value: chunkingTarget, onChange: setChunkingTarget, min: 100, max: 2000 },
        { label: "Max Tokens", value: chunkingMax, onChange: setChunkingMax, min: 200, max: 4000 },
        { label: "Overlap Tokens", value: chunkingOverlap, onChange: setChunkingOverlap, min: 0, max: 200 },
      ],
    },
    {
      title: "Retrieval",
      description: "Retrieval and reranking configuration",
      fields: [
        { label: "Top K Results", value: retrievalTopK, onChange: setRetrievalTopK, min: 10, max: 200 },
        { label: "Rerank Top N", value: rerankTopN, onChange: setRerankTopN, min: 3, max: 50 },
        { label: "Max Sources per Answer", value: maxSources, onChange: setMaxSources, min: 1, max: 20 },
      ],
    },
    {
      title: "Performance",
      description: "Caching and batching parameters",
      fields: [
        { label: "Cache TTL (seconds)", value: cacheTtl, onChange: setCacheTtl, min: 0, max: 604800 },
        { label: "Embedding Batch Size", value: embeddingBatch, onChange: setEmbeddingBatch, min: 10, max: 500 },
        { label: "Max Upload Size (MB)", value: maxUploadSize, onChange: setMaxUploadSize, min: 1, max: 500 },
      ],
    },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
          <SlidersHorizontal className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">System Settings</h1>
          <p className="text-sm text-muted-foreground">
            Configure RAG pipeline parameters. Changes take effect on next request.
          </p>
        </div>
      </div>

      {error && <ErrorCard message={error} />}
      {success && (
        <div className="rounded-lg bg-success/10 px-4 py-3 text-sm font-medium text-success animate-fade-in">
          ✓ System settings saved successfully
        </div>
      )}

      {settingGroups.map((group) => (
        <div key={group.title} className="rounded-xl border border-border bg-card">
          <div className="border-b border-border px-6 py-4">
            <h3 className="text-sm font-semibold text-foreground">{group.title}</h3>
            <p className="text-xs text-muted-foreground mt-0.5">{group.description}</p>
          </div>
          <div className="divide-y divide-border">
            {group.fields.map((field) => (
              <div key={field.label} className="flex items-center justify-between px-6 py-4">
                <span className="text-sm font-medium text-foreground">{field.label}</span>
                <input
                  type="number"
                  value={field.value}
                  onChange={(e) => field.onChange(Number(e.target.value))}
                  min={field.min}
                  max={field.max}
                  className="w-28 rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground text-right focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
                />
              </div>
            ))}
          </div>
        </div>
      ))}

      {/* Feature toggles */}
      <div className="rounded-xl border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-semibold text-foreground">Feature Flags</h3>
          <p className="text-xs text-muted-foreground mt-0.5">Enable or disable pipeline features</p>
        </div>
        <div className="divide-y divide-border">
          {[
            { label: "Query Rewriting", value: queryRewriting, onChange: setQueryRewriting, desc: "Generate 3 query variants for improved retrieval" },
            { label: "Cross-Encoder Reranking", value: reranker, onChange: setReranker, desc: "Use sentence-transformer model for result reranking" },
          ].map((toggle) => (
            <div key={toggle.label} className="flex items-center justify-between px-6 py-4">
              <div>
                <p className="text-sm font-medium text-foreground">{toggle.label}</p>
                <p className="text-xs text-muted-foreground mt-0.5">{toggle.desc}</p>
              </div>
              <button
                onClick={() => toggle.onChange(!toggle.value)}
                className={cn(
                  "relative h-6 w-11 rounded-full transition-colors",
                  toggle.value ? "bg-primary" : "bg-muted"
                )}
              >
                <span className={cn("absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow-sm transition-transform", toggle.value && "translate-x-5")} />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Cost limit */}
      <div className="rounded-xl border border-border bg-card">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-semibold text-foreground">Cost Control</h3>
        </div>
        <div className="flex items-center justify-between px-6 py-4">
          <div>
            <p className="text-sm font-medium text-foreground">Cost Limit (USD)</p>
            <p className="text-xs text-muted-foreground mt-0.5">
              System will reject requests when cumulative costs exceed this amount. Set to 0 for no limit.
            </p>
          </div>
          <input
            type="number"
            value={costLimit ?? 0}
            onChange={(e) => setCostLimit(Number(e.target.value) || null)}
            min={0}
            step={0.01}
            className="w-28 rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground text-right focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
          />
        </div>
      </div>

      <div className="flex justify-end">
        <button
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 disabled:opacity-60"
        >
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          Save Settings
        </button>
      </div>
    </div>
  );
}
