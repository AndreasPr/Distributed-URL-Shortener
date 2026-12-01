# Trust, legal and system UI verification

Date: 2026-11-30. Branch: step-15-12i-trust-legal-system, created from fetched,
up-to-date master. No backend, dependency, storage, auth rule or CSP edits.

## Verified facts and correction

- Review queue uses listFlagged(offset), 50 rows, and reviewFlagged(allow|block).
  Backend routes use require_platform_admin; review returns 204 or 404 "Verdict
  not found". Demo continues to use DemoAPIClient in memory.
- Warning GET and Continue both check policy. **Correction:** GET returns
  short_code as well as host/reasons. The UI deliberately consumes only host/reasons.
  Continue returns redirect_url and can reject with 451/410/404.
- Reports require category and a verified Turnstile token; 202 is real API success,
  with 404 for missing/deleted links and 429/Retry-After. Real CORS exposes Retry-After.
- Terms/privacy/abuse had legacy mains and template disclaimers. Their existing
  text is preserved verbatim. ABUSE_CONTACT_EMAIL remains server-only and the
  unset-mailbox message remains unchanged.
- No custom not-found/error/global-error pages existed. proxyShort returned empty
  error bodies. No existing unit test asserted an empty error body; the compatibility
  tests added here prove non-HTML and old single-argument callers remain empty.
- AppShell's public lists already cover legal/warn/report. Existing CSP permits
  inline styles, but proxy HTML intentionally uses neither styles nor scripts.

## Decisions and scope

Review decisions name the code and consequence in Radix dialogs. Only the pending
row is disabled; other rows can still be reviewed. Pagination steps back after a
successful decision empties a later page. Shared /me and server 403 both gate the
real queue. No user-suspension, denylist or report-history controls were added.
Destinations remain escaped text. Models are shown only when provided.

Warning errors are fixed messages for blocked, expired and unavailable, regardless
of upstream details. Continue is explicit and validates http/https with no URL
credentials. Report keeps the widget re-key/token-clear finally block on every
attempt; browser tests mock CAPTCHA only in the test environment.

LegalPage changes layout only. Proxy HTML is fixed text, preserves statuses and
Location/Retry-After, and uses no-store. Direct API-origin JSON errors are unchanged.
System boundaries never render error.message, stacks or digests. Global error
renders its own html/body and local styles/font. See ADR 0055.

The user explicitly authorized the marker-based AppShell exception and two initial
request guards. Exact changes:

| File | Changed lines | Purpose |
| --- | --- | --- |
| frontend/components/AppShell.tsx | 45; 58–65; 68 | Import helper, observe actual 404 marker lifetime, bypass shell/provider |
| frontend/components/WorkspaceIdentity.tsx | 2; 26 | Import helper and guard initial /me only |
| frontend/components/WorkspaceSwitcher.tsx | 2; 21 | Import helper and guard initial /workspaces only |

Only app/not-found.tsx sets the marker. It is a DOM attribute, removed with the
page, never a stored flag or path/query-derived value. Context is not fabricated;
the provider is absent on 404 and starts normally after leaving it. Existing
public/protected lists, redirects, switchTo and refresh implementations are unchanged.

## Tests and evidence

- short-link.test.cjs: all four HTML error statuses, empty non-HTML/legacy bodies,
  exact Location and Retry-After, no upstream/code reflection, invalid code and
  missing-origin behavior, empty 307 responses.
- system-pages.test.cjs: error/global-error fixed copy, retry wiring, no private
  message/stack/digest in markup, own html/body, marker emitted only by not-found.
- trust.spec.ts: named Allow/Block confirmations, independent row busy state,
  pagination/step-back, identity/server denial, report success/404/429 and fresh
  CAPTCHA tokens, Continue success/error statuses, 404 without workspace requests,
  navigation back to authenticated dashboard, unchanged signed-out guards.
- Axe checks both themes at desktop and 360px for flagged/report/warn/terms/privacy/
  abuse/404, with horizontal-overflow assertions. Existing demo/auth suites remain.
- public.spec.ts now expects v2 for privacy only. The four updated baselines are
  privacy-light-1280.png, privacy-light-390.png, privacy-dark-1280.png and
  privacy-dark-390.png. Demo snapshots are unchanged. Mobile privacy was visually
  inspected; the magenta strip is the pre-existing dynamic health-banner mask.
- The committed system-error.spec.ts uses an opt-in runtime fault fixture. The
  route exists only in the isolated temporary build, never in the shipped app:
  /fixture-system-error throws a fixed test sentinel.
  It exercises the actual Next error boundary and Try again without displaying the
  sentinel. Global-boundary privacy is component-tested, not a live root-layout crash.
  Without SYSTEM_ERROR_FIXTURE=true, this one browser test explicitly skips; the
  component privacy tests always run. This run enabled it, so it was exercised.

