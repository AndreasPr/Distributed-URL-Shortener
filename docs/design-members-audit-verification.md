# Workspace, members and audit UI verification

Date: 2026-11-28; teardown follow-up verified 2026-11-29. Branch: step-15-12h-workspace-members-audit.
Base: master at 22d758f, fast-forwarded from origin before creating the branch.

## Rechecked contracts

The supplied facts match the implementation. Relevant qualifications are noted
below; no backend permission or status was changed.

| Contract | Evidence |
| --- | --- |
| /me exposes user_id, workspace_id, role, email_verified, platform_admin | app/api/workspaces.py: me |
| Workspace list includes id/name/slug/plan/created_at; creation requires current-workspace owner permission | workspaces/create_workspace; app/api/principal.py ROLE_PERMISSIONS |
| Slug: 3–100 lowercase ASCII letters/digits, single internal hyphens; duplicate 409 | WorkspaceCreate; create_workspace IntegrityError |
| Creation additionally requires a human Principal and active user | create_workspace; existing mutation verification guard |
| Member read is workspace-scoped and available to all roles | members/workspace_for; permission workspaces:read |
| Owner-only member changes; last-owner 409; removal revokes creator keys | change_member; tests/test_tenancy.py and tests/test_auth_alignment.py |
| Pending invite has email/role/created_at, no id; duplicate 409 | members/invite |
| Audit requires keys:manage, limit 1–100, default 50 | app/api/trust.py: workspace_audit |
| Audit rows contain id/action/actor_id/target/created_at | workspace_audit; app/models/trust.py |
| Known action vocabulary matches the requested eight actions | app/services/trust.py; workspaces.py; routes.py; trust.py |
| Naive timestamps are interpreted as UTC | existing link-dates.timestamp and key-dates.formatKeyDate |

As before, role permissions on API-key Principals are also constrained by scopes.
Member identity disclosure checks Principal.allows("keys:manage"), not role alone.

A search of app/ for WorkspaceInvite found only its model, workspace routes and
data-rights cleanup. There is **no invitation acceptance, cancellation or email
sending flow**. The UI explicitly says invitations are recorded, no email is sent,
and acceptance is unavailable. It does not offer cancellation.

## Changes and decisions

- The only application backend change is an outer join to User in member listing,
  adding nullable email/display_name for keys:manage callers. Member/viewer fields
  remain null. Workspace boundaries and all old fields/statuses are unchanged.
- /app/settings/members and /app/settings/audit are authenticated routes;
  /app/members redirects to the members settings page. SettingsNav adds only these
  links in real mode; demo stays Appearance-only.
- Controls use shared WorkspaceIdentity, never a role from a member row. Owner
  confirmations identify self-actions, preserve server conflict messages and
  refresh list/identity. Removed-row focus returns to the heading. Self-removal
  reloads available workspaces without the stale selection and explains lost
  access if no workspace is available.
- Audit names resolve only from the current member list. Former/missing actors
  remain explicit, and key/link targets stay in their own namespaces. Unknown
  actions display their raw text safely. A member-list failure does not hide an
  otherwise successful audit result.
- Workspace creation reuses the existing switchTo path. Slug suggestions are
  ASCII-only; users can edit them. The server remains authoritative for conflicts.
- The checklist stays in memory, resets when workspaces change and removes the
  impossible create step for viewers with an explanatory message.
- Existing members(id): Promise<unknown> is deliberately unchanged; consumers
  use the new MembersResponse interface. New real-client methods are typed.
  No demo-client methods, dependencies, storage, CSP or authentication changes.

## Test coverage

- tests/test_tenancy.py: all four roles' member identity fields; limited API-key
  scopes; workspace 404; exact last-owner message and existing mutation matrix.
- tests/test_auth_alignment.py: removal still revokes the creator's keys and
  removes membership.
- frontend/tests/workspace-settings.test.cjs: slug suggestion/validation, server
  email grammar, known/unknown audit labels and target namespaces.
- Existing frontend/tests/key-dates.test.cjs: UTC under multiple browser zones,
  offset handling and invalid dates.
- frontend/e2e/members-audit.spec.ts; frontend/e2e/analytics-detail.spec.ts: owner invite/change/remove/cancel/focus,
  last-owner conflict, admin read-only members plus audit, member/viewer denial,
  workspace page reset, creation/conflict/switch, explicit errors/retry,
  self-demotion/self-removal, onboarding reset and viewer explanation.
- Axe WCAG A/AA checks cover both new pages in light/dark at 1280px and 360px;
  phone tests also check horizontal overflow. Dialogs reuse Radix trapping/Escape.
