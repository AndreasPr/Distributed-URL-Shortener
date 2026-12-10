import type { WorkspaceMember } from "./api";

export function suggestSlug(name: string): string {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 100).replace(/-+$/g, "");
}
export function validSlug(slug: string): boolean {
  return slug.length >= 3 && slug.length <= 100 && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug);
}
export function validInviteEmail(email: string): boolean {
  return email.length >= 3 && email.length <= 320 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}
export function memberLabel(member: WorkspaceMember): string {
  return member.display_name || member.email || `Member ${member.user_id.slice(0, 8)}`;
}
const labels: Record<string, string> = {
  "bio.created":"Bio page created", "bio.updated":"Bio page updated", "bio.published":"Bio page published", "bio.unpublished":"Bio page unpublished", "bio.deleted":"Bio page deleted", "bio.disabled":"Bio page disabled", "bio.enabled":"Bio page enabled",
  "workspace.plan_changed": "Workspace plan changed",
  "link.password_set": "Link password set", "link.password_removed": "Link password removed",
  "link.bulk_created": "Links imported",
  "link.updated": "Link updated", "link.archived": "Link archived", "link.restored": "Link restored",
  "key.created": "API key created", "key.revoked": "API key revoked",
  "link.allowed": "Link allowed", "link.disabled": "Link disabled",
  "member.removed": "Member removed", "member.role_changed": "Member role changed",
  "user.suspended": "User suspended", "account.deleted": "Account deleted",
};
export function auditLabel(action: string): string { return labels[action] ?? action; }
export function auditPerson(id: string | null, members: WorkspaceMember[]): string {
  const member = members.find(row => row.user_id === id);
  return member ? memberLabel(member) : `Unknown or former member${id ? ` (${id.slice(0, 8)})` : ""}`;
}
export function auditTarget(action: string, id: string | null, members: WorkspaceMember[]): string {
  if (action === "link.bulk_created") return id ?? "Links imported";
  if (action.startsWith("key.")) return `API key ${id ?? "unavailable"}`;
  if (action.startsWith("link.")) return `Link ${id ?? "unavailable"}`;
  if (action.startsWith("member.") || action === "user.suspended" || action === "account.deleted") return auditPerson(id, members);
  return id ?? "Unavailable";
}
