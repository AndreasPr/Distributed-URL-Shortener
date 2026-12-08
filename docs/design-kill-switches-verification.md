# Runtime kill-switch verification — step 15.13f

Branch: `step-15-13f-kill-switches`, from fetched `origin/master` at `7022488`.
Verification: 2026-12-04 through 2026-12-08 (America/Chicago). No dependencies, real secrets, hosted services
or paid resources changed. Work remains uncommitted unless separately stated.

## Step 0: unchanged baseline

Production build in an isolated frontend copy: exit 0. Full Playwright:
**161 passed, 1 existing skip, 52.6 seconds, exit 0**. The copy excluded real env
files and used the fake identity provider, Node 22 and port 3101 (3100 remains
unchanged in the repository). Logs: `/tmp/kill-switch-baseline-build-clean.log`,
`/tmp/kill-switch-baseline-e2e.log`. An initial sandboxed build stalled and was
stopped (130); an overlapping retry failed on its lock (1); the clean unchanged
run succeeded. No baseline test assertion was changed.

## Facts rechecked and decisions

- The six environment switches, public status controls, platform-admin dependency,
  existing LLM checks, tenant-required audit table and head 0012 were confirmed.
- Existing disabled bulk behavior was **403 bulk_disabled**, password setting
  **403 password_links_disabled**, not the newly requested 503 contract. Only
  those explicit assertions were updated; removal/unlock expectations remain.
- Existing audit retention is a **hard-coded 90-day cutoff**, not an environment
  setting. Existing audit deletes are unbatched. Keep them unchanged; the new
  event cleanup uses 90 days, a 100-row batch and keeps the latest ID per flag.
- API and cleanup share an owner-capable DB identity; there was no audit-table
  REVOKE UPDATE/DELETE restriction. Approved migration triggers protect against
  mistaken UPDATE/TRUNCATE and DELETE within 30 days or of the newest event.
  Owner credentials can alter the trigger/table: no tamper-proof claim.
- Actor UUIDs have no user FK. Account erasure leaves those pseudonymous IDs in
  event history; latest-per-flag records are retained indefinitely.
- `/app/admin/flags` uses existing `/app` proxy protection. Shell `/me` and
  workspace-switcher requests still run before the page check; the page itself
  adds only admin-flags GET/PATCH. Navigation is platform-admin-only; demo shows
  Sample. Robots and sitemap are unchanged and exclude the new private path.
- The background snapshot preserves last good values on failure; initial fallback
  is environment. Effective = environment AND stored value. Local committed
  changes publish immediately without a second SELECT; other processes converge
  on TTL. A stale in-flight refresh cannot overwrite a committed local change.
- Every ordinary hot-path read is in-memory. Refresh uses SET LOCAL timeout plus
  one registry SELECT, not Redis. Failure retry waits a TTL and warnings are
  throttled to once per 600 seconds. No flag names/reasons/actors in metric labels.
- READ_ONLY_MODE remains environment-only with existing exemptions. It still
  blocks PATCH generally, including flag changes; deployment control is recovery.
- Registry contains only five real gates. No strict-scanning, bio, anonymous
  shorten, forced-password or MCP-disable feature was invented.

## Metrics evidence

Before allowance update, the actual route-budget test failed:

```text
AssertionError: Review cardinality before adding routes
assert 45 <= 43
```

Only allowance 43→45 and its exact assertions changed. Boundaries remain
`(0.025, 0.1, 0.5, 2.0)`; five status classes and fixed 32 unchanged.
`(45 + 1) * 5 * (4 + 4) + 32 = 1,872`, versus previous 1,792, with `< 2000`
still enforced. Log: `/tmp/kill-switch-route-budget-before.log`.

## Test evidence

| Check | Actual result |
|---|---|
| Migration unit checks | 4 passed, 2 Docker-only skips; exit 0 |
| Initial module + migration | 15 passed, 2 skips; exit 0 |
| Existing enforcement + new module | 107 passed; exit 0 |
| Flags/API + cloud metrics | 36 passed; exit 0 |
| Trace privacy + module | 26 passed; exit 0 |
| Lifecycle + privacy + existing reliability | 52 passed; exit 0 |
| PostgreSQL triggers + existing entitlement/smoke path | 5 passed; exit 0 |
| Final focused flags tests | 31 passed; exit 0 |
| PostgreSQL triggers, schema parity, stalled refresh shutdown | 3 passed; exit 0 |
| make check (first successful full run) | 854 passed, 50 deselected, 94.73%; lint/types and 22 Prometheus rules/unit checks passed; exit 0 |
| MCP | 35 passed; lint/types passed; exit 0 |
| Frontend lint / TypeScript / unit | passed; 95 unit tests; exit 0 |
| Final build | unchanged retry passed; prior attempt failed on existing Next.js advisory |

