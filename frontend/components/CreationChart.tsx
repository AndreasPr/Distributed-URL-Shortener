import { useState } from "react";
import { Activity } from "lucide-react";
import type { URLEntry } from "../lib/api";
import { timestamp } from "../lib/link-dates";
import { localDayKey } from "../lib/analytics-series";
import { Card, CardHeader, CardContent, CardDescription, CardTitle } from "./ui/card";
import { EmptyState } from "./ui/empty-state";
import { Skeleton } from "./ui/skeleton";

const sources = [
  ["total", "Links", "#2563eb"],
  ["human", "People", "#059669"],
  ["api", "API keys", "#d97706"],
  ["agent", "Agents (reported)", "#6366f1"],
  ["unknown", "Unknown", "#64748b"],
] as const;

export function CreationChart({
  entries,
  now,
  loading,
  error,
  demo,
}: {
  entries: URLEntry[];
  now: number;
  loading: boolean;
  error: boolean;
  demo: boolean;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const series = Array.from({ length: 14 }, (_, i) => {
    const date = new Date(now);
    date.setDate(date.getDate() + i - 13);
    return { day: localDayKey(date), total: 0, human: 0, api: 0, agent: 0, unknown: 0 };
  });
  for (const entry of entries) {
    const day = localDayKey(new Date(timestamp(entry.created_at)));
    const row = series.find((d) => d.day === day);
    if (!row) continue;
    row.total++;
    const via = entry.created_via;
    row[via === "human" || via === "agent" || via === "api" ? via : "unknown"]++;
  }
  const peak = Math.max(...series.map((d) => d.total));
  const chartWidth = 700,
    chartHeight = 180,
    paddingX = 30,
    paddingY = 20;
  const y = (n: number) => chartHeight - paddingY - (n / (peak * 1.15 || 1)) * (chartHeight - 2 * paddingY);
  const points = series.map((data, i) => ({
    data,
    x: paddingX + (i / (series.length - 1)) * (chartWidth - 2 * paddingX),
    y: y(data.total),
  }));
  const line = (key: (typeof sources)[number][0]) =>
    points.map(({ x, data }, i) => (i ? "L" : "M") + x + " " + y(data[key])).join(" ");
  const pathD = line("total");
  const areaD = pathD + " L670 160 L30 160 Z";
  const hoveredPoint = hover === null ? null : series[hover];
  return (
    <Card className="traffic-panel">
      <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-3">
        <div>
          <CardTitle className="text-base flex items-center gap-2">
            <Activity className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h2>Links created per day by source</h2>
          </CardTitle>
          <CardDescription>
            {demo && "Sample · "}Last 14 local days · {entries.length} loaded links. Agent attribution is self-reported.
          </CardDescription>
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <Skeleton className="h-48" />
        ) : error ? (
          <p>Creation history unavailable.</p>
        ) : !peak ? (
          <EmptyState
            title="No links created in this window"
            description="No loaded links were created in the last 14 days."
          />
        ) : (
          <>
            <div className="space-y-4">
              {/* Responsive SVG Line Chart */}
              <div className="relative w-full overflow-hidden">
                <svg
                  role="group"
                  aria-label="Daily link creations by source"
                  viewBox={`0 0 ${chartWidth} ${chartHeight}`}
                  className="w-full h-48 sm:h-56 select-none"
                >
                  <defs>
                    <linearGradient id="chartGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#2563eb" stopOpacity="0.25" />
                      <stop offset="100%" stopColor="#2563eb" stopOpacity="0.0" />
                    </linearGradient>
                  </defs>

                  {/* Horizontal Grid lines */}
                  {[0.25, 0.5, 0.75, 1.0].map((ratio) => {
                    const y = chartHeight - paddingY - ratio * (chartHeight - paddingY * 2);
                    return (
                      <line
                        key={ratio}
                        x1={paddingX}
                        y1={y}
                        x2={chartWidth - paddingX}
                        y2={y}
                        stroke="currentColor"
                        className="text-slate-200 dark:text-white/5"
                        strokeDasharray="4 4"
                      />
                    );
                  })}

                  {/* Area fill */}
                  <path d={areaD} fill="url(#chartGradient)" />

                  {/* Main Line */}
                  <path
                    d={pathD}
                    fill="none"
                    stroke="#2563eb"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />

                  {sources
                    .slice(1)
                    .map(
                      ([key, , color]) =>
                        series.some((d) => d[key]) && (
                          <path key={key} d={line(key)} stroke={color} strokeWidth="2" fill="none" />
                        ),
                    )}
                  {/* Interactive Points */}
                  {points.map((p, idx) => (
                    <circle
                      role="img"
                      tabIndex={0}
                      aria-label={
                        p.data.day + " " + sources.map(([key, label]) => label + " " + p.data[key]).join(", ")
                      }
                      onFocus={() => setHover(idx)}
                      onBlur={() => setHover(null)}
                      key={idx}
                      cx={p.x}
                      cy={p.y}
                      r={hover === idx ? 5 : 3.5}
                      className="fill-white dark:fill-[#0f111a] stroke-blue-600 transition-all cursor-pointer"
                      strokeWidth="2"
                      onMouseEnter={() => setHover(idx)}
                      onMouseLeave={() => setHover(null)}
                    />
                  ))}
                </svg>
                {/* Hover Tooltip Overlay */}
                {hoveredPoint && (
                  <div className="pointer-events-none absolute top-2 right-4 p-2.5 rounded-lg border border-slate-200 dark:border-white/10 bg-white/95 dark:bg-[#0c0d15]/95 backdrop-blur-xs shadow-lg text-xs space-y-1">
                    <strong>{hoveredPoint.day}</strong>
                    {sources.map(([key, label]) => (
                      <div className="flex justify-between gap-4 text-[11px]" key={key}>
                        <span>{label}</span>
                        <span className="font-mono">{hoveredPoint[key]}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground pt-2 border-t border-slate-100 dark:border-white/5">
                {sources.map(([key, label, color]) => (
                  <span key={key} className="flex items-center gap-1.5">
                    <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
                    {label}
                  </span>
                ))}
                <span>
                  {series[0].day} – {series[13].day}
                </span>
              </div>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}
