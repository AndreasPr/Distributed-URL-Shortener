# 0071 — Workspace billing foundation

**Status** Accepted

## Context

ADR 0060 kept paid plans planned. The service needs a way to test paid
limits before accepting checkout requests or receiving asynchronous events.
A redirect back from checkout cannot establish payment.

## Decision

Keep billing off by default. When off, ignore billing credentials and overrides,
resolve stored paid tiers to Free and skip subscription reads. When enabled,
activate Pro and Team only. Developer stays planned. The catalog in
`app/services/entitlements.py` owns limits and USD display prices. The global
bulk and password switches remain ceilings. The cross-workspace daily user
count is compared with the destination workspace's allowance.

Use Stripe Python 17.2.0 and pin the default API to `2026-12-16.endive`.
Use a per-client key, a 10-second request timeout, at most two SDK network
retries and caller-supplied idempotency keys on every create. Both standard
and restricted key prefixes select the mode. Live credentials require an
explicit second opt-in. This rollout uses test mode only. Read secrets from
the backend environment. Never persist or log credentials, request bodies,
response bodies or raw provider errors. Reject SDK console logging and
suppress its Python logger during use.

Migration 0017 adds a customer mapping and a subscription snapshot, each
keyed by workspace with cascade deletion and a unique Stripe identifier.
Keep terminal subscription rows so cancellation cannot turn into an operator
comp. Event receipts use the provider event ID as primary key and index
received time for future retention. Enable RLS and revoke public client
access on all three tables. Store no email, card data or provider payloads.

### State and access

The caller verifies customer ownership and supplies a current single-item
snapshot. The service locks the workspace, resolves the configured price,
and flushes subscription, workspace and audit changes together. The caller
commits or rolls back. Identical accepted state produces no additional audit.
Keep the provider tier on the subscription for history even when the stored
workspace plan is cleared.

| Input | Workspace plan and access |
| --- | --- |
| No row | A paid assignment is an operator comp. CLI assignment writes workspace.plan_changed and rejects paid comps when any subscription row exists. |
| active or trialing | Store the mapped tier. Clear any delinquency anchor. |
| past_due | Keep the previous plan and first observed UTC timestamp. Allow a matching paid plan only before the anchor plus the configured grace period. |
| canceled, unpaid or incomplete_expired | Set Free immediately and retain the receipt of subscription history. |
| incomplete or paused | Use Free until activation. |
| Scheduled cancellation | Store the flag. The actual status controls access. |
| Unknown price | Reject the update. Commit billing.unknown_price without changing access. |
| Unknown status or invalid snapshot | Reject the input without applying state. |

Grace defaults to seven days. At exactly seven elapsed days access is Free,
even without another event. A repeat past-due notification cannot extend it.
A changed snapshot records billing.subscription_changed with old and new
tier, interval and status. Event deduplication and stale delivery ordering
belong to the future webhook consumer.

## Consequences

Downgrades preserve existing links, members, keys and profiles. New additions
face the lower limits. Migration 0014 enforces one bio page per workspace on
every tier. Multiple pages require a future schema and API change. The
512 KiB body ceiling can bind before a paid bulk row allowance.

The foundation consumed no routes. [ADR 0072](0072-billing-api.md) adds
checkout, portal and billing reads (12.2). Next are authenticated and idempotent
webhook processing (12.3), then customer-facing billing and rollout
verification (12.4–12.5, proposed scope). Disable billing before downgrading
0017. Downgrade drops billing history. Reconcile any stored paid assignments
before re-enabling, since a missing subscription row denotes a comp.

## Audit target amendment

[ADR 0075](0075-billing-hardening.md) changes the target of new subscription
transitions and unknown-price rejections to the workspace ID. Plan, interval
and status transitions are unchanged. Historical rows may still include
subscription identifiers.