- Full existing browser suite covers retained auth, demo, public, shell, links,
  analytics, account/keys, reliability and trust flows.

## Execution record

Tests use a temporary
frontend copy with fake loopback identity/API settings, not real .env files.
No live Supabase, email delivery or invitation acceptance is claimed.


| Command | Result | Exit |
| --- | --- | --- |
| make check | 726 passed, 39 deselected; 94.02% unit coverage; lint/types and Prometheus rule checks pass | 0 |
| make frontend-check | npm ci, lint, 51 Node tests and tsc pass | 0 |
| npm run lint (final source) | No warnings/errors | 0 |
| npx tsc --noEmit (final source) | No errors | 0 |
| npm test (final source) | 51 passed | 0 |
| npm run build (isolated fixture settings) | Compiles/builds; existing Next.js advisory warning remains | 0 after retry |
| npm run test:e2e -- --workers=4 --reporter=list (final source) | 99 passed, including all 21 new cases | 0 |
| Focused teardown test, repeat-each=10 | 10 passed | 0 |
| Focused onboarding test, repeat-each=10 | 10 passed | 0 |
| make mcp-test | Lint/types and 35 tests passed | 0 |
| git diff --check | Clean | 0 |

Actual output excerpts:

```text
Success: no issues found in 93 source files
TOTAL                                       3979    238  94.02%
========== 726 passed, 39 deselected, 2 warnings in 65.81s (0:01:05) ===========
Checking rules/slo.yml
  SUCCESS: 22 rules found
  SUCCESS

# tests 51
# pass 51
# fail 0

99 passed (32.1s)
10 passed (12.1s)  # teardown repeat
10 passed (5.4s)   # onboarding repeat

35 passed in 0.80s
```

An earlier full browser run passed all 99 tests (34.8s), but the subsequent run
reproduced an intermittent analytics-detail teardown error: its /me route.fetch
callback was still pending when the context closed. After the user authorized
the extra test-file fix, the test now awaits page.unrouteAll({ behavior: 'wait' })
before teardown. No assertions are removed or errors ignored. The focused test
passed 10 repeated runs (12.1s, exit 0). A follow-up full run exposed a second
test-only race: the onboarding test dispatched an event before the checklist
mounted. It now clicks the actual Copy button instead; 10 repeated runs passed
(5.4s, exit 0). The final full browser run passed all 99 tests (32.1s, exit 0).
Both earlier failures remain recorded in the temporary logs; no retries or
assertion suppression were added to Playwright configuration.

Earlier runs: a sandboxed targeted backend invocation had 99 passes and 5
loopback-server permission errors; rerunning with local server permission passed
in the full gate. The first make check passed Python checks but stopped because
Docker was off (make exit 2, Docker 125); starting Docker allowed the final gate
to pass. An initially sandboxed Next build stalled and was terminated, then rerun
with local process permissions. Next's existing security-advisory hook exited 1
after compiling; the identical retry exited 0 with a warning. No dependency was
changed or advisory suppressed. Initial browser failures in new tests exposed a
removed-row focus issue and selectors matching Next's route announcer; both are
fixed. Existing fake identity-server broken-pipe diagnostics occur during page
navigation and remain visible in test logs.

Complete local records (temporary, not committed):
/tmp/members-make-check-final.log, /tmp/members-frontend-check.log,
/tmp/members-lint-final.log, /tmp/members-types-final.log,
/tmp/members-unit-final.log, /tmp/members-build-final.log,
/tmp/members-e2e-final.log and /tmp/members-mcp.log. Follow-up records:
/tmp/members-teardown-repeat.log, /tmp/members-frontend-check-followup.log and
/tmp/members-e2e-followup.log, /tmp/members-onboarding-repeat.log,
/tmp/members-e2e-followup-final.log, /tmp/members-followup-lint.log and
/tmp/members-followup-types.log.
Backend tests here use SQLite/mocks; a real PostgreSQL integration run and live
Supabase/browser testing were not part of this verification.

## Changed files

- app/api/workspaces.py
- tests/test_tenancy.py; tests/test_auth_alignment.py
- frontend/lib/api.ts; frontend/lib/workspace-settings.ts
- frontend/components/SettingsNav.tsx; WorkspaceSwitcher.tsx; Onboarding.tsx
- frontend/app/app/settings/members/page.tsx
- frontend/app/app/settings/audit/page.tsx
- frontend/app/app/members/page.tsx
- frontend/tests/workspace-settings.test.cjs
- frontend/e2e/members-audit.spec.ts; frontend/e2e/analytics-detail.spec.ts
- docs/design-port-plan.md
- docs/adr/0054-member-identity-fields.md
- docs/design-members-audit-verification.md
