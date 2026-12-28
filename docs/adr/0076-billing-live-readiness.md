# 0076 — Read-only billing diagnostics and live return guards

Status: Accepted

## Context

Startup validates billing inputs but cannot confirm the configured Stripe
prices or distinguish healthy webhook processing from a growing backlog.
Operators need evidence before opening checkout and after the first payments.

## Decision

Keep diagnostics in the trusted CLI. Preflight checks configuration and the
mounted POST webhook without starting the API. Only explicit online mode
invokes the existing price verifier. Reject insecure live returns at startup,
retain strict pause parsing and log the enabled mode once per API startup.
A paused checkout or a full live key warrants a warning. A mode/permission
mismatch fails preflight.

Health reads local aggregates and workspace IDs only. Apply the time window
to receipt outcomes, never to unresolved work. Fail for receipts pending
longer than ten minutes or past-due workspaces without remaining grace.
Treat paid workspaces without a subscription as informational operator comps.

## Consequences

No new route, database object, worker or provider write is needed. Diagnostics
do not establish webhook delivery or exercise checkout. A clean report can
also mean the webhook never arrived. Operators must check receipt freshness
and follow the [billing runbook](../billing-runbook.md) before taking action.
