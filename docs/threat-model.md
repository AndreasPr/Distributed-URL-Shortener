# Threat model: URL shortener

Scope: the API, browser frontend, PostgreSQL, Redis, Kafka/Redis Streams,
analytics worker and Kubernetes monitoring. This is a portfolio deployment,
not a claim of production certification. The controls below are implemented;
cluster enforcement and operational controls still need deployment validation.

## Assets and trust boundaries

Assets include API keys, destination URLs (which can contain sensitive queries),
ownership records, click analytics, database credentials, availability and the
shortener's reputation. The browser and all request headers are untrusted.
The ingress terminates the public boundary; the API authenticates protected
operations. PostgreSQL is authoritative, Redis is a disposable cache and rate
limit store, and the broker transports untrusted event payloads. The worker
crosses the broker/database boundary. Operators with CLI, Docker, Kubernetes
or database access are privileged. Monitoring is an internal administrative
surface; browser-held API keys are never a server-side secret.

## Attacker goals and implemented controls

| Goal | Controls and evidence | Residual risk |
| --- | --- | --- |
| Phishing abuse | [URL validation](../app/schemas/url_schema.py), scoped creation and soft deletion in [routes](../app/api/routes.py); [URL feature tests](../tests/test_url_features.py) | Valid public HTTPS sites can still be malicious. The [async abuse pipeline](abuse-pipeline.md) adds offline heuristics and admin review; pending links still redirect, and classifiers can produce false positives/negatives. No destination fetching or reputation feed is implemented. |
| Link enumeration | Random seven-character codes, unique database constraint and bounded retries in [generator](../app/services/code_generator.py) and [repository](../app/repositories/url_repository.py); [tests](../tests/test_code_generation.py) | Codes are public identifiers, not authorization. Custom aliases are guessable; IP limits can be distributed around. |
| SSRF/internal navigation | HTTP(S)-only validation rejects credentials, local names and nonpublic literal IP addresses. Kubernetes [egress policies](../k8s/base/7-network-policies.yaml) restrict API/worker connections to dependencies and DNS. | The backend does not fetch destinations. Hostnames can resolve/rebind to private addresses in a visitor's browser. DNS resolution is not a complete destination safety guarantee. |
| Resource exhaustion | [Body middleware](../app/middleware/hardening.py) caps actual bytes at 16 KiB and body reading at ten seconds, including chunked input. [Token buckets](../app/middleware/rate_limiter.py), bounded event queue, cache single-flight, database/socket deadlines and container limits constrain work. [Hardening tests](../tests/test_hardening.py) cover boundary failures. | Many parallel connections, large response lists, expensive queries and distributed attackers can still exhaust capacity. Add ingress connection limits and pagination as later work. |
| Key theft or privilege escalation | [Key service](../app/services/api_keys.py) stores SHA-256 hashes, compares in constant time and supports revocation; [auth tests](../tests/test_auth.py). Browser keys remain in memory. Exact CORS origins, [frontend headers](../frontend/next.config.js), non-root containers and dropped capabilities reduce exposure. | Workspace-scoped queries enforce tenant boundaries; the trusted backend database role still bypasses RLS. TLS must be configured at ingress. XSS can steal in-memory keys. Static CSP retains unsafe-inline for Next hydration/styles; nonce-based CSP is deferred. |
| Information disclosure | Validation responses omit submitted input/context; unexpected errors return generic JSON. Redis health errors no longer echo exceptions. URL tracing redacts paths/queries. [Assembly tests](../tests/test_app_assembly.py) and [trace tests](../tests/test_trace_privacy.py) cover these contracts. | Operational exception logs may contain dependency details; restrict log access and retention. Public local metrics and health reveal operational information. Kubernetes metrics ports are restricted to Prometheus. |
| Supply-chain compromise | Hashed Python locks, npm lock, runtime-only backend dependencies, [Dependabot](../.github/dependabot.yml), and `make audit` using pip-audit. | Pins are not proof of safety. Audit requires network access, covers known Python advisories only, and is not an image or npm audit. Review updates and regenerate locks before merging. |

## Operational boundaries and exceptions

