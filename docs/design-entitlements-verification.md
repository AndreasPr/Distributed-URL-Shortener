# Step 15.13e — entitlements verification

Run dates: 2026-12-03–04 (America/Chicago). Branch
`step-15-13e-entitlements`, created from freshly fetched origin/master
9649d52 (password-links merge). No dependency, secret, billing, live-service,
CSP, storage or payment change. No commit or push performed.

## Step 0 baseline

Before source edits, isolated build exited 1 on the existing Next.js 16.4.3
security advisory; identical retry exited 0. This does not resolve the advisory.
No upgrade suggestion embedded in tool output was followed. First Playwright
attempt could not bind 3100 because Docker was already listening. Rather than stop
the user's service, only the temporary copy's test URLs/config/fake CORS origin
were changed to 3101. The repository configuration stays at 3100.
Full baseline: **154 passed, 1 existing opt-in skip (48.3s), exit 0**.
No analytics viewport or owner-request-count failure occurred in this baseline.
Logs: `/tmp/entitlements-baseline-{build,build-retry,e2e,e2e-retry}.log`.

## Facts checked and implementation choices

- Old creation Plan had daily/total only; limits and exact old error bodies/statuses
  are preserved. Daily counts remain in DailyCreation (user/day primary key), so
  deleting links does not restore daily allowance. Archived links count as stock.
- No existing member/key cap found. Five is the new Free default for each, with
  validated environment overrides. Existing over-cap data is not removed/revoked.
- Member POST currently creates pending invitations only. Invitations reserve slots
  alongside members; there is no new invitation acceptance/cancellation endpoint.
  Future acceptance must exchange a reservation atomically under the same lock.
- Correction to supplied facts: MCP and abuse/LLM functionality already exist.
  The declaration `mcp.enforced=false` does not disable the existing MCP server.
  No new feature enforcement, AI metering or QR metering was invented.
- Only Free active; unknown/planned stored plans resolve to Free. Planned values
  mirror Free placeholders and are not pricing. Legacy ownerless keys have null
  caller usage, not an invented zero. Meter stock counts are workspace-scoped.
- `/admin/usage`, rate limits, kill switches, scrypt/unlock controls and smoke
  credentials handling were not changed. The operator CLI, not a new HTTP route,
  sets active plans and audits actor `cli` with old/new values.
- The usage UI is within existing Settings (including demo Settings), avoiding a
  new frontend route. Shared identity supplies the workspace; stale responses are
  ignored on navigation/switching. Viewers get the same read-only meters.
- Marketing uses generated default catalog values checked against backend policy;
  live overrides are shown in authenticated usage. Demo is labeled Sample and uses
  no API requests. Planned billing controls remain disabled.

## Index audit and supporting changes outside the listed files

Explicit user approval permits migration 0012 and matching model declarations.
Reviewed all migrations 0001–0011 and URL/APIKey/TenantRecord models:

| Table | Existing index-producing constraints | Workspace reference |
|---|---|---|
| urls | primary key id; unique short_code | migration 0006 FK only; no leading-workspace index |
| api_keys | primary key id; unique key_hash | migration 0006 FK only; no leading-workspace index |

Foreign keys do not create indexes on their referencing columns in PostgreSQL.
New `ix_urls_workspace_deleted (workspace_id, deleted_at)` matches the exact
`workspace_id = … AND deleted_at IS NULL` count in usage and consume_creation;
no archived predicate is added. New `ix_api_keys_workspace_revoked
(workspace_id, revoked_at)` matches active-key counts. Members/invites use existing
workspace-leading primary keys; DailyCreation uses its user/day primary key.
Migration downgrade drops exactly the two indexes; existing rows, RLS and REVOKE
are unchanged. Plain CREATE INDEX briefly blocks writes. Dockerfile API startup,
Compose migration service and hosted startup still apply Alembic head automatically;
no manual data migration step. Model/schema parity and head assertions are tested.

Real PostgreSQL EXPLAIN captured with indexes present (tiny disposable data):

```text
URL count (also consume_creation):
Aggregate  (cost=1.01..1.02 rows=1 width=8)
  -> Seq Scan on urls  (cost=0.00..1.01 rows=1 width=0)
       Filter: deleted_at IS NULL AND workspace_id = <fixture UUID>
API-key count:
Aggregate  (cost=1.01..1.02 rows=1 width=8)
  -> Seq Scan on api_keys  (cost=0.00..1.01 rows=1 width=0)
       Filter: revoked_at IS NULL AND workspace_id = <fixture UUID>
```

