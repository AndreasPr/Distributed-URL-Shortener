"use client";
import { useEffect, useState } from "react";
import { realClient, type MembersResponse, type WorkspaceAudit, type WorkspaceMember } from "../../../../lib/api";
import { designFont } from "../../../../lib/design-font";
import { formatKeyDate } from "../../../../lib/key-dates";
import { auditLabel, auditPerson, auditTarget } from "../../../../lib/workspace-settings";
import { useWorkspaceIdentity } from "../../../../components/WorkspaceIdentity";
import { SettingsNav } from "../../../../components/SettingsNav";
import { Button } from "../../../../components/ui/button";
import { EmptyState } from "../../../../components/ui/empty-state";

export default function AuditPage() {
  const shared = useWorkspaceIdentity();
  const identity = shared?.identity;
  return <main data-design="v2" className={`${designFont.variable} mx-auto max-w-5xl space-y-6 p-4 sm:p-8`}>
    <SettingsNav /><h2 className="text-lg font-bold">Workspace audit</h2>
    {!identity ? <p role="status">{shared?.error || "Checking workspace permissions…"}</p>
      : !["owner", "admin"].includes(identity.role) ? <p>Only workspace owners and admins can read the audit log. Ask an owner or admin for access.</p>
      : <Audit key={identity.workspace_id} workspace={identity.workspace_id} />}
  </main>;
}
function Audit({workspace}: {workspace: string}) {
  const [limit, setLimit] = useState<25 | 50 | 100>(50), [retry, setRetry] = useState(0);
  const [state, setState] = useState<{ rows: WorkspaceAudit[]; members: WorkspaceMember[]; error: string; loading: boolean; identityError: boolean }>({ rows: [], members: [], error: "", loading: true, identityError: false });
  useEffect(() => {
    let active = true;
    Promise.allSettled([realClient.workspaceAudit(workspace, limit), realClient.members(workspace)]).then(([audit, members]) => {
      if (!active) return;
      setState({
        rows: audit.status === "fulfilled" ? audit.value : [],
        members: members.status === "fulfilled" ? (members.value as MembersResponse).members : [],
        error: audit.status === "rejected" ? (audit.reason instanceof Error ? audit.reason.message : "Audit unavailable.") : "",
        identityError: members.status === "rejected", loading: false,
      });
    });
    return () => { active = false; };
  }, [workspace, limit, retry]);
  return <section className="space-y-4" aria-label="Audit events">
    <p>Only the latest 100 events are available. This view is not a full audit export.</p>
    <label className="block" htmlFor="audit-limit">Events to show</label>
    <select id="audit-limit" className="min-h-11 rounded-md border bg-background p-2" value={limit} onChange={event => { setState(previous => ({...previous, loading:true, rows:[]})); setLimit(Number(event.target.value) as 25 | 50 | 100); }}>
      {[25, 50, 100].map(value => <option key={value}>{value}</option>)}
    </select>
    {state.loading ? <p className="screen-loading" role="status">Loading audit…</p> : state.error ? <div role="alert"><p>{state.error}</p><Button className="min-h-11" variant="outline" onClick={() => {setState(previous => ({...previous, loading:true}));setRetry(value => value + 1);}}>Retry</Button></div>
      : <>{state.identityError && <p role="status">Member names are unavailable; identifiers are shown instead.</p>}
        {!state.rows.length ? <EmptyState title="No audit events yet" description="Recorded workspace changes will appear here." /> :
          <table className="block w-full md:table" aria-label="Workspace audit events">
            <thead className="sr-only md:not-sr-only md:table-header-group"><tr>{["Action", "Actor", "Target", "Time (UTC)"].map(title => <th key={title} className="p-3 text-left">{title}</th>)}</tr></thead>
            <tbody className="block md:table-row-group">{state.rows.map(row => <tr key={row.id} className="mb-3 block rounded-xl border bg-card p-3 md:table-row md:p-0">
              <td className="block break-words p-2 font-medium md:table-cell">{auditLabel(row.action)}</td>
              <td className="block break-words p-2 md:table-cell"><span className="md:hidden">Actor: </span>{auditPerson(row.actor_id, state.members)}</td>
              <td className="block break-all p-2 md:table-cell"><span className="md:hidden">Target: </span>{auditTarget(row.action, row.target, state.members)}</td>
              <td className="block p-2 text-sm md:table-cell">{formatKeyDate(row.created_at)}</td>
            </tr>)}</tbody>
          </table>}
      </>}
  </section>;
}
