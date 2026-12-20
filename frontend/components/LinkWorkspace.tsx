"use client";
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
import { Card } from "./ui/card";
import { StatCard } from "./ui/stat-card";
import { Onboarding } from "./Onboarding";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { useLinkActions } from "./LinkActions";
import URLTable from "./URLTable";
export default function LinkWorkspace({
  overview = false,
}: {
  overview?: boolean;
}) {
  const shared = useWorkspaceIdentity();
  const { setCodes, create } = useLinkActions();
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
    <main data-design="v2" className={designFont.variable}>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-card p-4 shadow-xs sm:p-5">
          <h1
            data-overview={overview}
            className="text-xl font-bold tracking-tight"
          >
            {overview ? "Dashboard" : "Links"}
          </h1>
          {demo && <span>Sample</span>}
          {(demo ||
            (shared?.identity && shared.identity.role !== "viewer")) && (
            <Button onClick={create} aria-label="Create link">
              Create link
            </Button>
          )}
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
                  ["Clicks on listed links", stats.clicks],
                  ["Links shown", stats.links],
                  ["Links expiring soon", stats.expiring],
                  ["Agent-created links (loaded)", agents],
                ] as const
              ).map(([title, value]) => (
                <StatCard
                  key={title}
                  title={title}
                  value={loading ? "…" : error ? "Unavailable" : String(value)}
                  description={
                    (demo ? "Sample · " : "") +
                    (title === "Links expiring soon" ? "Next 7 days · " : "") +
                    (error || loading ? "Loaded links" : subset)
                  }
                />
              ))}
            </section>
            <div className="grid gap-6 lg:grid-cols-3">
              <section
                aria-label="Top links by clicks"
                className="min-w-0 rounded-xl border bg-card p-5 lg:col-span-2"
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
              <Onboarding />
            </div>
          </>
        )}
        <Card className="min-w-0 p-4 sm:p-6">
          {overview && (
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2>Recent URLs</h2>
              <Link
                className="inline-flex min-h-11 items-center text-sm font-medium underline"
                prefetch={false}
                href={linkPath}
              >
                View all links
              </Link>
            </div>
          )}
          <div className="mb-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <label htmlFor="link-search">
              Search links
              <Input
                id="link-search"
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
                <option value="all">All</option>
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
                <option value="">All origins</option>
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
          <URLTable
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
          {!preview && hasMore && !error && (
            <Button
              className="mt-4 min-h-11"
              disabled={loading}
              onClick={() => void reload(urls.length)}
            >
              Load more
            </Button>
          )}
        </Card>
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
