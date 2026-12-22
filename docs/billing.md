# Stripe test-mode owner checklist

Leave billing disabled until the backend environment is complete. This
foundation provides no checkout endpoint, webhook receiver or payment UI.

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
   specific event destination under **Workbench → Webhooks**. No receiver
   exists here yet. If there is no matching test signing secret, leave
   billing disabled until the webhook setup step. Do not invent one or
   point Stripe at a nonexistent endpoint.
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