Final combined integration: **895 passed, 14 deselected, 3 warnings, 94.93%
coverage, exit 0** (`/tmp/kill-switch-integration-final.log`). Final full browser
suite: **169 passed, 1 existing skip, 59.0 seconds, exit 0**
(`/tmp/kill-switch-browser-final-configured.log`). Original account and analytics
assertions remain unchanged.

On December 8 the trigger test was strengthened to distinguish the fixed 30-day
floor from the 90-day cleanup policy: deletion of a 40-day-old non-latest event
succeeds; a recent non-latest event and an old latest event remain protected.
Two targeted Testcontainers attempts failed during Ryuk port-mapping setup
(exit 1, no tests executed). The same two tests then ran in a temporary copy
using the repository's native Docker PostgreSQL fixture: **2 passed, 1 warning,
3.70 seconds, exit 0** (`/tmp/kill-switch-native-postgres.log`). The warning was
an unregistered integration marker in the temporary harness. This is local
PostgreSQL evidence, not a successful final Testcontainers retry. No fixtures,
dependencies or Ryuk settings were changed to hide the setup failure.

Complete console records are `/tmp/kill-switch-*.log` in the verification machine.
Not committed: build artifacts, temporary reports, real env files or credentials.

### Security and failure test map

- `tests/test_feature_flags.py`: registry validation; ceilings/missing rows;
  injectable-clock TTL, failure retention and fixed logs; single-flight and stale
  refresh race; start/stop/repeated lifecycle; API and both standalone workers;
  strict reasons/booleans; platform-admin-only authority including key rejection;
  transaction rollback/no-op/actor; two snapshots; status privacy; runtime gates;
  signup versus existing login; retention/latest/idempotence; config validation.
- `tests/integration/test_feature_flags.py`: migration with existing URL data,
  UPDATE/DELETE/TRUNCATE trigger contracts, downgrade/function removal, RLS;
  actual PostgreSQL statement timeout, connection return and no remaining thread.
- `tests/test_trace_privacy.py`: both routes with real HTTP/SQL instrumentation,
  scanning exported spans, logs and metrics for submitted reason and actor.
- `tests/integration/test_entitlements.py`: unchanged real-service smoke_prod path
  under Free defaults; only its migration-head expectation changed.
- `frontend/tests/flags.test.cjs`: reason bounds, ceiling lock and independent samples.
- `frontend/e2e/flags.spec.ts`: admin/denial/loading/error/locked/no-op, dialog
  reason and focus return, demo no requests, light/dark axe, 360px, feature
  banners, password setting disabled and removal allowed.

### Failures encountered and corrected

Formatting/mypy: long SQL/log literals and SQLAlchemy Row-to-dict typing; fixed.
Sandboxed make check: local fixture server binds were denied, producing four
failures/five errors; rerun with local socket access passed, no test suppression.
Initial combined integration: 892 passed, one failure for missing new tables in
the explicit table inventory; added exactly the approved table names.
Initial new browser tests: dialog focus did not return to its switch; added
explicit focus restoration. A new error assertion matched Next's route announcer;
scoped it to main. Native disabled option assertions now inspect the actual
`option.disabled` property (the matcher reported enabled despite `<option disabled>`).
The first full browser attempt had 165 passes and four failures in unchanged
account `/me` count and immediate 320px analytics-width assertions. A focused
rerun had one remaining width failure; the final unchanged full suite passed.
These intermittent failures are retained as a limitation, not claimed fixed.
The existing Next.js advisory remains unresolved; no dependency upgrade or bypass
was performed. No live Render propagation or production DB behavior was tested.

## Supporting changes outside the listed files

Explicitly approved:

- `app/main.py`, `app/workers/analytics_worker.py`, `app/workers/abuse_worker.py`:
  lifecycle start/stop only; hosted combined mode starts one refresher in the API,
  standalone workers each refresh on the same TTL. No queue/processing changes.
- `app/services/data_rights.py`: new-table retention only; old cleanup untouched.
- `tests/test_migrations.py`, `tests/integration/test_redis_postgres.py`,
  `tests/integration/test_entitlements.py`: head 0013 and exact table inventory.
- `frontend/components/EditLinkDialog.tsx`: flag-specific set/change restriction,
  preserving removal, other metadata controls and viewer behavior.
- `frontend/app/demo/[[...path]]/page.tsx`: one local Sample route.

`app/core/config.py` (only two refresh settings) and
`app/observability/cloud_metrics.py` (exactly two-route allowance) were explicitly
approved in the original prompt. The trigger is part of requested migration 0013.
