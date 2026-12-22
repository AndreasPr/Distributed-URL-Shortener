"use client";
import { OriginBadge } from "./OriginBadge";
import { ImportLinksDialog } from "./ImportLinksDialog";
import {
  Archive,
  ArchiveRestore,
  BarChart3,
  Calendar,
  Edit2,
  Lock,
  QrCode,
  Copy,
  ExternalLink,
  Layers,
  Trash2,
} from "lucide-react";
import Link from "next/link";
import { useRef, useState, useSyncExternalStore } from "react";
import { toast } from "sonner";
import { apiClient, APIError, type URLEntry } from "../lib/api";
import { useDemoMode } from "../lib/auth/demo-route";
import { EditLinkDialog, ArchiveLinkDialog } from "./EditLinkDialog";
import { QrDialog } from "./QrDialog";
import { shortLink } from "../lib/short-link";
import { expiryState, formatDate } from "../lib/link-dates";
import { designFont } from "../lib/design-font";
import { useLinkActions } from "./LinkActions";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { Button } from "./ui/button";
import { Badge } from "./ui/badge";
import { Skeleton } from "./ui/skeleton";
import { EmptyState } from "./ui/empty-state";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "./ui/dialog";

type Props = {
  showImport?: boolean;
  entries: URLEntry[];
  loading?: boolean;
  error?: string | null;
  reload: () => void;
  onTag?: (tag: string) => void;
  filtered?: boolean;
  clearFilters?: () => void;
};
const subscribe = () => () => {};
const clientReady = () => true;
const serverReady = () => false;

export function ImportAction({ reload, compact = false }: Pick<Props, "reload"> & { compact?: boolean }) {
  const ready = useSyncExternalStore(subscribe, clientReady, serverReady);
  const importTrigger = useRef<HTMLButtonElement | null>(null);
  const [importOpen, setImportOpen] = useState(false);
  return (
    <>
      <Button
        disabled={!ready}
        ref={importTrigger}
        className="min-h-11"
        variant="outline"
        onClick={() => setImportOpen(true)}
      >
        {!compact && <Layers aria-hidden size={14} />}Import CSV
      </Button>
      {importOpen && (
        <ImportLinksDialog
          returnFocus={() => importTrigger.current?.focus()}
          onClose={() => setImportOpen(false)}
          onCreated={reload}
        />
      )}
    </>
  );
}

