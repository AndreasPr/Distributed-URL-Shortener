# Step 0.4 API changes

Successful response shapes are unchanged. Error responses use FastAPI's existing
`{"detail": "..."}` convention. The readiness body retains
`status`, `db`, and `redis` (the former global `total_urls` was removed in step 15.12f).

| Request / condition | Previous status | New status |
| --- | --- | --- |
| `GET /urls`: service/query exception | 200 with an empty list | 503 with a generic error detail; exception logged |
| `GET /analytics/{code}`: code absent from the URL table | 200 with zero clicks | 404 |
| `GET /analytics/{code}`: service/query exception | 404 | 503 with a generic error detail; exception logged |
| `GET /health`: DB query or Redis unavailable (including false ping) | 200 with degraded body | 503 with the same body keys naming the failed dependency |
| `GET /health`: DB session acquisition fails | 500 | 503 with `db: unreachable` |
| `GET /{code}`: Redis connection/timeout failure, database contains code | 500 | 307 redirect from the database result |
| `GET /{code}`: Redis connection/timeout failure, database has no code | 500 | 404 |
| `GET /livez` | Previously handled as short code `livez` (normally 404; potentially 307 if present) | 200 with `{"status":"ok"}`, without dependency access |

An existing URL with no clicks still returns 200 and zero clicks from analytics.
Healthy readiness remains 200. `/health/redis` retains its existing status behavior:
connection/timeout errors return 503, while a false ping without an exception
retains its existing 200 error body. Its reads now log/count connectivity errors.
Dependency acquisition failures on other DB-backed routes still return 500.
Redirect fallback still requires a functioning database.

`livez` is now a reserved route, like existing `health` and `metrics` routes.
The base62 allocator's possible collision with reserved route names is not
redesigned in this step.

No rate limiter was registered: the assembled-app assertion is a strict expected
failure referencing step 2.1. Rate limiting, event delivery, and the abuse
pipeline are deferred.

# Step 1.3: URL features

- POST /shorten still returns 200 with only `short_code`. Optional `custom_alias`
  accepts 3–32 ASCII letters/digits/hyphen/underscore; optional `expires_at` accepts
  a future ISO timestamp with timezone. Duplicate aliases return 409, including
  aliases belonging to deleted/expired links. Reserved aliases return 422.
- URL validation now returns 422 for credentials, missing hosts, URLs longer than
  2048 characters, non-HTTP(S) schemes, localhost/local names, and private,
  loopback, link-local or other non-public IP literals, including IPv6. Hostnames
  are lowercased/IDNA-normalized and trailing dots removed. DNS is not resolved.
- GET /{code}: active remains 307; expired changes from 307 to 410; deleted
  changes from 307 to 404. Missing remains 404. Deletion takes precedence over
  expiry. Even cache hits require a healthy primary DB; DB failures can now
  return 500 where an old cache-only redirect could have returned 307.
- New DELETE /urls/{code}: 204 (empty body), or 404 for missing/already deleted.
  It commits deleted_at and attempts Redis eviction. No authentication/ownership
  protection is added in this step.
- GET /urls remains 200 with the same item fields; deleted entries are excluded.
  Expired entries and existing analytics remain available.
- OpenAPI now correctly documents successful redirects as 307 rather than the
  previous generated 200 declaration. This documentation correction does not
  change the successful redirect status itself.

Upgrade to Alembic 0003 before starting the updated application. Alias uniqueness
is case-sensitive; reserved names are rejected case-insensitively. API and cache
behavior is tested in [test_url_features.py](../tests/test_url_features.py).

# Step 1.4: Cache hardening

Response shapes and successful/error status contracts are unchanged. An open
Redis circuit now reports the existing /health 503 degraded body with Redis
unreachable, without waiting on another Redis socket operation. Known active
links still redirect (307), unknown links return 404, and expired links return
410 when PostgreSQL is healthy and Redis is unavailable. Unknown codes are
cached for 30 seconds; creations invalidate that entry and its in-flight loader.
A failed invalidation during a partial Redis outage can briefly leave a stale
404 on another replica (bounded by the negative TTL). Positive redirects still
validate deletion/expiry in PostgreSQL. See [ADR](adr/0029-cache-strategy.md).


