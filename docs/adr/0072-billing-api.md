# 0072 — Human workspace billing sessions

**Status** Accepted

## Context

The billing foundation resolves workspace plans locally. Owners need hosted
payment and management sessions without sharing card details with Relaymark.
A browser return alone cannot establish payment.

## Decision

Use the selected workspace and a human bearer session. Under
`/workspaces/{workspace_id}/billing` each operation charges independent
per-user and per-workspace token buckets. The table gives capacity and
hourly refill for each bucket. All responses use `Cache-Control: no-store`.

| Operation | Allowed role | Email verification | Tokens per hour | Success |
| --- | --- | --- | ---: | --- |
| POST checkout | Owner | Required | 10 | 200 hosted session URL |
| POST portal | Owner | Required | 10 | 200 hosted session URL |
| GET summary | Owner or admin | No additional check | 120 | 200 local plan summary |
| GET invoices | Owner | Required | 60 | 200 invoice page |

| HTTP | Condition |
| --- | --- |
| 400 | Conflicting credentials |
| 401 | Missing or invalid credentials |
| 403 | API key, insufficient role or missing required verification |
| 404 | Workspace missing or different from the selected workspace |
| 409 | `billing_already_subscribed` for active, trialing or past_due checkout, or `billing_no_customer` for portal |
| 422 | `billing_invalid_request` for invalid inputs |
| 429 | Either bucket exhausted, with the existing rate headers and Retry-After |
| 502 | `billing_request_failed` for provider rejection or malformed provider data |
| 503 | `billing_not_enabled` for disabled billing except summary |
| 503 | `billing_misconfigured` for credential or configuration failures, logged without provider details |
| 503 | `billing_unavailable` for transient failures, with Retry-After |

Lock the workspace for checkout. Resolve the price from the server catalog.
Use a stable workspace key for customer creation and hash the workspace,
configured price and floor of Unix seconds divided by 600 for checkout.
Retries inside the same window reuse the key. A window boundary can produce
a new session. Each successful request commits its audit row, even on replay.
Portal sessions use a fresh key. The server supplies every return URL.

Stripe becomes a subprocessor. Customer creation sends the verified owner's
email as the invoice address and workspace name and ID as metadata. Legal
page updates are scheduled for 12.5. Only the approved invoice fields and
temporary session links reach the authorized browser. Audit details contain
only plan and interval for checkout and an empty object for portal.

## Consequences

A slow provider can hold the workspace lock. A failed transaction can leave
remote work pending, so retry identities matter. No route grants paid access.
Keep billing disabled pending webhook reconciliation and rollout checks.

Four of ten slots from ADR 0070 are consumed. Remove the provisional
unscoped paths, including invoice detail, subscription management and
payment method. Reserve `/webhooks/stripe` for 12.3 and leave five slots
unnamed. With 52 registered templates, six remaining slots and other,
59 × 12 + 32 = 740 series. Unreserved capacity under this allowance is zero.
See the [API examples](../billing.md#workspace-api).
