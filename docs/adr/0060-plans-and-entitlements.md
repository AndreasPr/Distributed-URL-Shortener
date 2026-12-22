# 0060 — Centralized plans and entitlements without payments

## Context

Creation limits already existed (20 links per caller per UTC day and 200
non-deleted links per workspace by default). Bulk import and password creation
also had flags. Duplicating these policies in pricing pages or new services risks
limit bypasses, incorrect usage displays and accidental paid-tier activation.

## Decision

`app/services/entitlements.py` is the policy source. Only Free is active. Pro,
Team and Developer are planned placeholders with Free-sized values, NOT final
pricing. Unknown and planned stored IDs resolve to Free. Analytics retention,
bio pages, webhooks, extended back-halves and MCP have `enforced: false` declarations;
this does not disable existing MCP functionality or change analytics retention.
Future feature steps must call this module rather than invent their own plan rules.

Keep the exact existing daily/workspace error bodies, statuses, reset arithmetic,
verified-owner rule, user-then-workspace creation locks and rate limits. Password
removal and existing unlock are unaffected by the password creation flag. Bulk
row overflow remains request validation (422). Kill switches stay separate.

Add Free member and active-key caps, default five each, environment configurable.
Count pending invitations as reserved member slots: the current member POST
creates an invitation, not an accepted membership. Existing memberships and keys
are never deleted, revoked or demoted to meet a cap. Only additions are refused.
A workspace row lock serializes count and insertion, including operator-created
keys. Future invite acceptance must atomically exchange an invitation reservation
for membership under this same lock. There is no invite acceptance UI added here.

`GET /workspaces/{workspace_id}/usage` requires read permission and the principal's
workspace; mismatched IDs return 404. Strict DTOs contain no identity, email, key,
alias or destination. Daily usage uses the caller or key creator across workspaces;
ownerless legacy keys receive null rather than a fabricated daily zero. Stock
counts include archived links, exclude deleted links and revoked keys, and reserve
pending member invitations. Bulk rows show zero current request usage, not a
cumulative counter. Responses are no-store. `/admin/usage` is unchanged.

Per the user's revised scope, there is NO plan HTTP route. Local platform operators
use `python -m app.cli plan set --workspace <UUID> --plan free`. The common function
accepts active plans only and writes `workspace.plan_changed`, actor `cli`, old/new
plan values. Browser workspace owners/admins gain no plan-change capability. The
future Stripe webhook in step 12 requires its own authorization and route-budget
decision; this step adds no billing, secrets or paid services.

Settings shows tenant meters; demo Settings shows explicitly labeled fixed samples
in memory. A generated JSON catalog is checked against the backend policy by tests,
and the Free marketing page interpolates its defaults. Live operator overrides are
shown by usage, while marketing text explicitly says defaults. Planned buttons are
disabled. Over-cap progress bars clamp visually but retain actual count text.

## Supporting changes outside the listed files

Explicit user approvals cover:

- Migration 0012 and matching URL/APIKey model indexes: `ix_urls_workspace_deleted`
  on `(workspace_id, deleted_at)` and `ix_api_keys_workspace_revoked` on
  `(workspace_id, revoked_at)`. Audit of all migrations/model constraints found only
  URL primary `id`/unique `short_code`, key primary `id`/unique `key_hash`, and
  workspace foreign keys, not a leading-workspace index. Downgrade drops exactly
  the two indexes. RLS, privileges and data are untouched. Ordinary CREATE INDEX
  briefly blocks writes; existing startup migration paths apply it automatically.
- `cloud_metrics.py`: the actual failing route assertion was `assert 43 <= 42`.
  Before: 42 routes, five boundaries, 1,967 series. Raising routes alone would
  produce 2,012. Remove exactly interior boundary **0.25 seconds**; after: 43 routes,
  four boundaries, **1,792 series**. Route/status labels, five status classes, fixed
  32 series and hard `< 2000` test remain. No SLO/alert/panel references 0.25.

Boundary audit: repo-wide tracked-text search and targeted Grafana/Prometheus/k8s,
SLO/runbook/GRAFANA/OPENTELEMETRY/test search are recorded in the verification doc.
0.1 seconds is the cache-hit SLO and a test observation; 0.5 seconds is the
cache-miss SLO and hosted latency alert. Both remain. Other 0.25 occurrences are
retry delays, abuse thresholds, prototype CSS/chart fractions and historical eval
configuration, not histogram consumers. Removing this bucket reduces quantile
resolution between 0.1 and 0.5 seconds, not the alert threshold.

## Consequences

Indexed counts are still counts, not constant-time counters. The tiny PostgreSQL
test URL and API-key tables each contained one row and both chose sequential
scans in the final EXPLAIN run. No production speedup is claimed. Future large datasets may need measured
counter/materialization work. Pending invitations reserve capacity until removed
by existing operational tooling; no new cancellation feature is introduced.
Operator credentials remain privileged; CLI access is not delegated to browsers.
Free-tier values and planned placeholders are not a billing contract.

## Follow-up

[ADR 0071](0071-billing-foundation.md) activates Pro and Team behind
`BILLING_ENABLED`. The original Free fallback remains the default.