# Step 2.1: API-key authorization and token buckets

- POST /shorten, DELETE /urls/{code}, GET /urls and GET /analytics/{short_code}
  now return 401 for missing/invalid/revoked keys, or 403 for insufficient scope.
  Admin includes read/write; write alone does not include read.
- GET /admin/keys requires admin and returns metadata only. DELETE
  /admin/keys/{key_id} requires admin and returns 204 (including already revoked)
  or 404 if absent. CLI creation prints the full key once.
- Authenticated mutations can now return 429 with Retry-After and RateLimit headers;
  Redis limiter unavailability returns 503 with Retry-After: 1. Authentication
  database failures return 503. Public redirects can return 429 but fail open on
  Redis failure. Bucket identity uses route templates, not individual short codes.
- Successful existing response shapes remain unchanged. New URLs record the key
  ID in created_by; permissions remain workspace-wide, not per-owner.
- /health, /livez and redirects remain public. Local /metrics remains public;
  Kubernetes serves metrics only on internal port 8002 and returns 404 for the
  API-port /metrics path. Public Prometheus ingress is removed.
- The limiter is now registered and the old assembled-app xfail has been removed.

See [security.md](security.md) for scopes, headers, proxy trust and deployment steps.

## Step 2.2: request/error hardening

- Requests exceeding MAX_REQUEST_BODY_BYTES (default 16384) return JSON 413.
- Body reads exceeding ten seconds return JSON 408.
- Unexpected exceptions return JSON 500 with `detail: Internal server error`.
- Validation remains 422 with the `detail` list; entries omit `input` and `ctx`.
- Redis health remains 503 on failure but no longer includes exception text.

## Step 4.2: abuse verdict enforcement

- GET /{code}: adds **451** for a committed malicious verdict or admin block,
  including cache hits; admin allow overrides the verdict. Pending/suspicious
  links retain 307, expired links 410, and deleted/missing links 404.
- GET /admin/flagged: new admin-only 200 paginated unreviewed queue; 401/403 for
  missing/invalid key or insufficient scope, 422 for invalid pagination.
- POST /admin/flagged/{code}/review: new admin-only 204 for allow/block;
  404 for missing/deleted link or missing verdict, 422 for invalid decision,
  401/403 for auth failure, and existing write-limiter 429/503 semantics.
- POST /shorten retains its response shape/status; creation now atomically records
  an outbox entry. No broker or model request is made on the creation thread.

## Step 4.4: MCP support

- Added GET /urls/{code}/status (read/admin scope): 200 lifecycle/verdict metadata,
  404 unknown code, 422 invalid code; no redirect or click side effects.
- Added GET /admin/activity/{code} (admin scope): 200 bounded per-code completed-minute
  click/rejection signals with explicit source statuses, 422 invalid code/window.
  Partial source failures have null values and `failed` status in the 200 body.
- Both endpoints use existing 401 missing/invalid key and 403 insufficient-scope
  behavior. Existing endpoint status codes are unchanged.

## Step 15.1 — workspace boundaries

- Successful existing response shapes and public redirects remain unchanged.
- `/urls`, analytics, lifecycle/status previews, `/admin/flagged`, review, activity,
  key listing and revocation now use the authenticated key's workspace.
- A missing or cross-workspace `/admin/activity/{code}` now returns 404 instead of
  a zero-count response. Other cross-tenant lookups/mutations return 404 as well.
- Write/member keys can delete only links they created (other or unowned links
  return 404); workspace admins retain management of all workspace links.
- New `/me`, `/workspaces`, workspace member routes and `/api-keys` are documented
  in [security](security.md). New workspace/key/invite creation returns 201;
  duplicate workspace slugs/invites and last-owner removal/demotion return 409.
- Keys cannot obtain owner permissions. User-token authentication is step 15.3;
  owner mutations are currently unavailable to API-key callers (403). HTTP key
  creation/list/revoke is available to workspace admins now.

## Step 15.3a — auth alignment

