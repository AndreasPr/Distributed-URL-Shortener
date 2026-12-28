# Billing operations

Use a sandbox and an isolated test database. Never mix sandbox and live
customer mappings. The workspace has one customer and one subscription
slot. A mode change alone cannot migrate either. Keep live billing off
until the [owner decisions](billing-owner-decisions.md) and release checks
are complete. The commands below are for an authorized operator.

## Enable test mode in order

1. In Stripe select the intended sandbox. Create the four recurring prices
   matching the [catalog](billing.md#owner-editable-test-amounts). Configure
   the customer portal for payment updates, cancellation and switching
   between the permitted Pro and Team prices. Test portal configuration
   separately from live configuration.
2. In Render select the API service, then Environment. Set
   `BILLING_ENABLED=false`, `STRIPE_ALLOW_LIVE=false`, the sandbox
   `STRIPE_SECRET_KEY`, `STRIPE_API_VERSION` (default
   `2026-12-16.endive`), `STRIPE_PRICE_PRO_MONTHLY`,
   `STRIPE_PRICE_PRO_YEARLY`, `STRIPE_PRICE_TEAM_MONTHLY`,
   `STRIPE_PRICE_TEAM_YEARLY` and `BILLING_PAST_DUE_GRACE_DAYS=7`.
   Match any amount or limit overrides to the generated catalog.
   Set `PUBLIC_WEB_URL` to the exact frontend origin and include that
   origin in `CORS_ORIGINS`. Leave return overrides unset for the defaults
   in [Billing and Invoices](billing.md#billing-and-invoices). Deploy the
   migrated API. Keep public pricing off.
3. In Stripe Workbench → Webhooks, add an account snapshot destination at
   the HTTPS API origin plus `/webhooks/stripe`. Match the API version.
   Select `checkout.session.completed`, `customer.subscription.created`,
   `customer.subscription.updated`, `customer.subscription.deleted`,
   `invoice.paid` and `invoice.payment_failed`. Save that destination's
   signing secret as `STRIPE_WEBHOOK_SECRET` in Render. A local listener
   secret belongs only to that listener.
4. Enable `BILLING_ENABLED=true` on the API and redeploy. Billing routes
   are available to eligible direct clients now. Verify in a trusted
   operator environment with the same private settings. The first command
   checks settings only. The second reads four provider prices. Require
   test mode and four matches. Check a signed sandbox delivery and owner
   summary before proceeding.

   ```sh
   python -m app.cli billing verify --dry-run
   python -m app.cli billing verify
   ```

5. In Vercel → Project → Settings → Environment Variables, select only
   the intended test deployment. Check `NEXT_PUBLIC_API_URL`, then set
   `NEXT_PUBLIC_BILLING_ENABLED=true` and rebuild. Never put Stripe
   credentials in Vercel, a Blueprint, screenshots or shell arguments.
   The public flag affects pricing and prompts. It cannot secure the API.
6. As a verified owner use Billing & Invoices, check the test ribbon,
   complete sandbox checkout, verify a paid summary and limits, open an
   invoice, switch plans and test cancellation. Confirm admins have only
   summary access and members cannot act. Record outcomes without payloads.

## Rotate credentials

For a planned [API key roll](https://docs.stripe.com/keys), select the
correct account and mode, schedule the old key's expiration, save the
replacement in Render and redeploy. Verify prices, reads and hosted
sessions. Confirm old-key traffic stops before expiring it. Revoke a
compromised key immediately, review activity and replace it in every
authorized environment.

For a [destination secret roll](https://docs.stripe.com/webhooks#roll-endpoint-secrets),
choose **Roll secret** and delay expiration for a planned handoff.
During overlap Stripe signs with both secrets. Relaymark accepts one
configured secret at a time. Replace that value in Render, deploy, check
signed deliveries on the new instance and expire the old secret. Never
concatenate secrets. For exposure, expire immediately and replay missed
deliveries after repair.

## Read outcomes

Check Workbench → Webhooks → destination → Event deliveries for attempts,
HTTP response, next retry and **Resend**. Inspect the original event in
the Dashboard. Avoid pasting raw bodies, signatures or hosted links.
Locally inspect `billing_webhook_events_total` by `event_type` and
`outcome` at the protected metrics endpoint. This counter is local.
Use read-only aggregate queries against the intended database.

```sql
SELECT coalesce(outcome, 'pending') AS result, count(*), min(received_at)
FROM stripe_events GROUP BY 1 ORDER BY 1;

SELECT action, count(*), max(created_at)
FROM audit_log WHERE action LIKE 'billing.%' GROUP BY 1 ORDER BY 1;
```

A pending receipt has a null `processed_at`. Check its age against Stripe
attempts. Processed receipts older than 90 days are eligible for batched
cleanup. A 200 can mean changed, unchanged, duplicate, ignored, wrong mode,
unknown customer or rejected association or price. Inspect the recorded
outcome. A duplicate increments the counter without rewriting the original
receipt. Invalid signatures and disabled deliveries create no receipt.
Review billing.subscription_changed, billing.payment_failed,
billing.payment_recovered, billing.rejected_mismatch, billing.unknown_price
and billing.sync_requested. Restrict audit access because historical targets
can contain subscription identifiers. New state events target the workspace.

On a missing mapping, the receiver checks Stripe customer metadata before
applying the event. A provider failure leaves the receipt pending for retry.
For a completed `unknown_customer`, verify the account, mode, customer and
workspace in a trusted environment. Investigate conflicting mappings before
any repair. Resending a completed receipt cannot repair it. After a verified
mapping exists use owner Sync, then reconcile known subscriptions.

## Repair and incidents

Use the verified owner's session and matching workspace selection for
`POST /workspaces/{workspace_id}/billing/sync` with no body. Check the
returned effective plan. Reconcile starts from recorded subscriptions
only. It reads Stripe even in preview. In a private backend environment
preview one workspace, confirm mode and proposed change, then apply and
check the summary again. Replace the shell variable with an authorized
workspace UUID. Omit the workspace option for a separately reviewed
fleet operation, preview first. Apply commits per workspace and may stop
after partial progress.

```sh
python -m app.cli billing reconcile --workspace "$WORKSPACE_ID" --dry-run
python -m app.cli billing reconcile --workspace "$WORKSPACE_ID"
```

| Incident | Response |
| --- | --- |
| Webhook failing | Check URL, destination mode, signing secret, original body, API version and time. Investigate 400 signature or envelope, 413 over 256 KiB, 503 disabled or unavailable and 500 processing failure. Repair and resend pending or missing events. Completed receipts deduplicate even when the result was unknown_customer. |
| Render cold start | [Free services](https://render.com/docs/free) may take about a minute to wake. Check readiness and delivery history before resending. [Stripe retries](https://docs.stripe.com/webhooks#automatic-retries) sandbox deliveries three times over several hours and live deliveries with backoff for up to three days. Manual resend does not stop automatic retries. |
| Owner paid but Free | Verify selection, payment and price mapping. Sync first, then preview reconciliation if a row exists. A 409 missing customer requires investigation of the original mapping. Never offer another checkout or grant a comp to mask it. |
| Double charge or refund request | Check invoices, payments and all contracts for the customer. Escalate per approved policy. Authorized staff issue [refunds in Stripe Dashboard](https://docs.stripe.com/refunds) only. Check any duplicate subscription separately. Refunds alone do not change the local plan. A supported event refreshes subscription state, or use sync and verify. |
| Dispute | Assign an owner, review the [Dashboard deadline and evidence](https://docs.stripe.com/disputes/responding), preserve required records privately and record the outcome. Disputes are outside the six handled event types. |
| Stripe outage | Suspend new purchase promotion, check provider health, respect retry headers and avoid repeated purchases. Keep webhook recovery available. Repair pending receipts and reconcile after recovery. |
| Live key in test | With live permission false the enabled API rejects startup. Disabled billing ignores credentials. Remove and revoke the misplaced key, check activity, restore sandbox settings and verify mode. Never flip the permission to bypass startup. |
| Past due beyond grace | Compare UTC time to past_due_since plus configured days. Free applies at the deadline even if the stored plan remains paid. Ask the owner to update payment through Stripe. Sync and reconcile after settlement. Never reset the timestamp by hand. |

## Account deletion

Check all workspaces. Resolve outstanding invoices, finish or expire open
checkout sessions and run owner sync before deletion. Use the Stripe
portal through Billing & Invoices to cancel and confirm local state.
A missed first webhook or a checkout still in progress can evade this
local check. A scheduled cancellation does not settle outstanding balances.

| Condition | DELETE /me |
| --- | --- |
| Sole member and owner, active, trialing, past_due, unpaid or incomplete without scheduled end | 409 billing_subscription_active even during rollback |
| Scheduled end, paused, canceled, incomplete_expired or no row | Billing allows deletion |
| Last owner with other members | Transfer ownership first |
| Non-owner or another owner remains | Existing deletion rules apply |

The dialog may show a generic failure. Inspect the response code privately.
If billing is disabled, coordinate with the operator for provider-side
cancellation and controlled synchronization before retrying. Never remove
rows manually. See the [review](billing-review.md).

## Pause new subscriptions

Prefer `BILLING_CHECKOUT_PAUSED=true` in Render with `BILLING_ENABLED=true`.
Redeploy the API. Confirm the enabled summary reports `checkout_paused`
and Upgrade is disabled. Authorized checkout returns 503
`billing_checkout_paused` without Retry-After. Portal, invoices, webhook,
sync and paid access continue. Previously issued sessions can complete.
This does not stop renewals. Clear the pause and redeploy to resume sales.

## Rollback

Before full rollback, cancel affected subscriptions or arrange necessary
refunds first. Verify future collection separately. A refund alone does
not cancel renewal.

Set `BILLING_ENABLED=false` in Render and redeploy. Set
`NEXT_PUBLIC_BILLING_ENABLED=false` in Vercel and rebuild promptly.
Existing paid and comp workspaces resolve to Free. Stored plans, billing
rows and existing resources remain. Free limits apply to additions.
Authorized summaries still expose the stored and effective plans and
disabled flag. Eligible checkout, portal, invoices, sync and webhook
requests receive 503. The deletion guard remains active. Stripe can
continue collecting. Arrange direct support and monitor delivery failures.
Restore the same account, mode and price mapping, verify, recover missed
events and reconcile before restoring public pricing. Re-enabling can
restore stale local access before repair.

## Go-live checklist

- [ ] Sandbox end-to-end purchase, portal, cancellation and recovery verified.
- [ ] Owner decisions complete, legal pages reviewed by the owner, open review risks resolved or accepted.
- [ ] Live products, prices and portal configured. Sandbox data isolated.
- [ ] Live secrets in Render only. Explicit owner authorization for `STRIPE_ALLOW_LIVE`.
- [ ] Live webhook destination configured, signatures checked, monitoring and incident coverage assigned.
- [ ] Run `python -m app.cli billing verify` in the authorized live environment and confirm four matches before publishing.
- [ ] Owner authorizes the first real payment and a small Dashboard refund. Verify settlement, subscription state and any required cancellation separately.

## Live readiness and first-week checks

Run these commands from the repository root with the intended deployment's
environment already loaded. Never paste credentials into a command line.
Use an isolated sandbox for rehearsal. The commands print no provider IDs.
Health includes internal workspace IDs, so keep the report private.

Before opening live checkout, keep checkout paused and run both checks.

```sh
python -m app.cli billing preflight
python -m app.cli billing preflight --online
```

Offline preflight checks the billing switches, key mode and permission
flag, signing-secret format, distinct prices, return origins, CORS and
registration of POST /webhooks/stripe. Live mode requires an HTTPS
PUBLIC_WEB_URL and matching HTTPS returns. Relative return paths resolve
against that origin. Expect one startup log line, either
`billing live mode active` or `billing test mode active`, when enabled.

A FAIL exits nonzero. Keep checkout closed and correct the configuration.
A WARN alone exits zero. A pause is intentional during staging. Replace a
full live key with a restricted one. A test key with live permission enabled
fails preflight. Startup may reject invalid configuration before the router
can be checked. Re-run after correcting it.

Online preflight runs only after offline success. It reads the four prices
and checks mode, currency, unit amount and recurring interval/count against
the display catalog. It cannot establish webhook delivery, validity of the
signing secret, or permission to create sessions. Complete the release
checklist and sandbox checkout and portal flows separately.

After the first payments and daily during the first week, run

```sh
python -m app.cli billing health
python -m app.cli billing health --hours 24
```

These equivalent commands issue only SELECT queries. Use a read-only database
account with visibility across workspaces. A positive number of hours changes
the event outcome window only. Newest receipt time, subscription counts,
past-due grace deadlines, paid workspaces without a subscription row (operator
comps), and pending receipts older than ten minutes cover the whole database.
Times are UTC. The report includes the count and oldest age in seconds for
stale receipts. A receipt exactly ten minutes old is still within tolerance.

Exit 1 indicates stale receipts or a past-due workspace at or beyond its
grace deadline. A missing grace start is treated as outside grace. A FAIL
line indicates that the report itself could not run. Check webhook delivery
and retries, compare the provider state with the local summary and investigate
unexpected comps before authorizing reconciliation. Exit 0 can also mean no
events have arrived. Confirm the newest time and expected outcomes after a
payment. Neither diagnostic repairs state.

## Restricted live key

Use a dedicated restricted key. Match these permissions to the calls in
`app/services/billing/stripe_client.py`. Leave unrelated permissions off.
The resource names and permission identifiers below follow Stripe's
[permission names](https://docs.stripe.com/stripe-apps/reference/permissions)
and [endpoint permissions](https://docs.stripe.com/keys/permissions-reference),
checked on 2026-12-27. See also [restricted key setup](https://docs.stripe.com/keys/restricted-api-keys).

| Resource and access | Required endpoint permissions | Wrapper calls |
| --- | --- | --- |
| Customers — Write including read | `customer_write`, `customer_read` | POST /v1/customers and GET /v1/customers/{id} for recovery |
| Checkout Sessions — Write | `checkout_session_write` | POST /v1/checkout/sessions |
| Customer Portal — Write | `customer_portal_write` | POST /v1/billing_portal/sessions |
| Subscriptions — Read | `subscription_read` | GET /v1/subscriptions and GET /v1/subscriptions/{id} |
| Invoices — Read | `invoice_read` | GET /v1/invoices |
| Prices — Read | `plan_read` | GET /v1/prices/{id} |

The webhook signing secret is separate. Test the equivalent sandbox permissions
before issuing a live key. The permission mapping is a documentation check.
No live key or Dashboard account was tested.
