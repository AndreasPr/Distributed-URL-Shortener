# Step 15.13d — password-link verification

Date: 2026-12-03 (America/Chicago). Branch: step-15-13d-password-links, created
from fetched/up-to-date master fcc17bb. No dependency, real credential, live service,
CSP, cookie, plan, storage or deployment change. Nothing committed/pushed by this run.

## Step 0 baseline, before source edits

- Initial isolated build failed because Turbopack rejected a node_modules symlink
  outside its root, and printed the existing security advisory. Corrected the
  temporary copy to contain real dependencies; retry exited 0.
- Exact advisory: “Your version of Next.js is affected by a known security
  vulnerability.” Successful retry printed “This command is continuing after the
  upgrade reminder.” Installed Next.js remains 16.4.3. A retry does not resolve
  the advisory; no suggested upgrade command was executed or warning suppressed.
- All baseline Playwright: **140 passed, 1 skipped (41.6s), exit 0**. The previously
  reported analytics viewport test passed this run; no baseline flaky failure
  was observed. The skip is the pre-existing opt-in injected server-error fixture.
- Complete local records: /tmp/password-baseline-build.log,
  /tmp/password-baseline-build-retry.log, /tmp/password-baseline-e2e.log.

## Verified facts and corrections

- Resolver, positive cache lifecycle lookup, warning host/continue bypass, existing
  role/tenant checks, explicit export serializer and read-only exception confirmed.
- Correction: BulkRow **inherits URLCreate**; it is not independent. A before
  validator now rejects the password key even when null, before inherited parsing.
- warning_row previously omitted archived_at. It now rejects archived/protected
  rows before revealing the host, and locks the URL against concurrent edits.
- Warning continuation checks the row before its optional IP bucket: protected or
  missing links always get the same 404, even during rate-store failure. Expired
  warnings now return 410 before that optional failure; a valid unprotected warning
  still returns 503 when its trusted-IP limiter fails. Both cases are tested.
- Positive hits already reread lifecycle. Additionally every resolve caller now
  rereads lifecycle after single-flight, so a waiter cannot reuse stale protection.
  This adds narrow DB reads; one coalesced destination SELECT is not one total SQL
  SELECT. Cache counters/Redis command behavior otherwise remain unchanged.
- Existing /urls/status, list, detail and analytics remain authenticated. QR encodes
  only short URLs; platform admin inspection remains authorized. Export stays an
  explicit allowlist without hash fields.
- No existing password-hashing package was added; scrypt is standard library.
  Alembic head was 0010 and is now 0011. Existing GET /unlock aliases still resolve;
  new aliases named unlock are refused (tested). No live database alias scan claimed.
- Expiry is checked before and after the existing best-effort click publisher.
  The post-publication guard preserves the existing expiry-boundary regression test.
  Residual boundary: if expiry passes during publication, the response is 410 but
  an event may already have been enqueued; that event cannot be retracted.

## Implementation and measured choices

- No cookie/token: 307 prompt, public password POST, full policy recheck, then validated
  browser navigation. Prompts and rejected password/policy checks record no click (expiry/publication
  boundary noted above). Suspicious protected links
  return 451 review_required until admin allow; no warning bypass.
- Fixed scrypt N=32768, r=8, p=1, random 16-byte salt, 32-byte key, 64 MiB maxmem.
  One real verification measured **58.01 ms**, below the rough 100–300 ms target.
  Parameters were not changed to manufacture the target. Semaphore maximum two,
  nonblocking admission; saturation 503. Versioned hash and constant-time compare.
- Redis atomic per-code escalation and fixed-minute global cap, no local fallback.
  Chosen detail: counter generation includes a digest of the stored-hash generation
  to isolate old in-flight failures; counter history expires after 24 idle hours.
  Editing a password requires successful old-counter clearing before DB commit.
- The creation flag only gates set/change, preserving removal and unlocking existing
  links. No new plan/entitlement policy. Every set creates a new salt, including
  resubmission of the same password.
- UI clears password state after attempts, does not store it or put it in a URL,
  and exposes distinct error/countdown states. Demo refuses protection locally.
