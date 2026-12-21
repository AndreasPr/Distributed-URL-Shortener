"use client";
import {UserPlus, Trash2, Clock, Send} from 'lucide-react';
import {Card, CardHeader, CardTitle, CardContent, CardDescription} from '../../../../components/ui/card';
import {Table,TableHeader,TableBody,TableRow,TableHead,TableCell} from '../../../../components/ui/table';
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
import { Dialog, DialogTrigger, DialogContent, DialogTitle, DialogDescription } from "../../../../components/ui/dialog";

const roles: MemberRole[] = ["viewer", "member", "admin", "owner"];
const control = "min-h-11 rounded-md border bg-background px-3 py-2";
export default function MembersPage() {
  const shared = useWorkspaceIdentity();
  return <main data-design="v2" className={`${designFont.variable} mx-auto max-w-7xl min-w-0 space-y-6 p-4 sm:p-8`}>
    <SettingsNav />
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
      setInviting(false); setEmail(""); setMessage("Invitation recorded. No email has been sent."); await reload();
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

 const [inviting,setInviting]=useState(false);
 return <div className="space-y-6 animate-in fade-in duration-150">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-2">
            <span>Workspace Members & Roles</span>

 {!loading&&!error&&<Badge variant="secondary">{data.members.length} members</Badge>}</h2>
 <p className="text-xs text-muted-foreground">Manage member permissions and pending invitations in this workspace.</p>
 </div>
 {owner&&<Dialog open={inviting} onOpenChange={open=>{if(!busy){setActionError("");setInviting(open)}}}>
 <DialogTrigger asChild><Button><UserPlus className="w-4 h-4"/>Invite Member</Button></DialogTrigger>
 <DialogContent data-design="v2" className={`${designFont.variable} max-w-md [&>button]:min-h-11 [&>button]:min-w-11`}>
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-md bg-blue-100 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 flex items-center justify-center">
                  <UserPlus className="w-4 h-4" />
                </div>
                <div>
                  <DialogTitle>Invite Team Member</DialogTitle>
                  <DialogDescription>

 Record a pending invitation. No email is sent and acceptance is unavailable.
 </DialogDescription></div></div>
      <form onSubmit={invite} className="space-y-3">
        <label htmlFor="invite-email" className="block">Email</label><Input className="min-h-11" id="invite-email" type="email" maxLength={320} required value={email} onChange={event => setEmail(event.target.value)} />
        <label htmlFor="invite-role" className="block">Invitation role</label><select className={control} id="invite-role" value={inviteRole} onChange={event => setInviteRole(event.target.value as Exclude<MemberRole, "owner">)}>{roles.filter(role => role !== "owner").map(role => <option key={role}>{role}</option>)}</select>

 {actionError&&<div role="alert">{actionError}<PlanLimitHint message={actionError}/></div>}
 <div className="flex flex-wrap justify-end gap-2">
 <Button type="button" variant="outline" disabled={busy} onClick={()=>{setInviting(false);setActionError("")}}>Cancel</Button>
 <Button disabled={busy||!validInviteEmail(email)}><Send className="w-3.5 h-3.5"/>Record invitation</Button>
 </div>
 </form></DialogContent></Dialog>}
 </div>
    {!owner && <p>Only workspace owners can invite, change roles or remove members. Your membership list is read-only.</p>}
    <p role="status">{message}</p>
      <Card>
        <CardHeader>

 <CardTitle><h3 tabIndex={-1} ref={heading} className="text-base">Active Members</h3></CardTitle>
 <CardDescription>Joined dates are shown in UTC.</CardDescription>
 </CardHeader>
        <CardContent className="p-0">
    {loading ? <p className="screen-loading" role="status">Loading members…</p> : error ? <div role="alert"><p>{error}</p><Button className="min-h-11" variant="outline" onClick={reload}>Retry</Button></div>
      : !data.members.length ? <EmptyState title="No members available" description="Select a workspace you belong to." />
 : <Table tabIndex={0} aria-label="Workspace members">
              <TableHeader>
                <TableRow>
                  <TableHead>User</TableHead>
                  <TableHead>Email Address</TableHead>
                  <TableHead>Workspace Role</TableHead>
                  <TableHead>Joined Date</TableHead>

 {owner&&<TableHead className="text-right">Action</TableHead>}
 </TableRow></TableHeader>
 <TableBody>{data.members.map(member=><TableRow key={member.user_id}>
                    <TableCell>
                      <div className="flex items-center gap-2.5">
                          <span className="font-semibold text-xs text-slate-900 dark:text-slate-100">

 {memberLabel(member)}</span>{member.user_id===identity.user_id&&<Badge variant="secondary">You</Badge>}</div>
 </TableCell>
 <TableCell className="text-xs text-muted-foreground font-mono">{member.email||"—"}</TableCell>
 <TableCell>{owner?(
            <select className={control} aria-label={`Role for ${memberLabel(member)}`} value={member.role} disabled={busy} onChange={event => { trigger.current = event.currentTarget; setActionError(""); setAction({ member, role: event.target.value as MemberRole }); }}>{roles.map(role => <option key={role}>{role}</option>)}</select>

 ):<Badge variant="outline">{member.role}</Badge>}</TableCell>
 <TableCell className="text-xs text-muted-foreground">{formatKeyDate(member.created_at)}</TableCell>
 {owner&&<TableCell className="text-right">
            <Button className="min-h-11" variant="outline" disabled={busy} aria-label={`Remove ${memberLabel(member)}`} onClick={event => { trigger.current = event.currentTarget; setActionError(""); setAction({ member, role: null }); }}><Trash2 className="w-3.5 h-3.5"/>Remove</Button>

 </TableCell>}
 </TableRow>)}</TableBody></Table>}
 </CardContent></Card>
      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Clock className="w-4 h-4 text-slate-400" />
            <span>Pending Invitations</span>
          </CardTitle>
          <CardDescription>
      Invitations are recorded, but no email is sent and accepting an invite is not available yet.

 </CardDescription></CardHeader>
 <CardContent className="p-0">
 {!loading&&!error&&(data.pending_invites.length?
            <Table tabIndex={0} aria-label="Pending invitations">
              <TableHeader>
                <TableRow>
                  <TableHead>Invited Email</TableHead>
                  <TableHead>Assigned Role</TableHead>
                  <TableHead>Recorded Timestamp</TableHead>

 </TableRow></TableHeader>
 <TableBody>{data.pending_invites.map(invite=><TableRow key={invite.email}>
 <TableCell className="font-mono text-xs font-semibold text-slate-900 dark:text-slate-100">{invite.email}</TableCell>
 <TableCell><Badge variant="outline">{invite.role}</Badge></TableCell>
 <TableCell className="text-xs text-muted-foreground">{formatKeyDate(invite.created_at)}</TableCell>
 </TableRow>)}</TableBody></Table>:<p className="px-5 pb-4 text-xs">No pending invitations.</p>)}
 </CardContent></Card>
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
