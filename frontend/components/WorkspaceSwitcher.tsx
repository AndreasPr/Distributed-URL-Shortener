"use client";
import { hasNotFoundPage } from "../lib/system-page";
import { useEffect, useRef, useState } from "react";
import { useWorkspaceIdentity } from "./WorkspaceIdentity";
import { realClient, Workspace } from "../lib/api";
import { designFont } from "../lib/design-font";
import { suggestSlug, validSlug } from "../lib/workspace-settings";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "./ui/dialog";
export function WorkspaceSwitcher() {
  const [rows, setRows] = useState<Workspace[]>([]);
  const shared = useWorkspaceIdentity();
  const current = shared?.identity?.workspace_id ?? "";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false), [name, setName] = useState(""), [slug, setSlug] = useState("");
  const [edited, setEdited] = useState(false), [createError, setCreateError] = useState("");
  const createButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (hasNotFoundPage()) return;
    let active = true;
    const load = () => realClient.workspaces().then(rows => { if (active) { setRows(rows); setError(""); } })
      .catch(error => { if (active) setError(error.message); });
    void load();
    window.addEventListener("workspace-list-changed", load);
    return () => { active = false; window.removeEventListener("workspace-list-changed", load); };
  }, []);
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
    setBusy(true); setCreateError("");
    try {
      const workspace = await realClient.createWorkspace(name.trim(), slug);
      setRows(await realClient.workspaces());
      await switchTo(workspace.id);
      setOpen(false);
    } catch (cause) { setCreateError(cause instanceof Error ? cause.message : "Could not create workspace."); }
    finally { setBusy(false); }
  }
  return (
    <div className="flex min-w-0 flex-wrap items-center gap-1">
      <label className="sr-only" htmlFor="workspace">
        Workspace
      </label>
      <select
        className="min-h-11 min-w-0 w-36 max-w-full rounded-lg border bg-muted px-3 text-sm font-medium"
        id="workspace"
        disabled={busy || !current}
        value={current}
        onChange={(e) => switchTo(e.target.value)}
      >
        {rows.map((row) => (
          <option key={row.id} value={row.id}>
            {row.name}
          </option>
        ))}
      </select>
      {!shared?.identity && !shared?.error && <span aria-hidden className="h-11 w-28" />}
      {shared?.identity?.role === "owner" && !shared.error && <Button ref={createButton} className="min-h-11 text-xs" size="sm" variant="ghost" onClick={() => { setName(""); setSlug(""); setEdited(false); setCreateError(""); setOpen(true); }}>New workspace</Button>}
      <Dialog open={open} onOpenChange={value => { if (!busy) setOpen(value); }}>
        <DialogContent data-design="v2" className={`${designFont.variable} [&>button]:min-h-11 [&>button]:min-w-11`} onCloseAutoFocus={event => {event.preventDefault();createButton.current?.focus();}}>
          <DialogTitle className="pr-10">New workspace</DialogTitle><DialogDescription>Create a workspace with yourself as owner. A unique slug identifies it.</DialogDescription>
          <form onSubmit={create} className="space-y-3">
            <label className="block" htmlFor="workspace-name">Workspace name</label><Input className="min-h-11" id="workspace-name" required maxLength={100} value={name} onChange={event => {setName(event.target.value);if (!edited) setSlug(suggestSlug(event.target.value));}} />
            <label className="block" htmlFor="workspace-slug">Slug</label><Input className="min-h-11" id="workspace-slug" required minLength={3} maxLength={100} value={slug} aria-describedby="slug-help" aria-invalid={!!slug && !validSlug(slug)} onChange={event => {setEdited(true);setSlug(event.target.value);}} />
            <p id="slug-help" className="text-sm">Use 3–100 lowercase letters, digits and single hyphens, with no leading or trailing hyphen.</p>
            {createError && <p role="alert">{createError}</p>}
            <div className="flex flex-wrap gap-2"><Button className="min-h-11" type="button" variant="outline" disabled={busy} onClick={() => setOpen(false)}>Cancel</Button><Button className="min-h-11" disabled={busy || !validSlug(slug) || !name.trim()}>Create workspace</Button></div>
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
}