- Two 390px demo screenshots intentionally change for the required real-workspace
  notice; light/dark images were visually inspected before updating snapshots.

## Test map

| Requirement | Executable evidence |
|---|---|
| Migration preserves old rows, downgrade, RLS | tests/integration/test_link_passwords.py::test_password_migration_existing_rows; existing model-schema checks |
| KDF roundtrip/salts/format/compare/Unicode bounds | tests/test_link_passwords.py::test_hash_roundtrip_salts_format_compare_and_bounds |
| Bounded KDF concurrency | test_semaphore_saturation |
| Lockout escalation/cap/reset/global admission/Redis failure | test_lockout_math_cap_reset_generation_and_global; integration test_real_redis_password_lifecycle and test_unlock_redis_outage_fails_closed_with_real_client |
| Cold/warm/new-password/warning bypasses | test_cold_warm_new_password_and_warning_bypasses; test_lifecycle_rechecked_after_shared_load; test_protected_warning_returns_missing_even_if_ip_bucket_is_unavailable |
| Missing/deleted/archive/expiry/block/deny/review/allow | test_precedence; test_review_required_then_allow_block; test_missing_dummy_locked_no_hash_readonly_and_redis_down |
| Own/other workspace, user/key scopes and roles | parametrized test_password_edit_authorization; test_cross_tenant_flag_and_privacy; existing tenancy suite |
| No hash in serializers/exports/audit/errors | test_cold_warm_new_password_and_warning_bypasses; test_cross_tenant_flag_and_privacy; test_password_validation_and_database_errors_are_safe |
| Real emitted HTTP/service spans, logs and metric labels | tests/test_trace_privacy.py::test_password_routes_never_export_secret (sentinel password/hash scan, PrivacySpanProcessor) |
| Defaults and invalid limits, safe config errors | test_password_settings_defaults; parametrized test_settings_fail_safely |
| Bulk rejects password and keeps original quotas/atomicity | hash/bounds test; unchanged tests/test_bulk_links.py and integration/test_bulk_links.py |
| Browser password/redirect validation and /s passthrough | frontend/tests/link-password.test.cjs |
| Browser states/create/edit/confirm/viewer/demo/QR/phone/light-dark axe | frontend/e2e/password-links.spec.ts (14 tests) |

## Supporting changes outside the listed files

Explicitly approved by the user before editing:

- **app/core/config.py lines 50–67**: only PASSWORD_LINKS_ENABLED, failure threshold,
  initial/max delay, global minute cap and concurrency. Bounded positive integers,
  fixed KDF memory parameters, safe error without submitted values. Tests above
  exercise defaults, bad ranges and a nonnumeric secret sentinel.
- **app/observability/cloud_metrics.py lines 19–20**: comment and MAX_ROUTES 41→42,
  only after test_cardinality_budget_with_real_sdk_and_adversarial_paths failed at
  tests/test_cloud_observability.py with `assert 42 <= 41`. Current 42 routes plus
  other yield **1,967 series**. The existing `< 2000` assertion, labels, buckets and
  all other limits stay unchanged. Added exact 42/1967 assertions in that test.

ADR 0059 records both approved supporting changes. New password modules/pages and
requested behavior tests are feature implementation, not unrelated supporting work.

## Gate results and honest history

Complete local command outputs are retained in /tmp/password-*.log (not committed
build artifacts). Early gates caught a stale migration-head assertion, three old
lifecycle/serializer test expectations, line-length issues, and the route budget;
these were corrected. A warning-rate-store test was updated to verify the intentional
lifecycle-first precedence plus the still-failing unexpired rate-store case.
Initial new browser tests had ambiguous alert/status selectors matching Next's route
announcer, and sampled pending requests from the prior page during a demo transition;
selectors and fixture synchronization were corrected. No runtime retry or guard was
removed to hide these failures. The first all-browser run had 151 passed, two expected
snapshot failures, one skipped; visually reviewed snapshots were then updated.

