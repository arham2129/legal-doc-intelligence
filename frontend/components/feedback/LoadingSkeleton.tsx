"use client";

import React from "react";
import { cn } from "@/lib/utils";

interface LoadingSkeletonProps {
  variant?: "card" | "table" | "text" | "stat" | "chart";
  count?: number;
  className?: string;
}

function Shimmer({ className }: { className?: string }) {
  return (
    <div className={cn("relative overflow-hidden rounded-lg bg-muted", className)}>
      <div className="absolute inset-0 -translate-x-full animate-shimmer bg-gradient-to-r from-transparent via-white/20 to-transparent" />
    </div>
  );
}

export function LoadingSkeleton({ variant = "card", count = 1, className }: LoadingSkeletonProps) {
  if (variant === "stat") {
    return (
      <div className={cn("grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4", className)}>
        {Array.from({ length: count }).map((_, i) => (
          <div key={i} className="rounded-xl border border-border bg-card p-6">
            <div className="flex items-center justify-between">
              <Shimmer className="h-4 w-20" />
              <Shimmer className="h-10 w-10 rounded-xl" />
            </div>
            <Shimmer className="mt-3 h-8 w-24" />
            <Shimmer className="mt-2 h-3 w-16" />
          </div>
        ))}
      </div>
    );
  }

  if (variant === "table") {
    return (
      <div className={cn("rounded-xl border border-border bg-card", className)}>
        <div className="border-b border-border px-6 py-4">
          <Shimmer className="h-5 w-32" />
        </div>
        {Array.from({ length: count }).map((_, i) => (
          <div key={i} className="flex items-center gap-4 border-b border-border px-6 py-4 last:border-0">
            <Shimmer className="h-4 w-48" />
            <Shimmer className="h-4 w-16" />
            <Shimmer className="h-4 w-20" />
            <Shimmer className="ml-auto h-6 w-16 rounded-full" />
          </div>
        ))}
      </div>
    );
  }

  if (variant === "chart") {
    return (
      <div className={cn("rounded-xl border border-border bg-card p-6", className)}>
        <Shimmer className="h-5 w-40 mb-4" />
        <Shimmer className="h-64 w-full rounded-lg" />
      </div>
    );
  }

  return (
    <div className={cn("space-y-3", className)}>
      {Array.from({ length: count }).map((_, i) => (
        <Shimmer key={i} className="h-4 w-full" />
      ))}
    </div>
  );
}
