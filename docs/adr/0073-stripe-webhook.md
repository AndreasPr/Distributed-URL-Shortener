# 0073 — Signed Stripe deliveries and subscription repair

**Status** Accepted

## Context

Checkout can return before payment settles. Deliveries may be repeated or
arrive out of order. Owners must never receive a paid tier from a redirect,
a metadata field or an invoice amount. ADR 0072 also held a workspace lock
across two potentially slow provider calls.

## Decision

Checkout snapshots the verified owner, workspace and customer under the
existing lock and commits before customer or session creation. Both retry
keys retain their previous scope. A second short transaction reacquires the
workspace lock, checks the mapping and commits the audit. A savepoint
handles competing inserts. Reuse the winning mapping only if it agrees with
the hosted session. Otherwise return a retryable failure. A failed local
commit may leave remote work, and subscription state can change between
the two transactions. Stripe idempotency alone cannot prevent two purchases
in different windows.

### Delivery contract

POST /webhooks/stripe accepts signed snapshot events. Verify the exact UTF-8
body with the SDK's Stripe-Signature verifier and a 300-second tolerance.
An acknowledgment contains only `{"received":true}`.

| Event | Operation | Usual outcome |
| --- | --- | --- |
| checkout.session.completed | Match client_reference_id against the existing customer mapping and retrieve the subscription | changed, unchanged or rejected_mismatch |
| customer.subscription.created | Retrieve current terms | changed or unchanged |
| customer.subscription.updated | Retrieve current terms, even before created arrives | changed or unchanged |
| customer.subscription.deleted | Force canceled after retrieval. On provider 404 resource_missing use matching previously verified terms | changed, unchanged or ignored if no matching contract |
| invoice.payment_failed | Retrieve current subscription. Audit billing.payment_failed on transition into past_due | changed or unchanged |
| invoice.paid | Retrieve current subscription. Audit billing.payment_recovered on past_due to active | changed or unchanged |
| Other | Skip without a provider read | ignored |

Invoice references may come from parent.subscription_details or the older
subscription field. Skip unsubscribed invoices. Use the existing state
function for plan, interval, grace anchor and unknown-price audits.
Never create a customer mapping from an arbitrary webhook. A delivery
racing the first checkout commit can see unknown_customer. Replay it after
checking the association. Reconcile alone cannot discover a missing first
subscription row.

### Transaction and ordering rules

Commit an insert-on-conflict-do-nothing claim first. Lock its receipt and
skip completed rows. A crash leaves a pending receipt available for retry.
Lock the customer before the remote read so distinct events for that
customer cannot apply stale reads concurrently. Check the returned customer
and subscription ID. Ignore cancellation of a superseded subscription,
replacement of a still-active contract by a different ID and resurrection
of the same canceled ID. Investigate multiple active subscriptions manually.
The state function acquires the workspace lock after retrieval. Commit the
receipt completion, outcome, state and audit together. The customer and
receipt locks cover the provider read, so slow reads can cause lock timeouts
and retries. Checkout never holds a transaction during its provider calls.

### Middleware and capacity

- Only the exact POST gets a 256 KiB byte limit. Keep chunk counting and
  the existing body read timeout. Oversized requests fail before dispatch.
- Skip browser CORS handling for that POST and its OPTIONS preflight.
  Existing origins, headers and other routes are unchanged.
- No user, key, cookie, workspace header or trust dependency. The signature
  authenticates the sender. No change to IP handling or rate limits because
  the existing buckets match other endpoints. Keep startup readiness,
  read-only protection, request correlation, tracing and HTTP metrics.
  Browser CSP does not apply to this API.
- Consume slot five of ten. 53 routes + five unnamed slots + other = 59
  values. 59 × 12 + 32 = 740 hosted series. Only the local registry adds
  billing_webhook_events_total, with seven categories and twelve fixed
  outcomes. Body middleware refusals do not reach this counter.

### Failures and retries

| HTTP | Meaning and action |
| --- | --- |
| 200 | Acknowledged, including duplicate, ignored, unknown_customer, mode_mismatch (warning), rejected_mismatch (audit) and rejected_unknown_price (audit). Investigate rejected mappings or prices before replaying or reconciling. |
| 400 | Missing, invalid or expired signature or malformed envelope. Check endpoint secret and clock. |
| 413 | Body exceeds cap. Investigate payload size. |
| 503 | Disabled (billing_not_enabled), startup, read-only or provider unavailability. Retry after recovery. |
| 500 | Unexpected processing failure. Roll back, emit a fixed error without exception details and retry. |

## Consequences

Render free-tier cold starts may delay settlement. Stripe retries failed
deliveries within a finite window. Reconcile known subscriptions after
missed notifications or extended downtime. Dry runs use a separate session
that never flushes changes. Real runs commit per tenant, so reruns can
resume after partial progress. No operator reconciliation runs in CI.

The existing purge removes up to 100 completed receipts per run older than
90 days by receipt time. Keep pending rows for recovery. Deduplication ends
after purge. Store only receipt metadata and outcomes, never the signed
body. See [operator instructions](../billing.md#webhook).
