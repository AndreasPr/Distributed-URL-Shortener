# Billing review

Scope covers master at `97d2cf2` and the deletion guard below. Evidence
uses repository paths and line numbers after the change. The rating describes
the finding before mitigation. Informational rows record controls. No live
billing CLI, Stripe account or production database was used.

| Finding | Severity | Evidence | Decision |
| --- | --- | --- | --- |
| A sole owner could delete the account while collections continued. | High | app/api/workspaces.py:562–658, app/services/data_rights.py:275–282 | Fixed for recorded chargeable rows under the workspace lock. See decision table. |
| Local state can miss a first purchase or a second concurrent checkout. | High | app/services/billing/console.py:133–205,309–332,354–397, app/models/billing.py:64–70 | Open. Verify Stripe before erasure. Sync discovers the first subscription. A still-open checkout may complete after deletion. A single local row cannot represent concurrent contracts. |
| Direct workspace deletion would drop local customer and subscription mappings without canceling Stripe. | High | app/models/billing.py:30–35,64–70,93–100, app/services/data_rights.py:275–282 | No workspace deletion endpoint. Purge renames personal workspaces. Prohibit direct removal operationally pending a provider-aware deletion workflow. Event receipts have no workspace FK. |
| Subscription IDs appear in two audit targets and can reach workspace audit readers. | Medium | app/services/billing/state.py:119–120,154–155, app/api/trust.py:484–518 | Open. Remove or redact these targets and review historical records in a separately approved change. They are identifiers, not credentials. |
| The account dialog discards the structured 409 message. | Medium | frontend/lib/api.ts:325–329,473–477, frontend/app/account/page.tsx:152–155 | Open by scope. Dialog closes and displays “The request could not be completed.” Add a specific code mapping later. |
| Disabling billing cuts local access but leaves remote collection running. The switches can disagree. | High | app/services/entitlements.py:91–92,129–130,200–221, app/services/billing/console.py:67–71, frontend/components/marketing/Plans.tsx:20–24 | Operational mitigation only. Coordinate both flags. Authorized summary still discloses disabled state and stored tier. Never treat rollback as cancellation. |
| A processed unknown-customer delivery cannot be repaired by resending the same event. | Medium | app/services/billing/webhook.py:150–168,205–218,269–281 | Use sync once mapping exists. Reconcile requires a local subscription. Investigate absent mappings manually. |
| Cold starts and synchronous provider reads risk timeout and redelivery. | Medium | app/api/stripe_webhook.py:134–147, app/services/billing/webhook.py:150–168, app/services/billing/stripe_client.py:134–139 | Monitor pending receipts. A customer lock spans provider retrieval. See retry guidance in the runbook. |
| Workspace roles and selected tenant align with ADRs 0072 and 0074. | Informational | app/api/billing.py:132–198,237–255, tests/test_billing_api.py:121–174,393–424 | Keep all five routes human only. See matrix. |
| Public signed delivery matches ADR 0073. | Informational | app/api/stripe_webhook.py:49–65,95–148, app/middleware/hardening.py:85–101 | Exact body, SDK signature tolerance 300 seconds, actual byte cap 256 KiB, read timeout 10 seconds. Disabled 503, invalid 400, oversized 413, retryable 503 or 500. |
| Concurrent claims and stale events have distinct controls. | Informational | app/services/billing/webhook.py:80–118,142–168,193–218, tests/integration/test_stripe_webhook.py:25–112 | Commit unique claim, lock receipt, skip completed, retry pending. Serialize by customer, retrieve current state and ignore superseded cancellations. Wrong mode, unknown type and mismatched association are acknowledged without granting access. |
| Customer records outlive personal export and purge. | Informational | app/services/data_rights.py:44–132,245–308, app/models/billing.py:20–100 | User export excludes all three tables. Purge retains workspace records. Only processed receipts older than 90 days qualify, up to 100 per pass. No automatic Stripe erasure. |
| Last-owner membership mutations already fail. | Informational | app/api/workspaces.py:406–428,526–552, tests/test_tenancy.py:257 | Both removal paths and demotion preserve an owner. With another owner, billing continues. Check the billing contact separately because the original verified email was sent when creating the customer. |
| Checkout and sync have independent limits and retry boundaries. | Informational | app/api/billing.py:118–129,187–198, app/services/billing/console.py:149–176,354–397 | Keep both user and workspace hourly buckets. Checkout deduplication is price and time-window scoped. Sync skips conflicting updates and audits changes only. |
| Hosted navigation needs no Stripe script or CORS exception. | Informational | frontend/proxy.ts:14–19, app/main.py:105–110, frontend/components/BillingPage.tsx:41–55, app/core/config.py:247–260, app/services/billing/console.py:101–106,173–175,234–235,298–302 | Return paths stay on the web origin. Browser requires HTTPS and Stripe domain boundaries, without embedded credentials. Server restricts session hosts. Future Stripe.js integration needs scoped script, frame, connection and possibly image directives per [Stripe CSP guidance](https://docs.stripe.com/security/guide), nonce and privacy review. |
| Grace is exclusive and comp depends on no subscription history row. | Informational | app/services/entitlements.py:185–221, app/services/billing/state.py:41–53, tests/test_billing.py:131–209 | Active or trialing matching plans qualify. Past due retains prior access only before the deadline. Terminal rows prevent accidental comp. Never delete billing history to repair access. |
| Redaction is bounded by the audit exception above. | Informational | app/services/billing/stripe_client.py:85–118, app/api/billing.py:59–96, app/api/stripe_webhook.py:68–94,137–147, app/observability/metrics.py:250–286, app/schemas/billing.py:29–90 | Fixed errors, SDK diagnostics suppressed, no provider examples in billing OpenAPI. Only fixed event type and outcome labels. Checkout, portal and invoice URLs belong in authorized responses only. Keep SDK debug off and restrict access logs. |
| A checkout return parameter is user-controlled. | Low | frontend/components/BillingPage.tsx:133–181, frontend/e2e/billing.spec.ts:249–279 | The initial payment message can be triggered by a URL. Only a verified server summary grants access. Consider neutral pending text later. |

## Access and deletion

All five workspace operations require matching selection. Missing authentication
returns 401, conflicting credentials 400, foreign selection 404 and a same-scope
API key or denied role 403. A depleted bucket returns 429. No workspace
credential substitutes for the separate webhook signature.

| Operation | Human role | Verified email required | Capacity per hour per user and workspace |
| --- | --- | --- | ---: |
| GET summary | owner or admin | No additional check | 120 |
| GET invoices | owner | Yes | 60 |
| POST checkout | owner | Yes | 10 |
| POST portal | owner | Yes | 10 |
| POST sync | owner | Yes | 10 |

The only account deletion entry point is DELETE /me. It removes memberships
and marks the user for later purge. The workspace itself survives. The new
check runs after the shared-workspace rule and before any mutation, in the
existing user then sorted workspace lock order. Blocking avoids network I/O
inside locks and avoids silently canceling shared service.

| Situation | Outcome |
| --- | --- |
| Last owner with other members | Existing 409 requiring ownership transfer |
| Sole member and owner, active, trialing, past_due, unpaid or incomplete, cancellation flag false | 409 billing_subscription_active, even with billing disabled |
| Scheduled end, canceled, incomplete_expired, paused or absent subscription | Existing deletion flow allowed, subject to other workspaces |
| Another owner remains or caller is a non-owner | Existing flow unchanged |

Before deletion, finish or expire pending checkouts, run owner sync and
confirm cancellation in the Stripe portal. A scheduled end permits deletion
by decision. It does not prove all outstanding invoices are settled. The
guard cannot see unrecorded purchases. No migration or provider call added.

## Evidence and gaps

A case-sensitive fixed-string git grep on tracked text at the base revision
found 28 lines containing `sk_`, 121 containing `rk_`, six containing
`whsec_` and 31 containing `price_`. At token boundaries the first two had
zero matches. The latter two had six and 26 matches respectively in docs,
validation, implementation names and tests. No apparent real credentials or
price literals found. This excludes ignored files, historical commits and
external logs. No credential values reproduced.

Tests cover access and rate limits (tests/test_billing_api.py:121–174),
missed checkout and sync conflicts (:467–529), signature, replay, ordering,
retention and rollback on failure (tests/test_stripe_webhook.py:113–333),
and mocked hosted navigation, invoice paging, role visibility and timeout
(frontend/e2e/billing.spec.ts:99–389). New lifecycle cases in
tests/test_trust_controls.py and rollback in tests/test_billing.py cover
the previously missing three-table and paid-to-disabled cases. Remaining
gaps include simultaneous checkout completion and deletion, multiple
contracts, historical audit redaction, live account configuration, delayed
signing-secret rotation, disputes, real delivery timing and real mobile
hosted checkout. See the [runbook](billing-runbook.md).