No speedup is claimed: both tiny tables (one existing row each) chose sequential
scans. Final command output: `/tmp/entitlements-explain-final.log` (1 passed).

## Approved metrics change (supporting changes outside the listed files)

`app/observability/cloud_metrics.py`: actual pre-change test failure:

```text
tests/test_cloud_observability.py::test_cardinality_budget_with_real_sdk_and_adversarial_paths
AssertionError: Review cardinality before adding routes
assert 43 <= 42
```

Before: 42 routes, five boundaries, **1,967** series. Adding only the usage route
without changing buckets gives **2,012**, above the unchanged ceiling. Removed
exactly **0.25 seconds**, an interior boundary. After: 43 routes, four boundaries
(0.025, 0.1, 0.5, 2.0), **1,792** including the fixed 32. Five status classes,
route/status labels, all other limits and `assert ... < 2000` remain unchanged.
Tests assert exact routes, boundaries and 1792; the future Stripe route needs a
separate budget decision. There is no plan PATCH route in this step.

Search evidence (before changes):

```bash
git grep -n -E '(^|[^0-9.])(0\.025|0\.1|0\.25|0\.5|2\.0)([^0-9.]|$)'
rg -n 'histogram|bucket|latency|le=|threshold|SLO' /tmp/entitlements-boundaries-tracked.txt
```

| Boundary | Consumers/reference results | Decision |
|---|---|---|
| 0.025 | cloud_metrics BOUNDS; unrelated integration polling | retain |
| 0.1 | cloud_metrics BOUNDS; test_cloud_observability latency.record; docs/slo.md 100 ms cache-hit SLO | retain |
| 0.25 | BOUNDS only as a telemetry boundary; other occurrences are retry delays, abuse policy, evaluation configuration, prototype style/chart fractions | remove |
| 0.5 | grafana/cloud/hosted-latency.json:62; docs/slo.md 500 ms miss target; grafana/cloud/README.md:36; Terraform latency alarm; Prometheus/k8s 0.5 cache-miss ratio is unrelated | retain |
| 2.0 | BOUNDS; unrelated versions/durations | retain |

Targeted scan covered Grafana dashboards/alerts, Prometheus rules, k8s, SLO/runbook,
GRAFANA.md, OPENTELEMETRY.md and tests. No panel, alert or SLO threshold references
the removed bucket. Repository-wide matches are listed below by file/line; version,
CSS, sample and retry values are not histogram consumers.

## Tests and results

| Check | Actual result |
|---|---|
| Item 1 existing trust/bulk/password + new module | passing focused runs |
| Refactor regression | initial missing timedelta import failed 47 tests; restored; 183 passed unchanged expectations |
| Usage/CLI/tenancy/metrics focused | 84 passed |
| make check | exit 0: 823 passed, 48 deselected; 94.34%; lint/types and 22 Prometheus rules/tests pass |
| make test-integration | exit 0: 857 passed, 14 deselected; 94.56%, above 93.6% floor |
| Additional PostgreSQL EXPLAIN/races/smoke | exit 0: 4 passed (7.49s), unchanged smoke_prod function against TestClient + real PostgreSQL/Redis worker |
| Additional grandfather test | exit 0: 13 entitlement tests passed |
| Frontend unit initial | failed: VM test loaders did not resolve new imports; loaders updated, no assertions removed |
| Frontend unit retry | exit 0: 90 passed; later quota-message tests recorded below |
| New Playwright initial | 6 passed, 1 failed: member GET mock had wrong response shape; corrected |
| Final build/browser/frontend/MCP checks | final results recorded below |

No hosted smoke, real Stripe, production EXPLAIN benchmark or resolved Next security
advisory is claimed. Existing opted-out injected-server-error test remains skipped.
Complete logs are under /tmp/entitlements-*.log, not committed artifacts.

Test map: tests/test_entitlements.py (policy, CLI, stock/grandfathering, usage
privacy/tenant/roles), tests/integration/test_entitlements.py (indexes/downgrade,
real races, smoke_prod), tests/test_cloud_observability.py (exact series budget),
frontend/tests/entitlements.test.cjs and api.test.cjs (defaults/meters/errors),
frontend/e2e/entitlements.spec.ts (meters, 100%, planned, viewer, demo, four forms,
320px and light/dark axe). Existing password removal/unlock-disabled and bulk
boundary tests remain unchanged and pass in the full backend gates.

