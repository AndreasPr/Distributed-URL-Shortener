# Link management — step 15.13b verification

Date: 2026-12-02. Branch: step-15-13b-link-management.

## Scope and facts

The requested facts were checked against the listed code and prior design records.
One qualification: delete uses an ownership-filtered SQL UPDATE, which obtains a
PostgreSQL row lock, rather than an explicit SELECT FOR UPDATE. New PATCH uses an
exclusive SELECT FOR UPDATE. Active list filtering means non-archived; expired or
blocked entries remain listed, preserving the old default list semantics.

Implemented: title/tags, tenant search/filter/offset, direct detail, metadata/expiry
PATCH and archive/restore. Creation/auth/delete/quotas remain unchanged. Tags load
in a single batch query after the bounded list query. Query values are bound and
LIKE wildcards escaped with !. No workspace-wide count is added.

## Destination editing is deliberately excluded

The worker reads long_url, rolls back before inference, and calls store with only
the short code. An old in-flight assessment can insert after an edit, suppressing
the fresh assessment. Deleting the verdict and enqueueing is not equivalent to
creation; the outbox also has a short-code primary key. Following the explicit
fallback, PATCH rejects long_url and the UI has no destination editor. Fixing this
requires a versioned classification/store contract outside this PR. Tests prove
rejected destination patches preserve the destination, metadata and admin decision.
See [ADR 0057](adr/0057-link-management.md).

## Migration and deployment

0010 adds nullable title/archived_at without rewriting existing PostgreSQL URL
rows, plus link_tags with URL cascade FK, workspace FK, composite primary key and
workspace/tag index. RLS and PUBLIC/anon/authenticated revocations follow 0009.
SQLite and PostgreSQL upgrade/downgrade tests preserve existing URL rows.

No normal manual migration is required: Dockerfile api startup runs alembic upgrade
head; Render's APP_ROLE=all invokes app.hosted and the lifespan supervisor calls
app/db/startup.py migrate() under a transaction-scoped advisory lock. Compose/kind
keep their migration service/job. render.yaml was not edited. Custom launchers
bypassing these paths must run alembic upgrade head themselves. Deploy the backend
and migration before the frontend. Downgrade discards new metadata/archive state;
never run new application code against the downgraded schema.

## Decisions

- Archive returns public 404, retains clicks and consumes capacity. Restore retains
  normal expiry/abuse enforcement. Positive cache hits re-read archived_at.
- PATCH applies only model_fields_set, uses DELETE ownership rules, commits once,
  evicts Redis/SingleFlight, and audits only actor/code/action, not title/destination.
- Frontend query state lives in the URL; debounce is 300ms. AbortController plus
  generation guards reject stale results. No browser storage was introduced.
- Optional TypeScript additions tolerate older responses; migrated API always
  supplies title/tags/archived_at. Demo mirrors metadata and expiry in memory.
- Editing an unchanged expired link does not resend its expired timestamp.
- No dependency, bulk/CSV/UTM/password or creator filter was introduced.

## Tests and actual results

| Check | Result |
| --- | --- |
| Migration-focused SQLite checks | 4 passed, 2 Docker checks deselected |
| Focused step 3 backend suite | 150 passed, 1 skipped |
| Focused step 4 backend suite | 175 passed, 2 skipped |
| Final make check | 743 passed, 41 deselected; lint/types and 22 Prometheus rules passed |
| Final make test-integration | 770 passed, 14 deselected; combined coverage 94.46% (floor 93.6%) |
| Final frontend lint and TypeScript | Passed (exit 0) |
| Frontend unit tests | 72 passed |
| Isolated production build | One earlier build passed on retry; latest build exited 1 at the existing Next.js security advisory prompt |
| New/affected Playwright suites | NOT RUN yet; tests written, no passing claim |
| Changed-source Gitleaks and git diff --check | Passed (exit 0); no allowlist |
| make frontend-check / final browser gate | Pending |

Actual backend excerpts:

```text
743 passed, 41 deselected, 2 warnings in 60.83s
SUCCESS: 22 rules found
Required test coverage of 93.6% reached. Total coverage: 94.46%
770 passed, 14 deselected, 3 warnings in 81.13s
```

The integration retry used the documented
TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock with Ryuk enabled.
Initial sandboxed unit tests could not bind local servers. Initial integration
failed during Ryuk setup; the socket override resolved it. Later failures were
stale lifecycle test doubles, a table-set assertion missing link_tags, test-only
metadata registration, and formatting; these were corrected before the final gates.

The latest build retry was not executed: automatic approval review could not
complete because of the account usage limit. This is not an unsafe-action finding.
No live deployment or hosted smoke is claimed. The existing Next.js advisory is
not fixed or suppressed by this change. Overall task verification is incomplete.

Relevant tests: tests/test_link_management.py (validation, search safety, permissions,
tenancy, lifecycle, audit, capacity and atomicity); tests/test_migrations.py and
 tests/integration/test_link_management.py (roundtrip/RLS and real-cache behavior);
frontend/tests/link-management.test.cjs (pure helpers/demo); frontend/e2e/link-management.spec.ts
(search/pagination/edit errors/archive/viewer/accessibility, pending execution).

Local logs: /tmp/lm-check-complete.log, /tmp/lm-integration-final.log,
/tmp/lm-lint.log, /tmp/lm-types.log, /tmp/lm-unit.log, /tmp/lm-build-final.log.
These are temporary records, not repository artifacts.

Final local lint, TypeScript and 72 frontend unit tests passed (exit 0), logs
/tmp/lm-lint-final.log, /tmp/lm-types-final.log, /tmp/lm-unit-final.log.
Changed-source Gitleaks passed with no leaks; /tmp/lm-gitleaks-changes.log.

### Browser failure follow-up (2026-12-02)

Fixed the Status label association (separate label and select), the edit test's
PATCH mock (`/urls*` does not match `/urls/one`), and the ambiguous Tag filter
selector (also matched Remove tag filter). No backend behavior changed.

Isolated fixture verification: `npx playwright test e2e/link-management.spec.ts
--reporter=list` exited 0: **11 passed (6.3s)**. Lint and TypeScript exited 0;
frontend unit tests exited 0: **72 passed**. `git diff --check` exited 0.
`npm run build` compiled and generated pages but exited 1 at the existing Next.js
security upgrade advisory; this is **not a passing build**. Browser tests used
that generated output with the fake local identity provider, not live services.
Full browser regressions were not rerun in this follow-up.

### Full-suite workspace conflict regression (2026-12-02)

The user's full run reported 132 passed, two failed, one skipped. The shared
client's new 409/422 link-edit messages incorrectly replaced workspace errors.
Scoped these messages to PATCH /urls/{code}; workspace last-owner and duplicate
slug explanations now retain their existing behavior. Five API-client regression
tests cover workspace conflicts and safe link-edit errors.

Actual follow-up results:
- `make frontend-check`: exit 0 (npm ci, lint, 77 unit tests, TypeScript).
- `npm run test:e2e`: exit 0; **134 passed, 1 skipped (45.2s)**, isolated local
  fake identity provider. The skipped server-error test requires its opt-in
  injected fault route; that route was not installed.
- `npm run build`: exit 1 after successful compilation/page generation, at the
  existing Next.js security advisory. Browser tests used the generated output;
  this does not establish a passing build or resolve the advisory.
- No backend or MCP changes; their gates were not rerun for this frontend fix.

Complete local command records: /tmp/lm-conflict-frontend-check.log,
/tmp/lm-conflict-e2e.log and /tmp/lm-conflict-build.log (temporary, not committed).
