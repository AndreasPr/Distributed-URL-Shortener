import type { CreatedVia, AttributionCounts } from "./link-attribution";
import type { BioInput, BioResult } from "./bio";
import { fetchPublicBio } from "./bio";
import type { FlagsResponse } from "./flags";
import {planMessage} from "./entitlements";
import type {BulkRow, BulkPreview, RowResult} from "./csv";
import { linkQuery, type LinkSearch, type LinkPatch } from './link-management';
import { anonymousMessage, readiness, unavailableMessage, probeHealth, type Controls } from "./reliability";
import { DemoAPIClient } from "./demo-api";
import { accessToken, signOut } from "./auth/browser";
export function isDemoRoute() {
  return (
    typeof window !== "undefined" &&
    (window.location.pathname === "/demo" ||
      window.location.pathname.startsWith("/demo/"))
  );
}
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "";
function timedFetch(url: string, options: RequestInit = {}): Promise<Response> {
  return fetch(url, { ...options, signal: options.signal ? AbortSignal.any([options.signal, AbortSignal.timeout(10000)]) : AbortSignal.timeout(10000) });
}
export type AnonymousResult = {short_code:string; short_url:string; expires_at:string};
export interface ShortenRequest {
  long_url: string;
  custom_alias?: string;
  expires_at?: string;
  password?: string;
}

export interface ShortenResponse {
  created_via?: CreatedVia | null;
  agent_label?: string | null;
  short_code: string;
  long_url: string;
  created_at?: string;
}

export interface Analytics {
  short_code: string;
  total_clicks: number;
  timestamps: string[];
}

export interface HealthResponse {
  status: string;
  db?: string;
  redis: string;
  workers?: Record<string, { healthy?: boolean }>;
  migrations?: string;
}

export class UnlockError extends Error {
  constructor(readonly status: number, readonly code: string, readonly retryAfter: number) { super("Unlock request failed"); }
}

export class APIError extends Error {
  constructor(message: string, public readonly status: number, public readonly code?: string) { super(message); }
}

export interface UrlStatus {
  short_code: string;
  status: "active" | "expired" | "blocked" | "deleted" | "archived";
  expires_at: string | null;
  verdict: string | null;
}

export interface URLEntry {
  created_via?: CreatedVia | null;
  agent_label?: string | null;
  password_protected?: boolean;
  title?: string | null;
  tags?: string[];
  archived_at?: string | null;
  expires_at: string | null;
  short_code: string;
  long_url: string;
  created_at: string;
  click_count: number;
}

export interface FlaggedURL {
  created_via?: "anonymous";
  short_code: string;
  long_url: string;
  verdict: "suspicious" | "malicious";
  score: number;
  reasons: string[];
  source: string;
  model: string | null;
  created_at: string;
}

export interface Identity {
  user_id: string | null;
  workspace_id: string;
  role: string;
  email_verified: boolean;
  platform_admin: boolean;
}
export interface WorkspaceUsage {
  attribution?: AttributionCounts;
  plan: {id:string;status:'active'|'planned'};
  meters: {name:string;used:number|null;limit:number;unit:string;period:string;resets_at:string|null;enforced:boolean}[];
  plans: {id:string;status:'active'|'planned'}[];
  declared: {name:string;status:'active'|'planned';enforced:boolean}[];
}
export interface Workspace {
  plan?: string;
  plan_status?: 'active'|'planned';
  id: string;
  name: string;
  slug: string;
}
export type MemberRole = "viewer" | "member" | "admin" | "owner";
export interface WorkspaceMember {
  user_id: string; role: MemberRole; created_at: string;
  email: string | null; display_name: string | null;
}
export interface PendingInvite { email: string; role: MemberRole; created_at: string }
export interface MembersResponse { members: WorkspaceMember[]; pending_invites: PendingInvite[] }
export interface WorkspaceAudit { id: number; action: string; actor_id: string | null; target: string | null; created_at: string }
export interface CreatedWorkspace extends Workspace { plan: string; created_at: string }
export interface ProgrammaticKey {
  created_at: string;
  last_used_at: string | null;
  id: number;
  name: string;
  prefix: string;
  scopes: string[];
  revoked_at: string | null;
}
export type BillingInterval = "month" | "year";
export type Tier = "pro" | "team";
export interface PaidPlan {
  id: Tier;
  daily: number;
  total: number;
  members: number;
  api_keys: number;
  bulk_rows: number;
  bulk_enabled: boolean;
  password_enabled: boolean;
  bio_pages: number;
  bio_links: number;
  prices: { interval: BillingInterval; amount: number; currency: "usd" }[];
}
export interface BillingSummary {
  enabled: boolean;
  plan: string;
  effective_plan: string;
  mode?: "test" | "live" | null;
  status?: string | null;
  interval?: BillingInterval | null;
  current_period_end?: string | null;
  cancel_at_period_end?: boolean | null;
  past_due_since?: string | null;
  grace_ends_at?: string | null;
  plans?: PaidPlan[] | null;
  checkout_paused?: boolean;
  has_customer?: boolean | null;
}
export interface InvoicePage {
  items: {
    id: string;
    number: string | null;
    status: string | null;
    created: number;
    currency: string;
    amount_due: number;
    amount_paid: number;
    hosted_invoice_url: string | null;
    invoice_pdf: string | null;
  }[];
  has_more: boolean;
  next_cursor: string | null;
}

