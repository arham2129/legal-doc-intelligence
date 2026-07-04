"use client";

import React, { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { FileText, Layers, Hash, BookOpen, ChevronDown, ChevronRight, ArrowLeft } from "lucide-react";
import { api, type DocumentResponse, type ApiError } from "@/lib/api";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { cn } from "@/lib/utils";

interface ChunkData {
  id: string;
  text: string;
  section_heading: string | null;
  page_numbers: number[] | null;
  clause_reference: string | null;
  token_count: number;
  chunk_index: number;
}

export default function DocumentDetailPage() {
  const params = useParams();
  const router = useRouter();
  const docId = params.id as string;
  const [doc, setDoc] = useState<DocumentResponse | null>(null);
  const [chunks, setChunks] = useState<ChunkData[]>([]);
  const [loading, setLoading] = useState(true);
  const [chunksLoading, setChunksLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "chunks">("overview");
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set());

  useEffect(() => {
    async function load() {
      try {
        const data = await api.get<DocumentResponse>(`/documents/${docId}`);
        setDoc(data);
      } catch (err) {
        setError((err as ApiError).detail || "Failed to load document");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [docId]);

  // Fetch chunks lazily when switching to the chunks tab
  useEffect(() => {
    if (activeTab !== "chunks" || chunks.length > 0) return;
    async function loadChunks() {
      setChunksLoading(true);
      try {
        const data = await api.get<ChunkData[]>(`/documents/${docId}/chunks`);
        setChunks(data);
      } catch {
        // Non-fatal — chunks tab will just show empty
      } finally {
        setChunksLoading(false);
      }
    }
    loadChunks();
  }, [activeTab, docId, chunks.length]);

  if (loading) return <LoadingSkeleton variant="card" count={3} />;
  if (error) return <ErrorCard message={error} />;
  if (!doc) return null;

  // Group chunks by section
  const sectionMap = new Map<string, ChunkData[]>();
  chunks.forEach((c) => {
    const key = c.section_heading || "Ungrouped";
    if (!sectionMap.has(key)) sectionMap.set(key, []);
    sectionMap.get(key)!.push(c);
  });

  const toggleSection = (key: string) => {
    const next = new Set(expandedSections);
    if (next.has(key)) next.delete(key);
    else next.add(key);
    setExpandedSections(next);
  };

  const statusColor: Record<string, string> = {
    QUEUED: "bg-warning/10 text-warning",
    PROCESSING: "bg-blue-500/10 text-blue-500",
    COMPLETED: "bg-success/10 text-success",
    FAILED: "bg-destructive/10 text-destructive",
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Back link */}
      <button
        onClick={() => router.back()}
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to documents
      </button>

      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary/10">
            <FileText className="h-6 w-6 text-primary" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-foreground">{doc.title}</h1>
            <div className="mt-1 flex items-center gap-3 text-sm text-muted-foreground">
              <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", statusColor[doc.status])}>
                {doc.status}
              </span>
              {doc.page_count && <span>{doc.page_count} pages</span>}
              {doc.file_size_bytes && <span>{(doc.file_size_bytes / 1024 / 1024).toFixed(1)} MB</span>}
              <span>{new Date(doc.created_at).toLocaleDateString()}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 border-b border-border">
        {(["overview", "chunks"] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={cn(
              "px-4 py-2.5 text-sm font-medium transition-all border-b-2",
              activeTab === tab
                ? "border-primary text-primary"
                : "border-transparent text-muted-foreground hover:text-foreground"
            )}
          >
            {tab === "overview" ? "Overview" : `Chunks (${doc.chunk_count})`}
          </button>
        ))}
      </div>

      {/* Overview tab */}
      {activeTab === "overview" && (
        <div className="rounded-xl border border-border bg-card p-6">
          <h3 className="text-sm font-semibold text-foreground mb-4">Document Metadata</h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[
              { label: "Original Filename", value: doc.filename_original },
              { label: "MIME Type", value: doc.mime_type || "—" },
              { label: "Page Count", value: doc.page_count?.toString() || "—" },
              { label: "Chunks", value: doc.chunk_count.toString() },
              { label: "File Size", value: doc.file_size_bytes ? `${(doc.file_size_bytes / 1024 / 1024).toFixed(2)} MB` : "—" },
              { label: "Status", value: doc.status },
              { label: "Uploaded", value: new Date(doc.created_at).toLocaleString() },
              { label: "Last Updated", value: new Date(doc.updated_at).toLocaleString() },
            ].map((item) => (
              <div key={item.label} className="rounded-lg bg-muted/30 px-4 py-3">
                <p className="text-xs font-medium text-muted-foreground">{item.label}</p>
                <p className="mt-1 text-sm font-medium text-foreground">{item.value}</p>
              </div>
            ))}
          </div>
          {doc.error_message && (
            <div className="mt-4 rounded-lg bg-destructive/10 p-4">
              <p className="text-sm font-medium text-destructive">Error</p>
              <p className="mt-1 text-sm text-destructive/80">{doc.error_message}</p>
            </div>
          )}
        </div>
      )}

      {/* Chunks tab */}
      {activeTab === "chunks" && (
        <div className="rounded-xl border border-border bg-card">
          {chunksLoading ? (
            <div className="p-6">
              <LoadingSkeleton variant="table" count={5} />
            </div>
          ) : doc?.chunk_count === 0 || chunks.length === 0 ? (
            <div className="p-8 text-center">
              <Layers className="mx-auto h-10 w-10 text-muted-foreground" />
              <p className="mt-3 text-sm font-medium text-foreground">No chunks yet</p>
              <p className="mt-1 text-xs text-muted-foreground">
                Chunks will appear after ingestion completes
              </p>
            </div>
          ) : (
            <div className="divide-y divide-border">
              <div className="px-6 py-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground bg-muted/30">
                Section → Chunks with details
              </div>
              {Array.from(sectionMap.entries()).map(([section, sectionChunks]) => (
                <div key={section}>
                  <button
                    onClick={() => toggleSection(section)}
                    className="flex w-full items-center gap-3 px-6 py-3 text-left hover:bg-muted/20 transition-colors"
                  >
                    {expandedSections.has(section) ? (
                      <ChevronDown className="h-4 w-4 text-muted-foreground" />
                    ) : (
                      <ChevronRight className="h-4 w-4 text-muted-foreground" />
                    )}
                    <BookOpen className="h-4 w-4 text-primary" />
                    <span className="text-sm font-medium text-foreground">{section}</span>
                    <span className="text-xs text-muted-foreground">({sectionChunks.length} chunks)</span>
                  </button>
                  {expandedSections.has(section) && (
                    <div className="border-t border-border bg-muted/10">
                      {sectionChunks.map((chunk) => (
                        <div key={chunk.id} className="border-b border-border/50 px-10 py-3 last:border-0">
                          <div className="flex items-center gap-3 text-xs text-muted-foreground">
                            <Hash className="h-3 w-3" />
                            <span>Chunk {chunk.chunk_index}</span>
                            <span>•</span>
                            <span>{chunk.token_count} tokens</span>
                            {chunk.page_numbers?.length && (
                              <>
                                <span>•</span>
                                <span>Pages {chunk.page_numbers.join(", ")}</span>
                              </>
                            )}
                            {chunk.clause_reference && (
                              <>
                                <span>•</span>
                                <span className="text-primary">{chunk.clause_reference}</span>
                              </>
                            )}
                          </div>
                          <p className="mt-1.5 text-sm text-foreground/80 line-clamp-2">
                            {chunk.text.slice(0, 200)}…
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
