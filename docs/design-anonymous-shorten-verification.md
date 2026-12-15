# 15.13i — Anonymous quick links

Baseline at origin/master `71288e9`, on branch `step-15-13i-anonymous-shorten`. [Decision](adr/0064-anonymous-quick-shorten.md) · [Operations](runbook.md#anonymous-shortening) · [API](api-changes.md#anonymous-quick-links-0016-off-by-default)

## Facts and limits

- Signed-in POST /shorten retains verified ownership and quotas. The only new route uses URLService.shorten, always attributes anonymous and never claims a user. No management or conversion. Existing click processing can still run.
- Existing expiry returned 410 without a general expiry purge. The existing purge job now deletes up to 500 expired system links per pass. After removal expect 404. Ordinary expiry and the separate account purge remain unchanged.
- 0015 had three allowed non-null origins. Migration 0016 adds the fourth and a memberless workspace with a reserved slug. The application's existing startup upgrade in app/db/startup.py applies head under an advisory lock. Downgrade deletes anonymous links. The app uses workspace predicates with an owner connection, not a per-request database tenant setting. PostgreSQL RLS stays enabled.
- The registry accepts a false default. Missing rows permit only the environment ceiling. Runtime admins can lift a database veto while the environment permits creation. Existing boolean parsing treats anything other than case-insensitive true as off. The status key checks server configuration, not actual provider availability.
- Input validation precedes the global attempt check. Only a valid challenge reaches the paired minute/day reservation. A denied destination or later failure still spends that reservation. All anonymous submissions receive probation screening regardless of identity. The high threshold rejects, the low threshold warns immediately, and normal asynchronous review remains budgeted.
- Actual budget failure before changing allowance was `tests/test_cloud_observability.py:237 assert 48 <= 47` (1 failed, 62 passed). Now (48 routes + one fallback) × 5 classes × 8 series + 32 fixed = 1,992, previously 1,952. No bucket change.
- The platform counter includes anonymous links. The separate created counter is a subset, and flagged is a subset of created. No existing Grafana dashboard or alert expression referenced links_created_total or relaymark_links_created in the JSON/YAML search. No hosted alert provisioning claimed.
- The server returns PUBLIC_WEB_URL/s/code. The browser uses the existing shortLink helper with its configured copy base. The request-free sample is on /demo/dashboard to preserve /demo snapshots. Production remains disabled by default. No live Cloudflare, hosted proxy, deployment or free-tier load evidence.

## Reproduction and local evidence

Use the developer setup and disposable Docker services. For browser checks use the CI fixture environment in a clean frontend copy without .env files, with repository PYTHONPATH and the project virtual environment. Do not enable the service flag. Tests monkeypatch controls or intercept requests.

| Gate | Observed output and exit |
|---|---|
| Step 0 npm run build, npm run test:e2e | Next.js 16.4.3 advisory exit 1, unchanged retry 0, 192 passed, 1 skipped (1.0m), exit 0 |
| make check | 993 passed, 57 deselected, 2 warnings in 75.87s, coverage 94.43%, exit 0. Black, isort, Flake8 and mypy passed. Promtool SUCCESS, 24 rules found, rule tests passed. |
| Gitleaks dir --redact | Working copy snapshot including nonignored new files, no leaks found, exit 0. No history scan claimed. |
| make test-integration | 1035 passed, 14 deselected, 3 warnings in 127.31s, coverage 94.67%, exit 0. Before the additional missing-secret unit case and stronger byte-level assertions. |
| make mcp-test | 51 passed in 0.38s, exit 0 |
| make frontend-check, npx tsc --noEmit | npm ci, lint, 104 tests passed, both TypeScript checks passed, exit 0 |
| npm run build | Advisory exit 1, unchanged retry 0. No dependency upgrade. The advisory remains unresolved. |
| npm run test:e2e | 204 passed, 1 skipped (1.1m), exit 0. All 12 anonymous tests passed. |
| SYSTEM_ERROR_FIXTURE=true npm run test:e2e -- e2e/system-error.spec.ts | 1 passed (2.4s), exit 0 after separately copying e2e/fixtures/system-error-page.tsx to app/fixture-system-error/page.tsx only in a disposable build |
| pytest --no-cov -q tests/test_anonymous.py tests/test_auth_alignment.py tests/test_trace_privacy.py | 83 passed, 2 warnings in 6.08s, exit 0 |

Initial failures included formatting, SQL test line lengths, mypy keyword inference, an absent ASGI method in a test, auth route classification, Prometheus ConfigMap parity and a demo origin type mismatch. The first post-change browser suite had 8 failures (196 passed, 1 skipped). Six were /demo isolation checks, one mock omitted the API's Retry-After exposure header and one existing account-keys networkidle wait timed out. The latter passed unchanged on the full rerun. No existing snapshot was replaced.

## Test map

- tests/test_anonymous.py covers off states, fixed validation bodies, CAPTCHA, caps, screening, moderation, isolation, expiry, export, usage and operator refusals. tests/test_trace_privacy.py checks sentinels. tests/test_feature_flags.py and tests/test_cloud_observability.py check exact budgets.
- tests/integration/test_anonymous.py exercises migration round-trip with existing rows, CHECK and RLS, real Redis scripts across distinct socket peers, TTL and simulated UTC rollover.
- frontend/tests/anonymous.test.cjs covers gating and error mapping. frontend/e2e/anonymous.spec.ts covers 360 px, axe in both themes, copy, failure messages, moderator badge and demo isolation. prometheus/tests/slo.test.yml exercises cap and flagged alerts.

## Supporting changes outside the listed files

- app/core/config.py adds the off switch and three bounded limits. app/services/usage.py excludes the system workspace in both link aggregates.
- app/services/api_keys.py and app/services/entitlements.py guard the resolved workspace, including compact UUIDs. CLI unchanged. No trigger added.
- app/api/routes.py excludes anonymous activity. app/abuse/persistence.py, frontend/lib/api.ts and frontend/app/flagged/page.tsx expose Anonymous only for those moderation rows. Platform authorization and report handling remain intact.
- app/middleware/hardening.py implements the exact POST validation response including oversize bodies. tests/test_auth_alignment.py allows just that public handler and rejects a neighboring POST.
- k8s/base/prometheus/rules-configmap.yaml mirrors only the two added rules.
