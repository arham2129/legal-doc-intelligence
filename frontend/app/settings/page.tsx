"use client";

import React, { useEffect, useState } from "react";
import { Save, Loader2 } from "lucide-react";
import { api, type UserSettingsResponse, type ApiError } from "@/lib/api";
import { LoadingSkeleton } from "@/components/feedback/LoadingSkeleton";
import { ErrorCard } from "@/components/feedback/ErrorCard";
import { cn } from "@/lib/utils";

export default function SettingsPage() {
  const [settings, setSettings] = useState<UserSettingsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const [maxSources, setMaxSources] = useState(10);
  const [theme, setTheme] = useState("light");
  const [notify, setNotify] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const data = await api.get<UserSettingsResponse>("/settings");
        setSettings(data);
        setMaxSources(data.default_max_sources);
        setTheme(data.theme);
        setNotify(data.notify_ingestion_complete);
      } catch (err) {
        setError((err as ApiError).detail || "Failed to load settings");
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
      await api.patch<UserSettingsResponse>("/settings", {
        default_max_sources: maxSources,
        theme,
        notify_ingestion_complete: notify,
      });
      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch (err) {
      setError((err as ApiError).detail || "Failed to save settings");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSkeleton variant="card" count={3} />;

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-foreground">Settings</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Customize your document intelligence experience
        </p>
      </div>

      {error && <ErrorCard message={error} />}
      {success && (
        <div className="rounded-lg bg-success/10 px-4 py-3 text-sm font-medium text-success animate-fade-in">
          ✓ Settings saved successfully
        </div>
      )}

      <div className="rounded-xl border border-border bg-card divide-y divide-border">
        {/* Max sources */}
        <div className="flex items-center justify-between px-6 py-5">
          <div>
            <p className="text-sm font-medium text-foreground">Default Max Sources</p>
            <p className="text-xs text-muted-foreground mt-0.5">
              Maximum sources included per query response
            </p>
          </div>
          <input
            type="number"
            value={maxSources}
            onChange={(e) => setMaxSources(Number(e.target.value))}
            min={1}
            max={20}
            className="w-20 rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
          />
        </div>

        {/* Theme */}
        <div className="flex items-center justify-between px-6 py-5">
          <div>
            <p className="text-sm font-medium text-foreground">Theme</p>
            <p className="text-xs text-muted-foreground mt-0.5">
              Interface color scheme preference
            </p>
          </div>
          <select
            value={theme}
            onChange={(e) => setTheme(e.target.value)}
            className="rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
          >
            <option value="light">Light</option>
            <option value="dark">Dark</option>
            <option value="system">System</option>
          </select>
        </div>

        {/* Notifications */}
        <div className="flex items-center justify-between px-6 py-5">
          <div>
            <p className="text-sm font-medium text-foreground">Ingestion Notifications</p>
            <p className="text-xs text-muted-foreground mt-0.5">
              Get notified when document ingestion completes
            </p>
          </div>
          <button
            onClick={() => setNotify(!notify)}
            className={cn(
              "relative h-6 w-11 rounded-full transition-colors",
              notify ? "bg-primary" : "bg-muted"
            )}
          >
            <span
              className={cn(
                "absolute left-0.5 top-0.5 h-5 w-5 rounded-full bg-white shadow-sm transition-transform",
                notify && "translate-x-5"
              )}
            />
          </button>
        </div>
      </div>

      <div className="flex justify-end">
        <button
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition-all hover:bg-primary/90 disabled:opacity-60"
        >
          {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
          Save Changes
        </button>
      </div>
    </div>
  );
}
