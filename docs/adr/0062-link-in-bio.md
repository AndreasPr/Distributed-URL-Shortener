# 0062 — Public bio pages reuse real short links

## Context

Public profiles invite impersonation, phishing, enumeration and resource abuse.
The existing URL creation, quota, probation, outbox, review and redirect machinery
must remain the only destination safety boundary. Only Free is active.

## Decision

One page per workspace, at most five links by default. Bio rows store presentation
and references to real short links, never destinations. New links use URLCreate,
destination_denied, creation_user, consume_creations and the existing repository,
outbox and probation functions in the page transaction. Replacing a destination
creates a new short link and archives the old one. No uploads, embeds, arbitrary
styles, external fonts or images. Fixed prototype theme IDs are reference data,
not imported prototype code. Plain text is normalized and validated; handles are
ASCII, normalized lowercase and reserved-name checked. All pages are noindex,
no-store; approval-based indexing is future work.

GET/PUT /workspaces/{workspace_id}/bio share one template; GET /bio/{handle}
is the second. The metrics allowance is 47, four unchanged boundaries and
1,952 series below 2,000. Public responses exclude destinations and tenant/user
identifiers. Hidden, unpublished, disabled and unknown pages share generic 404.
Existing short-link redirects retain warning/password/lifecycle handling.

Redis holds approximate daily views with 90-day TTL and a fail-open global rate
cap, without visitor identifiers. Bots are not filtered. Short-link reports reuse
Turnstile-protected reporting; page-level complaints use /abuse. A dedicated
page-report table is a follow-up. CLI disable/enable is audited and requires a
trusted operator laptop database connection on Render Free. Runtime bio_publishing
and its environment ceiling disable all public pages; editing drafts remains
available. Existing link-disable routes can empty a page without CLI access.

Approved supporting frontend changes: AppShell gets a segment-aware /bio branch
without SessionLink or workspace providers; ReliabilityBanner skips subscription,
polling and rendering on that same public surface. /app/bio keeps its normal
shell and banner. proxy.ts already reads/refreshes sessions only for protected
routes or /login; it needs no change. Root providers contain next-themes, tooltip,
Sonner and the reliability banner; fonts are bundled locally. Public fetching
is server-side, without forwarding credentials, to the public API only.
The existing nonce CSP and authentication rules remain unchanged.

## Consequences

Bio-created links consume ordinary user/day and workspace quotas. Counts and
writes must serialize using the existing user-then-workspace lock order. No
partial page, URL, outbox, quota or audit state may survive a failed save.
Limit reductions never delete existing data. Unpublish is immediate because
responses are no-store. Public identity is unverified: the permanent disclaimer
and working report paths are mandatory. View counts can be lost during Redis
outages/restarts and are not unique-human analytics. Tests and implementation
status are recorded in design-link-in-bio-verification.md; no hosted claim yet.


## Supporting decisions approved during implementation

The creator is a nullable plain UUID, not a foreign key. Suspension/deletion hides
public pages through the creator's status without changing page rows; unsuspension
restores visibility. Account export includes only the creator's presentation data
and ordered titles, no destinations or views. During the existing 30-day purge,
a sole-owner page is removed; if another active owner/admin exists, the shared
page is retained, unpublished and its creator nulled. A later owner/admin save
adopts it. Existing URL and audit erasure rules remain unchanged.

The approved next.config.js bio-only headers add noindex/no-store. The existing
proxy still supplies no-referrer and the nonce CSP. A local /s/:code rewrite
matches the unchanged Vercel rule exactly; both resolve to /api/short/:code, not
to each other, so they cannot form a rewrite loop. This supplies local/CI parity;
no live Vercel behavior was tested. A production-mode test uses a temporary
loopback HTTPS certificate trusted only by its child Next process. It proves 307
and Location forwarding, HTML 404 preservation and rejection of plain HTTP
API_ORIGIN. It does not prove live Render behavior. The fixture is owned by its
spec, so playwright.config.ts remains unchanged and existing servers are untouched.

Supporting files: AppShell.tsx, ReliabilityBanner.tsx, WorkspaceUsage.tsx,
next.config.js, e2e/identity_provider.py, the isolated HTTPS helper/spec,
data_rights.py and associated tests. WorkspaceUsage derives labels from each
catalog entry (unknown statuses safely retain the existing planned wording).
Existing VM-based API test loaders only gained the bio module import; their
assertions were not weakened. Migration head/schema assertions now include 0014.
