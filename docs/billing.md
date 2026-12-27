# Stripe test-mode owner checklist

Leave billing disabled until the backend environment is complete. The
workspace API and webhook receiver support test-mode verification. The
console now uses Stripe-hosted checkout and the customer portal.
Leave live billing disabled.

1. Create or sign into the Stripe Dashboard. Select a sandbox or test mode
   and confirm the test environment indicator before creating any objects.
2. Open **Product catalog → Add product**. Create Pro with a recurring,
   flat-rate USD monthly price. Save, open Pro, and add a second recurring
   price billed every year. Repeat for Team. Use one unit per interval.
   See [Stripe's product and price guide](https://docs.stripe.com/products-prices/manage-prices).
3. Open each price and copy its price ID to the corresponding backend
   environment variable below. Product IDs cannot substitute for prices.
4. Under **Settings → Billing → Customer portal**, configure and save the
   test portal. Review allowed customer actions before offering access.
   See [portal configuration](https://docs.stripe.com/customer-management/activate-no-code-customer-portal).
5. In **Developers → API keys**, use a test credential for this environment.
   Keep it in a private secret manager. A restricted credential needs
   price read permission for verification. A signing secret belongs to a
   specific event destination under **Workbench → Webhooks**. Follow the
   [webhook instructions](#webhook) to get a real test signing secret
   before enabling billing.
6. In **Render → API service → Environment**, add the backend variables
   using [Render's environment editor](https://render.com/docs/configure-environment-variables).
   Set the credential and signing secret privately, add the four price
   references, and leave live authorization off. Check PUBLIC_WEB_URL.
   Save and deploy only when ready. Never put credentials in a Blueprint,
   source control, frontend configuration, command arguments or support logs.
7. In a trusted backend shell with the same environment, first run
   `python -m app.cli billing verify --dry-run`. Expect test mode and a
   configuration-only result. Stop if the mode is live. Then run
   `python -m app.cli billing verify` manually. This reads four prices.
   Require four matches and exit status zero. Never run the network check
   in CI. A mismatch requires correcting the catalog or price selection.

## Owner-editable test amounts

These are test defaults in USD cents. Each amount must match its corresponding
Stripe recurring price. A yearly amount covers the whole year.

| Price reference | Amount variable | Default cents |
| --- | --- | ---: |
| STRIPE_PRICE_PRO_MONTHLY | PRO_MONTHLY_CENTS | 900 |
| STRIPE_PRICE_PRO_YEARLY | PRO_YEARLY_CENTS | 9000 |
| STRIPE_PRICE_TEAM_MONTHLY | TEAM_MONTHLY_CENTS | 2900 |
| STRIPE_PRICE_TEAM_YEARLY | TEAM_YEARLY_CENTS | 29000 |

## Owner-editable test limits

Prefix each suffix with `PRO_` or `TEAM_`. Global kill switches still apply.

| Suffix | Pro | Team |
| --- | ---: | ---: |
| DAILY_LINKS | 200 | 1000 |
| WORKSPACE_LINKS | 5000 | 50000 |
| WORKSPACE_MEMBERS | 10 | 50 |
| WORKSPACE_API_KEYS | 10 | 50 |
| BULK_ROWS | 1000 | 5000 |
| BULK_ENABLED | true | true |
| PASSWORD_ENABLED | true | true |
| BIO_LINKS | 25 | 50 |

All plans enforce **one bio page per workspace** under migration 0014.
Multiple pages are a separate future feature. The 512 KiB batch request
limit remains in force. Existing resources survive a downgrade.

Use plan set only for operator comps on workspaces without subscription
history. Never delete a subscription row to grant a comp. To turn off paid
access, disable BILLING_ENABLED and restart. This leaves stored state intact
and does not cancel subscriptions at Stripe. See [ADR 0071](adr/0071-billing-foundation.md).

## Billing and Invoices

Open `/app/settings/billing` in the selected workspace. The server summary
controls availability. Owners can choose a plan and billing interval.
Only owners fetch invoices. Admins see a read-only summary. Members and
viewers get a notice without a billing request. The sample at
`/demo/app/settings/billing` runs in memory.

The defaults for `BILLING_SUCCESS_URL` and `BILLING_CANCEL_URL` are
`/app/settings/billing?checkout=success` and
`/app/settings/billing?checkout=cancel` under `PUBLIC_WEB_URL`.
Explicit environment values take precedence when billing is enabled.
Check any overrides before testing. The portal shares the cancel return URL.
The browser removes the checkout parameter. On success it requests one
owner sync and checks the summary every two seconds for up to 30 seconds
while pending. Only the backend can confirm paid access. Refresh if
processing continues. Returning to the page cannot cancel a subscription.

Build with `NEXT_PUBLIC_BILLING_ENABLED=true` only when the server is
configured and the public catalog matches the deployment. It enables
pricing and upgrade prompts. Leave it unset to retain the unannounced
pricing copy. Run `python -m scripts.generate_plan_catalog` from the
repository root with the intended public settings, review the generated
`frontend/lib/plan-catalog.json` and rebuild. Check the USD amounts and
limits against the workspace summary. The public catalog contains no
Stripe price identifiers. Keep the frontend flag consistent for the
production build and its browser tests.

### Design reference adaptations

The reference is `docs/design-reference/src/pages/app/settings/BillingPage.tsx`.
The console retains the subscription and payment grid, inset plan panel,
two meter slots, tier cards, and invoice table in that order.

| Difference | Reason |
| --- | --- |
| Use the Settings navigation and workspace role boundaries | 4. Existing console identity and permissions apply. |
| Replace simulated states, plan changes and downloads with API results and hosted links | 4. The API owns state and invoice pagination. |
| Substitute workspace links and members for monthly activity | 2. The usage endpoint supplies stock limits. |
| Omit card details, billing contact and tax information | 2. The summary supplies none of these fields. |
| Omit recommended plans, invented benefits and timing claims | 1. The catalog only describes actual offers and limits. |
| Show test mode, grace, scheduled end, interval selection and checkout return notices | 4. These follow the billing contract. |
| Replace the simulated portal and proration dialog with hosted navigation | 4. Stripe manages payment changes. |
| Validate Stripe destinations and isolate new tabs | 3. An unexpected URL must not control navigation. |
| Wrap narrow controls, use theme contrast tokens and announce status | 3. Phone and assistive technology access. |
| Use fixed sample content only in demo | 4. Demo must stay isolated from billing. |

### Local billing comparison

The gallery used the Billing pair from `scripts/fidelity/measure.mjs` in
a scratch copy with the job list filtered to Billing and local responses
for a Pro owner in test mode, usage and empty invoices. The reference
shows a sample Team workspace. The scoring code and tolerances are
unchanged. Screenshots and raw measurements are in the ignored
`fidelity-gallery/billing-console/` directory.

| View | Viewport difference | Pixel difference | Box probes within / paired |
| --- | ---: | ---: | ---: |
| 1440 light | 21.92% | 46.96% | 3 / 29 |
| 1440 dark | 24.12% | 48.02% | 7 / 29 |
| 390 light | 32.49% | 51.82% | 0 / 16 |
| 390 dark | 32.72% | 52.20% | 0 / 16 |

The text probe paired 28 elements. Of these, 24 differed in text or had
empty text and all four comparable elements passed. Another 26 elements
were unpaired. These results do not establish visual parity. The real
shell keeps its health strip and wrapping Settings navigation (4). The
test-mode notice replaces the prototype's state simulator in this view
(4). The shorter payment card and empty invoice history change full-page
height (2 and 4). Shared controls retain accessible touch targets (3).

## Workspace API

Use a human bearer session for the selected workspace. Substitute the
workspace UUID and session privately. Never save headers or session links
in logs. Each example shows a separate HTTP request.

```http
GET /workspaces/{workspace_id}/billing/summary
Authorization: Bearer <session>
X-Workspace-ID: <workspace_id>

POST /workspaces/{workspace_id}/billing/checkout
Authorization: Bearer <session>
X-Workspace-ID: <workspace_id>
Content-Type: application/json

{"plan":"pro","interval":"month"}

POST /workspaces/{workspace_id}/billing/portal
Authorization: Bearer <session>
X-Workspace-ID: <workspace_id>

GET /workspaces/{workspace_id}/billing/invoices?limit=12&starting_after=<invoice_cursor>
Authorization: Bearer <session>
X-Workspace-ID: <workspace_id>
```

Owners and admins can read summary. Disabled deployments return only
`enabled: false`, stored `plan` and `effective_plan`. Enabled deployments
include mode, status, interval, period end, cancellation and grace fields,
customer presence and the paid plan limits and prices in USD cents.
Summary never contacts Stripe. Enabled summary and Sync responses include
`checkout_paused` (boolean, default false). The disabled summary omits it.
With `BILLING_CHECKOUT_PAUSED=true`, authorized checkout returns HTTP 503
with `detail.code=billing_checkout_paused` and no Retry-After. The console
disables upgrades. Existing access, invoices and portal remain available.
The return banner says “Checking your payment” until the server confirms
an active Pro or Team plan or the existing timeout expires.

The remaining operations require a verified owner and return 503 when
disabled. Choose pro or team and month or year. Checkout and portal return
only `url`. Send no body to portal. Open the returned session with Stripe.
Never infer a plan change from the browser redirect. Use portal for an
existing active, trialing or past-due subscription.

Omit starting_after on the first page. Limit defaults to 12 and accepts
1 through 24. Read items and use next_cursor as starting_after while
has_more is true. Without a customer, invoices returns an empty page.
See [ADR 0072](adr/0072-billing-api.md) for errors and limits.

## Webhook

Use a Stripe sandbox or test mode throughout. Replace the placeholder from
12.1 verification. The API key and webhook signing secret are different.
Keep the signing secret only in the ignored local root `.env` for a local
listener or in Render's API environment for a hosted destination. Never put
either in frontend variables, source, support messages, logs or command
arguments. The two secrets are specific to their respective destinations.

### Local listener

1. In a private terminal run `stripe login` and confirm the intended test
   account. Start `stripe listen --forward-to localhost:8000/webhooks/stripe`.
2. Leave the listener running. Copy its printed signing secret (prefix
   `whsec_`) privately into `STRIPE_WEBHOOK_SECRET` in the root `.env`.
3. Complete the test credentials, four prices and return URLs above. Keep
   `STRIPE_ALLOW_LIVE=false`. Only when ready, set `BILLING_ENABLED=true`
   in the local test environment. Start the backend with these variables
   loaded and a disposable migrated local database. The stock Compose API
   environment does not forward billing variables automatically. For a
   host-run API with the local database and Redis URLs already configured,
   use `.venv/bin/python -m uvicorn app.main:app --env-file .env --host 127.0.0.1 --port 8000`.
   Only one server may bind port 8000. Check that the backend is in test
   mode with the configuration-only CLI check in the same environment.
4. In another terminal run `stripe trigger customer.subscription.created`.
   Expect HTTP 200 in the listener for the signed delivery. The generated
   customer normally has no Relaymark mapping, so unknown_customer is
   expected. This smoke test establishes transport and signature handling
   only. Verify transitions with the offline suite.
5. When finished, stop forwarding and disable local billing unless needed
   for continued test-mode verification.

### Hosted test destination

1. Deploy the receiver and confirm the API origin. In Stripe select the
   intended test environment. Open **Workbench → Webhooks → Create an
   event destination**. Choose **Your account**, **Snapshot** and the API
   version used by the backend.
2. Select exactly these six event types.

   - `checkout.session.completed`
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.paid`
   - `invoice.payment_failed`

3. Choose **Continue → Webhook endpoint → Continue**. Enter
   `https://<render-api-host>/webhooks/stripe` and create the destination.
4. Open that destination's settings and choose **Reveal secret** under
   **Signing secret**. In Render open **API service → Environment** and
   privately set `STRIPE_WEBHOOK_SECRET` to that destination's value.
   Complete the test configuration before enabling test billing and
   redeploying. Keep live authorization off.
5. Check **Event deliveries** for the result. Investigate recurring
   failures using [ADR 0073](adr/0073-stripe-webhook.md). A 200 also
   acknowledges duplicates, ignored events and rejected associations.

See Stripe's [webhook setup](https://docs.stripe.com/webhooks) and
[signature troubleshooting](https://docs.stripe.com/webhooks/signature).

### Missing customer mapping

The receiver retrieves the Stripe customer before trusting its workspace
metadata. A valid unclaimed workspace can recover its mapping under lock.
Missing, invalid or conflicting associations produce `unknown_customer`
and HTTP 200. Provider failures return 503 and leave the event pending.
A completed receipt cannot be reopened by resending it. See
[ADR 0075](adr/0075-billing-hardening.md).

### Operator recovery

Only run these commands in a trusted operator environment. Even dry runs
read Stripe. Start with a preview of one known subscription.

```sh
python -m app.cli billing reconcile --workspace <workspace-uuid> --dry-run
python -m app.cli billing reconcile --dry-run
```

Replace the bracketed argument before running. Review the outcome and
effective tier, including any expired grace window. Remove `--dry-run`
only to apply verified changes. Each workspace commits separately. The
command covers stored subscriptions only. Investigate missing mappings
before resending missed events. The existing account purge also retires
old completed receipts. Never run that broader job as a webhook smoke test.

## Owner subscription sync

After checkout, a verified workspace owner can refresh a delayed or missed
payment update. Send a human session and the selected workspace. Omit the
body, including plan, customer, subscription and price identifiers.

```http
POST /workspaces/{workspace_id}/billing/sync
Authorization: Bearer <session>
X-Workspace-ID: <workspace_id>
```

A 200 response has the same fields as GET summary and uses no-store.
Read effective_plan to decide current access. A successful refresh can
still show Free if Stripe has no subscription or the price is unknown.
Use GET summary for routine reads. Sync has independent limits of ten
requests per hour per user and per workspace. Respect Retry-After on 429.

**Operator note.** For a mapped customer with a missing first subscription,
ask the verified owner to sync once. A 409 billing_no_customer requires
checking the original checkout and customer association. For a 200 with
unexpected access, inspect the latest subscription status, grace window,
and billing.unknown_price audit before checking the configured price
mapping. A 503 billing_not_enabled means billing is switched off.
Use reconcile for existing subscription records. Never grant an operator
comp as a substitute for verifying a purchase. See [ADR 0074](adr/0074-billing-sync.md).
