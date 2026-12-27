# 0075 — Pause checkout independently of paid access

Status: Accepted

## Context

Full rollback removes paid access while Stripe can continue collecting.
A redirect can be forged, and a delivery can arrive before the customer
mapping commits. Billing also needs a useful deletion error without
exposing provider identifiers in new workspace audit entries.

## Decision

Keep billing enabled and set `BILLING_CHECKOUT_PAUSED=true` to refuse new
checkout sessions. Default to false. Enabled summaries include the boolean
`checkout_paused`. Preserve disabled responses, owner permissions, rate
limits, paid access, portal, invoices, sync and webhooks.

Read missing customer metadata directly from Stripe. Accept only a valid
existing non-system workspace with a compatible mapping. Fetch subscription
terms outside the webhook transaction. Recheck the pending receipt, lock
the association and workspace, insert missing mappings with conflict
handling and compare the subscription update time before applying terms.
Commit the receipt and effects together. A concurrent update leaves the
event pending for retry. Within a process a bounded set of locks coalesces
duplicate deliveries. Across processes redundant reads can occur.

Use workspace IDs for new state audit targets. Preserve historical rows.
Keep the deletion dialog open on the specific subscription conflict and
link to billing. Treat a return parameter as a request to check payment.
Only an active paid server summary warrants an activation message.

## Consequences

No provider call during webhook database locks, new table or new endpoint.
A pause cannot revoke issued sessions or stop renewals. Missing or conflicting
metadata still requires investigation. A completed receipt remains final.
Operator reconcile retains its existing separate locking protocol.
