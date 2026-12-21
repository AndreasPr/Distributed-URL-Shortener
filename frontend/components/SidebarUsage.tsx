"use client";

import { createContext, useState, useEffect, useContext, useRef } from "react";
import { apiClient, type WorkspaceUsage } from "../lib/api";
import { meterPercent } from "../lib/entitlements";

type UsageState = {
  data: WorkspaceUsage | null;
  failed: boolean;
  retry: () => void;
};
export const UsageContext = createContext<UsageState | null>(null);

export function useShellUsage(workspace?: string): UsageState {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{
    workspace: string;
    attempt: number;
    data: WorkspaceUsage | null;
  } | null>(null);
  // Share the in-flight read across strict-mode effect replays. A different
  // workspace replaces the cache, even when navigating back to a prior one.
  const pending = useRef<{
    workspace: string;
    attempt: number;
    request: Promise<WorkspaceUsage>;
  } | null>(null);
  useEffect(() => {
    if (!workspace) {
      pending.current = null;
      return;
    }
    let active = true;
    if (
      pending.current?.workspace !== workspace ||
      pending.current.attempt !== attempt
    )
      pending.current = {
        workspace,
        attempt,
        request: apiClient.getWorkspaceUsage(workspace),
      };
    pending.current.request
      .then((data) => {
        if (active)
          setResult({
            workspace,
            attempt,
            data: Array.isArray(data?.meters) ? data : null,
          });
      })
      .catch(() => {
        if (active) setResult({ workspace, attempt, data: null });
      });
    return () => {
      active = false;
    };
  }, [workspace, attempt]);
  const current =
    workspace && result?.workspace === workspace && result.attempt === attempt
      ? result
      : null;
  return {
    data: current?.data ?? null,
    failed: current?.data === null,
    retry: () => setAttempt((n) => n + 1),
  };
}
export function useConsoleUsage() {
  const usage = useContext(UsageContext);
  if (!usage) throw new Error("Workspace usage requires the console shell");
  return usage;
}

export function SidebarUsage() {
  const { data } = useConsoleUsage();
  const meter = data?.meters.find((m) => m.name === "workspace_links");
  if (!meter) return null;
  const { used, limit } = meter;
  if (
    used == null ||
    !Number.isFinite(used) ||
    used < 0 ||
    !Number.isFinite(limit) ||
    limit <= 0
  )
    return null;
  const percent = Math.round(meterPercent(used, limit));
  return (
    <div className="p-2.5 rounded-lg border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a] space-y-1.5">
      <div className="flex items-center justify-between text-[11px]">
        <span className="font-medium text-slate-700 dark:text-slate-300">
          Links used
        </span>
        <span className="font-mono tabular-nums font-semibold text-slate-900 dark:text-slate-100">
          {percent}%
        </span>
      </div>
      <div
        role="progressbar"
        aria-label="Links used"
        aria-valuemin={0}
        aria-valuemax={limit}
        aria-valuenow={Math.min(used, limit)}
        aria-valuetext={`${used} of ${limit} links`}
        className="w-full bg-slate-200 dark:bg-white/10 h-1.5 rounded-full overflow-hidden"
      >
        <div
          className="bg-blue-600 h-full rounded-full motion-safe:transition-all"
          style={{ width: `${percent}%` }}
        />
      </div>
      <div className="flex items-center justify-between text-[10px] text-slate-600 dark:text-slate-400 font-mono tabular-nums">
        <span>{used.toLocaleString()}</span>
        <span>/ {limit.toLocaleString()}</span>
      </div>
    </div>
  );
}
