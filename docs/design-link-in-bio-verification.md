# Link-in-bio verification — step 15.13g

Started 2026-12-08 (America/Chicago), branch step-15-13g-link-in-bio from
freshly fetched master 494a983. Local implementation and validation recorded below (completed 2026-12-09).

## Step 0 baseline

Before application changes: production build exit 1 on existing Next.js advisory;
unchanged retry exit 0. No dependency change or advisory suppression.
Full Playwright: 168 passed, one existing skip, one failure (49.7s), exit 1.
Existing password-links viewer/demo test observed one API request instead of zero.
Account /me request-count and 320px analytics assertions passed this run (zero
failures in one full baseline run). No existing assertions changed.
Logs: /tmp/bio-baseline-build.log, /tmp/bio-baseline-build-retry.log,
/tmp/bio-baseline-e2e.log. Fixture-only build in /private/tmp/bio-baseline.

## Request-path review

proxy.ts only invokes Supabase for protected routes or /login. /bio is public;
no proxy or CSP changes required. AppShell's legacy public header mounts
SessionLink (Supabase getUser and auth subscription), so the approved bio branch
omits it and WorkspaceIdentity/WorkspaceSwitcher. Global Providers mounts
ReliabilityBanner (health/status polling), next-themes, TooltipProvider and Sonner.
The approved banner exemption prevents subscription as well as polling.
Fonts are local bundled assets. Public data fetch forwards no browser cookies or authorization and accesses only
the public bio API. The fake API rejects credentialed bio requests; production
browser tests cover both signed-in and signed-out visits.

## Supporting changes outside the listed files

- frontend/components/ReliabilityBanner.tsx: approved public-bio-only exemption.
- frontend/components/AppShell.tsx: approved static public-bio branch; all existing
  routes, SessionLink and authentication rules unchanged.

## Verified facts and corrections

The metrics gate counts unique path templates, not methods. Baseline allowance 45,
four boundaries, 1,872 series; two templates produce 47 and 1,952. No bucket change.
The original gate failed `assert 47 <= 45` before the approved allowance update.
The prototype themes use Tailwind utility strings plus accent hex values rather
than a complete CSS-variable map; theme IDs are retained with local fixed CSS.


## Final behavior and evidence

- Migration 0014 adds bio_pages and bio_links, RLS and grants revocation. Real
  PostgreSQL verifies upgrade/downgrade with existing URL data and schema parity.
  Creator is nullable UUID without a foreign key; existing startup migration paths
  apply the new head automatically (no manual migration step added).
- Save uses existing URLCreate, destination_denied, creation_user,
  consume_creations, enqueue_created and probation. It locks user then workspace;
  real PostgreSQL concurrent saves cannot exceed the daily cap. Late failures,
  including preparing the response, roll back URL/page/outbox/quota/audit rows.
- Tests cover malicious destinations, reserved/case-normalized handles, generic
  collision errors, roles, tenant mismatch, verified creator keys, lifecycle
  hiding, password hash preservation, draft/publication flags, Redis outage and
  global cap, approximate view keys/expiry, and CLI audit/redaction.
- Public output excludes destinations and identities. Existing redirect code
  retains password/warning behavior. Trace tests instrument both new templates,
  including rejected input, with private sentinels and inspect spans/logs/audits.
- The creator status check hides suspended/deleted users without mutating pages;
  unsuspension restores them. Export includes only that creator's presentation.
  Purge deletes sole-owner pages or retains shared pages unpublished with null
  creator; later owner/admin save adopts them. Existing link/audit cleanup remains.
- Public browser tests prove same-origin-only requests, no /me or /status, signed
  in and out; real 404 for unknown handles, noindex/no-store and nonce CSP; report
  links; light/dark axe and phone width. Existing /warn retains session behavior.
- Editor tests cover creation, edits, keyboard reorder, publication, unpublication,
  deletion, plan error, readonly viewer/member, local Sample and accessibility.
  The demo adds only `/demo/app/bio`, with the public renderer as its live preview.

## Additional supporting changes outside the listed files

- `app/services/data_rights.py` and `tests/test_bio_pages.py`: approved export and
  shared-page-safe purge, with suspension/unsuspension and idempotence tests.
- `frontend/next.config.js`: approved bio-only noindex/no-store headers; existing
  proxy supplies no-referrer and CSP. Identical `/s/:code` rewrite matches unchanged
  vercel.json (unit parity assertion). No existing /s page was present to shadow.
- `frontend/e2e/identity_provider.py`, `https_fixture.py`, `bio-proxy.spec.ts`:
  public fixture and isolated, random-port HTTPS stand-in. A short-lived certificate
  is generated at runtime, trusted only by a child Next process through
  NODE_EXTRA_CA_CERTS and removed on shutdown. No system trust or TLS bypass.
  `playwright.config.ts` needed no change: the special spec owns its child servers.
