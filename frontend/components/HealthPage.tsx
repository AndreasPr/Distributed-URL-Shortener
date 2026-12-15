"use client";
import { useEffect, useState } from "react";
import { apiClient, type HealthResponse } from "../lib/api";
import type { Controls } from "../lib/reliability";
import { designFont } from "../lib/design-font";
import { Button } from "./ui/button";
export default function HealthPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null),
    [controls, setControls] = useState<Controls | null>(null);
  const [error, setError] = useState(""),
    [loading, setLoading] = useState(true),
    [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const result = await apiClient.getHealth();
        if (active) setHealth(result);
        const settings = await apiClient.getControls();
        if (active) setControls(settings);
      } catch (cause) {
        if (active)
          setError(
            cause instanceof Error ? cause.message : "Status unavailable.",
          );
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [attempt]);
  const workers = health?.workers ? Object.values(health.workers) : [];
  return (
    <div className={`${designFont.variable} w-full px-4 sm:px-6 py-12`}>
      <div className="mx-auto max-w-4xl space-y-10">
        <section className="space-y-4">
          <h1 className="text-center text-3xl font-extrabold tracking-tight">
            System Health
          </h1>
          <p className="text-center text-xs">Status at page load.</p>
          {loading && <p role="status">Checking service status…</p>}
          {error && (
            <div role="alert">
              <p>{error}</p>
              <Button
                onClick={() => {
                  setError("");
                  setLoading(true);
                  setAttempt((value) => value + 1);
                }}
              >
                Retry
              </Button>
            </div>
          )}
          {health && (
            <p className="rounded-xl border p-4 bg-muted text-sm">
              API status: {health.status}
            </p>
          )}
        </section>
        {health && (
          <section className="space-y-4">
            <h2 className="text-sm font-bold uppercase tracking-wider">
              Infrastructure
            </h2>
            <dl className="grid gap-4 sm:grid-cols-2">
              {Object.entries({
                API: health.status,
                Database: health.db ?? "unknown",
                Redis: health.redis,
                "Background workers": workers.length
                  ? workers.every((worker) => worker.healthy)
                    ? "ready"
                    : "not ready"
                  : "not reported",
                Migrations: health.migrations ?? "not reported",
              }).map(([label, value]) => (
                <div className="panel p-5" key={label}>
                  <dt className="text-sm text-muted-foreground">{label}</dt>
                  <dd className="font-medium">{value}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}
        <section className="panel p-5 text-sm space-y-3">
          <h2 className="font-bold uppercase tracking-wider">Uptime history</h2>
          <p>
            Only current checks are available. No historical uptime or incident
            feed is published.
          </p>
          <div className="flex gap-0.5" aria-hidden>
            {Array.from({ length: 90 }, (_, i) => (
              <span key={i} className="h-8 flex-1 bg-muted rounded-sm" />
            ))}
          </div>
          <p className="text-xs">90 days · No historical readings</p>
        </section>
        {controls && (
          <section className="rounded-xl border bg-card p-5 space-y-2">
            <h2 className="text-sm font-bold uppercase tracking-wider">
              Current controls
            </h2>
            <p>Signups: {controls.signups_enabled ? "enabled" : "paused"}</p>
            <p>
              Link creation:{" "}
              {controls.link_creation_enabled ? "enabled" : "paused"}
            </p>
            <p>LLM checks: {controls.llm_enabled ? "enabled" : "paused"}</p>
            <p>Read-only mode: {controls.read_only_mode ? "on" : "off"}</p>
          </section>
        )}
      </div>
    </div>
  );
}
