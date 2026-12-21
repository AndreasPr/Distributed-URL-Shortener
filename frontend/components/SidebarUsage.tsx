"use client";

import { createContext } from "react";
import type { WorkspaceUsage } from "../lib/api";
import { meterPercent } from "../lib/entitlements";

export type UsageSnapshot = {
  workspace: string;
  meter: WorkspaceUsage["meters"][number];
};

export const PublishUsage = createContext<
  ((usage: UsageSnapshot | null) => void) | null
>(null);

export function SidebarUsage({
  snapshot,
  workspace,
}: {
  snapshot: UsageSnapshot | null;
  workspace?: string;
}) {
  if (!snapshot || snapshot.workspace !== workspace) return null;
  const { used, limit } = snapshot.meter;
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
