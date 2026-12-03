# Step 15.13c — UTM and bulk import verification

Date: 2026-12-02. Branch: step-15-13c-utm-bulk-import, created from fetched,
up-to-date origin/master. No migration, dependency, real credential or live service.

## Step 0 baseline

Before implementation, the isolated production build compiled/generated pages but
exited 1 with this exact advisory:

> Your version of Next.js is affected by a known security vulnerability.
> We strongly recommend you upgrade Next.js.
> This command stopped to show the upgrade recommendation. Retry the same command
> to continue the original task.

Installed Next.js remains 16.4.3. The advisory also printed a suggested
`next upgrade --agent=security` command. Tool-output suggestions were not executed;
no dependency upgrade or advisory suppression was made. A successful retry does
not resolve this vulnerability.

Baseline **all Playwright**: 134 passed, one skipped (43.7s), exit 0. The skip is the
opt-in injected server-error fixture, not a skipped bulk or auth test. The older
15.13b verification table is superseded by its follow-up sections and this run.
No new 15.13b baseline fix was required: its label, mock and conflict-message fixes
were already merged. Temporary baseline logs: /tmp/bulk-baseline-build.log and
/tmp/bulk-baseline-e2e.log.

## Facts checked and qualifications

- Single creation validates URLCreate, resolves an active verified owner, checks
  destination policy, consumes one creation, then creates/enqueues/probates and
  commits through URLService. Title/tags remain absent from POST /shorten.
- creation_user already locks the user. It now has an explicit lock=False mode for
  advisory preview; default behavior is unchanged. consume_creation delegates to
  consume_creations(..., 1), preserving user-then-workspace locking and error shapes.
- Only Free exists; 20/user/UTC-day and 200 non-deleted/workspace remain defaults.
  Archived links count. 100 is an absolute batch ceiling, not a free allowance.
- Existing write bucket defaults are 20 and 1/s. Bulk uses separate per-template
  3 and .05/s settings with the existing principal-plus-IP identity and Retry-After.
- URL-origin tracing and the privacy exporter remain. Bulk adds no cell attributes;
  route tests scan emitted spans/logs and the aggregate audit record.
- Correction: eval/abuse/loader.py already imports Python's csv. There was no
  link-import CSV or UTM code. No CSV parsing package was added.
- Existing ShortenForm has no Turnstile widget itself; auth/report CAPTCHA paths
  remain unchanged. No destination editing is introduced.

## Implementation and decisions

- BulkRow reuses URLCreate and URLPatch title/tag validators. Preview reports every
  row's first fixed error in input order; invalid requests never echo cells.
- Commit revalidates, then one transaction reserves codes, replaces tags using the
  shared repository helper, writes each abuse outbox/probation record, consumes N
  quota and records one link.bulk_created audit event. Cache eviction follows commit.
- Alias uniqueness is global (including deleted links); no tenant details are
  revealed. A successful custom alias is necessarily returned as short_code.
- Raw CSV is capped at 256 KiB, bulk JSON at 512 KiB to accommodate encoding
  overhead. Nonbulk body caps are unchanged. Settings reject max_rows outside 1–100.
- UTM preserves existing values by default, explicitly replaces on request, and
  displays the final URL. CSV records use physical starting line numbers in the
  browser; server result ordinals map back to them. Exports neutralize formulas.
- Dialog state and data are memory-only; guarded confirmation never retries writes.
  Server preview is advisory, and a network error after commit can be ambiguous.
- Demo is local simulation, not a backend-security proof. It validates lexical
  inputs, metadata, alias collisions and tab allowances; it has no live denylist.
- Metrics route budget increases 40 to 41 templates; calculated active-series bound
  remains below 2,000. No identity, alias, destination or title labels are added.

## Supporting changes outside the listed files

Explicitly approved by the user: app/services/reliability.py uses matched creation
route templates for /shorten and both bulk routes, normalizing trailing slash for
route matching. The existing 503 body/message/Retry-After is reused unchanged.
Case-mismatched unknown routes never execute creation. Tests in
 tests/test_bulk_links.py cover disabled/enabled creation, no writes, unaffected
GET/PATCH and near-miss paths. Import confirmation reads existing /status controls
and uses the same pause message; frontend/e2e/bulk-import.spec.ts tests no commit
request when disabled.

## Verification history and limitations

Initial backend gate hit sandbox socket restrictions; rerun with local socket
permission passed. Initial integration run had two new privacy-fixture failures
(missing required email), fixed before the final run. An intermediate command
named a nonexistent tests/test_reliability.py and collected no tests; the corrected
path is tests/test_free_tier_reliability.py. Initial browser fixtures omitted fake
CAPTCHA, and the dialog lacked focus return; both were fixed. An intermediate
full browser run had 134 passed, five failed, one skipped: two expected demo UTM
snapshot changes and three unchanged account/analytics assertions. All 23 account
and analytics tests passed on a separate rerun. Both runs remain recorded.

Local complete logs are /tmp/bulk-*.log, not committed build artifacts. Final
results are recorded below. No hosted smoke, real identity provider or live import
is claimed. The opt-in server exception fixture is not installed.

## Final gate results (current)

| Command | Actual result |
|---|---|
| make check | 778 passed, 42 deselected; Black/isort/Flake8/mypy and Prometheus checks; see /tmp/bulk-check-final.log |
| make test-integration | Exit 0: 806 passed, 14 deselected; coverage 94.62%, floor 93.6%; /tmp/bulk-integration-final.log |
| Strengthened PostgreSQL rollback test | Exit 0: 1 passed; --run-integration --no-cov; /tmp/bulk-pg-final.log |
| make frontend-check | Exit 0: npm ci, lint, 83 unit tests and TypeScript; /tmp/bulk-frontend-check-final.log |
| npm run build | First final attempt exit 1 at security advisory; identical retry exit 0; /tmp/bulk-build-final.log and /tmp/bulk-build-final-retry.log |
| make mcp-test | Exit 0: lint/types and 35 passed; /tmp/bulk-mcp.log |
| Changed-source Gitleaks | Exit 0, no leaks; no allowlist; /tmp/bulk-gitleaks.log |
| All Playwright, latest run | Exit 1: 139 passed, 1 failed, 1 skipped (41.1s); /tmp/bulk-all-browser-final.log |

The remaining browser failure is the unchanged analytics light-theme 320px assertion
immediately after setViewportSize. The 23-test account/analytics rerun passed, but
that does not erase the full-suite failure. A test-only expect.poll adjustment was
requested from the user before changing the out-of-scope assertion. No frontend
production layout/auth code was changed to hide it. Two intentionally changed
mobile demo snapshots were visually reviewed and updated for the UTM disclosure.
All six new bulk browser scenarios passed in the full run, including the creation
switch test. The skipped injected-server-error test remains unverified here.

The focused PostgreSQL command first omitted --run-integration and skipped one
test; it was corrected and rerun (1 passed). No skipped test was counted as passing.