Historical PR labels 15.1 (PR #70) and 15.2 (PR #72) map to roadmap tenancy 15.2
and JWT auth 15.3; their implementation/history is retained.

- Human POST/PUT/PATCH/DELETE operations now return **403** with
  `detail.code=email_unverified` until trusted email confirmation. API keys are
  exempt; the local login bootstrap remains local-only.
- Anonymous bearer sessions now return generic **401**, with a Bearer challenge.
- `/admin/flagged`, its review action and `/admin/activity/{code}` are global and
  require verified allowlisted human platform admin. Workspace admins/owners and
  admin API keys now receive **403**; valid platform admins can review any tenant.
  Missing global targets still return **404**. This breaks the current API-key-only
  MCP review/activity transport intentionally; no automatic privilege bypass exists.
- `/me` and `/auth/dev-login` can return **429** (Retry-After) or **503** if Redis
  cannot enforce their per-IP limit. Write buckets now include actor kind and IP.
- `/me` adds `email_verified` and `platform_admin`; existing fields remain.
- Human key scopes exceeding current membership return **403** at HTTP creation;
  after removal or incompatible demotion, those keys authenticate as **401**.
- Production requires Supabase auth at startup. Local non-loopback/unknown
  listeners require explicit acknowledgement. Upgrade through migration `0008`.

## Frontend authentication contracts (step 15.4)

- GET /workspaces returns every workspace in the authenticated human's memberships;
  API keys still see only their own workspace. No unrelated tenant is disclosed.
- DELETE /me accepts `{ "confirmation": "DELETE" }` and returns 204 after application
  user deactivation, key revocation and membership removal. API keys receive 403,
  unverified humans receive 403/email_unverified, invalid confirmation receives 422,
  and deleting a last owner receives 409. Shared data and the Supabase identity are
  retained. No other existing route was renamed.

## Trust controls (15.5)

POST /shorten now returns 403 for an ownerless key or inactive/unverified owner, 429 (Retry-After) for the UTC daily cap, 402 for workspace capacity, and 422 for configured own/denied domains. Successful response shapes are unchanged. Suspicious redirect 307 now targets the frontend warning page; a confirmed Continue resolves the stored destination after a fresh policy check. Malicious/blocked remains 451; deletion remains 404 and expiry 410.

New public warning/report endpoints and authenticated moderation/export/audit endpoints are documented in [trust controls](trust-controls.md). Unconfigured/unavailable CAPTCHA returns 503; invalid CAPTCHA 400; report rate limits 429; accepted reports 202. DELETE /me allows a sole personal-workspace owner, retaining 409 for the last owner of a shared workspace.

## Free-tier reliability

- Public `GET /status`: effective boolean admission switches, no secrets, no-store.
  `status` is now a reserved alias; existing aliases named `status` require operator
  review because that path serves configuration rather than redirecting.
- `GET /admin/usage`: aggregate measurements, platform-admin humans or a verified,
  active platform-admin-owned admin key on this endpoint only. Unknown measurements
  are explicit; no cross-tenant identifiers are returned.
- Disabled creation and read-only mutation requests return 503 with structured
  `detail.code` and Retry-After. New local provisioning returns 503 when signup is
  disabled. Existing-user login and public redirect policies remain intact.

## Step 15.12e — list expiry (additive)

Each `GET /urls` item now includes `expires_at`: an ISO 8601 UTC timestamp
(e.g. `2030-03-10T07:00:00+00:00`) or `null`. Existing fields, default limit 20,
ordering, workspace scope and soft-delete exclusion are unchanged. No status
field is added; expiry is not a claim about abuse/review status.

## Step 15.12f — public health and bounded lists

- GET /health no longer returns `total_urls` or performs a global URL count. Its existing 200/503 status policy, `status`, `db`, `redis`, and optional `workers`/`migrations` remain. The separate `/health/redis` endpoint is unchanged and is not used by the status UI.
- GET /urls defaults to 20; `limit` must be an integer from 1 through 100. Zero, negative and over-100 values now return 422. Workspace filtering and newest-first ordering are unchanged.
- Analytics and URL status responses are unchanged. The frontend detail page looks up destination/created date only within the latest 100 links and reports when absent. Analytics timestamps remain unbounded.

## Step 15.13b — link management

- Migration 0010 adds nullable `urls.title` (120 characters), `urls.archived_at`
  (naive UTC storage), and tenant-scoped `link_tags`.
- GET `/urls` remains a plain array, default limit 20, maximum 100. Each item adds
  `title` (string/null), `tags` (normalized sorted strings) and `archived_at` (ISO
  UTC/null). Existing fields remain. Deleted links remain excluded.
- Optional `q` (<=100 characters) literally matches code/title/destination,
  case-insensitively; `%`, `_` and `!` are escaped bound values. `tag` selects one
  normalized tag; `status=active|archived|all` defaults to active (non-archived,
  including expired/blocked). `offset>=0` paginates stable created_at/id desc order.
- GET `/urls/{code}` requires links:read and returns the same item shape, including
  archived links; deleted/cross-workspace/missing returns 404.
- PATCH `/urls/{code}` requires the same edit ownership permission as DELETE.
  Optional fields: title (trimmed string/null), tags (replacement list, <=10 unique
  normalized tags), archived (boolean), expires_at (future aware timestamp/null).
  Only supplied fields change. Empty/unknown/invalid fields return 422. Viewers
  and insufficient scope return 403; missing/deleted/other tenant or non-owned
  member/write-key target returns 404. Success returns the updated item (200).
- Destination PATCH is deliberately **not supported** (long_url returns 422).
  See ADR 0057 for the stale-classification race requiring an abuse-pipeline change.
- Status precedence: deleted, archived, expired, blocked, active. Public archived
  redirects return 404, including warm cache hits; restored links resume normal
  expiry/abuse checks. No new public redirect status code. Analytics are retained;
  archived rows still count toward workspace capacity.
- Audit action names: link.updated, link.archived, link.restored; target is the code,
  details are empty (no title/destination).

## Step 15.13c: UTM and bulk creation

UTM is browser-only; POST /shorten is unchanged. New authenticated write routes:

- `POST /urls/bulk/validate`: `{rows:[{long_url,alias?,title?,tags?,expires_at?}]}`.
  Returns 200 `{max_rows,remaining_daily,remaining_workspace,rows}`. Each result
  contains `row` (1-based submitted-array ordinal), `status` valid/invalid and,
  for an invalid row, `error:{code,message}`. It writes no import data, consumes
  no quota and holds no creation row locks. Browser maps ordinals to CSV line numbers.
- `POST /urls/bulk`: same input, revalidated independently. Returns 200
  `{rows:[{row,status:"created",short_code}]}` after one transaction commits.
  Invalid rows return 422 `detail:{max_rows,remaining_daily,remaining_workspace,rows}`;
  an alias race returns 409 with a safe per-row error. No partial success.

Codes: `invalid_url`, `destination_denied`, `alias_reserved`,
`alias_duplicate_in_batch`, `alias_taken`, `invalid_alias`, `invalid_title`,
`invalid_tags`, `invalid_expiry`, `invalid_row`. Messages are fixed and never echo
cells. Structural errors use 422 `invalid_bulk_request`; oversized JSON uses 413.
Disabled bulk uses 403 `bulk_disabled`; failed transactions use 503 `bulk_failed`.
Existing 401 authentication, 403 permission/verified-owner, 429 daily allowance
(with Retry-After), 402 workspace cap, and rate-limit 429 contracts apply.
Creation disabled uses the existing 503 `link_creation_disabled` response,
including on validate. READ_ONLY_MODE also retains its existing behavior.

Settings: `BULK_IMPORT_ENABLED=true`, `BULK_IMPORT_MAX_ROWS=100` (1–100),
`BULK_RATE_CAPACITY=3`, `BULK_RATE_REFILL=0.05`. JSON body limit 512 KiB on these two
routes only; CSV files 256 KiB. Free defaults remain 20 links/user/UTC day and 200
non-deleted links/workspace, including archived links. Preview is not a reservation.
No destination URLs, titles or submitted aliases are returned in errors. Successful
custom aliases are necessarily returned as their public short_code.

## Step 15.13d — optional link passwords

POST /shorten accepts optional `password`; PATCH /urls/{code} accepts a string to
set/change or null to remove. Existing edit permissions, ownership, tenant 404s,
creation quotas and kill switches apply. Passwords are 6–128 Unicode characters
and at most 512 UTF-8 bytes, never trimmed. Every set rehashes with a fresh salt.
Bulk rows reject password, even null. List/detail add `password_protected: boolean`.
Neither input password nor hash appears in a response, export or audit record.
Audit actions are `link.password_set` and `link.password_removed` (actor/code only).

Public POST /unlock/{code}, JSON `{ "password": "<shared-password>" }`, needs no
API key or account. Success is 200 `{ "redirect_url": "<destination>" }` with
Cache-Control: no-store; no cookie/token. Exactly one click event is attempted.
Wrong password: 401 `wrong_password`; malformed payload: 422; missing, deleted,
archived or unprotected: identical 404; expired: 410; block: 451 `blocked`;
unreviewed suspicious protected link: **451 `review_required`** until admin allow.
429 `unlock_limited` supplies Retry-After; Redis failure/KDF saturation/DB outage:
503 `unlock_unavailable`. No automatic POST retry. A lost success response can
therefore leave the visitor unsure whether a click was recorded.

GET /{code} prompts protected links with 307 to PUBLIC_WEB_URL/unlock/code and
no-store, after lifecycle/block checks; prompts record no clicks. Both public
warning endpoints return missing-link 404 for protected links. The /s proxy passes
the unlock 307 and Location without following it. QR still encodes only the short URL.
READ_ONLY_MODE allows public unlock like warning continuation; it does not allow edits.

| Environment setting | Default | Bounds / purpose |
|---|---|---|
| PASSWORD_LINKS_ENABLED | true | Single gate for creating/changing protection; does not remove existing protection |
| PASSWORD_FAILURE_THRESHOLD | 5 | 1–20 failures per escalation |
| PASSWORD_LOCK_SECONDS | 30 | 1 through maximum delay |
| PASSWORD_MAX_LOCK_SECONDS | 900 | Initial delay through 900 seconds |
| PASSWORD_GLOBAL_PER_MINUTE | 60 | 1–600; shared fixed-minute admission cap |
| PASSWORD_VERIFY_CONCURRENCY | 2 | 1–2 per process; no unbounded KDF queue |

Scrypt parameters are fixed in the versioned hash format. Migration 0011 adds
nullable password_hash VARCHAR(255) and password_set_at TIMESTAMP; existing links
stay unprotected. Existing startup/Compose migration commands apply it; no manual
migration step. Do not downgrade a running password-enabled deployment.

## Step 15.13e — tenant usage and Free entitlements

`GET /workspaces/{workspace_id}/usage` accepts a member/viewer human or read-scoped
API key in that workspace. A different workspace ID returns 404. Responses are
`Cache-Control: no-store` and contain `plan: {id,status}`, `meters`, `plans` and
`declared` (planned unenforced features). Each meter contains `name`, `used`,
`limit`, `unit`, `period`, `resets_at` (UTC ISO or null) and `enforced`.
Daily usage is per caller/key creator across all workspaces, not per-workspace;
ownerless legacy keys have `used: null`. Members include pending invitations;
workspace links include archived but not deleted links; active keys exclude revoked
keys. Bulk rows are per-request capacity, shown with used zero. No PII is returned.

Only Free is active. Unknown/planned stored plan IDs enforce Free. Workspace lists
also return the effective `plan` and `plan_status`. `/admin/usage` remains global,
platform-admin-only and unchanged. There is no new plan HTTP endpoint.

Local operator command (no key/token argument):

```bash
.venv/bin/python -m app.cli plan set --workspace <workspace-UUID> --plan free
```

It rejects planned/unknown plans and audits old/new plan with actor `cli`.

| Limit | Status and `detail.code` | Contract |
|---|---|---|
| Members or active keys | 402 `plan_limit_reached` | `detail` has `code`, `limit` (`members`/`api_keys`), `plan: free`, fixed `message` |
| Daily links | 429 `daily_creation_limit` | Existing body preserved; `Retry-After` until next UTC day |
| Workspace links | 402 `workspace_link_limit` | Existing body preserved |
| Bulk disabled | 403 `bulk_disabled` | Existing body preserved |
| Bulk row count | 422 validation | Existing invalid-row-count contract preserved |
| Password creation disabled | 403 `password_links_disabled` | Existing body preserved; removal/unlock still work |

`FREE_WORKSPACE_MEMBERS=5` and `FREE_WORKSPACE_API_KEYS=5` are new server-only
positive-integer settings (1–100000); invalid values fail startup without echoing
input. Existing FREE_DAILY_LINKS, FREE_WORKSPACE_LINKS, BULK_IMPORT_* and
PASSWORD_LINKS_ENABLED keep their defaults. No new rate or password-abuse settings.
Already-over-cap workspaces keep every existing member/key; only additions fail.

Migration 0012 adds two stock-count indexes, applies through existing startup
migration paths and briefly blocks writes while building. Downgrade drops those
indexes only. See ADR 0060 and design-entitlements-verification.md.

## Runtime feature controls (15.13f)

`GET /admin/flags` and `PATCH /admin/flags/{name}` require a verified human platform
admin, not a workspace owner/admin or an API key. GET returns the five registry
entries, environment ceiling, stored/effective values, last actor UUID/time,
READ_ONLY_MODE information and latest 20 events. PATCH accepts only
`{"enabled": false, "reason": "Incident response"}` (strict boolean, nonblank
1–200 character reason). It returns the same view plus `changed`; no-op writes
no event. Unknown names are 404, invalid bodies 422, unauthorized authority 403;
normal authentication/rate-limit failures remain 401/429. Success and dependency
outage responses are no-store. A database failure returns a generic 503, not SQL
or submitted text. Event mutation routes do not exist.

`/status` retains its four keys and adds `bulk_import_enabled` and
`password_links_enabled`. No actor, reason or DB state is public. Signup and link
creation use their existing 503 codes with Retry-After; bulk disabled changes from
403 `bulk_disabled` to 503 `bulk_import_disabled`; password setting changes from
403 to 503 `password_links_disabled`. These intentional contract changes preserve
message text, password removal, unlock and redirects.

`FLAGS_CACHE_TTL_SECONDS` defaults to 5 (1–60); `FLAGS_STATEMENT_TIMEOUT_MS`
defaults to 500 (50–2000). Both fail startup validation without echoing bad values.
Environment AND stored state determines effective values; a missing row enables
the DB side. Environment-only READ_ONLY_MODE remains the recovery control.
Migration 0013 runs through the existing automatic Alembic startup paths.

## Workspace bio pages (0014)

GET/PUT `/workspaces/{workspace_id}/bio` reuse workspace authorization: GET for
read principals; PUT requires `links:manage` (admin/owner and corresponding key
scope), verified human or active verified key creator. Wrong workspace is 404.
GET returns `{page: null}` or owner presentation, link status/click totals and 30
approximate daily views (null counts during counter outage). PUT replaces state:
`handle`, `display_name`, `bio`, `theme`, `published`, optional `delete`, `links`.
Rows have `title`, `active`, and exactly one of existing page `short_code` or new
`long_url`. References cannot attach another workspace's or unrelated short link.
Unknown fields and invalid text return a redacted 422. Handle conflicts return409;
limits402, daily quota429, disabled publishing/creation503 with Retry-After300.
All new URLs consume ordinary quotas and run the existing safety/outbox pipeline.
Removed/replaced rows archive their short links; page deletion archives all its
links. Destinations are never editable in place.

Public GET `/bio/{handle}` returns display_name, bio, theme and title/short_code
pairs only. Unknown/unpublished/disabled/creator-suspended/deleted/flag-off pages
share404. Inactive, archived, deleted, expired and blocked links are omitted.
No-store/noindex; Redis global cap120/minute fails open on outage. Approximate
views use per-page UTC-day counters, expire after90 days, and record no visitor
identity. Existing password and warning flows occur through short links.

Settings: `BIO_PUBLISHING_ENABLED=true`, `FREE_BIO_PAGES=1` (only one supported),
`FREE_BIO_LINKS=5` (1–100). Runtime registry flag `bio_publishing` can only restrict
its environment ceiling. Drafts remain editable when publishing is off. Bio pages
and links appear in tenant usage; Free public defaults come from the same catalog.
Migration0014 is applied by the existing startup migration path, no manual data
migration. No billing or indexing approval system is introduced.

## 15.13h — informational creation attribution

Migration 0015 adds nullable `urls.created_via` (human/api/agent) and `agent_label`
(up to 40 characters). Existing rows remain NULL; no backfill. Deployment's existing
`alembic upgrade head` / hosted startup migration applies this automatically.

- POST /shorten and successful POST /urls/bulk rows add `created_via` and
  `agent_label`; private GET /urls and GET /urls/{code} expose the same fields.
- GET /urls accepts `created_via=human|api|agent|unknown`, combined with existing
  filters and pagination. Unknown selects NULL; invalid values return 422.
- GET /workspaces/{id}/usage adds `attribution: {human,api,agent,unknown}` counts of
  non-deleted workspace links (archived included), using one grouped query. These
  are informational counts, not quota meters.
- Personal link exports include the fields; PATCH rejects them. No public bio
  response, audit record, click event or telemetry label includes the agent label.
- User sessions always record human, ignoring attribution headers. API keys record
  api unless `X-Relaymark-Client` is exactly `mcp` (case/whitespace sensitive), then
  agent. Optional `X-Relaymark-Agent-Label` is NFC-normalized, trimmed and limited
  to 1–40 characters from `[A-Za-z0-9 ._:/-]`; invalid values are dropped silently.
  It is stored only for agent rows. The MCP client adds these headers and reads
  optional `MCP_AGENT_LABEL` from its environment; default none.

The label is self-reported, not proof of an agent or person. Attribution must never
be used for authorization, billing or abuse decisions. No API route was added;
MAX_ROUTES stays 47 / 1,952 series, with the existing 2,000 ceiling. The CLI has no
link-creation command and is unchanged. Other non-request creation retains NULL.

## Anonymous quick links (0016, off by default)

`GET /status` adds `anonymous_shorten_enabled`. It requires both creation switches, writes allowed and configured server-side Turnstile credentials and hostnames. It cannot verify the browser site key or provider availability.

`POST /shorten/anonymous` accepts exactly two JSON strings, `long_url` (existing HTTP(S) validation) and `turnstile_token` (nonblank), each at most 2,048 characters. Credentials and client attribution are ignored. Success is 200 with only `short_url` (PUBLIC_WEB_URL plus /s/code), `short_code` and `expires_at` (seven days UTC). The browser copies via the existing configured short-link base. No ownership transfer, editing or statistics. Create a separate signed-in link to manage it.

| HTTP | Meaning |
|---|---|
| 404 | Disabled, read-only or creation blocked. Same detail as an unknown route. |
| 422 | Invalid input including malformed JSON and body limit violations always returns `{"detail":{"code":"anonymous_request_invalid","message":"Check the URL and security check."}}`. Denied destinations return `{"detail":"destination_not_allowed"}`. |
| 400 | Failed challenge including hostname or action mismatch |
| 429 | Global fixed window exhausted. Observe Retry-After in seconds. |
| 503 | Challenge, limiter or creation unavailable. Retry-After is 30 seconds. |

Optional environment settings are `ANONYMOUS_SHORTEN_ENABLED` (default false), `ANON_ATTEMPTS_PER_MINUTE` (60), `ANON_CREATES_PER_MINUTE` (10) and `ANON_DAILY_CAP` (200). See [operations](runbook.md#anonymous-shortening). Only anonymous rows in the platform moderation queue include `created_via`, always "anonymous".

## Workspace billing

The [workspace API](billing.md#workspace-api) adds POST checkout and portal
and GET summary and invoices beneath `/workspaces/{workspace_id}/billing`.
Human sessions only. Billing-specific failures use `detail.code` and
`detail.message`. Existing authentication and quota errors keep their
original shapes. See [ADR 0072](adr/0072-billing-api.md).