## Execution record

Checks use /private/tmp/trust-browser/frontend with fake loopback identity/API
settings; no real .env files were copied. No live provider, CAPTCHA or deployment
claims are made. Final command results and local log locations follow below.


To reproduce the runtime boundary test, use a disposable frontend copy with the
same fake identity/API settings as the browser suite, then **in that copy only**:

```bash
mkdir -p app/fixture-system-error
cp e2e/fixtures/system-error-page.tsx app/fixture-system-error/page.tsx
npm run build
SYSTEM_ERROR_FIXTURE=true npm run test:e2e -- --workers=2 --reporter=list
```

Never copy the fixture into the actual app tree or deploy it. The fixture contains
only a fixed exception sentinel; no key, token, real endpoint or private data.

### Results (2026-11-30)

| Command/check | Exit | Actual result |
| --- | --- | --- |
| `make check` | 0 | 726 passed, 39 deselected; 94.02% coverage; mypy 93 files; 22 Prometheus rules and rule tests passed |
| `make frontend-check` | 0 | Clean install, lint, 59 unit tests, TypeScript passed |
| `make mcp-test` | 0 | 35 passed; formatting, lint and mypy passed |
| `npm run lint` | 0 | No warnings/errors |
| `npx tsc --noEmit` | 0 | No diagnostics |
| `npm test` | 0 | 59 passed, 0 failed |
| `npm run build` (isolated fake environment) | 0 | Production build completed, including the temporary error-boundary fixture |
| 404 navigation regression repeated five times | 0 | 5 passed (8.9s) |
| Legal-body comparison with HEAD | 0 | Terms, privacy and abuse body text unchanged verbatim |

Actual output excerpts:

```text
TOTAL                                       3979    238  94.02%
726 passed, 39 deselected, 2 warnings in 73.36s
SUCCESS: 22 rules found
35 passed in 4.47s
# pass 59
# fail 0
5 passed (8.9s)
```

Local complete logs (temporary, not committed): `/tmp/trust-make-check.log`,
`/tmp/trust-frontend-final.log`, `/tmp/trust-mcp.log`, `/tmp/trust-final-lint.log`,
`/tmp/trust-final-types.log`, `/tmp/trust-unit-final.log`,
`/tmp/trust-build-final.log`, `/tmp/trust-404-repeat.log` and
`/tmp/trust-e2e-complete.log`.

Earlier checks were not all green: the initial unit mock export was corrected;
privacy baselines and intentionally changed permission copy were updated; the
mock report response now exposes Retry-After as the real API does. A 404 test
initially counted unfinished requests from its preceding login; it now waits for
that identity to load before recording unknown-page requests. Earlier full runs
also hit unchanged account-key request-count and analytics viewport assertions;
focused unchanged reruns passed (analytics five times). No unrelated production
or test behavior was changed to hide those failures.

A sandboxed browser invocation could not bind a loopback port (exit 1); it was
rerun with local-server permission. Some build attempts completed compilation but
exited 1 at Next.js's security-upgrade prompt; the recorded successful build is
exit 0. The installed Next.js security advisory remains unresolved: this task
forbids dependency upgrades. A passing build is not a claim that advisory is fixed.
No live Turnstile, Supabase, Vercel or hosted proxy behavior was verified. The
root global-error boundary is component-tested; only the ordinary error boundary
was triggered in the browser fixture.

### Changed-file summary

- UI: flagged page, TrustPages, shared LegalPage and three legal pages;
  SystemPage plus Next not-found/error/global-error.
- Proxy: lib/short-link.ts and app/api/short/[code]/route.ts.
- Approved shell exception: AppShell, WorkspaceIdentity, WorkspaceSwitcher and
  lib/system-page.ts; exact lines are listed above and in ADR 0055.
- Tests: trust/demo/auth/public browser suites, opt-in system-error fixture/test,
  short-link and system-page unit suites, four privacy snapshots only.
- Documentation: this record, ADR 0055 and design-port-plan.md.

No backend, dependency, environment, authentication policy, CSP or demo-router
change was made. No files were staged or committed by this task.

Final complete browser suite:

```text
SYSTEM_ERROR_FIXTURE=true npm run test:e2e -- --workers=2 --reporter=list
118 passed
Exit status: 0
```

This includes the shell, design, public, auth, demo, trust, account/key,
workspace/member/audit, analytics, reliability and injected error-boundary tests.
The final run had no failed or skipped tests. Earlier failures above remain
recorded rather than being presented as an uninterrupted clean run.
