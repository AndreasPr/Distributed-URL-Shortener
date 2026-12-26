# 0074 — Owner-initiated subscription recovery

**Status** Accepted

## Context

A customer mapping can exist before the first checkout webhook arrives.
If that delivery never succeeds, the owner can remain on Free. The
operator reconcile command starts from known subscription rows, so it
cannot discover this first subscription. A browser redirect proves
nothing about payment.

## Decision

Expose POST `/workspaces/{workspace_id}/billing/sync` with no body.
Reuse checkout's verified human owner checks and billing switch. Charge
independent ten-per-hour user and workspace buckets for this operation.
Return the same no-store BillingSummary as GET summary.

Read the customer mapping and local subscription update timestamp. End
the transaction before listing Stripe subscriptions with status all.
Follow SDK pagination in pages of 100 so an older active contract can
outrank a page of canceled contracts. Among active, trialing and past_due
contracts choose the highest created timestamp. If none qualify use the
newest contract of any status. Equal timestamps retain provider order.
An empty list preserves local state.

Reacquire the workspace lock and check the mapping before applying the
snapshot. A changed mapping requires a retry. If another refresh committed
during the remote read, prefer its local state. Otherwise use the existing
subscription transition and commit its audit with billing.sync_requested
only on change. The latter records the requesting owner and workspace,
with no additional details. An unchanged replay writes nothing. A rejected
price retains the existing billing.unknown_price audit and grants no access.

## Consequences

Webhooks remain the normal update path. Sync can discover a missing first
subscription. Operator reconcile repairs known subscriptions in bulk.
None can discover a missing customer mapping through this operation.
Full pagination costs provider calls and time proportional to history.
A first past_due observation does not grant a paid plan. The existing
grace rule still decides effective access.

Sync consumes billing slot six of ten. With 54 registered templates, four
unnamed reservations and other, 59 × 12 + 32 = 740 cloud series.