const billingErrors = new Map([
  ["billing_checkout_paused", "New subscriptions are temporarily unavailable."],
  ["billing_not_enabled", "Billing is not enabled on this deployment."],
  ["billing_already_subscribed", "Already subscribed. Manage your plan in Stripe."],
  ["billing_no_customer", "No billing account yet. Start checkout first."],
  ["billing_unavailable", "Billing is temporarily unavailable. Try again later."],
  ["billing_misconfigured", "Billing setup is incomplete. Contact support."],
  ["billing_request_failed", "Billing request failed. Try again."],
]);

export class APIClient {
  private apiKey = "";
  private bearerToken = "";
  private tokenExpiresAt = 0;
  private loginPromise: Promise<void> | null = null;
  private workspace = "";
  constructor(private baseUrl: string = API_BASE_URL) {}
  setWorkspace(id: string) {
    this.workspace = id;
  }
  setBearerToken(token: string) {
    this.apiKey = "";
    this.bearerToken = token;
    this.tokenExpiresAt = token ? Infinity : 0;
  }
  setApiKey(key: string) {
    this.apiKey = key;
    this.bearerToken = "";
    this.tokenExpiresAt = 0;
  }
  private async authHeaders(): Promise<Record<string, string>> {
    const headers: Record<string, string> = this.workspace
      ? { "X-Workspace-ID": this.workspace }
      : {};
    if (this.apiKey) return { ...headers, "X-API-Key": this.apiKey };
    if (process.env.NEXT_PUBLIC_LOCAL_AUTH === "true") {
      if (Date.now() >= this.tokenExpiresAt) {
        this.loginPromise ??= timedFetch(`${this.baseUrl}/auth/dev-login`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ user: "owner" }),
        })
          .then(async (response) => {
            if (!response.ok) throw new Error("Local demo login failed");
            const body = await response.json();
            this.bearerToken = body.access_token;
            this.tokenExpiresAt = Date.now() + (body.expires_in - 30) * 1000;
          })
          .finally(() => {
            this.loginPromise = null;
          });
        await this.loginPromise;
      }
    } else if (!this.bearerToken) {
      const token = await accessToken();
      return token ? { ...headers, Authorization: `Bearer ${token}` } : headers;
    }
    return this.bearerToken
      ? { ...headers, Authorization: `Bearer ${this.bearerToken}` }
      : headers;
  }
  async request<T>(
    path: string,
    options: RequestInit = {},
    authenticated = true,
    skipReadiness = false,
  ): Promise<T> {
    // Wake using a safe health probe before auth/provisioning or a mutation.
    if (!skipReadiness && typeof window !== "undefined") await readiness(this.baseUrl).ensure(this.baseUrl);
    const response = await timedFetch(this.baseUrl + path, {
      ...options,
      headers: {
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...(authenticated ? await this.authHeaders() : {}),
        ...options.headers,
      },
    }).catch(async (cause) => {
      if (options.signal?.aborted) throw cause;
      if (!skipReadiness && typeof window !== "undefined") {
        readiness(this.baseUrl).reset();
        await readiness(this.baseUrl).ensure(this.baseUrl);
      }
      // The request may have committed. Do not automatically resend writes.
      throw new Error(unavailableMessage + " Check the result before resubmitting changes.");
    });
    if (!response.ok) {
      if (response.status === 401) {
        this.bearerToken = "";
        this.tokenExpiresAt = 0;
        this.apiKey = "";
        this.workspace = "";
        if (process.env.NEXT_PUBLIC_LOCAL_AUTH !== "true")
          await signOut().catch(() => {});
        if (typeof window !== "undefined")
          window.location.assign(
            new URL("/login?error=session", window.location.origin).href,
          );
        throw new Error("Your session expired. Please sign in again.");
      }
      const body = await response.json().catch(() => null);
      if (path.includes("/billing/")) {
        const message = response.status === 429
          ? "Too many billing requests. Try again later."
          : billingErrors.get(body?.detail?.code);
        if (message) throw new APIError(message, response.status, body?.detail?.code);
      }
      if (path === '/urls/bulk' || path === '/urls/bulk/validate') {
        if(response.status===413)throw new Error('Import is too large; reduce the batch.');
        if(response.status===422||response.status===409)throw new APIError('Import rejected. Check every row with the server again; no links were created.',response.status);
      }
      if (body?.detail?.code === 'daily_creation_limit' || body?.detail?.code === 'workspace_link_limit') {
        const retry=response.headers.get('Retry-After');
        throw new APIError(planMessage(body.detail.code==='daily_creation_limit'?'daily_links':'workspace_links')+(retry?` Retry after ${retry} seconds.`:''),response.status);
      }
      if (body?.detail?.code === 'plan_limit_reached')
        throw new APIError(planMessage(body.detail.limit), response.status);
      if (response.status === 402)
        throw new Error("Your plan limit has been reached.");
      if (response.status === 403)
        throw new APIError(
          body?.detail?.code === "email_unverified"
            ? "Confirm your email before making changes."
            : "You do not have permission to perform this action.",
          403,
        );
      if (response.status === 404)
        throw new APIError("This resource was not found in your workspace.", 404);
      if (response.status === 429) {
        const retry = response.headers.get("Retry-After");
        throw new Error(
          `Too many requests. ${retry ? `Retry after ${retry}.` : "Please wait and retry."}`,
        );
      }
      if (/^\/workspaces\/[^/]+\/bio$/.test(path)) {
        if(response.status===409)throw new APIError('Handle unavailable. Choose another handle.',409);
        if(response.status===422)throw new APIError('Check the handle, plain text, theme and public destinations.',422);
        if(response.status===503&&body?.detail?.code==='bio_publishing_disabled')throw new APIError('Bio publishing is temporarily disabled. Save an unpublished draft instead.',503);
      }
      if (response.status === 503 && body?.detail?.code === 'bulk_import_disabled') throw new APIError('Bulk import is temporarily disabled.',503);
      if (response.status === 503 && body?.detail?.code === 'password_links_disabled') throw new APIError('Setting or changing link passwords is temporarily disabled. Removal and unlock still work.',503);
      if (response.status >= 500 && body?.detail?.code) {
        throw new Error("Changes are temporarily paused. Existing links remain available.");
      }
      if (response.status >= 500)
        throw new Error(
          "The service is temporarily unavailable. Please retry.",
        );
      if (options.method === "PATCH" && /^\/urls\/[^/]+$/.test(path) && response.status === 409) throw new APIError("The link changed or conflicts with another request. Refresh and retry.", 409);
      if (options.method === "PATCH" && /^\/urls\/[^/]+$/.test(path) && response.status === 422) throw new APIError("Check the title, tags, future expiry and password length, then retry.", 422);
      if (typeof body?.detail?.code === "string" && typeof body.detail.message === "string")
        throw new APIError(body.detail.message, response.status, body.detail.code);
      throw new Error(
        typeof body?.detail === "string"
          ? body.detail
          : "The request could not be completed.",
      );
    }
    return response.status === 204 ? (undefined as T) : response.json();
  }
  async unlock(code: string, password: string): Promise<{redirect_url: string}> {
    const response = await timedFetch(this.baseUrl + '/unlock/' + encodeURIComponent(code), {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({password}), credentials: 'omit', cache: 'no-store',
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) throw new UnlockError(response.status, body?.detail?.code, Number(response.headers.get('Retry-After')) || 0);
    if (typeof body?.redirect_url !== 'string') throw new Error('Invalid unlock response');
    return {redirect_url: body.redirect_url};
  }
  async anonymousShorten(long_url:string,turnstile_token:string):Promise<AnonymousResult>{
    const response=await timedFetch(this.baseUrl+"/shorten/anonymous",{
      method:"POST", credentials:"omit", redirect:"error",cache:"no-store",
      headers:{"Content-Type":"application/json"},body:JSON.stringify({long_url,turnstile_token})
    });
    if(!response.ok){
      const detail=await response.json().then(body=>body?.detail).catch(()=>null);
      throw new APIError(anonymousMessage(response.status,response.headers.get("Retry-After"),detail),response.status);
    }
    return response.json();
  }
  bulkValidate(rows:BulkRow[]):Promise<BulkPreview>{return this.request('/urls/bulk/validate',{method:'POST',body:JSON.stringify({rows})});}
  bulkCreate(rows:BulkRow[]):Promise<{rows:RowResult[]}>{return this.request('/urls/bulk',{method:'POST',body:JSON.stringify({rows})});}
  shorten(
    longUrl: string,
    customAlias?: string,
    expiresAt?: string,
    password?: string,
  ): Promise<ShortenResponse> {
    return this.request("/shorten", {
      method: "POST",
      body: JSON.stringify({
        long_url: longUrl,
        custom_alias: customAlias,
        expires_at: expiresAt,
        password,
      }),
    });
  }
  getAnalytics(code: string): Promise<Analytics> {
    return this.request("/analytics/" + encodeURIComponent(code));
  }
  deleteUrl(code: string): Promise<void> {
    return this.request("/urls/" + encodeURIComponent(code), {
      method: "DELETE",
    });
  }
  listFlagged(offset = 0): Promise<FlaggedURL[]> {
    return this.request(`/admin/flagged?limit=50&offset=${offset}`);
  }
  reviewFlagged(code: string, decision: "allow" | "block"): Promise<void> {
    return this.request(
      "/admin/flagged/" + encodeURIComponent(code) + "/review",
      { method: "POST", body: JSON.stringify({ decision }) },
    );
  }
  getHealth(): Promise<HealthResponse> {
    return probeHealth(this.baseUrl);
  }
  getControls(): Promise<Controls> { return this.request("/status", {}, false, true); }
  getUrlStatus(code: string): Promise<UrlStatus> { return this.request(`/urls/${encodeURIComponent(code)}/status`); }
  getUrl(code: string): Promise<URLEntry> { return this.request(`/urls/${encodeURIComponent(code)}`); }
  updateUrl(code: string, patch: LinkPatch & {password?: string | null}): Promise<URLEntry> { return this.request(`/urls/${encodeURIComponent(code)}`, {method:'PATCH',body:JSON.stringify(patch)}); }
  searchUrls(filters: LinkSearch, signal?: AbortSignal): Promise<URLEntry[]> {
    const query=linkQuery(filters);return this.request(`/urls${query ? '?' + query : ''}`, {signal});
  }
  listUrls(limit?: number): Promise<URLEntry[]> {
    return this.request(limit === undefined ? "/urls" : `/urls?limit=${limit}`);
  }
  me(): Promise<Identity> {
    return this.request("/me");
  }
  private billingPath(operation: string) {
    return `/workspaces/${encodeURIComponent(this.workspace)}/billing/${operation}`;
  }
  getBillingSummary(): Promise<BillingSummary> {
    return this.request(this.billingPath("summary"));
  }
  startCheckout(plan: Tier, interval: BillingInterval): Promise<{url: string}> {
    return this.request(this.billingPath("checkout"), {
      method: "POST", body: JSON.stringify({ plan, interval }),
    });
  }
  openPortal(): Promise<{url: string}> {
    return this.request(this.billingPath("portal"), {method: "POST"});
  }
  listInvoices(limit = 12, startingAfter?: string): Promise<InvoicePage> {
    const query = new URLSearchParams({limit: String(limit)});
    if (startingAfter) query.set("starting_after", startingAfter);
    return this.request(this.billingPath("invoices") + "?" + query);
  }
  syncBilling(): Promise<BillingSummary> {
    return this.request(this.billingPath("sync"), {method: "POST"});
  }
  workspaces(): Promise<Workspace[]> {
    return this.request("/workspaces");
  }
  getBio(id:string):Promise<BioResult> { return this.request(`/workspaces/${encodeURIComponent(id)}/bio`); }
  saveBio(id:string,data:BioInput):Promise<BioResult> { return this.request(`/workspaces/${encodeURIComponent(id)}/bio`,{method:"PUT",body:JSON.stringify(data)}); }
  getPublicBio(handle:string) { return fetchPublicBio(handle); }
  getFlags(): Promise<FlagsResponse> { return this.request("/admin/flags"); }
  setFlag(name: string, enabled: boolean, reason: string): Promise<FlagsResponse> {
    return this.request(`/admin/flags/${encodeURIComponent(name)}`, {method:"PATCH", body:JSON.stringify({enabled,reason})});
  }
  getWorkspaceUsage(id: string): Promise<WorkspaceUsage> {
    return this.request(`/workspaces/${encodeURIComponent(id)}/usage`);
  }
  members(id: string): Promise<unknown> {
    return this.request(`/workspaces/${encodeURIComponent(id)}/members`);
  }
  createWorkspace(name: string, slug: string): Promise<CreatedWorkspace> {
    return this.request("/workspaces", { method: "POST", body: JSON.stringify({ name, slug }) });
  }
  inviteMember(id: string, email: string, role: Exclude<MemberRole, "owner">): Promise<{email: string; role: MemberRole; status: "pending"}> {
    return this.request(`/workspaces/${encodeURIComponent(id)}/members`, { method: "POST", body: JSON.stringify({ email, role }) });
  }
  changeMemberRole(id: string, user: string, role: MemberRole): Promise<void> {
    return this.request(`/workspaces/${encodeURIComponent(id)}/members/${encodeURIComponent(user)}`, { method: "PATCH", body: JSON.stringify({ role }) });
  }
  removeMember(id: string, user: string): Promise<void> {
    return this.request(`/workspaces/${encodeURIComponent(id)}/members/${encodeURIComponent(user)}`, { method: "DELETE" });
  }
  workspaceAudit(id: string, limit: 25 | 50 | 100 = 50): Promise<WorkspaceAudit[]> {
    return this.request(`/workspaces/${encodeURIComponent(id)}/audit?limit=${limit}`);
  }
  keys(): Promise<ProgrammaticKey[]> {
    return this.request("/api-keys");
  }
  createKey(
    name: string,
    scopes: string[],
  ): Promise<Pick<ProgrammaticKey, "id" | "name" | "prefix" | "scopes"> & { key: string }> {
    return this.request("/api-keys", {
      method: "POST",
      body: JSON.stringify({ name, scopes }),
    });
  }
  revokeKey(id: number): Promise<void> {
    return this.request(`/api-keys/${id}`, { method: "DELETE" });
  }
  deleteAccount(): Promise<void> {
    return this.request("/me", {
      method: "DELETE",
      body: JSON.stringify({ confirmation: "DELETE" }),
    });
  }
}
export type URLClient = Pick<
  APIClient,
  | "getBio"
  | "saveBio"
  | "getPublicBio"
  | "setApiKey"
  | "bulkValidate"
  | "bulkCreate"
  | "anonymousShorten"
  | "shorten"
  | "getAnalytics"
  | "deleteUrl"
  | "listFlagged"
  | "reviewFlagged"
  | "getHealth"
  | "listUrls"
  | "getUrl"
  | "updateUrl"
  | "searchUrls"
  | "getUrlStatus"
  | "getControls"
  | "getWorkspaceUsage"
  | "getFlags"
  | "setFlag"
>;
export const realClient = new APIClient();
const demoClient = new DemoAPIClient();
// Selection occurs per call, never globally from a build-time demo flag.
export const apiClient = new Proxy(realClient, {
  get(target, key) {
    const selected = isDemoRoute() ? demoClient : target;
    const value = Reflect.get(selected, key);
    return typeof value === "function" ? value.bind(selected) : value;
  },
});
