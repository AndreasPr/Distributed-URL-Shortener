"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useDemoMode } from "../../lib/auth/demo-route";
import { apiClient, type Analytics, type URLEntry } from "../../lib/api";
import { designFont } from "../../lib/design-font";
import { analyticsPrivacy } from "../../components/AnalyticsResults";
import Link from "next/link";
import { ArrowRight, Activity } from "lucide-react";
import { analyticsSeries, type DayClicks } from "../../lib/analytics-series";
import { formatDate } from "../../lib/link-dates";
import { StatCard } from "../../components/ui/stat-card";
import { EmptyState } from "../../components/ui/empty-state";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import { Input } from "../../components/ui/input";
export default function AnalyticsPage() {
  const demo = useDemoMode(),
    query = useSearchParams().get("code") || "";
  const [shortCode, setShortCode] = useState(query),
    [rows, setRows] = useState<URLEntry[]>([]);
  const [data, setData] = useState<Analytics | null>(null),
    [loading, setLoading] = useState(false);
  const [error, setError] = useState(""),
    [listError, setListError] = useState("");
  const flight = useRef({ generation: 0 });
  const load = useCallback(async (code: string) => {
    const id = ++flight.current.generation;
    setShortCode(code);
    setLoading(true);
    setError("");
    setData(null);
    try {
      const result = await apiClient.getAnalytics(code.trim());
      if (id === flight.current.generation) setData(result);
    } catch (error) {
      if (id === flight.current.generation) setError(error instanceof Error ? error.message : "Analytics unavailable");
    } finally {
      if (id === flight.current.generation) setLoading(false);
    }
  }, []);
  const [listing,setListing]=useState(true);
  async function loadList() {
    setListing(true);
    try {
      setRows(await apiClient.listUrls(100));
      setListError("");
    } catch (error) {
      setListError(error instanceof Error ? error.message : "Links unavailable");
    } finally {
      setListing(false);
    }
  }
  useEffect(() => {
    let active = true;
    const tracker = flight.current;
    void Promise.resolve().then(() => {
      if (active) {
        void loadList();
        if (query) void load(query);
      }
    });
    return () => {
      active = false;
      tracker.generation++;
    };
  }, [query, load]);

  const [selectedRange, setSelectedRange] = useState<7 | 30 | 90>(30);
  return (
    <main data-design="v2" className={designFont.variable}>
      <div className="space-y-6 animate-in fade-in duration-150">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <span>Analytics</span>
            </h1>
            <p className="text-xs text-muted-foreground">{demo ? "Sample · " : ""}Recorded clicks for one short link</p>
          </div>
          <div className="flex items-center gap-1 p-1 bg-white dark:bg-[#0f111a] border border-slate-200 dark:border-white/10 rounded-lg text-xs">
            {([7, 30, 90] as const).map((r) => (
              <button
                key={r}
                aria-pressed={r === selectedRange}
                disabled={!data}
                type="button"
                onClick={() => setSelectedRange(r)}
                className={`px-2.5 py-1 rounded capitalize transition-colors ${
                  selectedRange === r
                    ? "bg-blue-600 text-white font-semibold"
                    : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white"
                }`}
              >
                {r} Days
              </button>
            ))}
          </div>
        </div>
        <Card className="p-4 text-xs">
          <label className="block">
            Latest links (up to 100)
            <select
              className="mt-2 block w-full rounded border bg-background p-2"
              value={rows.some((row) => row.short_code === shortCode) ? shortCode : ""}
              onChange={(e) => {
                if (e.target.value) void load(e.target.value);
              }}
            >
              <option value="">Choose a link</option>
              {rows.map((row) => (
                <option key={row.short_code} value={row.short_code}>
                  {row.short_code}
                </option>
              ))}
            </select>
          </label>
          {listError && (
            <div role="alert">
              <p>{listError}</p>
              <Button variant="outline" onClick={loadList}>
                Retry links
              </Button>
            </div>
          )}
          <form
            className="flex flex-wrap gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              if (shortCode.trim()) void load(shortCode);
              else setError("Please enter a short code");
            }}
          >
            <Input
              className="min-w-0 flex-1"
              aria-label="Short code"
              value={shortCode}
              placeholder={demo ? "Try sample01" : "Enter short code"}
              onChange={(e) => setShortCode(e.target.value)}
            />
            <Button disabled={loading}>Search</Button>
          </form>
        </Card>
        {loading && <p role="status">Loading analytics…</p>}
        {error && (
          <div role="alert">
            <p>{error}</p>
            <Button onClick={() => load(shortCode)}>Retry</Button>
          </div>
        )}

        {data ? (
          <Traffic key={data.short_code} data={data} days={selectedRange} />
        ) : (
          <p className="text-sm text-muted-foreground">{analyticsPrivacy}</p>
        )}
        <Ranking rows={rows} loading={listing} unavailable={!!listError} demo={demo} />
      </div>
    </main>
  );
}
function Traffic({ data, days }: { data: Analytics; days: 7 | 30 | 90 }) {
  const [table, setTable] = useState(false);
  const [now] = useState(() => new Date());
  const [hoveredPoint, setHoveredPoint] = useState<DayClicks | null>(null);
  const result = analyticsSeries(data.timestamps, days, now);
  // Keep rolling statistics anchored to today when showing older activity.
  const historical = !result.peak && result.last !== null && new Date(result.last) < now;
  const windowData = historical && result.last ? analyticsSeries(data.timestamps, days, new Date(result.last)) : result;
  const timeSeries = windowData.series;
  const maxClicks = Math.max(...timeSeries.map((d) => d.clicks)) * 1.15 || 1;
  const chartWidth = 720;
  const chartHeight = 180;
  const paddingX = 30;
  const paddingY = 20;

  const points = timeSeries.map((d, i) => {
    const x = paddingX + (i / (timeSeries.length - 1)) * (chartWidth - paddingX * 2);
    const y = chartHeight - paddingY - (d.clicks / maxClicks) * (chartHeight - paddingY * 2);
    return { x, y, data: d };
  });

  const pathD = points.reduce((acc, p, i) => (i === 0 ? `M ${p.x} ${p.y}` : `${acc} L ${p.x} ${p.y}`), "");

  return (
    <section aria-label="Click analytics" className="space-y-6">
      <Card>
        <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2">
          <div>
            <CardTitle className="text-base flex items-center gap-2">
              <Activity className="w-4 h-4 text-blue-600 dark:text-blue-400" />

              <span>Clicks by local calendar day</span>
            </CardTitle>
            <CardDescription className="break-all">
              {data.short_code} · Time zone: {Intl.DateTimeFormat().resolvedOptions().timeZone}. Days follow your local
              calendar.
            </CardDescription>
          </div>

          <div className="flex items-center gap-4 text-xs">
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-blue-600" />
              <span className="text-slate-600 dark:text-slate-400">Total Redirects</span>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {!result.total ? (
            <EmptyState title="No clicks recorded" description="Click timestamps will appear here after processing." />
          ) : (
            <>
              {historical ? (
                <p className="text-xs text-muted-foreground">
                  No clicks in the last {days} days. Showing {days} days ending on the last recorded click.
                </p>
              ) : !result.peak && <p>No clicks in this window.</p>}
              <div className="space-y-3">
                <div className="relative w-full overflow-hidden">
                  <svg
                    role="img"
                    aria-label="Daily clicks, values available in the table"
                    viewBox={`0 0 ${chartWidth} ${chartHeight}`}
                    preserveAspectRatio="none"
                    className="block w-full h-48 sm:h-56 select-none"
                  >
                    {/* Grid Lines */}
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

                    {/* Total Traffic Line (Blue) */}
                    <path d={pathD} fill="none" stroke="#2563eb" strokeWidth="2.5" strokeLinecap="round" />
                    {/* Points */}
                    {points.map((p, idx) => (
                      <circle
                        key={idx}
                        cx={p.x}
                        cy={p.y}
                        r={hoveredPoint?.day === p.data.day ? 5 : 3.5}
                        className="fill-white dark:fill-[#0f111a] stroke-blue-600 cursor-pointer"
                        strokeWidth="2"
                        onMouseEnter={() => setHoveredPoint(p.data)}
                        onMouseLeave={() => setHoveredPoint(null)}
                      />
                    ))}
                  </svg>

                  {hoveredPoint && timeSeries.some((d) => d.day === hoveredPoint.day) && (
                    <div className="absolute top-2 right-4 p-2.5 rounded-lg border border-slate-200 dark:border-white/10 bg-white/95 dark:bg-[#0c0d15]/95 backdrop-blur-xs shadow-lg text-xs space-y-1">
                      <p className="font-semibold text-slate-900 dark:text-slate-100 font-mono">{hoveredPoint.day}</p>
                      <div className="flex items-center justify-between gap-4 text-[11px]">
                        <span className="text-slate-500">Total:</span>
                        <span className="font-bold font-mono text-blue-600">
                          {hoveredPoint.clicks.toLocaleString()}
                        </span>
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center justify-between text-xs text-muted-foreground pt-1 border-t border-slate-100 dark:border-white/5">
                  <span>Start: {timeSeries[0].day}</span>
                  <span>End: {timeSeries[timeSeries.length - 1].day}</span>
                </div>
              </div>

              <Button
                variant="outline"
                aria-expanded={table}
                aria-controls="click-table"
                onClick={() => setTable(!table)}
              >
                {table ? "Hide table" : "Show as table"}
              </Button>
              {table && (
                <table id="click-table" className="w-full">
                  <caption>Daily clicks in the displayed window</caption>
                  <thead>
                    <tr>
                      <th scope="col">Local day</th>
                      <th scope="col">Clicks</th>
                    </tr>
                  </thead>
                  <tbody>
                    {timeSeries.map((day) => (
                      <tr key={day.day}>
                        <th scope="row" className="p-2 font-normal">
                          {day.day}
                        </th>
                        <td className="text-center">{day.clicks}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}
        </CardContent>
      </Card>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <StatCard
          title="Total Clicks"
          value={String(data.total_clicks)}
          description="Reported by the analytics endpoint"
        />
        <StatCard title="Last 7 days" value={String(result.last7)} description="Calendar days including today" />
        <StatCard title="Last 30 days" value={String(result.last30)} description="Calendar days including today" />
        <StatCard
          title="First click"
          value={result.first ? formatDate(result.first) : "None"}
          description="From valid recorded timestamps"
        />
        <StatCard
          title="Last click"
          value={result.last ? formatDate(result.last) : "None"}
          description="From valid recorded timestamps"
        />
        <StatCard
          title="Peak day"
          value={windowData.peak ? `${windowData.peak.day} (${windowData.peak.clicks})` : "None"}
          description="Within the displayed window; earliest day wins ties"
        />
      </div>
      <p className="text-sm text-muted-foreground">{analyticsPrivacy}</p>
      {result.total !== data.total_clicks && (
        <p role="status">
          The timestamp count differs from the reported total; invalid or incomplete records may be present.
        </p>
      )}
    </section>
  );
}

function Ranking({
  rows,
  loading,
  unavailable,
  demo,
}: {
  rows: URLEntry[];
  loading: boolean;
  unavailable: boolean;
  demo: boolean;
}) {
  const ranked = [...rows].sort((a, b) => b.click_count - a.click_count).slice(0, 5);
  const maximum = ranked[0]?.click_count || 1;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">
          <h2>Top Performing Short Links</h2>
        </CardTitle>
        <CardDescription>
          {demo && "Sample · "}All-time clicks across {rows.length} loaded links (up to 100), independent of the chart
          window.
        </CardDescription>
      </CardHeader>
      <CardContent className="min-w-0">
        {loading ? (
          <p>Loading ranking…</p>
        ) : unavailable ? (
          <p>Ranking unavailable.</p>
        ) : !ranked.length ? (
          <EmptyState title="No links to rank" description="The ranking appears once links are available." />
        ) : (
          <table aria-label="Top performing links" className="w-full text-left table-fixed text-xs border border-slate-200 dark:border-white/10 rounded-lg [&_th]:h-9 [&_th]:px-1 sm:[&_th]:px-3.5 [&_td]:px-1 sm:[&_td]:px-3.5 [&_th]:text-[10px]! [&_th]:font-medium! [&_th]:bg-transparent!">
            <thead className="border-b bg-slate-50 dark:bg-white/[0.02] text-muted-foreground uppercase tracking-wider text-[10px]">
              <tr>
                <th scope="col" className="w-10 sm:w-20 text-center">
                  Rank
                </th>
                <th scope="col">Short Link</th>
                <th scope="col" className="hidden sm:table-cell">
                  Target Title
                </th>
                <th scope="col" className="w-14 sm:w-24 text-right">
                  Clicks
                </th>
                <th scope="col" className="hidden sm:table-cell text-center">
                  Relative clicks
                </th>
                <th scope="col" className="w-14 sm:w-32 text-right">
                  Action
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-white/5 text-slate-800 dark:text-slate-200">
              {ranked.map((l, i) => {
                const href = (demo ? "/demo" : "") + "/links/" + encodeURIComponent(l.short_code);
                const bar = (
                  <div className="bg-muted h-1.5 rounded-full" aria-hidden>
                    <div
                      className="bg-blue-600 h-full rounded-full"
                      style={{ width: (100 * l.click_count) / maximum + "%" }}
                    />
                  </div>
                );
                return (
                  <tr key={l.short_code} className="hover:bg-slate-50/80 dark:hover:bg-white/[0.03]">
                    <td className="text-center">{i + 1}</td>
                    <td className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400 break-all py-3.5">
                      <Link prefetch={false} href={href} className="hover:underline">
                        {l.short_code}
                      </Link>
                      <div className="sm:hidden">{bar}</div>
                    </td>
                    <td className="hidden sm:table-cell px-3.5 text-xs text-slate-700 dark:text-slate-300 truncate">
                      {l.title || l.long_url}
                    </td>
                    <td className="font-mono font-semibold text-right break-all">{l.click_count.toLocaleString()}</td>
                    <td className="hidden sm:table-cell px-3.5">{bar}</td>
                    <td className="text-right">
                      <Button variant="ghost" size="sm" asChild>
                        <Link prefetch={false} aria-label={`Inspect ${l.short_code}`} href={href}>
                          <span className="hidden sm:inline">Inspect</span>
                          <ArrowRight className="w-3 h-3" />
                        </Link>
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </CardContent>
    </Card>
  );
}