### Repository boundary-match inventory

`.env.example:30`, `.env.example:67`, `app/abuse/heuristics.py:33`, `app/abuse/heuristics.py:34`, `app/cache/redis_client.py:54`, `app/cache/redis_client.py:55`, `app/cache/singleflight.py:21`, `app/core/config.py:135`, `app/core/config.py:249`, `app/events/publisher.py:79`, `app/events/publisher.py:110`, `app/main.py:139`, `app/observability/cloud_metrics.py:21`, `app/observability/sampling.py:36`, `app/workers/supervisor.py:34`, `app/workers/supervisor.py:72`, `docker-compose.yml:172`, `docs/abuse-eval-verification.md:16`, `docs/abuse-eval-verification.md:718`, `docs/adr/0022-retry-ambiguous-click-publications.md:15`, `docs/adr/0030-event-bus.md:59`, `docs/adr/0031-abuse-pipeline.md:41`, `docs/adr/0056-browser-static-qr.md:14`, `docs/baseline.md:3`, `docs/baseline.md:128`, `docs/baseline.md:189`, `docs/chaos.md:90`, `docs/ci-browser-kind-repair-verification.md:92`, `docs/cleanup-verification.md:3`, `docs/design-qr-verification.md:31`, `docs/design-reference/src/components/common/PageStateSimulator.tsx:111`, `docs/design-reference/src/components/links/CsvImportModal.tsx:152`, `docs/design-reference/src/components/navigation/CommandPalette.tsx:474`, `docs/design-reference/src/components/navigation/CommandPalette.tsx:526`, `docs/design-reference/src/components/navigation/CommandPalette.tsx:529`, `docs/design-reference/src/components/navigation/Sidebar.tsx:139`, `docs/design-reference/src/components/navigation/Sidebar.tsx:147`, `docs/design-reference/src/components/navigation/Topbar.tsx:72`, `docs/design-reference/src/components/navigation/WorkspaceSwitcher.tsx:71`, `docs/design-reference/src/components/navigation/WorkspaceSwitcher.tsx:93`, `docs/design-reference/src/components/showcase/ComponentShowcase.tsx:389`, `docs/design-reference/src/context/ToastContext.tsx:67`, `docs/design-reference/src/context/ToastContext.tsx:79`, `docs/design-reference/src/design-system/Badge.tsx:16`, `docs/design-reference/src/design-system/Badge.tsx:17`, `docs/design-reference/src/design-system/PricingCard.tsx:75`, `docs/design-reference/src/design-system/Toast.tsx:34`, `docs/design-reference/src/design-system/Toast.tsx:46`, `docs/design-reference/src/design-system/tokens.ts:47`, `docs/design-reference/src/design-system/tokens.ts:48`, `docs/design-reference/src/design-system/tokens.ts:55`, `docs/design-reference/src/design-system/tokens.ts:56`, `docs/design-reference/src/design-system/tokens.ts:63`, `docs/design-reference/src/design-system/tokens.ts:64`, `docs/design-reference/src/design-system/tokens.ts:90`, `docs/design-reference/src/design-system/tokens.ts:91`, `docs/design-reference/src/index.css:74`, `docs/design-reference/src/index.css:78`, `docs/design-reference/src/layouts/AdminLayout.tsx:89`, `docs/design-reference/src/pages/BlogPage.tsx:168`, `docs/design-reference/src/pages/ChangelogPage.tsx:31`, `docs/design-reference/src/pages/ChangelogPage.tsx:55`, `docs/design-reference/src/pages/ContactPage.tsx:74`, `docs/design-reference/src/pages/DesignSystemPage.tsx:91`, `docs/design-reference/src/pages/DesignSystemPage.tsx:164`, `docs/design-reference/src/pages/DesignSystemPage.tsx:240`, `docs/design-reference/src/pages/DesignSystemPage.tsx:251`, `docs/design-reference/src/pages/DesignSystemPage.tsx:274`, `docs/design-reference/src/pages/DesignSystemPage.tsx:324`, `docs/design-reference/src/pages/DesignSystemPage.tsx:440`, `docs/design-reference/src/pages/DesignSystemPage.tsx:482`, `docs/design-reference/src/pages/DesignSystemPage.tsx:549`, `docs/design-reference/src/pages/DesignSystemPage.tsx:593`, `docs/design-reference/src/pages/DesignSystemPage.tsx:644`, `docs/design-reference/src/pages/DocsPage.tsx:108`, `docs/design-reference/src/pages/DocsPage.tsx:199`, `docs/design-reference/src/pages/DocsPage.tsx:213`, `docs/design-reference/src/pages/DocsPage.tsx:227`, `docs/design-reference/src/pages/DocsPage.tsx:258`, `docs/design-reference/src/pages/LandingPage.tsx:192`, `docs/design-reference/src/pages/PricingPage.tsx:121`, `docs/design-reference/src/pages/PricingPage.tsx:157`, `docs/design-reference/src/pages/QrCodesPage.tsx:184`, `docs/design-reference/src/pages/QrCodesPage.tsx:204`, `docs/design-reference/src/pages/ReportPage.tsx:67`, `docs/design-reference/src/pages/StatusPage.tsx:60`, `docs/design-reference/src/pages/StatusPage.tsx:88`, `docs/design-reference/src/pages/StatusPage.tsx:134`, `docs/design-reference/src/pages/UseCasesPage.tsx:149`, `docs/design-reference/src/pages/admin/AdminCustomersPage.tsx:253`, `docs/design-reference/src/pages/admin/AdminFlaggedPage.tsx:225`, `docs/design-reference/src/pages/admin/AdminFlaggedPage.tsx:227`, `docs/design-reference/src/pages/admin/AdminFlaggedPage.tsx:232`, `docs/design-reference/src/pages/admin/AdminFlaggedPage.tsx:237`, `docs/design-reference/src/pages/admin/AdminFlaggedPage.tsx:268`, `docs/design-reference/src/pages/admin/AdminFlaggedPage.tsx:436`, `docs/design-reference/src/pages/admin/AdminFlagsPage.tsx:328`, `docs/design-reference/src/pages/admin/AdminOverviewPage.tsx:73`, `docs/design-reference/src/pages/admin/AdminOverviewPage.tsx:210`, `docs/design-reference/src/pages/admin/AdminOverviewPage.tsx:271`, `docs/design-reference/src/pages/admin/AdminOverviewPage.tsx:305`, `docs/design-reference/src/pages/app/AnalyticsPage.tsx:225`, `docs/design-reference/src/pages/app/DashboardPage.tsx:352`, `docs/design-reference/src/pages/app/DashboardPage.tsx:358`, `docs/design-reference/src/pages/app/LinkDetailPage.tsx:392`, `docs/design-reference/src/pages/app/LinkDetailPage.tsx:578`, `docs/design-reference/src/pages/app/LinksPage.tsx:405`, `docs/design-reference/src/pages/app/LinksPage.tsx:438`, `docs/design-reference/src/pages/app/settings/AccountPage.tsx:123`, `docs/design-reference/src/pages/app/settings/BillingPage.tsx:125`, `docs/design-reference/src/pages/app/settings/KeysPage.tsx:337`, `docs/design-reference/src/pages/app/settings/KeysPage.tsx:383`, `docs/design-reference/src/pages/app/settings/MembersPage.tsx:369`, `docs/design-reference/src/pages/app/settings/WebhooksPage.tsx:398`, `docs/design-reference/src/pages/auth/LoginPage.tsx:128`, `docs/design-reference/src/pages/auth/LoginPage.tsx:139`, `docs/design-reference/src/pages/auth/LoginPage.tsx:150`, `docs/design-reference/src/pages/auth/LoginPage.tsx:186`, `docs/design-reference/src/pages/auth/LoginPage.tsx:187`, `docs/design-reference/src/pages/auth/LoginPage.tsx:329`, `docs/design-reference/src/pages/legal/AupPage.tsx:135`, `docs/design-reference/src/pages/legal/LegalDocumentLayout.tsx:43`, `docs/design-reference/src/pages/legal/LegalDocumentLayout.tsx:51`, `docs/design-reference/src/pages/legal/RefundsPage.tsx:83`, `docs/design-reference/src/pages/legal/RefundsPage.tsx:89`, `docs/design-reference/src/pages/legal/RefundsPage.tsx:95`, `docs/design-reference/src/pages/legal/SubprocessorsPage.tsx:193`, `docs/design-reference/src/pages/legal/TermsPage.tsx:34`, `docs/design-reference/src/pages/legal/TermsPage.tsx:173`, `docs/developer.md:172`, `docs/eval-results.md:150`, `docs/eval-results.md:208`, `docs/eval-results.md:267`, `docs/eval-results.md:366`, `docs/eval-results.md:439`, `docs/hosted-profile.md:28`, `docs/kubernetes-verification.md:201`, `docs/kubernetes-verification.md:210`, `docs/llm.md:126`, `eval/abuse/legacy.py:81`, `eval/abuse/recall.py:127`, `eval/abuse/run.py:52`, `eval/splits/policy.json:30`, `eval/splits/policy.json:108`, `eval/splits/policy.json:244`, `eval/splits/policy.json:253`, `frontend/app/globals.css:28`, `frontend/app/globals.css:29`, `frontend/app/globals.css:106`, `frontend/app/globals.css:139`, `frontend/app/globals.css:144`, `frontend/app/globals.css:145`, `frontend/components/ui/badge.tsx:5`, `frontend/package-lock.json:65`, `frontend/package-lock.json:384`, `frontend/package-lock.json:399`, `frontend/package-lock.json:412`, `frontend/package-lock.json:475`, `frontend/package-lock.json:485`, `frontend/package-lock.json:546`, `frontend/package-lock.json:559`, `frontend/package-lock.json:574`, `frontend/package-lock.json:584`, `frontend/package-lock.json:598`, `frontend/package-lock.json:624`, `frontend/package-lock.json:646`, `frontend/package-lock.json:665`, `frontend/package-lock.json:847`, `frontend/package-lock.json:869`, `frontend/package-lock.json:891`, `frontend/package-lock.json:913`, `frontend/package-lock.json:935`, `frontend/package-lock.json:957`, `frontend/package-lock.json:979`, `frontend/package-lock.json:1001`, `frontend/package-lock.json:1020`, `frontend/package-lock.json:1049`, `frontend/package-lock.json:1068`, `frontend/package-lock.json:1087`, `frontend/package-lock.json:1106`, `frontend/package-lock.json:1388`, `frontend/package-lock.json:3060`, `frontend/package-lock.json:3754`, `frontend/package-lock.json:4136`, `frontend/package-lock.json:4155`, `frontend/package-lock.json:4358`, `frontend/package-lock.json:4368`, `frontend/package-lock.json:4384`, `frontend/package-lock.json:4551`, `frontend/package-lock.json:4913`, `frontend/package-lock.json:5438`, `frontend/package-lock.json:5567`, `frontend/package-lock.json:5621`, `frontend/package-lock.json:5634`, `frontend/package-lock.json:5665`, `frontend/package-lock.json:6836`, `frontend/package-lock.json:6903`, `frontend/package-lock.json:6936`, `frontend/package-lock.json:6957`, `frontend/package-lock.json:6978`, `frontend/package-lock.json:6999`, `frontend/package-lock.json:7020`, `frontend/package-lock.json:7041`, `frontend/package-lock.json:7062`, `frontend/package-lock.json:7083`, `frontend/package-lock.json:7104`, `frontend/package-lock.json:7125`, `frontend/package-lock.json:7146`, `frontend/package-lock.json:7718`, `frontend/package-lock.json:7737`, `frontend/package-lock.json:8330`, `frontend/package-lock.json:8910`, `grafana/cloud/hosted-latency.json:62`, `infra/terraform/modules/observability/main.tf:60`, `k8s/base/prometheus/rules-configmap.yaml:97`, `mcp-server/tests/fixtures/api-contract.json:14`, `mcp-server/tests/test_abuse_flagging.py:10`, `prometheus/rules/slo.yml:90`, `scripts/chaos/run.py:238`, `scripts/perf_workload.js:29`, `scripts/smoke_prod.py:57`, `tests/conftest.py:88`, `tests/integration/conftest.py:26`, `tests/integration/test_link_passwords.py:138`, `tests/integration/test_redis_postgres.py:236`, `tests/integration/test_tenant_boundaries.py:39`, `tests/integration/test_valkey_compatibility.py:45`, `tests/test_abuse_eval.py:101`, `tests/test_abuse_recall.py:67`, `tests/test_auth_alignment.py:239`, `tests/test_cache_strategy.py:112`, `tests/test_cache_strategy.py:113`, `tests/test_cloud_observability.py:217`, `tests/test_event_bus.py:491`, `tests/test_link_passwords.py:316`, `tests/test_mcp_api_contract.py:62`, `tests/test_rate_limiter.py:16`, `tests/test_rate_limiter.py:18`, `tests/test_rate_limiter.py:26`, `tests/test_rate_limiter.py:28`, `tests/test_rate_limiter.py:30`, `tests/test_rate_limiter.py:32`, `tests/test_tenancy.py:58`, `tests/test_url_features.py:343`


