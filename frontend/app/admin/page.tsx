"use client";

import React, { useEffect, useState } from "react";
import { FileText, Layers, Users, Search, AlertCircle, DollarSign, Activity, TrendingUp } from "lucide-react";
import { StatCard } from "@/components/StatCard";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { api, type AdminStatsResponse, type CostSummaryResponse, type ApiError } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function AdminPage() {
  const [stats, setStats] = useState<AdminStatsResponse | null>(null);
  const [costs, setCosts] = useState<CostSummaryResponse | null>(null);
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        const [statsData, costsData, jobsData] = await Promise.all([
          api.get<AdminStatsResponse>("/admin/stats"),
          api.get<CostSummaryResponse>("/admin/costs"),
          api.get<{ jobs: any[] }>("/admin/jobs"),
        ]);
        setStats(statsData);
        setCosts(costsData);
        setJobs(jobsData.jobs);
      } catch (err) {
        setError((err as ApiError).detail || "Failed to load admin data");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-48 rounded-lg bg-muted animate-pulse" />
        <LoadingSkeleton variant="stat" count={6} />
        <LoadingSkeleton variant="chart" />
        <LoadingSkeleton variant="table" count={5} />
      </div>
    );
  }

  if (error) return <ErrorCard message={error} />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Admin Overview</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          System health, usage metrics, and cost analytics
        </p>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard icon={FileText} label="Documents" value={stats?.total_documents ?? 0} color="primary" />
        <StatCard icon={Layers} label="Chunks" value={(stats?.total_chunks ?? 0).toLocaleString()} color="success" />
        <StatCard icon={Activity} label="Processing" value={stats?.documents_processing ?? 0} color="warning" />
        <StatCard icon={AlertCircle} label="Failed" value={stats?.documents_failed ?? 0} color="danger" />
        <StatCard icon={Search} label="Queries" value={stats?.total_queries ?? 0} color="info" />
        <StatCard icon={Users} label="Users" value={stats?.total_users ?? 0} color="primary" />
      </div>

      {/* Cost breakdown */}
      {costs && (
        <div className="rounded-xl border border-border bg-card p-6">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="text-base font-semibold text-foreground">Cost Breakdown</h3>
              <p className="text-sm text-muted-foreground">Cumulative API costs</p>
            </div>
            <div className="flex items-center gap-2 rounded-xl bg-primary/10 px-4 py-2">
              <DollarSign className="h-5 w-5 text-primary" />
              <span className="text-lg font-bold text-primary">
                ${costs.total_cost_usd.toFixed(4)}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {[
              { label: "OCR", value: costs.ocr_cost_usd, color: "bg-blue-500" },
              { label: "Embedding", value: costs.embedding_cost_usd, color: "bg-emerald-500" },
              { label: "Generation", value: costs.generation_cost_usd, color: "bg-purple-500" },
            ].map((item) => {
              const pct = costs.total_cost_usd > 0 ? (item.value / costs.total_cost_usd) * 100 : 0;
              return (
                <div key={item.label} className="rounded-lg bg-muted/30 p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-foreground">{item.label}</span>
                    <span className="text-sm font-bold text-foreground">${item.value.toFixed(4)}</span>
                  </div>
                  <div className="mt-2 h-2 rounded-full bg-muted overflow-hidden">
                    <div
                      className={cn("h-full rounded-full transition-all", item.color)}
                      style={{ width: `${Math.max(pct, 1)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4 border-t border-border pt-4 sm:grid-cols-4">
            {[
              { label: "Docs Processed", value: costs.documents_processed },
              { label: "Queries Served", value: costs.queries_served },
              { label: "Avg/Document", value: `$${costs.avg_cost_per_document_usd.toFixed(4)}` },
              { label: "Avg/Query", value: `$${costs.avg_cost_per_query_usd.toFixed(4)}` },
            ].map((item) => (
              <div key={item.label} className="text-center">
                <p className="text-xs text-muted-foreground">{item.label}</p>
                <p className="mt-1 text-sm font-bold text-foreground">{item.value}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent jobs */}
      <div className="rounded-xl border border-border bg-card shadow-sm overflow-hidden">
        <div className="border-b border-border px-6 py-4">
          <h3 className="text-sm font-semibold text-foreground">Recent Ingestion Jobs</h3>
        </div>
        {jobs.length === 0 ? (
          <div className="px-6 py-8 text-center">
            <p className="text-sm text-muted-foreground">No ingestion jobs yet</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border bg-muted/30">
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Document</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Status</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Chunks</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Pages</th>
                  <th className="px-6 py-3 text-left text-xs font-semibold uppercase tracking-wider text-muted-foreground">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {jobs.map((job) => {
                  const statusColor: Record<string, string> = {
                    PROCESSING: "bg-blue-500/10 text-blue-500",
                    COMPLETED: "bg-success/10 text-success",
                    FAILED: "bg-destructive/10 text-destructive",
                  };
                  return (
                    <tr key={job.document_id} className="transition-colors hover:bg-muted/20">
                      <td className="px-6 py-4 text-sm font-medium text-foreground">{job.title}</td>
                      <td className="px-6 py-4">
                        <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium", statusColor[job.status] || "bg-muted text-muted-foreground")}>
                          {job.status}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-sm text-muted-foreground">{job.chunks_created}</td>
                      <td className="px-6 py-4 text-sm text-muted-foreground">{job.page_count ?? "—"}</td>
                      <td className="px-6 py-4 text-sm text-muted-foreground">
                        {new Date(job.updated_at).toLocaleString()}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
