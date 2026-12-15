# 0064 — Anonymous seven-day links (off by default)

## Context
A public shortener can facilitate phishing, consume provider quotas and leak data across tenants. Render peer-only mode cannot identify visitors. No per-IP defence is claimed.

## Decision
Deployment owns the ceiling. Leave ANONYMOUS_SHORTEN_ENABLED unset. The runtime anonymous_shorten switch, global creation switch and read-only mode can veto creation with a generic 404. Show the landing card only with configured Turnstile and affirmative status. Never derive identity from credentials or headers.

Use strict URL/token input, then a global 60/minute attempt window before Turnstile (hostname and anonymous_shorten action). Only successful challenges reach atomic global 10/minute and 200/UTC-day reservations before denial and screening. Fixed windows allow boundary bursts. Denied destinations and downstream failures consume reservations. Redis failures close admission. Restart or eviction can reset counters. Each attempt costs one Redis script call, valid challenges a second, plus internal operations and existing cache/outbox traffic. An attacker can exhaust shared capacity. No paid service is required.

Reject product/denied hosts and high heuristic scores. Persist gray warnings in the creation transaction before serving redirects. Retain the existing asynchronous abuse pipeline and model budget. No new synchronous model call. Keep labels, credentials, destinations and challenge data out of telemetry. Platform-wide links_created_total includes anonymous successes. Subtract anonymous_shorten_total{result="created"} over the same interval to measure authenticated creations including API keys.

Migration 0016 reserves a memberless UUID with a slug outside the user grammar. Free defaults are inert. No creator, management, claim, statistics or export. Operators cannot assign plans or keys through services. A database guard is possible later hardening. Platform admins alone retain moderation, reports and emergency takedown. Exclude anonymous rows from activity and tenant usage. Existing expiry gives 410 until purge, then 404. Hourly worker cleanup removes expired anonymous rows and dependent data. Downgrade discards all anonymous links.

## Consequences and kill procedure
Watch daily cap, flagged rate, Redis and challenge availability. On abuse or cost pressure disable anonymous_shorten in /app/admin/flags, then unset the Render variable and redeploy. Confirm status false and POST 404. Use deployment directly if admin writes are blocked. Snapshot refresh can lag or retain stale state during outages. Existing links still work until blocked or expired. Disable individual abusive codes separately.

## Implementation limits

The registry permits an administrator to lift a database veto only within a deployment-enabled ceiling. Do not rely on a runtime veto alone for a permanent shutdown. No additional database role or grant. Tenant checks remain in the application and RLS remains enabled. Migration 0016 runs through the existing advisory-locked startup upgrade.

The new route initially failed `assert 48 <= 47` in tests/test_cloud_observability.py. The route allowance now equals 48. Unchanged status classes and histogram boundaries give 1,992 series including the existing fixed 32, up from 1,952. The separate anonymous counter is local Prometheus only. No additional hosted route fits under the current budget.