export default function URLTable({
  showImport = true,
  entries,
  loading,
  error,
  reload,
  onTag,
  filtered,
  clearFilters,
}: Props) {
  const demo = useDemoMode();
  const shared = useWorkspaceIdentity();
  const { create } = useLinkActions();
  const canDelete = demo || (!!shared?.identity && shared.identity.role !== "viewer");
  const [checked, setChecked] = useState<string[]>([]);
  const chosen = entries.filter((entry) => checked.includes(entry.short_code));
  async function copySelection() {
    try {
      await navigator.clipboard.writeText(
        chosen.map((entry) => (demo ? entry.short_code : shortLink(entry.short_code))).join("\n"),
      );
      toast.success("Selection copied.");
    } catch {
      toast.error("Copy unavailable.");
    }
  }
  const [selected, setSelected] = useState<URLEntry | null>(null);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState("");
  const trigger = useRef<HTMLButtonElement | null>(null);
  const heading = useRef<HTMLParagraphElement | null>(null);
  async function remove() {
    if (!selected || busy) return;
    setBusy(true);
    setFailure("");
    try {
      let alreadyGone = false;
      try {
        await apiClient.deleteUrl(selected.short_code);
      } catch (error) {
        if (!(error instanceof APIError && error.status === 404)) throw error;
        alreadyGone = true;
      }
      setSelected(null);
      reload();
      toast.success(alreadyGone ? "Link unavailable; list refreshed." : "Link deleted.");
    } catch (error) {
      setFailure(error instanceof Error ? error.message : "Could not delete link.");
    } finally {
      setBusy(false);
    }
  }
  async function copy(entry: URLEntry) {
    try {
      await navigator.clipboard.writeText(demo ? entry.short_code : shortLink(entry.short_code));
      toast.success("Copied.");
      window.dispatchEvent(new CustomEvent("onboarding", { detail: "copy" }));
    } catch {
      toast.error("Copy unavailable; select the link to copy it manually.");
    }
  }
  return (
    <section
      aria-label="Recent links"
      className="space-y-4 [&_td_button]:min-h-11 [&_td_button]:min-w-11 [&_td_button]:p-1.5"
    >
      {canDelete && showImport && <ImportAction compact reload={reload} />}
      <p ref={heading} tabIndex={-1} className="text-sm text-muted-foreground">
        Showing {entries.length} links
      </p>
      {!showImport && !loading && !error && chosen.length > 0 && (
        <Button variant="outline" onClick={copySelection}>
          <Copy />
          Copy selected ({chosen.length})
        </Button>
      )}
      {loading ? (
        <div role="status" aria-label="Loading links" className="space-y-3">
          <span className="sr-only">Loading recent URLs...</span>
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-20 w-full" />
          ))}
        </div>
      ) : error ? (
        <div role="alert" className="rounded-lg border p-4">
          <p>{error}</p>
          <Button variant="outline" onClick={reload}>
            Retry
          </Button>
        </div>
      ) : !entries.length && filtered ? (
        <EmptyState
          title="No matches"
          description="Try another search or clear the filters."
          action={
            <Button variant="outline" onClick={clearFilters}>
              Clear filters
            </Button>
          }
        />
      ) : !entries.length ? (
        <EmptyState
          title="No links yet"
          description={
            canDelete ? "Create your first link to start tracking clicks." : "This workspace has no links to view."
          }
          action={canDelete ? <Button onClick={create}>Create your first link</Button> : undefined}
        />
      ) : (
        <div className="relative w-full rounded-lg border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a]">
          <table className="block w-full caption-bottom text-xs text-left md:table md:table-fixed">
            <thead className="sr-only md:not-sr-only md:table-header-group border-b border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/[0.02] text-slate-600 dark:text-slate-400 font-semibold tracking-wider uppercase text-[10px]">
              <tr>
                {!showImport && (
                  <th scope="col" className="w-10 text-center">
                    <input
                      type="checkbox"
                      aria-label="Select all links"
                      className="size-4 accent-blue-600"
                      checked={chosen.length === entries.length}
                      onChange={(event) => setChecked(event.target.checked ? entries.map((e) => e.short_code) : [])}
                    />
                  </th>
                )}
                {(showImport
                  ? ["Short Link", "Destination Target", "Creator", "Clicks", "Status", "Actions"]
                  : ["Short Link & Alias", "Target Destination", "Origin Creator", "Total Clicks", "Status", "Actions"]
                ).map((label, i) => (
                  <th
                    key={label}
                    scope="col"
                    className={
                      "h-9 px-3.5 align-middle font-medium! text-[10px]! bg-transparent! select-none " +
                      (i === 3 || i === 5 ? "text-right " : "") +
                      ["w-[18%]", "w-[18%]", "w-[14%]", "w-[10%]", "w-[14%]", ""][i]
                    }
                  >
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody
              className="block md:table-row-group data-[overview=false]:[&_td]:align-top data-[overview=true]:[&_td]:align-middle divide-y divide-slate-100 dark:divide-white/5 text-slate-800 dark:text-slate-200"
              data-overview={showImport}
            >
              {entries.map((entry) => {
                const code = entry.short_code;
                const marked = checked.includes(code);
                const url = demo ? code : shortLink(code);
                const detail = (demo ? "/demo" : "") + "/links/" + encodeURIComponent(code);
                const expiry = expiryState(entry.expires_at);
                return (
                  <tr
                    key={code}
                    data-state={marked ? "selected" : undefined}
                    className="block md:table-row transition-colors hover:bg-slate-50/80 dark:hover:bg-white/[0.03] data-[state=selected]:bg-slate-100 dark:data-[state=selected]:bg-white/[0.06]"
                  >
                    {!showImport && (
                      <td className="block md:table-cell w-10 align-top text-center pt-3.5">
                        <input
                          type="checkbox"
                          aria-label={`Select ${code}`}
                          className="size-4 accent-blue-600"
                          checked={marked}
                          onChange={() => setChecked(marked ? checked.filter((id) => id !== code) : [...checked, code])}
                        />
                      </td>
                    )}
                    <td className="block md:table-cell p-3.5 break-all">
                      <div className="space-y-1">
                        <div className="flex items-center gap-1.5 font-mono text-xs font-semibold">
                          <Link
                            href={detail}
                            className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
                          >
                            <span>{entry.title || code}</span>
                          </Link>
                          {!showImport && entry.password_protected && (
                            <Lock aria-hidden className="size-3 text-amber-500" />
                          )}
                          {!showImport && entry.expires_at && (
                            <Calendar aria-hidden className="size-3 text-slate-400" />
                          )}
                        </div>
                        {!demo && (
                          <p
                            className="text-[11px] text-slate-700 dark:text-slate-300 font-medium truncate"
                            title={url}
                          >
                            {url}
                          </p>
                        )}
                        {demo && <p>This is not a working redirect link.</p>}
                        <div className="flex flex-wrap gap-1">
                          {entry.tags?.map((tag) => (
                            <Button
                              key={tag}
                              variant="outline"
                              className="min-h-11 max-w-full whitespace-normal break-all"
                              aria-label={`Filter tag ${tag}`}
                              onClick={() => onTag?.(tag)}
                            >
                              {tag}
                            </Button>
                          ))}
                        </div>
                      </div>
                    </td>
                    <td className="block md:table-cell p-3.5 text-xs text-muted-foreground max-w-sm">
                      <span title={entry.long_url} className="truncate block">
                        {entry.long_url}
                      </span>
                      <p className="text-[11px] font-mono pt-1">Created {formatDate(entry.created_at)}</p>
                    </td>
                    <td className="block md:table-cell p-3.5 text-xs">
                      <OriginBadge link={entry} />
                    </td>
                    <td
                      className={
                        showImport
                          ? "block md:table-cell p-3.5 font-semibold md:text-right break-all"
                          : "block md:table-cell p-3.5 font-semibold font-mono md:text-right break-all"
                      }
                    >
                      <span className="md:hidden">Clicks: </span>
                      {entry.click_count.toLocaleString()}
                    </td>
                    <td className="block md:table-cell p-3.5">
                      <div className="flex flex-wrap gap-1 [&_span]:max-w-full [&_span]:whitespace-normal">
                        {entry.password_protected && <Badge variant="secondary">Password protected</Badge>}
                        {entry.archived_at && <Badge variant="secondary">Archived</Badge>}
                        <Badge variant="secondary">
                          {expiry === "expired"
                            ? "Expired"
                            : expiry === "none"
                              ? "No expiry"
                              : expiry === "invalid"
                                ? "Expiry unavailable"
                                : `Expires ${formatDate(entry.expires_at)}`}
                        </Badge>
                      </div>
                    </td>
                    <td className="block md:table-cell p-3.5 text-right">
                      <div
                        className={
                          showImport
                            ? "flex flex-wrap items-center justify-end gap-1.5"
                            : "flex flex-wrap items-center justify-end gap-1"
                        }
                      >
                        <Button
                          variant="ghost"
                          size="sm"
                          title="Copy shortlink"
                          className="p-1.5 rounded hover:bg-slate-100 dark:hover:bg-white/10 text-muted-foreground hover:text-slate-900 dark:hover:text-white transition-colors"
                          aria-label={`Copy ${code}`}
                          onClick={() => copy(entry)}
                        >
                          <Copy className="w-3.5 h-3.5" />
                        </Button>
                        {!demo && /^https?:\/\//.test(url) && (
                          <a
                            className="inline-flex items-center justify-center min-h-11 min-w-11 rounded hover:bg-muted"
                            href={url}
                            target="_blank"
                            rel="noreferrer"
                            title="Open short link"
                            aria-label={`Open ${code}`}
                          >
                            <ExternalLink className="size-3.5" />
                          </a>
                        )}
                        <QrDialog
                          icon={<QrCode className="size-3.5" />}
                          code={code}
                          passwordProtected={entry.password_protected}
                        />
                        {!showImport && (
                          <Link
                            prefetch={false}
                            title="Analytics"
                            aria-label={`Analytics for ${code}`}
                            href={(demo ? "/demo" : "") + "/analytics?code=" + encodeURIComponent(code)}
                            className="inline-flex items-center justify-center min-h-11 min-w-11 p-1.5 rounded hover:bg-slate-100 dark:hover:bg-white/10 text-muted-foreground"
                          >
                            <BarChart3 className="size-3.5" />
                          </Link>
                        )}
                        {canDelete && (
                          <>
                            <EditLinkDialog icon={<Edit2 className="size-3.5" />} link={entry} onSaved={reload} />
                            <ArchiveLinkDialog
                              icon={
                                entry.archived_at ? (
                                  <ArchiveRestore className="size-3.5" />
                                ) : (
                                  <Archive className="size-3.5" />
                                )
                              }
                              link={entry}
                              onSaved={reload}
                            />
                            <Button
                              variant="ghost"
                              size="sm"
                              title="Delete Short Link"
                              className="p-1.5 rounded hover:bg-rose-50 dark:hover:bg-rose-950/40 text-muted-foreground hover:text-rose-700 dark:hover:text-rose-300 transition-colors"
                              aria-label={`Delete ${code}`}
                              onClick={(event) => {
                                trigger.current = event.currentTarget;
                                setFailure("");
                                setSelected(entry);
                              }}
                            >
                              <Trash2 className="size-3.5" />
                            </Button>
                          </>
                        )}
                        <Link
                          href={detail}
                          className="inline-flex items-center min-h-11 text-xs hover:underline"
                          aria-label={`Details for ${code}`}
                        >
                          Details
                        </Link>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      <Dialog
        open={!!selected}
        onOpenChange={(open) => {
          if (!open && !busy) setSelected(null);
        }}
      >
        <DialogContent
          data-design="v2"
          className={designFont.variable}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            (trigger.current?.isConnected ? trigger.current : heading.current)?.focus();
          }}
        >
          <DialogTitle>Delete link?</DialogTitle>
          <DialogDescription className="break-all">
            Remove {selected?.short_code}? It will stop redirecting. This cannot be undone here.
          </DialogDescription>
          {failure && <p role="alert">{failure}</p>}
          <div className="flex flex-wrap gap-3">
            <Button variant="outline" disabled={busy} onClick={() => setSelected(null)}>
              Cancel
            </Button>
            <Button disabled={busy} onClick={remove}>
              {busy ? "Deleting…" : "Confirm delete"}
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    </section>
  );
}
