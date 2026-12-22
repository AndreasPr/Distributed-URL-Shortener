"use client";
import {useConsoleUsage} from "./SidebarUsage";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { readLinkFilters } from "../lib/link-management";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { useCallback, useEffect, useRef, useState } from "react";
import { useDemoMode } from "../lib/auth/demo-route";
import { apiClient, type URLEntry } from "../lib/api";
import { designFont } from "../lib/design-font";
import { linkStats } from "../lib/link-dates";
import { Card, CardTitle, CardHeader, CardContent, CardDescription } from "./ui/card";
import {
  ArrowRight,
  Activity,
  BarChart3,
  Bot,
  SlidersHorizontal,
  Link2,
  Plus,
  Zap,
} from "lucide-react";
import ShortenForm from "./ShortenForm";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { useLinkActions } from "./LinkActions";
import URLTable, { ImportAction } from "./URLTable";
export default function LinkWorkspace({
  overview = false,
}: {
  overview?: boolean;
}) {
  const used = useConsoleUsage().data?.meters.find(m => m.name === "workspace_links")?.used;
  const shared = useWorkspaceIdentity();
  const { setCodes, create, openUtm, workspaceName, plan } = useLinkActions();
  const demo = useDemoMode();
  const router = useRouter(),
    pathname = usePathname(),
    params = useSearchParams();
  const query = `${params}`;
  const filters = readLinkFilters(new URLSearchParams(`${query}`));
  const filtered = !!(
    filters.q ||
    filters.tag ||
    filters.created_via ||
    filters.status !== "active"
  );
  const [hasMore, setHasMore] = useState(false);
  const controller = useRef<AbortController | null>(null);
  function changeFilters(change: Record<string, string>) {
    const next = new URLSearchParams(params.toString());
    Object.entries(change).forEach(([key, value]) => {
      if (value && value !== "active") next.set(key, value);
      else next.delete(key);
    });
    router.replace(pathname + (next.toString() ? "?" + next.toString() : ""), {
      scroll: false,
    });
  }
  const clearFilters = () =>
    changeFilters({ q: "", tag: "", status: "", created_via: "" });
  const [status, setStatus] = useState("Checking");
  const [urls, setUrls] = useState<URLEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [now, setNow] = useState(Date.now);
  const request = useRef({ generation: 0 });
  const reload = useCallback(
    async (offset = 0) => {
      controller.current?.abort();
      const abort = new AbortController();
      controller.current = abort;
      const generation = ++request.current.generation;
      setLoading(true);
      setError(null);
      try {
        const rows = await apiClient.searchUrls(
          { ...readLinkFilters(new URLSearchParams(`${query}`)), offset },
          abort.signal,
        );
        if (generation === request.current.generation) {
          setUrls((previous) => (offset ? [...previous, ...rows] : rows));
          setHasMore(rows.length === 20);
        }
      } catch (error) {
        if (!abort.signal.aborted && generation === request.current.generation)
          setError(
            error instanceof Error ? error.message : "Could not load links.",
          );
      } finally {
        if (generation === request.current.generation) {
          setLoading(false);
          setNow(Date.now());
        }
      }
    },
    [query],
  );
  useEffect(() => {
    let active = true;
    const tracker = request.current;
    const debounce = setTimeout(() => {
      if (active) void reload();
    }, 300);
    if (overview)
      apiClient
        .getHealth()
        .then((health) => {
          if (active) setStatus(health.status);
        })
        .catch(() => {
          if (active) setStatus("Unavailable");
        });
    const refresh = () => {
      void reload();
    };
    window.addEventListener("links-changed", refresh);
    const timer = setInterval(() => setNow(Date.now()), 30000);
    return () => {
      active = false;
      tracker.generation++;
      controller.current?.abort();
      clearTimeout(debounce);
      clearInterval(timer);
      window.removeEventListener("links-changed", refresh);
    };
  }, [reload, overview]);
  const canCreate =
    demo || (!!shared?.identity && shared.identity.role !== "viewer");
  const stats = linkStats(urls, now);
  useEffect(() => {
    setCodes(error || loading ? [] : urls.map((row) => row.short_code));
    return () => setCodes([]);
  }, [urls, error, loading, setCodes]);
  const agents = urls.filter((row) => row.created_via === "agent").length;
  const preview = overview && !filtered;
  const ranked = (overview ? [...urls] : [])
    .sort((a, b) => b.click_count - a.click_count)
    .slice(0, 5);
  const subset =
    "Among the " +
    urls.length +
    (urls.length === 1 ? " loaded link" : " loaded links");
  const linkPath = demo ? "/demo/links" : "/links";
  return (
    <main
      data-links-view={overview ? "dashboard" : "links"}
      data-design="v2"
      className={designFont.variable}
    >
      <div className="space-y-6">
        <div
          className={
            overview
              ? "rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a] p-4 sm:p-5 shadow-xs space-y-3"
              : ""
          }
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h1
                data-overview={overview}
                className="flex flex-wrap items-center gap-2 text-lg font-bold tracking-tight"
              >
                {overview ? "Workspace Dashboard" : "Short Links Management"}
                {!overview && !error && !loading && (
                  <span className="rounded bg-muted px-1.5 text-[10px] leading-4 font-mono">
                    {urls.length} loaded
                  </span>
                )}
                {overview && (demo || plan) && (
                  <span className="text-[10px] px-1.5 py-0.5 font-medium rounded bg-indigo-50 text-indigo-700 border border-indigo-200 dark:bg-indigo-950/40 dark:text-indigo-300 dark:border-indigo-800/50 font-mono">
                    {demo ? "Sample" : plan?.toUpperCase()}
                  </span>
                )}
              </h1>
              <p className="text-xs text-muted-foreground">
                Links and creation sources for <strong>{workspaceName}</strong>
              </p>
            </div>
            <div className="link-tools flex flex-wrap gap-2">
              {overview && (
                <Button asChild variant="outline" size="sm">
                  <Link prefetch={false} href={linkPath}>
                    <Link2 aria-hidden size={14} />
                    Browse All Links{used != null && Number.isSafeInteger(used) && used >= 0
                      ? <span title="Workspace usage at last load, including archived links"> ({used})</span>
                      : !loading && !error && <span> ({urls.length} loaded)</span>}
                  </Link>
                </Button>
              )}
              {!overview && canCreate && (
                <>
                  <Button variant="outline" size="sm" onClick={openUtm}>
                    <SlidersHorizontal aria-hidden size={14} />
                    UTM Builder
                  </Button>
                  <ImportAction reload={() => void reload()} />
                </>
              )}
              {canCreate && (
                <Button data-create-link="" size="sm" onClick={create}>
                  <Plus aria-hidden size={14} />
                  {overview ? "New Short Link" : "Create Short Link"}
                </Button>
              )}
            </div>
          </div>
          {overview && canCreate && <ShortenForm quick />}
        </div>
        {!demo && shared?.identity?.role === "viewer" && (
          <p role="status">
            This workspace is read-only for viewers. You can view links and
            analytics.
          </p>
        )}
        {overview && (
          <>
            <section
              aria-label="Link statistics"
              className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
            >
              {(
                [
                  [
                    "Clicks on listed links",
                    stats.clicks,
                    BarChart3,
                    "text-blue-600 dark:text-blue-400",
                  ],
                  [
                    "Active Short Links",
                    urls.filter((row) => !row.archived_at).length,
                    Link2,
                    "text-emerald-600 dark:text-emerald-400",
                  ],
                  [
                    "Links expiring soon",
                    stats.expiring,
                    Zap,
                    "text-amber-600 dark:text-amber-400",
                  ],
                  [
                    "Agent-created links (loaded)",
                    agents,
                    Bot,
                    "text-indigo-600 dark:text-indigo-400",
                  ],
                ] as const
              ).map(([title, value, Icon, color]) => (
                <Card
                  key={title}
                  className="flex flex-col justify-between p-5 gap-0"
                >
                  <div className="flex items-center justify-between gap-1 text-muted-foreground">
                    <h2 className="text-xs font-medium tracking-tight">
                      {title}
                    </h2>
                    <Icon aria-hidden className={"size-4 shrink-0 " + color} />
                  </div>
                  <div
                    data-slot="card-content"
                    className="mt-3 text-2xl font-bold font-mono tabular-nums tracking-tight"
                  >
                    {loading ? "…" : error ? "Unavailable" : value}
                  </div>
                  <p className="mt-2 text-xs text-muted-foreground">
                    {demo && "Sample · "}
                    {title === "Links expiring soon" && "Next 7 days · "}
                    {title === "Active Short Links" && "Not archived · "}
                    {error || loading ? "Loaded links" : subset}
                  </p>
                </Card>
              ))}
            </section>
            <section
              className="traffic-panel rounded-lg border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a] shadow-xs"
              aria-label="Redirect traffic and agent attribution"
            >
              <div className="p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
                <h2 className="flex items-center gap-2 text-base font-semibold">
                  <Activity className="size-4 text-primary" aria-hidden />
                  Redirect Traffic &amp; Agent Attribution
                </h2>
                <p className="mt-1 text-xs text-muted-foreground">
                  Monthly workspace traffic and agent invocation history are
                  unavailable.
                </p>
              </div>
              <div className="p-5 md:p-6">
                <div className="grid gap-5 min-h-48 sm:min-h-56 items-center md:grid-cols-3">
                  <div className="md:col-span-2">
                    <p className="text-xs text-muted-foreground mb-3">
                      Creation source ·{" "}
                      {loading || error ? "Loaded links" : subset}
                    </p>
                    <ul className="space-y-2 text-xs">
                      {(["human", "api", "agent", "unknown"] as const).map(
                        (origin, index) => {
                          const count = urls.filter(
                            (row) => (row.created_via ?? "unknown") === origin,
                          ).length;
                          const color = [
                            "bg-blue-600",
                            "bg-emerald-600",
                            "bg-indigo-500",
                            "bg-slate-500",
                          ][index];
                          return (
                            <li
                              key={origin}
                              className="grid grid-cols-[8rem_1fr_auto] items-center gap-3"
                            >
                              <span className="flex items-center gap-2">
                                <span
                                  className={"size-2 rounded-full " + color}
                                />
                                {
                                  [
                                    "Human",
                                    "API",
                                    "Agent (reported)",
                                    "Unknown",
                                  ][index]
                                }
                              </span>
                              <span className="rounded-full h-2 bg-muted overflow-hidden">
                                <span
                                  className={"block h-full " + color}
                                  style={{
                                    width:
                                      loading || error || !urls.length
                                        ? "0%"
                                        : (100 * count) / urls.length + "%",
                                  }}
                                />
                              </span>
                              <span className="font-mono">
                                {loading || error ? "—" : count}
                              </span>
                            </li>
                          );
                        },
                      )}
                    </ul>
                  </div>
                  <div className="rounded-lg border border-dashed p-4 text-xs text-muted-foreground flex items-center">
                    Open an individual link for its click history. Agent labels
                    are self-reported.
                  </div>
                </div>
              </div>
            </section>
            <div className="min-w-0">
              <section
                aria-label="Top links by clicks"
                className="min-w-0 rounded-xl border bg-card p-5"
              >
                <h2>Top links by clicks</h2>
                <p className="mb-4 text-xs text-muted-foreground">
                  {demo && "Sample · "}
                  {loading || error ? "Based on loaded links" : subset}
                </p>
                {loading ? (
                  <div className="h-40 animate-pulse rounded-lg bg-muted motion-reduce:animate-none" />
                ) : error ? (
                  <p>Ranking unavailable</p>
                ) : !ranked.length ? (
                  <p>Create a link to see its clicks here.</p>
                ) : (
                  <ol>
                    {ranked.map((row) => (
                      <li
                        key={row.short_code}
                        className="grid grid-cols-[minmax(0,1fr)_2fr_auto] items-center gap-3 py-2 text-xs tabular-nums"
                      >
                        <span
                          className="truncate font-mono"
                          title={row.short_code}
                        >
                          {row.short_code}
                        </span>
                        <span aria-hidden className="h-2 rounded-full bg-muted">
                          <span
                            className="block h-full rounded-full bg-primary"
                            style={{
                              width:
                                (100 * row.click_count) /
                                  Math.max(1, ranked[0].click_count) +
                                "%",
                            }}
                          />
                        </span>
                        <span>{row.click_count}</span>
                      </li>
                    ))}
                  </ol>
                )}
              </section>
            </div>
          </>
        )}
        <div className="min-w-0 space-y-6">
          <div className="link-filters rounded-lg border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a] shadow-xs p-4 grid gap-3 text-xs font-medium sm:grid-cols-2 xl:grid-cols-[2fr_1fr_1fr_1fr] [&_input]:mt-1 [&_select]:mt-1">
            <label htmlFor="link-search">
              Search links
              <Input
                id="link-search"
                placeholder="Search links…"
                maxLength={100}
                value={filters.q}
                onChange={(e) => changeFilters({ q: e.target.value })}
              />
            </label>
            <div>
              <label htmlFor="link-status">Status</label>
              <select
                id="link-status"
                className="block min-h-11 w-full rounded border bg-background px-2"
                value={filters.status}
                onChange={(e) => changeFilters({ status: e.target.value })}
              >
                <option value="active">Active</option>
                <option value="archived">Archived</option>
                <option value="all">All Statuses</option>
              </select>
            </div>
            <label htmlFor="link-tag">
              Tag filter
              <Input
                id="link-tag"
                maxLength={32}
                value={filters.tag}
                onChange={(e) => changeFilters({ tag: e.target.value })}
              />
            </label>
            <div>
              <label htmlFor="link-origin">Created via</label>
              <select
                id="link-origin"
                className="block min-h-11 w-full rounded border bg-background px-2"
                value={filters.created_via || ""}
                onChange={(e) => changeFilters({ created_via: e.target.value })}
              >
                <option value="">All Creators</option>
                <option value="human">Human</option>
                <option value="api">API</option>
                <option value="agent">Agent (self-reported)</option>
                <option value="unknown">Unknown</option>
              </select>
            </div>
          </div>
          <p className="mb-3 text-sm text-muted-foreground">
            Active means not archived; expired or blocked links may still
            appear. Archived links still count toward your cap; delete to free
            capacity.
          </p>
          {filtered && (
            <div className="mb-3 flex flex-wrap gap-2">
              {(["q", "tag", "status", "created_via"] as const)
                .filter(
                  (key) =>
                    filters[key] &&
                    (key !== "status" || filters.status !== "active"),
                )
                .map((key) => (
                  <Button
                    key={key}
                    className="min-h-11"
                    variant="outline"
                    onClick={() => changeFilters({ [key]: "" })}
                    aria-label={`Remove ${key} filter`}
                  >
                    {key}: {filters[key]} ×
                  </Button>
                ))}
              <Button variant="outline" onClick={clearFilters}>
                Clear filters
              </Button>
            </div>
          )}
          <Card className="min-w-0">
            {overview && <CardHeader className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <CardTitle className="text-base"><h2>Recent Short Links</h2></CardTitle>
                <CardDescription>Recently created short links and their destinations</CardDescription>
              </div>
              <Button variant="outline" size="sm" asChild>
                <Link prefetch={false} href={linkPath}>View all links <ArrowRight className="w-3.5 h-3.5" /></Link>
              </Button>
            </CardHeader>}
            <CardContent className="min-w-0">
          <URLTable
            showImport={overview}
            entries={preview ? urls.slice(0, 5) : urls}
            loading={loading && !urls.length}
            error={error}
            reload={() => {
              void reload();
            }}
            onTag={(tag) => changeFilters({ tag })}
            filtered={filtered}
            clearFilters={clearFilters}
          />
            </CardContent>
          </Card>
          {!preview && hasMore && !error && (
            <Button
              className="mt-4 min-h-11"
              disabled={loading}
              onClick={() => void reload(urls.length)}
            >
              Load more
            </Button>
          )}
        </div>
        {overview && (
          <Card className="p-4">
            <h2 className="font-semibold">Service status</h2>
            <p>{status}</p>
            <p className="text-sm text-muted-foreground">Status at page load</p>
            <Link
              href={demo ? "/demo/health" : "/health"}
              className="underline"
            >
              View health
            </Link>
          </Card>
        )}
      </div>
    </main>
  );
}
