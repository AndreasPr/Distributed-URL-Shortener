"use client";
import { hasNotFoundPage } from "../lib/system-page";
import { useEffect, useRef, useState } from "react";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { realClient, Workspace } from "../lib/api";
import { designFont } from "../lib/design-font";
import { suggestSlug, validSlug } from "../lib/workspace-settings";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
} from "./ui/dialog";
import { Check, Plus, ChevronsUpDown } from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "./ui/dropdown-menu";
export function useWorkspaceSwitcher(demo: boolean, count: number) {
  const [rows, setRows] = useState<Workspace[]>([]);
  const shared = useWorkspaceIdentity();
  const current = shared?.identity?.workspace_id ?? "";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false),
    [name, setName] = useState(""),
    [slug, setSlug] = useState("");
  const [edited, setEdited] = useState(false),
    [createError, setCreateError] = useState("");
  const createButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (demo || hasNotFoundPage()) return;
    let active = true;
    const load = () =>
      realClient
        .workspaces()
        .then((rows) => {
          if (active) {
            setRows(rows);
            setError("");
          }
        })
        .catch((error) => {
          if (active) setError(error.message);
        });
    void load();
    window.addEventListener("workspace-list-changed", load);
    return () => {
      active = false;
      window.removeEventListener("workspace-list-changed", load);
    };
  }, [demo]);
  async function switchTo(id: string) {
    setBusy(true);
    setError("");
    const previous = current;
    realClient.setWorkspace(id);
    try {
      await shared?.refresh();
      window.dispatchEvent(new Event("workspace-changed"));
    } catch (error) {
      realClient.setWorkspace(previous);
      setError(
        error instanceof Error ? error.message : "Workspace unavailable",
      );
    } finally {
      setBusy(false);
    }
  }
  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (busy || !validSlug(slug) || !name.trim()) return;
    setBusy(true);
    setCreateError("");
    try {
      const workspace = await realClient.createWorkspace(name.trim(), slug);
      setRows(await realClient.workspaces());
      await switchTo(workspace.id);
      setOpen(false);
    } catch (cause) {
      setCreateError(
        cause instanceof Error ? cause.message : "Could not create workspace.",
      );
    } finally {
      setBusy(false);
    }
  }
  const selected = rows.find((row) => row.id === current);
  const workspaceName = demo
    ? "Sample workspace"
    : (selected?.name ?? "Workspace");
  const picker = (
    <div className="min-w-0">
      <DropdownMenu modal={false}>
        <DropdownMenuTrigger asChild>
          <button
            type="button"
            aria-label="Workspace"
            value={current}
            disabled={demo || busy || !current || !rows.length}
            ref={createButton}
            className="flex w-full items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2 text-left transition-colors hover:bg-slate-100 dark:border-white/10 dark:bg-white/[0.03] dark:hover:bg-white/[0.06]"
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <span className="grid size-7 shrink-0 place-items-center rounded-md border border-blue-500/20 bg-blue-600 text-xs font-bold text-white dark:bg-blue-600/30">
                {workspaceName.charAt(0)}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-xs font-semibold text-slate-900 dark:text-slate-100">
                  {workspaceName}
                </span>
                <span className="flex gap-1.5 text-[10px] text-slate-600 dark:text-slate-400">
                  <span className="capitalize">
                    {demo
                      ? "Sample"
                      : (selected?.plan ?? shared?.identity?.role)}
                  </span>
                  {count > 0 && (
                    <span>
                      · {count} {count === 1 ? "link" : "links"} loaded
                    </span>
                  )}
                </span>
              </span>
            </span>
            {!demo && (
              <ChevronsUpDown className="size-4 shrink-0 text-slate-500 dark:text-slate-400" />
            )}
          </button>
        </DropdownMenuTrigger>
        <DropdownMenuContent
          data-design="v2"
          align="start"
          aria-label="Available Workspaces"
          className={
            designFont.variable +
            " w-[var(--radix-dropdown-menu-trigger-width)] border-slate-200 bg-white dark:border-white/10 dark:bg-[#0f111a]"
          }
        >
          <div className="px-2 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">
            Available Workspaces
          </div>
          <div className="max-h-56 space-y-0.5 overflow-y-auto">
            {rows.map((row) => (
              <DropdownMenuItem
                key={row.id}
                textValue={row.name}
                aria-current={current === row.id ? true : undefined}
                onSelect={() => {
                  if (row.id !== current) void switchTo(row.id);
                }}
                className="cursor-pointer p-2 text-xs aria-current:bg-blue-50 aria-current:text-blue-800 dark:aria-current:bg-blue-950/40 dark:aria-current:text-blue-300"
              >
                <span className="grid size-5 shrink-0 place-items-center rounded bg-slate-200 text-[10px] font-bold dark:bg-white/10">
                  {row.name.charAt(0)}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate leading-none">
                    {row.name}
                  </span>
                  <span className="mt-0.5 block truncate text-[10px] text-slate-600 dark:text-slate-300">
                    {row.slug}
                  </span>
                </span>
                {row.plan && (
                  <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] dark:bg-white/10">
                    {row.plan}
                  </span>
                )}
                {current === row.id && (
                  <Check className="size-3.5 shrink-0 text-blue-600 dark:text-blue-400" />
                )}
              </DropdownMenuItem>
            ))}
          </div>
          {shared?.identity?.role === "owner" && !shared.error && (
            <>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                className="cursor-pointer p-2 text-xs"
                onSelect={() => {
                  setName("");
                  setSlug("");
                  setEdited(false);
                  setCreateError("");
                  setOpen(true);
                }}
              >
                <Plus className="size-3.5 text-blue-600 dark:text-blue-400" />
                Create Workspace
              </DropdownMenuItem>
            </>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      <Dialog
        open={open}
        onOpenChange={(value) => {
          if (!busy) setOpen(value);
        }}
      >
        <DialogContent
          data-design="v2"
          className={`${designFont.variable} [&>button]:min-h-11 [&>button]:min-w-11`}
          onCloseAutoFocus={(event) => {
            event.preventDefault();
            createButton.current?.focus();
          }}
        >
          <DialogTitle className="pr-10">New workspace</DialogTitle>
          <DialogDescription>
            Create a workspace with yourself as owner. A unique slug identifies
            it.
          </DialogDescription>
          <form onSubmit={create} className="space-y-3">
            <label className="block" htmlFor="workspace-name">
              Workspace name
            </label>
            <Input
              className="min-h-11"
              id="workspace-name"
              required
              maxLength={100}
              value={name}
              onChange={(event) => {
                setName(event.target.value);
                if (!edited) setSlug(suggestSlug(event.target.value));
              }}
            />
            <label className="block" htmlFor="workspace-slug">
              Slug
            </label>
            <Input
              className="min-h-11"
              id="workspace-slug"
              required
              minLength={3}
              maxLength={100}
              value={slug}
              aria-describedby="slug-help"
              aria-invalid={!!slug && !validSlug(slug)}
              onChange={(event) => {
                setEdited(true);
                setSlug(event.target.value);
              }}
            />
            <p id="slug-help" className="text-sm">
              Use 3–100 lowercase letters, digits and single hyphens, with no
              leading or trailing hyphen.
            </p>
            {createError && <p role="alert">{createError}</p>}
            <div className="flex flex-wrap gap-2">
              <Button
                className="min-h-11"
                type="button"
                variant="outline"
                disabled={busy}
                onClick={() => setOpen(false)}
              >
                Cancel
              </Button>
              <Button
                className="min-h-11"
                disabled={busy || !validSlug(slug) || !name.trim()}
              >
                Create workspace
              </Button>
            </div>
          </form>
        </DialogContent>
      </Dialog>
      {(error || shared?.error) && (
        <p role="alert" className="text-xs">
          {error || shared?.error}
        </p>
      )}
    </div>
  );
  return { workspaceName, plan: selected?.plan, picker };
}