| Check | Result |
|---|---|
| Baseline build | Corrected temporary dependency copy: exit 0; security advisory remains |
| Baseline all Playwright | Exit 0: 140 passed, 1 skipped |
| New hash measurement | 58.01 ms, one verification, real hashlib.scrypt |
| Focused PostgreSQL/Redis migration/Lua | Initial exit 0: 2 passed; expanded outage/anonymous checks included in final integration gate |
| Frontend lint / standalone tsc / npm test | Exit 0 / 0 / 0; 86 tests passed |
| make frontend-check | Exit 0: locked install, lint, 86 tests, TypeScript |
| Production build | Exit 1 on existing advisory; identical retry exit 0, /tmp/password-build-retry.log |
| All final Playwright | Exit 0: 154 passed, 1 skipped (44.2s), /tmp/password-browser-all-final.log |
| make mcp-test | Exit 0: lint/types and 35 passed, /tmp/password-mcp.log |
| Changed-source Gitleaks | Exit 0, no leaks, no allowlist, /tmp/password-gitleaks.log |
| make check | Exit 0: Black/isort/Flake8/mypy; 811 passed, 45 deselected; 94.43% coverage; 22 Prometheus rules and rule tests passed; /tmp/password-check-final-success.log |
| make test-integration | Exit 0: 842 passed, 14 deselected, 3 warnings (95.39s); coverage 94.65% exceeds 93.6% floor; /tmp/password-integration-completed.log |

One gate reached 809 passing unit tests then Docker was unavailable for Prometheus
(exit 125, overall make exit 2). Docker Desktop was restarted; subsequent results
are recorded rather than treating this blocked attempt as passing.

Not claimed: hosted Render/Vercel deployment, live /s behavior, real Supabase tests,
formal constant-time network behavior, or a resolved Next.js advisory. The opted-out
server-error injection test remains unverified here; optional Kafka is not part of
this feature gate. No manual data migration is required by normal Alembic startup,
but deploying this branch still requires rebuilding the API/frontend. Downgrade
removes protection and must not run while protected links are served.

Final reruns also caught the removed post-publication expiry guard; it was restored
and the pre-existing expiry regression passes. One sandboxed attempt failed on
localhost socket permissions (802 passed, 4 failed, 5 errors); the successful
`make check` above ran with local socket/Docker access. This was not a test waiver.

## Changed-file inventory

- alembic/versions/0011_link_passwords.py
- app/api/routes.py
- app/api/trust.py
- app/core/config.py
- app/middleware/hardening.py
- app/models/url.py
- app/observability/cloud_metrics.py
- app/repositories/url_repository.py
- app/schemas/url_schema.py
- app/services/link_passwords.py
- app/services/reliability.py
- app/services/url_service.py
- docs/adr/0059-password-protected-links.md
- docs/api-changes.md
- docs/claims.md
- docs/design-password-links-verification.md
- docs/design-port-plan.md
- docs/threat-model.md
- frontend/app/unlock/[code]/page.tsx
- frontend/components/AppShell.tsx
- frontend/components/EditLinkDialog.tsx
- frontend/components/LinkDetail.tsx
- frontend/components/PasswordField.tsx
- frontend/components/QrDialog.tsx
- frontend/components/ShortenForm.tsx
- frontend/components/URLTable.tsx
- frontend/components/UnlockPage.tsx
- frontend/e2e/password-links.spec.ts
- frontend/e2e/public.spec.ts-snapshots/demo-dark-390.png
- frontend/e2e/public.spec.ts-snapshots/demo-light-390.png
- frontend/lib/api.ts
- frontend/lib/demo-api.ts
- frontend/lib/link-password.ts
- frontend/lib/workspace-settings.ts
- frontend/tests/link-password.test.cjs
- tests/integration/test_link_passwords.py
- tests/integration/test_redis_postgres.py
- tests/test_cache_strategy.py
- tests/test_cloud_observability.py
- tests/test_link_passwords.py
- tests/test_migrations.py
- tests/test_tenancy.py
- tests/test_trace_privacy.py
- tests/test_trust_controls.py
- tests/test_url_service.py

Final documentation check: 104 local links resolve; git diff --check passes.
Final redacted changed-file Gitleaks scan: exit 0, no leaks, no allowlist.

Additional real-PostgreSQL stampede check: exit 0, 1 passed (4.93s),
/tmp/password-stampede.log; one destination load plus fresh lifecycle checks.
