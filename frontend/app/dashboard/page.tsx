"use client";

import React, { useCallback, useEffect, useState } from "react";
import { FileText, Layers, Clock, AlertCircle, Upload, Trash2, Eye } from "lucide-react";
import { StatCard } from "@/components/StatCard";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { api, type DocumentListResponse, type DocumentResponse, type ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";
import Link from "next/link";

const statusColors: Record<string, string> = {
  QUEUED: "bg-warning/10 text-warning",
  PROCESSING: "bg-blue-500/10 text-blue-500",
  COMPLETED: "bg-success/10 text-success",
  FAILED: "bg-destructive/10 text-destructive",
};

export default function DashboardPage() {
  const [docs, setDocs] = useState<DocumentResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [showUpload, setShowUpload] = useState(false);
  const [dragOver, setDragOver] = useState(false);

  const fetchDocs = useCallback(async () => {
    try {
      setLoading(true);
      const data = await api.get<DocumentListResponse>("/documents");
      setDocs(data.documents);
      setError(null);
    } catch (err) {
      const e = err as ApiError;
      setError(e.detail || "Failed to load documents");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDocs();
  }, [fetchDocs]);

  // Poll for updates if any documents are processing
  useEffect(() => {
    const hasActiveJobs = docs.some(d => d.status === "QUEUED" || d.status === "PROCESSING");
    if (!hasActiveJobs) return;

    const timeout = setTimeout(() => {
      fetchDocs();
    }, 3000);

    return () => clearTimeout(timeout);
  }, [docs, fetchDocs]);

  const handleUpload = async (files: FileList | File[]) => {
    setUploading(true);
    try {
      const uploaded: string[] = [];
      for (const file of Array.from(files)) {
        const res = await api.upload<{ document_id: string }>("/documents/upload", file);
        uploaded.push(res.document_id);
      }
      // Auto-start ingestion for the newly uploaded docs
      if (uploaded.length > 0) {
        try {
          await api.post("/ingestion/start", { document_ids: uploaded });
        } catch {
          // Ingestion errors are non-fatal here (e.g. key not configured)
        }
      }
      setShowUpload(false);
      fetchDocs();
    } catch (err) {
      const e = err as ApiError;
      setError(e.detail || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files.length > 0) {
      handleUpload(e.dataTransfer.files);
    }
  };

  const handleDelete = async (docId: string, title: string) => {
    if (!confirm(`Delete "${title}"? This cannot be undone.`)) return;
    try {
      await api.delete(`/documents/${docId}`);
      setDocs((prev) => prev.filter((d) => d.id !== docId));
    } catch (err) {
      const e = err as ApiError;
      setError(e.detail || "Delete failed");
    }
  };

  const totalDocs = docs.length;
  const totalChunks = docs.reduce((sum, d) => sum + d.chunk_count, 0);
  const processing = docs.filter((d) => d.status === "PROCESSING" || d.status === "QUEUED").length;
  const failed = docs.filter((d) => d.status === "FAILED").length;

  if (loading) {
    return (
      <div className="space-y-6 animate-fade-in">
        <div className="flex items-center justify-between">
          <div>
            <div className="h-8 w-48 rounded-lg bg-muted animate-pulse" />
            <div className="mt-2 h-4 w-64 rounded bg-muted animate-pulse" />
          </div>
        </div>
        <LoadingSkeleton variant="stat" count={4} />
        <LoadingSkeleton variant="table" count={5} />
      </div>
    );
  }

  return (
    <>
      <div className="space-y-6 animate-fade-in">
        {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-foreground">Dashboard</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage your legal documents and track ingestion progress
          </p>
        </div>
        <button
          onClick={() => setShowUpload(true)}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground shadow-sm transition-all hover:bg-primary/90 hover:shadow-md active:scale-[0.98]"
        >
          <Upload className="h-4 w-4" />
          Upload Document
        </button>
      </div>

      {error && <ErrorCard message={error} onRetry={fetchDocs} />}

      {/* Stat cards */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard icon={FileText} label="Total Documents" value={totalDocs} color="primary" />
        <StatCard icon={Layers} label="Total Chunks" value={totalChunks.toLocaleString()} color="success" />
        <StatCard icon={Clock} label="Processing" value={processing} color="warning" />
        <StatCard icon={AlertCircle} label="Failed" value={failed} color="danger" />
      </div>

      {/* Document table */}
      {docs.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No documents yet"
          description="Upload your first legal document to get started with AI-powered analysis."
          action={
              <button
              onClick={() => setShowUpload(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 active:scale-[0.98]"
            >
              <Upload className="h-4 w-4" />
              Upload Document
            </button>
          }
        />
      ) : (
        <div className="rounded-xl border border-border bg-card shadow-sm overflow-hidden">
          <div className="border-b border-border px-6 py-4">
            <h3 className="text-sm font-semibold text-foreground">Documents</h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Title</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Pages</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Chunks</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Status</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Uploaded</th>
                  <th className="px-6 py-3 text-right text-xs font-semibold uppercase tracking-wider text-muted-foreground">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {docs.map((doc) => (
                  <tr key={doc.id} className="transition-colors hover:bg-muted/20">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/10">
                          <FileText className="h-4 w-4 text-primary" />
                        </div>
                        <div>
                          <p className="text-sm font-medium text-foreground">{doc.title}</p>
                          <p className="text-xs text-muted-foreground">
                            {doc.file_size_bytes
                              ? `${(doc.file_size_bytes / 1024 / 1024).toFixed(1)} MB`
                              : "—"}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-muted-foreground">{doc.page_count ?? "—"}</td>
                    <td className="px-6 py-4 text-sm text-muted-foreground">{doc.chunk_count}</td>
                    <td className="px-6 py-4">
                      <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", statusColors[doc.status] || "bg-muted text-muted-foreground")}>
                        {doc.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 text-sm text-muted-foreground">
                      {new Date(doc.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end gap-1">
                        <Link
                          href={`/dashboard/${doc.id}`}
                          className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-sm text-primary hover:bg-primary/10 transition-colors"
                        >
                          <Eye className="h-3.5 w-3.5" />
                          View
                        </Link>
                        <button
                          onClick={() => handleDelete(doc.id, doc.title)}
                          className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-sm text-muted-foreground hover:bg-destructive/10 hover:text-destructive transition-colors"
                          title="Delete document"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      </div>

      {/* Upload modal */}
      {showUpload && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-card p-6 shadow-2xl animate-fade-in">
            <h2 className="text-lg font-semibold text-foreground">Upload Document</h2>
            <p className="mt-1 text-sm text-muted-foreground">
              Supported: PDF, TIFF, PNG, DOCX. Max 100MB.
            </p>

            <div
              onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={handleDrop}
              className={cn(
                "mt-4 flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-10 transition-colors",
                dragOver
                  ? "border-primary bg-primary/5"
                  : "border-border hover:border-primary/50"
              )}
            >
              <Upload className="h-10 w-10 text-muted-foreground" />
              <p className="mt-3 text-sm font-medium text-foreground">
                Drag & drop files here
              </p>
              <p className="mt-1 text-xs text-muted-foreground">
                or click to browse
              </p>
              <label className="mt-4 cursor-pointer rounded-lg bg-primary/10 px-4 py-2 text-sm font-medium text-primary transition-all hover:bg-primary/20 active:scale-[0.98]">
                Browse Files
                <input
                  type="file"
                  accept=".pdf,.tiff,.tif,.png,.docx"
                  multiple
                  onChange={(e) => {
                    if (e.target.files && e.target.files.length > 0) {
                      handleUpload(e.target.files);
                      e.target.value = '';
                    }
                  }}
                  className="hidden"
                />
              </label>
            </div>

            <div className="mt-4 flex justify-end gap-3">
              <button
                onClick={() => setShowUpload(false)}
                className="rounded-lg border border-border px-4 py-2 text-sm font-medium text-foreground hover:bg-accent transition-all active:scale-[0.98]"
              >
                Cancel
              </button>
            </div>

            {uploading && (
              <div className="mt-3 flex items-center gap-2 text-sm text-primary">
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />
                Uploading...
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}
