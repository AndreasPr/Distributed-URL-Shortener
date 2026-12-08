# 0061 — Runtime feature restrictions with an environment ceiling

## Context

The existing switches are startup environment settings. An incident needs a
runtime restriction without redeploying, without blocking redirects or putting
synchronous database work into async request middleware. API and worker processes
currently share an owner-capable database role; there is no separate audit writer
or cleanup role. This is not a design-prototype port.

## Decision (implementation plan)

Register only signups, link_creation, llm, bulk_import and password_links_set.
Registry metadata (environment name, default, description) is code, not mutable
DB metadata. Future bio/anonymous-create steps must register and test their own
real enforcement points. No strict-scanning or fake control is introduced.
Effective state is environment AND database, with missing rows enabled.
READ_ONLY_MODE remains environment-only and preserves its existing exemptions.
Runtime flags never restrict existing login, redirects, unlock, warning continue,
admin identity or flag changes. Signup control gates application provisioning,
not the external identity provider's own registration endpoint.

Each process uses an in-memory snapshot. A single background daemon refreshes with
a validated 1–60 second TTL (default 5), a short transaction-local statement
timeout, and a promptly closed connection. Reads never initiate DB I/O. Failures
retain the last good snapshot; before first success the environment applies.
Failure logs contain fixed text only, are rate-limited, and increment a bounded
counter. Start/stop are idempotent and must not delay or fail process startup.
Shutdown wakes the sleeper and bounds waiting; tests must exercise blocked I/O
and prove thread cleanup, not merely rely on the daemon flag.
A successful write publishes its committed state immediately in its process;
other API and worker processes converge within one TTL while DB access is healthy.
Outages can prolong staleness. No Redis commands are added.

Exactly GET /admin/flags and PATCH /admin/flags/{name} are added. Both require a
verified human platform admin. PATCH strictly accepts a boolean and a required
1–200 character reason. Unknown names are 404; unchanged DB values are
no-ops without an event. Changes and events commit together, serialized per flag, including the
first missing-row write. Responses are no-store; latest 20 events are private.
No reason, email, actor or variable flag name enters telemetry. Public /status
keeps its original keys and only adds feature booleans needed by controls.
The route budget becomes 45 / 1,872 series with the four boundaries unchanged;
the pre-change failing assertion must be recorded before changing the allowance.

Migration 0013 adds feature_flags and feature_flag_events with RLS and existing
PUBLIC/anon/authenticated revocations. The actor is a stored UUID with no user
foreign key, so user erasure does not update events or prevent user deletion.
The latest event per flag remains even after retention, retaining pseudonymous
attribution. There is no HTTP event update/delete endpoint.
PostgreSQL triggers reject every UPDATE and TRUNCATE. DELETE requires age over
30 days and a newer event for the same flag. Application cleanup retains the
existing 90-day cutoff, deletes in bounded batches and keeps each newest event.
There is currently no configurable audit retention setting: existing code uses
90 days. Preserve that cutoff (above the 30-day trigger floor), without inventing
an unapproved setting. Migration downgrade removes the new tables/triggers/function
only; startup migrations remain automatic.

The trigger protects against mistaken application statements, early deletion and
updates, not a holder of database-owner credentials who can alter the trigger or
table. Strict role/credential separation is a future deployment change. This is
not a tamper-proof audit log.

Bulk disabling currently returns 403 bulk_disabled; password setting returns 403
password_links_disabled. This step intentionally changes disabled-feature HTTP
responses to the requested 503 stable codes and Retry-After, preserving message
text and password removal/unlock. Existing signups/link-creation codes remain.

The admin UI uses existing v2 primitives and a reason confirmation, shows locked
environment ceilings and READ_ONLY_MODE information. Demo uses labeled in-memory
samples only. Public controls carry no audit data. No dependency, storage or CSP
change is needed.

## Supporting changes outside the listed files

Approved lifecycle-only wiring: app/main.py, app/workers/analytics_worker.py and
app/workers/abuse_worker.py (shared supervisor only if required). Workers refresh
on the same TTL, so changes reach healthy workers within one TTL.
Approved retention extension: app/services/data_rights.py; existing migration-head
and model/schema parity tests update to 0013 without weakened assertions.
The trigger belongs to the explicitly requested migration 0013.

## Consequences and verification

A compromised platform admin can restrict the registered features, but cannot
raise an environment ceiling. Environment edits/redeploy remain recovery when
DB or admin UI is unavailable. A lost snapshot after process restart falls back
to environment settings, so runtime restrictions alone are not durable outage
policy. Operators should also set environment values for prolonged incidents.
Every process incurs at most one small registry lookup per TTL, apart from
explicit admin reads/writes. Multi-process changes are not instantaneous.

Implementation is verified locally: combined integration 895 passed, frontend
unit 95 passed and full browser suite 169 passed with one existing skip. See
[verification](../design-kill-switches-verification.md) for commands, transient
failures and the native PostgreSQL fallback for the final trigger assertion.
No hosted behavior or paid service is claimed.


Frontend route choice: `/app/admin/flags` inherits existing `/app` proxy protection;
no proxy/auth rule changes. The normal shell still performs its shared `/me` and
workspace-switcher requests before the page check. The page adds only the flags
GET/PATCH. Existing robots rules disallow non-public routes and sitemap remains
unchanged. Approved supporting UI edits are EditLinkDialog.tsx (only password
set/change disabled, removal retained) and the demo catch-all (sample route only).