## Final frontend and MCP results

- Full Playwright: **161 passed, 1 existing skip (47.1s), exit 0**;
  `/tmp/entitlements-browser-all.log`. All seven new scenarios passed; no old
  assertion or screenshot was weakened/updated.
- Production build: advisory exit 1, unchanged retry **exit 0**;
  `/tmp/entitlements-build-final-retry.log`. The existing Next.js advisory remains.
- `make frontend-check`: **exit 0**, npm ci, lint, **93 unit tests**, TypeScript;
  `/tmp/entitlements-frontend-final.log`.
- `make mcp-test`: **exit 0**, lint, types, **35 passed**;
  `/tmp/entitlements-mcp.log`.

The existing VM test loaders in frontend/tests/{api,demo-api,public-content}.test.cjs
now load the real entitlement module via load-entitlements.cjs. All original
assertions stay unchanged. New api.test.cjs cases exercise the new stock error and
legacy daily/workspace errors without echoing server-provided message text.

## Final backend verification and inventory (2026-12-04)

- Final `make test-integration`: exit 0, **859 passed, 14 deselected, 94.56% coverage**; `/tmp/entitlements-integration-final.log`.
- Final focused entitlement unit tests: exit 0, **15 passed**; `/tmp/entitlements-unit-final.log` (includes subsequent CLI redaction and key-cap validation cases).
- Final lint and type checks: exit 0; mypy **96 source files**; `/tmp/entitlements-lint-final.log`, `/tmp/entitlements-types-final.log`.
- Final real PostgreSQL index upgrade/downgrade with existing URL and key rows: exit 0, **1 passed**; `/tmp/entitlements-explain-final.log`.
- Local documentation links: **108 checked, zero missing**. Changed-file Gitleaks scan: no leaks.

