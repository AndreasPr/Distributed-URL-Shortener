"use client";
import {PlanLimitHint} from '../../../../components/PlanLimitHint';
import { useCallback, useEffect, useRef, useState } from "react";
import { realClient, type MembersResponse, type WorkspaceMember, type MemberRole } from "../../../../lib/api";
import { designFont } from "../../../../lib/design-font";
import { formatKeyDate } from "../../../../lib/key-dates";
import { memberLabel, validInviteEmail } from "../../../../lib/workspace-settings";
import { useWorkspaceIdentity } from "../../../../components/WorkspaceIdentity";
import { SettingsNav } from "../../../../components/SettingsNav";
import { Button } from "../../../../components/ui/button";
import { Input } from "../../../../components/ui/input";
import { Badge } from "../../../../components/ui/badge";
import { EmptyState } from "../../../../components/ui/empty-state";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "../../../../components/ui/dialog";

const roles: MemberRole[] = ["viewer", "member", "admin", "owner"];
const control = "min-h-11 rounded-md border bg-background px-3 py-2";
export default function MembersPage() {
  const shared = useWorkspaceIdentity();
  return <main data-design="v2" className={`${designFont.variable} mx-auto max-w-5xl space-y-6 p-4 sm:p-8`}>
    <SettingsNav /><h2 className="text-lg font-bold">Workspace members</h2>
    {shared?.identity ? <Members key={shared.identity.workspace_id} /> : <p role="status">{shared?.error || "Checking workspace permissions…"}</p>}
  </main>;
}
function Members() {
  const shared = useWorkspaceIdentity()!;
  const identity = shared.identity!;
  const [removed, setRemoved] = useState(false);
  const owner = identity.role === "owner" && !removed;
  const [data, setData] = useState<MembersResponse>({ members: [], pending_invites: [] });
  const [loading, setLoading] = useState(true), [error, setError] = useState(""), [message, setMessage] = useState("");
  const [email, setEmail] = useState(""), [inviteRole, setInviteRole] = useState<Exclude<MemberRole, "owner">>("member");
  const [action, setAction] = useState<{ member: WorkspaceMember; role: MemberRole | null } | null>(null);
  const [busy, setBusy] = useState(false), [actionError, setActionError] = useState("");
  const trigger = useRef<HTMLElement | null>(null), heading = useRef<HTMLHeadingElement>(null);
  const generation = useRef(0);
  const reload = useCallback(async () => {
    const ticket = generation.current;
    try {
      // Preserve the existing members(id): Promise<unknown> signature; this is its documented response.
      const result = await realClient.members(identity.workspace_id) as MembersResponse;
      if (ticket === generation.current) { setData(result); setError(""); }
    } catch (cause) { if (ticket === generation.current) setError(cause instanceof Error ? cause.message : "Members unavailable."); }
    finally { if (ticket === generation.current) setLoading(false); }
  }, [identity.workspace_id]);
  useEffect(() => {
    const lifecycle = generation; const ticket = lifecycle.current;
    void Promise.resolve().then(() => { if (ticket === lifecycle.current) void reload(); });
    return () => { lifecycle.current++; };
  }, [reload]);
  async function invite(event: React.FormEvent) {
    event.preventDefault(); if (busy) return;
    const ticket = generation.current; setBusy(true); setMessage(""); setActionError("");
    try {
      await realClient.inviteMember(identity.workspace_id, email, inviteRole);
      if (ticket !== generation.current) return;
      setEmail(""); setMessage("Invitation recorded. No email has been sent."); await reload();
    } catch (cause) { if (ticket === generation.current) setActionError(cause instanceof Error ? cause.message : "Could not record invitation."); }
    finally { if (ticket === generation.current) setBusy(false); }
  }
  async function confirm() {
    if (!action || busy) return;
    const ticket = generation.current; setBusy(true); setActionError("");
    try {
      if (action.role === null) await realClient.removeMember(identity.workspace_id, action.member.user_id);
      else await realClient.changeMemberRole(identity.workspace_id, action.member.user_id, action.role);
      if (ticket !== generation.current) return;
      const selfRemoved = action.role === null && action.member.user_id === identity.user_id;
      if (action.role === null) trigger.current = null; // The removed row cannot receive focus.
      setAction(null); setMessage("Membership updated.");
      if (selfRemoved) {
        setRemoved(true);
        // The old workspace is no longer accessible. Reload membership without its stale header.
        realClient.setWorkspace("");
        window.dispatchEvent(new Event("workspace-list-changed"));
        try {
          const workspaces = await realClient.workspaces();
          if (ticket !== generation.current) return;
          realClient.setWorkspace(workspaces[0]?.id ?? "");
          await shared.refresh();
          window.dispatchEvent(new Event("workspace-changed"));
        } catch {
          // Refresh even if the remaining-workspace lookup failed, so the shell
          // can surface revoked access instead of silently retaining old permissions.
          await shared.refresh().catch(() => undefined);
          if (ticket === generation.current) { setData({ members: [], pending_invites: [] }); setError("You no longer belong to this workspace. Select another workspace to continue."); }
        }
      } else {
        await reload(); await shared.refresh();
      }
    } catch (cause) { if (ticket === generation.current) setActionError(cause instanceof Error ? cause.message : "Membership could not be updated."); }
    finally { if (ticket === generation.current) setBusy(false); }
  }
  return <div className="space-y-6">
    {!owner && <p>Only workspace owners can invite, change roles or remove members. Your membership list is read-only.</p>}
    <h2 ref={heading} tabIndex={-1} className="text-xl font-semibold">Current members</h2>
    <p role="status">{message}</p>
    {loading ? <p className="screen-loading" role="status">Loading members…</p> : error ? <div role="alert"><p>{error}</p><Button className="min-h-11" variant="outline" onClick={reload}>Retry</Button></div>
      : !data.members.length ? <EmptyState title="No members available" description="Select a workspace you belong to." />
      : <table className="block w-full md:table" aria-label="Workspace members">
        <thead className="sr-only md:not-sr-only md:table-header-group"><tr><th className="p-3 text-left">Member</th><th className="p-3 text-left">Role</th><th className="p-3 text-left">Joined (UTC)</th>{owner && <th className="p-3 text-left">Manage</th>}</tr></thead>
        <tbody className="block md:table-row-group">{data.members.map(member => <tr key={member.user_id} className="mb-3 block rounded-xl border bg-card p-3 md:table-row md:p-0">
          <td className="block break-words p-2 md:table-cell"><span className="font-medium">{memberLabel(member)}</span>{member.user_id === identity.user_id && <Badge className="ml-2" variant="secondary">You</Badge>}{member.display_name && member.email && <p className="break-all text-sm text-muted-foreground">{member.email}</p>}</td>
          <td className="block p-2 md:table-cell"><Badge variant="outline">{member.role}</Badge></td>
          <td className="block p-2 text-sm md:table-cell">{formatKeyDate(member.created_at)}</td>
          {owner && <td className="block p-2 md:table-cell"><div className="flex flex-wrap gap-2">
            <select className={control} aria-label={`Role for ${memberLabel(member)}`} value={member.role} disabled={busy} onChange={event => { trigger.current = event.currentTarget; setActionError(""); setAction({ member, role: event.target.value as MemberRole }); }}>{roles.map(role => <option key={role}>{role}</option>)}</select>
            <Button className="min-h-11" variant="outline" disabled={busy} aria-label={`Remove ${memberLabel(member)}`} onClick={event => { trigger.current = event.currentTarget; setActionError(""); setAction({ member, role: null }); }}>Remove</Button>
          </div></td>}
        </tr>)}</tbody>
      </table>}
    {owner && <section className="space-y-4 rounded-xl border bg-card p-4" aria-labelledby="invite-heading">
      <h2 id="invite-heading" className="text-xl font-semibold">Invite a member</h2>
      <form onSubmit={invite} className="space-y-3">
        <label htmlFor="invite-email" className="block">Email</label><Input className="min-h-11" id="invite-email" type="email" maxLength={320} required value={email} onChange={event => setEmail(event.target.value)} />
        <label htmlFor="invite-role" className="block">Invitation role</label><select className={control} id="invite-role" value={inviteRole} onChange={event => setInviteRole(event.target.value as Exclude<MemberRole, "owner">)}>{roles.filter(role => role !== "owner").map(role => <option key={role}>{role}</option>)}</select>
        <div><Button className="min-h-11" disabled={busy || !validInviteEmail(email)}>Record invitation</Button></div>
      </form>
    </section>}
    {!action && actionError && <div role="alert">{actionError}<PlanLimitHint message={actionError}/></div>}
    <section className="space-y-3" aria-labelledby="pending-heading"><h2 id="pending-heading" className="text-xl font-semibold">Pending invitations</h2>
      <p>Invitations are recorded, but no email is sent and accepting an invite is not available yet.</p>
      {!loading && !error && (data.pending_invites.length ? <ul className="space-y-3">{data.pending_invites.map(invite => <li key={invite.email} className="rounded-xl border p-4"><p className="break-all">{invite.email}</p><Badge variant="outline">{invite.role}</Badge><p className="mt-2 text-sm">{formatKeyDate(invite.created_at)}</p></li>)}</ul> : <p>No pending invitations.</p>)}
    </section>
    <Dialog open={!!action} onOpenChange={open => { if (!open && !busy) setAction(null); }}>
      <DialogContent data-design="v2" className={`${designFont.variable} [&>button]:min-h-11 [&>button]:min-w-11`} onCloseAutoFocus={event => { event.preventDefault(); (trigger.current?.isConnected ? trigger.current : heading.current)?.focus(); }}>
        <DialogTitle className="pr-10">{action?.role === null ? "Remove member?" : "Change member role?"}</DialogTitle>
        <DialogDescription className="break-words">{action && `${memberLabel(action.member)}${action.member.user_id === identity.user_id ? " (this is you)" : ""}: ${action.role === null ? "remove membership and revoke their workspace API keys." : `change role to ${action.role}.`}`}</DialogDescription>
        {actionError && <div role="alert">{actionError}<PlanLimitHint message={actionError}/></div>}
        <div className="flex flex-wrap gap-2"><Button className="min-h-11" variant="outline" disabled={busy} onClick={() => setAction(null)}>Cancel</Button><Button className="min-h-11" disabled={busy} onClick={confirm}>Confirm {action?.role === null ? "removal" : "role change"}</Button></div>
      </DialogContent>
    </Dialog>
  </div>;
}