All Kubernetes containers have resource requests/limits, non-root execution,
RuntimeDefault seccomp and no privilege escalation. Root filesystems are read
only except Kafka/Zookeeper, whose supplied images generate writable runtime
configuration. Writable data/cache/tmp volumes remain intentional. Database
volume ownership must match the image user; hostPath provisioners may not apply
fsGroup. Containers still share the host kernel.

NetworkPolicies default-deny both directions and allow explicit dependency,
DNS, ingress-controller and metrics flows. They require a policy-capable CNI;
see the [Kubernetes policy documentation](https://kubernetes.io/docs/concepts/services-networking/network-policies/).
No network encryption or broker authentication is added. DNS is still an egress
channel. Prometheus now uses static service targets and no service-account
credentials; cluster-wide discovery is removed. Grafana plugin downloads and
external telemetry are blocked. An external trace collector needs an explicit,
narrow egress rule before enabling it.

See [deployment caveats and verification](security-hardening-verification.md)
for what was actually run. Live cluster enforcement and vulnerability auditing
must not be inferred from passing mock/static tests.

## Auth alignment trust boundaries

The JWT signature establishes a subject, not an authorization role or verified
email. [Trusted email lookup](../app/services/email_verification.py) checks the
Supabase user endpoint's subject and confirmation timestamp, with bounded HTTP,
and persists an hourly attempt budget. [Human write gating](../app/api/auth.py)
rejects unverified writes and anonymous sessions. Platform access requires a
verified stored email on a server-configured allowlist; token role/metadata cannot
grant it. Workspace admins/API keys cannot use global review/activity endpoints.

[Key issuance](../app/services/api_keys.py) checks membership scope ceilings,
retains delegated creators and rejects oversized keys after demotion. Member
removal revokes keys transactionally. Auth endpoints are IP-limited; write buckets
include actor kind/ID and trusted-proxy-derived IP. Distributed attackers and NAT
sharing remain limitations; Redis failure blocks auth-limited routes and writes.

The [ACL migration](../alembic/versions/0008_auth_role_privileges.py) denies existing
Supabase Data API roles application privileges and removes PUBLIC inheritance.
It does not implement tenant RLS policies or strip arbitrary role memberships.
It affects default grants of the migration creator, not every future database role.

Residual risks: trusted email state can be one hour stale, or older during outages
because the requested policy preserves prior values. In-flight checks can see
previous state. Token theft works until expiry/local suspension; XSS can steal
in-memory credentials. The browser OAuth UI is not built. Local mode is explicitly
passwordless; startup requires a recognized loopback listener or acknowledgement,
logs a CRITICAL warning and is always prohibited in production.

## Trust-control update

Verified-owner creation and transactional user/workspace quotas constrain abuse, including creation through API keys. Account takeover still grants the victim's remaining permissions: provider MFA and operational session revocation remain important. Suspension disables owned links and keys. Public report CAPTCHA and IP limits reduce automated abuse; reports are not proof, and malicious reports can still create false warnings. Global moderation requires a verified platform admin; audit reads remain workspace-scoped.

Warning pages reveal only the destination host/reasons before Continue. Continue accepts a code, never a caller-supplied destination, and rechecks blocks and lifecycle state. Product-host denial prevents configured self-loops; operators must configure every alias. Random codes reduce enumeration but do not provide authorization or secrecy; public warning/status/report paths are still enumerable. No destination is fetched by the heuristics. See [trust controls](trust-controls.md) and [ADR 0041](adr/0041-trust-controls-and-retention.md) for retention and residual risks.


## Hosted peer-only IP boundary

The Render Blueprint explicitly selects `CLIENT_IP_MODE=peer_only`. The application
uses socket peers and ignores X-Forwarded-For, Forwarded, X-Real-IP and vendor IP
headers. The startup warning makes reduced attribution visible. No guessed proxy
CIDRs or trust-all networks are accepted. Production still defaults to the stricter
trusted_proxies configuration unless peer_only is explicitly selected.

To prevent shared-bucket denial of service, anonymous IP buckets are not enforced
in peer-only mode. Authenticated user/key write quotas and database creation caps
remain; `/me` uses a post-auth principal bucket. Public reports require Turnstile,
and no anonymous creation is enabled. Residual risks: no visitor-IP attribution,
no anonymous per-visitor rate limiting, resource exhaustion from public traffic,
CAPTCHA farming, and identity buckets distributed across changing proxy peers.
This does not claim protection against all denial-of-service attacks. Local/kind
retain default trusted-proxy behavior. [Decision](adr/0044-explicit-peer-ip-mode.md).

## Bulk import and UTM

CSV files remain in browser memory; only bounded JSON rows reach the API. Both bulk
routes retain write permissions and verified-owner checks. The commit revalidates
all rows, product/denylist destinations and global aliases; user/workspace locks
prevent quota bypass across concurrent single and bulk creation. Preview cannot
reserve capacity. Dedicated rate buckets bound expensive dry runs. A failed batch
rolls back links, tags, abuse outbox, quota and audit together.

Every CSV export quotes cells and prefixes formula-leading characters. UTF-8 errors,
binary input, excessive bytes and row counts are rejected rather than truncated.
Preview renders cells as React text, never HTML. Cells can contain sensitive URLs;
no cells are included in error responses, telemetry or the aggregate audit event.
Downloads remain the user's responsibility. UTM is not a security sanitizer: the
server applies normal public-host rules to the final URL. No pages are fetched.
Hostnames can still resolve to private addresses in visitors' browsers. A lost
commit response is ambiguous; the frontend never automatically retries writes.

## Password-link boundary (15.13d)

Password protection gates anonymous destination disclosure, not authorized workspace
readers or recipients who can share the revealed destination. Versioned scrypt with
random salts and constant-time digest comparison slows offline guessing. A bounded,
nonqueued KDF semaphore limits memory exhaustion. Public attempts require Redis:
per-code escalating lockouts, a global verification cap and optional trusted-IP
bucket. Peer-only hosted mode never treats a shared proxy address as visitor proof.
Redis loss fails unlock closed; ordinary unprotected redirects retain DB fallback.

Every resolver caller, including single-flight waiters, rechecks lifecycle/protection.
Warning host/continue endpoints conceal protected destinations. Blocked/expired
links cannot be unlocked; suspicious protected links require admin allow (451
review_required). Browser navigation accepts only HTTP(S), without credentials.
Password values and hashes never enter event payloads, cache entries, audit bodies,
exported telemetry or public/owner API serializers; 422 responses use safe messages.
The only hash persistence is the protected database column and its database backups.

Residual risks: deliberate temporary lockout, shared global-cap denial, fixed-minute
boundary bursts, Redis restart resetting counters, network timing differences, and
recipients disclosing the destination. Per-process KDF bounds multiply with replicas.
No cookie or reusable unlock token is issued. Changing/removing a password resets
its counter generation; unprotected destinations learned earlier cannot be recalled.
Future preview/AI summary/audio endpoints must not expose protected destinations.
See [ADR 0059](adr/0059-password-protected-links.md) and
[verification](design-password-links-verification.md).

## Entitlements (15.13e)

Plan escalation fails to Free for unknown/planned stored values. Only an operator
CLI can assign the active Free plan; no browser plan-change route or paid plan
exists. New key/member stock limits serialize count and insertion under the
workspace lock; invitations reserve member slots. Existing over-cap data remains
usable. Usage requires the principal's workspace and read permission, returns 404
for cross-tenant IDs, and exposes no identifiers or destinations. Daily allowances
follow the human/key owner across workspaces. Public pricing defaults are tested
against the policy artifact; actual overrides are visible only in authenticated
usage. Future invite acceptance and new feature writers must reuse these locks and
policy helpers. A privileged database operator can still bypass application limits.

## Runtime restriction controls

A compromised verified platform-admin session can disable the five registered
features, but cannot enable anything disabled in the environment. Workspace roles
and API keys cannot change flags. Strict reason-required writes and private audit
events commit together. Existing users can log in; redirects, unlock and warning
continuation do not consult runtime creation flags. READ_ONLY_MODE remains an
environment-only recovery measure with its existing write exemptions.

The API and workers cache state per process. Healthy replicas converge within one
TTL; an outage retains a potentially stale snapshot. A newly started process with
no snapshot uses environment values, so operators must set environment ceilings
for durable incident restrictions. Refresh logs/counters contain no submitted
reason, actor or email. There are no per-request DB/Redis flag reads.

Audit triggers reject UPDATE/TRUNCATE and deletion within 30 days or of each
flag's latest event. Cleanup uses the existing 90-day cutoff in bounded batches
and preserves the latest event indefinitely, including its pseudonymous actor
UUID (no user foreign key). It does not alter existing account erasure behavior.
These guards protect against application mistakes, not the shared database owner:
that credential can alter tables/triggers. Separate owner, web and cleanup roles
and credentials remain a follow-up; this is not a tamper-proof log.

## Public bio pages

Handles and content are unverified, so brand squatting and impersonation remain
risks even with reserved-name checks. The permanent unverified-page notice and
link-specific CAPTCHA report paths remain visible. Page-level reports use /abuse;
a structured page-report queue is future work. Profiles are noindex, which is a
crawler instruction, not access control; enumeration and scraping remain possible.

Bio links reference real short links and reuse URL validation, denylist, quotas,
probation, abuse outbox/review and redirect enforcement. Later malicious verdicts,
admin blocks, expiry, deletion and archive hide links. Passwords remain enforced
on redirect. Presentation contains no destinations, external images/embeds or user
CSS. Unicode controls/invisible formatting and embedded contact URLs are rejected;
remaining text is React text, not HTML. Allowed theme IDs are fixed locally.

Public request traffic is separated from session-aware chrome and global health
polling. No cookies or credentials are forwarded by server-side bio reads.
The Redis global cap is best-effort and fails open; quotas and infrastructure
limits still constrain availability. Views are approximate, bots included, contain
no visitor identifier and expire after90 days. Redis failure loses counts.

Bio creator IDs are nullable plain UUIDs. Export includes only that creator's
presentation and ordered titles, never view counters or other creators' pages.
Suspension/deletion hides via the creator check without mutating pages. At30-day
purge, a sole-owner page is removed; with another active admin/owner it is retained
unpublished, creator cleared, until saved/published again. Existing URL/audit
purge rules remain; a shared page may lose links owned by the erased user.

## Informational agent attribution (15.13h)

An API-key holder can send `X-Relaymark-Client: mcp` and impersonate any allowed
agent label. Neither attribution field is authenticated agent identity, a billing
signal, authorization input or abuse evidence. Sessions cannot claim agent origin:
the shared helper chooses human from the authenticated Principal and ignores headers.
Keys, scopes, verified ownership, quotas and moderation continue to decide access.

Labels are bounded, NFC-normalized, ASCII-allowlisted and rendered as React text.
Control/bidi/invisible characters, markup and oversized values are silently dropped,
never returned in validation errors. Labels must contain no secrets or personal data;
accepted values live in private workspace list/detail/create responses and the
creator's data export, not logs, spans, metric labels, audits or public bio pages.
Existing personal-link purge rules remove them with their links. NULL is unknown,
not inferred from ownership or traffic. No MCP click attribution is implemented:
MCP status reads do not follow redirects or create clicks.

## Anonymous creation

An attacker can distribute phishing links or exhaust global capacity even with valid challenges. There is no per-IP protection on Render. Disabled by default, the route rejects malformed requests with a fixed 422 (anonymous_request_invalid) without reflecting field names, destination or challenge material. Valid bodies consume an attempt before Turnstile. A provider or Redis outage closes admission. Restart, eviction and fixed-window boundaries can weaken caps. Reservations include subsequent refusals. Denylist and product-host checks precede heuristic refusal or mandatory warning. Screening can miss harmful destinations.

Platform admins are the only moderators of anonymous links. Reports, review and disable-by-code remain available. A reserved memberless workspace separates anonymous links from tenant management, quotas, exports and activity. Creation stores no creator, IP, user agent, cookies or challenge data. The destination itself is persisted and the normal click pipeline still runs. Links expire after seven days and await batched cleanup. Database owners could change membership directly. See [ADR 0064](adr/0064-anonymous-quick-shorten.md).