Changed files (including approved supporting migration, model declarations, head assertions and metrics adjustment):

- `alembic/versions/0012_entitlement_indexes.py`
- `app/api/workspaces.py`
- `app/cli.py`
- `app/core/config.py`
- `app/models/api_key.py`
- `app/models/url.py`
- `app/observability/cloud_metrics.py`
- `app/schemas/url_schema.py`
- `app/services/api_keys.py`
- `app/services/bulk_links.py`
- `app/services/entitlements.py`
- `app/services/link_passwords.py`
- `app/services/trust.py`
- `docs/adr/0060-plans-and-entitlements.md`
- `docs/api-changes.md`
- `docs/claims.md`
- `docs/design-entitlements-verification.md`
- `docs/design-port-plan.md`
- `docs/threat-model.md`
- `frontend/app/app/keys/page.tsx`
- `frontend/app/app/settings/members/page.tsx`
- `frontend/app/settings/page.tsx`
- `frontend/components/ImportLinksDialog.tsx`
- `frontend/components/PlanLimitHint.tsx`
- `frontend/components/ShortenForm.tsx`
- `frontend/components/WorkspaceUsage.tsx`
- `frontend/e2e/entitlements.spec.ts`
- `frontend/lib/api.ts`
- `frontend/lib/content/public-pages.ts`
- `frontend/lib/demo-api.ts`
- `frontend/lib/entitlements.ts`
- `frontend/lib/plan-catalog.json`
- `frontend/lib/workspace-settings.ts`
- `frontend/tests/api.test.cjs`
- `frontend/tests/demo-api.test.cjs`
- `frontend/tests/entitlements.test.cjs`
- `frontend/tests/load-entitlements.cjs`
- `frontend/tests/public-content.test.cjs`
- `tests/integration/test_entitlements.py`
- `tests/integration/test_redis_postgres.py`
- `tests/test_cloud_observability.py`
- `tests/test_entitlements.py`
- `tests/test_migrations.py`