- `frontend/components/WorkspaceUsage.tsx`: only the import and declaration-label
  expression changed. Enforced entries show `Enforced`; false/unknown keeps exact
  prior `planned, not enforced`. Unit test covers enforced, planned and unknown.
  The old sample assertion now requires only link_in_bio_pages to be enforced;
  no existing label text assertion existed. Public Free copy reads the generated
  catalog; demo sample also uses that catalog. No handwritten planned-bio claim
  remained in these frontend sources. Existing meters/cards/buttons are unchanged;
  the requested two new meters raise the E2E expected total from five to seven
  (the light/dark assertion and demo assertion in entitlements.spec.ts).
- Existing VM API test loaders gained only the new bio import; assertions unchanged.
  Migration head/model inventories and feature registry counts include the new
  tables/flag. No authentication rules, proxy.ts, SessionLink, CSP or dependency
  versions changed.

The local /s rewrite and unchanged Vercel rule have the same target, not each
other: no rewrite loop. Production tests verify 307/Location, existing HTML 404,
no Set-Cookie and rejection of HTTP upstreams. This tests a local stand-in only,
not live deployment behavior. Existing 410/451/503 proxy code is untouched.

## Validation record

Commands use CPython 3.11.14 and Node 22.23.4. Browser builds use a private temporary
copy without real environment files and the existing fake identity provider.
Full logs are local `/tmp/bio-*.log`; excerpts and exit statuses follow.

| Check | Actual result | Exit | Complete local record |
|---|---|---|---|
| `make frontend-check` (npm ci, lint, unit tests, tsc) | 99 passed, 0 failed; lint/types passed | 0 | `/tmp/bio-frontend-check.log` |
| `npm run build` final unchanged retry | Production build completed; /bio/[handle] and /app/bio emitted | 0 | `/tmp/bio-build-finish-retry.log` |
| `make test-integration` | 956 passed, 14 deselected, 3 warnings; 94.43% coverage | 0 | `/tmp/bio-integration-complete.log` |
| Additional collision/counter tests | 60 bio unit tests passed | 0 | `/tmp/bio-final-unit.log` |
| `make mcp-test` | 35 passed; MCP lint/types passed | 0 | `/tmp/bio-mcp-final.log` |
| Changed-file Gitleaks scan | no leaks found | 0 | `/tmp/bio-gitleaks-changes.log` |

Failures preserved, not hidden:
- Initial final make check inside the sandbox: exit 2, four failures and five
  setup errors from `PermissionError` binding loopback HTTP fixture sockets.
  Re-run with socket permission is recorded below; no test was disabled.
- Next.js 16.4.3 advisory interrupted multiple build attempts (exit 1); unchanged
  retry succeeded. No dependency upgrade, advisory bypass or suppression added.
  This successful build does not resolve the existing dependency advisory.
- First final browser run: 179 passed, one skipped, four failed (exit 1).
  The new bio alert selector also matched Next's route announcer; scoped to main.
  Three existing entitlements cases expected five meters; updated to seven for
  the two explicitly required bio meters. No baseline flaky assertion was edited.

## Limits

No live Render/Vercel/Supabase verification, external calls, paid resources or
production credentials. No unique-human view analytics, uploads, page-report
table or indexing approval. No claim of verified profile identity. Runtime views
can be lost on Redis restart; quotas and URL state remain in PostgreSQL. Existing
Next advisory remains a separate dependency issue. Nothing staged or committed.


Final backend gate (`/tmp/bio-check-final.log`, exit 0):

```text
919 passed, 53 deselected, 2 warnings in 84.34s
Checking rules/slo.yml
  SUCCESS: 22 rules found
  SUCCESS
```

Black, isort, full Flake8 and mypy passed in that gate. The integration run above
preceded the last two added collision/counter unit cases; both passed in the
60-case focused run and in this 919-test gate. No application change followed
that integration run.

The second full browser run (`/tmp/bio-e2e-final.log`) had 182 passed, one skipped,
one failure, exit 1: unchanged account-keys "permissions explain denial: member"
observed two /me calls instead of one. It is the previously documented intermittent
assertion; no auth/identity code or that test changed. All new bio cases passed.
The first full changed-code run had no account or analytics-width failure.


Final confirmation (`/tmp/bio-e2e-confirm.log`, exit 1):

```text
1 failed: e2e/password-links.spec.ts:33:5
  viewer has no password controls and demo remains memory only
1 skipped
182 passed (57.2s)
```

This is the same extra-API-request assertion seen in the pre-change baseline.
All 14 new bio/proxy scenarios passed in both final runs. The account /me test
failed once in three changed-code full runs (zero in the single baseline run);
the 320px analytics assertion failed zero times across those four full runs.
Password-demo failed once in three changed-code runs and in the baseline run.
No retries were hidden, and the complete browser gate is **not green**. These
previously documented intermittent tests remain unchanged and require separate
investigation; this branch does not claim to fix them.

Final standalone frontend lint, tsc and unit checks also passed (99 tests,
zero failures; `/tmp/bio-lint-complete.log`, `/tmp/bio-types-complete.log`,
`/tmp/bio-unit-complete.log`, exit 0). Documentation local-link validation and
`git diff --check` passed. No dependency version, real .env, certificate, key,
database, build artifact or secret-scanning allowlist was added.

## Changed-file inventory

- `alembic/versions/0014_bio_pages.py`
- `app/api/routes.py`
- `app/api/workspaces.py`
- `app/cli.py`
- `app/core/config.py`
- `app/models/trust.py`
- `app/observability/cloud_metrics.py`
- `app/services/bio_pages.py`
- `app/services/data_rights.py`
- `app/services/entitlements.py`
- `app/services/feature_flags.py`
- `docs/adr/0062-link-in-bio.md`
- `docs/api-changes.md`
- `docs/claims.md`
- `docs/design-link-in-bio-verification.md`
- `docs/design-port-plan.md`
- `docs/hosting-runbook.md`
- `docs/runbook.md`
- `docs/threat-model.md`
- `frontend/app/app/bio/page.tsx`
- `frontend/app/bio/[handle]/page.tsx`
- `frontend/app/bio/not-found.tsx`
- `frontend/app/bio/page.tsx`
- `frontend/app/demo/[[...path]]/page.tsx`
- `frontend/app/globals.css`
- `frontend/components/AppShell.tsx`
- `frontend/components/BioEditor.tsx`
- `frontend/components/PublicBio.tsx`
- `frontend/components/ReliabilityBanner.tsx`
- `frontend/components/WorkspaceUsage.tsx`
- `frontend/e2e/bio-proxy.spec.ts`
- `frontend/e2e/bio.spec.ts`
- `frontend/e2e/entitlements.spec.ts`
- `frontend/e2e/https_fixture.py`
- `frontend/e2e/identity_provider.py`
- `frontend/lib/api.ts`
- `frontend/lib/bio-validation.json`
- `frontend/lib/bio.ts`
- `frontend/lib/content/public-pages.ts`
- `frontend/lib/demo-api.ts`
- `frontend/lib/entitlements.ts`
- `frontend/lib/plan-catalog.json`
- `frontend/lib/workspace-settings.ts`
- `frontend/next.config.js`
- `frontend/tests/api.test.cjs`
- `frontend/tests/bio.test.cjs`
- `frontend/tests/bulk-import.test.cjs`
- `frontend/tests/demo-api.test.cjs`
- `frontend/tests/entitlements.test.cjs`
- `frontend/tests/link-management.test.cjs`
- `frontend/tests/load-bio.cjs`
- `tests/integration/test_bio_pages.py`
- `tests/integration/test_entitlements.py`
- `tests/integration/test_redis_postgres.py`
- `tests/test_bio_pages.py`
- `tests/test_cloud_observability.py`
- `tests/test_entitlements.py`
- `tests/test_feature_flags.py`
- `tests/test_migrations.py`
- `tests/test_trace_privacy.py`

## Follow-up: Settings theme hydration

The reported /settings warning came from next-themes resolving a saved preference
on the browser while server output had all aria-pressed values false. The narrow
fix in frontend/app/settings/page.tsx uses a useSyncExternalStore server snapshot
before exposing the selected state. No warning suppression, new storage or theme
behavior change. This supporting fix was requested through the reported failure.
frontend/e2e/settings-hydration.spec.ts tests all three stored preferences, no
hydration console errors, and switching/persisting the selection.

Actual checks: make frontend-check exit 0 (99 unit tests, lint and tsc passed);
production build exit 1 on the existing advisory, unchanged retry exit 0;
focused Playwright: 3 passed (6.8s), exit 0. Complete local logs:
/tmp/settings-hydration-check.log, /tmp/settings-hydration-build.log,
/tmp/settings-hydration-build-retry.log, /tmp/settings-hydration-browser.log.
This trace concerns Settings rendering; it does not establish a failed bio save.

## Follow-up: browser PUT preflight

Manual testing exposed a missing method in the assembled API CORS policy:
OPTIONS requested PUT, but allow_methods contained only GET/POST/PATCH/DELETE/
OPTIONS. The browser rejected the save before sending PUT. app/main.py now adds
PUT without widening origins, headers or credentials. The assembly assertion and
tests/test_app_assembly.py cover the actual bio preflight with Authorization,
Content-Type and X-Workspace-ID and verify that an untrusted origin still fails.
Mocked browser API responses did not exercise the real backend CORS middleware;
this real assembled-application regression closes that testing gap. No real
bearer token from diagnostics is stored in the repository or test fixtures.

CORS follow-up results: focused assembly suite 20 passed, 1 skipped (Docker-only
check), exit 0; full make check 921 passed, 53 deselected, 2 warnings in 77.19s,
exit 0, with lint/types and 22 Prometheus rules successful. Logs:
/tmp/bio-cors-focused.log and /tmp/bio-cors-check.log. Existing containers require
an API image rebuild/recreation before the new allowed method takes effect.
