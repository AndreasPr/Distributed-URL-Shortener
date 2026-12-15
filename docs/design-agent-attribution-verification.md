# Agent attribution verification — step 15.13h

December 13, 2026. Branch: `step-15-13h-agent-attribution`, based on fetched
`origin/master` `fc73840` (browser stabilization merged). No dependency upgrades,
new API routes, credentials, cloud deployment or live MCP calls.

## Facts and decisions

- `Principal.auth_method` is `user` or `api_key`. One helper serves shorten,
  bulk preview/commit and new bio links. Sessions always record `human`, even
  with spoofed MCP headers; keys record `api` unless the client value is exactly
  `mcp`. The optional label is self-reported, not an identity or permission.
- Correction approved by the user: `app.cli` has **no link-creation command**.
  It is unchanged. Operator HTTP clients using keys record `api`; non-request
  creation and historical rows remain NULL/Unknown.
- Correction: HTTP `GET /urls` exposes status, q, tag, limit and offset, not the
  repository's internal code filter. No unrelated filter was added.
- MCP's status call does not create clicks; its transport does not follow
  redirects. No agent-click attribution was built.
- API metrics remain 47 routes and 1,952 budgeted series, below 2,000. No changes
  to `cloud_metrics.py`, authorization, quotas, abuse decisions or PATCH fields.
- Migration 0015 adds nullable fields and a CHECK without backfill. Existing
  Docker startup, Compose migration service and kind migration job apply head;
  no new manual deploy step. PostgreSQL tests exercise upgrade/downgrade,
  existing rows, allowed/invalid origins and RLS. No index was added.
- The manifest generator reads the TOOLS AST without importing runtime settings.
  A stale-file test enforces regeneration. MCP and backend sanitizer vectors are
  compared without coupling the standalone MCP runtime to the backend.
- The MCP page explains that global review/activity endpoints require a human
  platform admin; an MCP admin-scope API key does not acquire that permission.

## Step 0 baseline

The first production build compiled/typechecked but exited 1 on an existing
Next.js security advisory. An unchanged retry exited 0. No dependency changed.
The unchanged production browser suite then passed three consecutive times:

```text
186 passed, 1 skipped (59.4s)
186 passed, 1 skipped (1.0m)
186 passed, 1 skipped (52.8s)
```

The existing skipped test is the opt-in injected system-error scenario.

## Final gates

| Command | Actual outcome |
| --- | --- |
| `make check` | Exit 0; Black/isort/Flake8/mypy pass; 962 passed, 55 deselected, 94.44% unit coverage; promtool validates 22 rules and rule tests pass |
| `make frontend-check` | Exit 0; clean npm install, lint, 102 unit tests and TypeScript pass |
| `npm run lint`; `npx tsc --noEmit`; `npm test` in isolated frontend | Each exit 0; 102 tests pass |
| `make mcp-test` | Exit 0; lint/types pass; 51 passed in 0.88s |
| `npm run build` | Latest unchanged retry exit 0; preceding attempt exit 1 on the existing Next.js security advisory (see limitations) |
| `npm run test:e2e` | Exit 0; 192 passed, 1 existing opt-in skip, 1.3m; retries disabled |
| Gitleaks source scan | Exit 0; tracked/new non-ignored source snapshot, 5.61 MB; no leaks, no allowlist added |
| `git diff --check` | Exit 0 |
| `make test-integration` | Exit 0; 1,007 passed, 14 deselected, 94.69% combined coverage (93.6% floor); real disposable PostgreSQL/Redis, Ryuk enabled |

The browser suite ran against the same compiled source using the fake local
identity provider, production Next server and loopback HTTPS proxy fixture.
No real `.env` file was copied to that test checkout. The successful build retry
used the same source; the advisory is not considered remediated by retrying.

Actual final integration output:

```text
TOTAL                                       5212    277  94.69%
Required test coverage of 93.6% reached. Total coverage: 94.69%
1007 passed, 14 deselected, 3 warnings in 105.21s (0:01:45)
```

## Test map

- `tests/test_link_attribution.py`: strict rule matrix; label rejection including
  control/bidi/zero-width/HTML/Unicode/10,000-character inputs; HTTP malformed
  labels do not fail creation; all single/bulk/bio origins; entry-point AST guard;
  immutable fields; filters/pagination; workspace isolation, grouped counts,
  viewer/read keys, personal export, public/audit/log/error/metric privacy.
- `tests/test_trace_privacy.py::test_agent_label_never_exported_in_spans`:
  captured spans strip sentinel header/label attributes.
- `tests/integration/test_link_attribution.py`: real PostgreSQL migration
  roundtrip and all three agent creation paths with Redis Streams; explicit
  redirects publish events without labels. Existing migration/model parity tests
  remain intact apart from head assertions.
- `tests/test_mcp_api_contract.py`: recorded actual handlers; MCP creation
  response includes `agent` and synthetic label. `mcp-server/tests/test_protocol.py`
  checks transport headers and unchanged gates; `test_attribution.py` checks labels.
- `tests/test_mcp_manifest.py`: checked-in manifest matches TOOLS.
- `frontend/tests/link-attribution.test.cjs`: formatting, filter composition,
  copied config matches documentation without a key.
- `frontend/e2e/agent-attribution.spec.ts`: six browser tests covering badges,
  filters/detail, viewer, tool manifest/config copy, real/missing counts, demo
  zero requests, phone width and light/dark axe.

## PostgreSQL query plans

Actual disposable PostgreSQL plan excerpts (`migration.log`, exit 0):

```text
GroupAggregate
  Group Key: created_via
  -> Sort (Sort Key: created_via)
       -> Index Scan using ix_urls_workspace_deleted on urls
            Index Cond: workspace_id = <fixture UUID> AND deleted_at IS NULL
Limit
  -> Index Scan using ix_urls_workspace_deleted on urls
       Index Cond: workspace_id = <fixture UUID> AND deleted_at IS NULL
       Filter: created_via = 'agent'
```

This is a tiny fixture, not a speedup or large-scale capacity measurement.
Counts include non-deleted archived links and are not entitlement meters.

## Supporting changes outside the listed files

All three categories were explicitly approved:

1. `app/schemas/url_schema.py`: only optional `created_via` and `agent_label`
   response fields (plus Literal import); URLCreate validators unchanged.
   Covered by the real-handler contract and HTTP creation-path tests.
2. `app/api/workspaces.py`: only forwards bio-save headers to `save_page`.
   Session→human and key→api/agent covered by the parameterized bio tests;
   authorization, routes and response status unchanged.
3. Existing migration-head assertions in `tests/test_migrations.py`,
   `tests/integration/test_redis_postgres.py` and
   `tests/integration/test_entitlements.py`: only 0014→0015. Version-specific
   bio migration 0014 assertions remain unchanged.

## Failures, corrections and limits

Earlier iterations exposed frontend lint/VM-loader errors, additive-response
expectations in backend tests, and new browser selectors that included an option
or the Next announcer. Fixed these without weakening existing browser tests.
The detail test now waits for its heading before asserting badges. An integration
head assertion still expected 0014 and was updated under the existing approval.
That first combined run exited 1 with 1,006 passed and one failed. A focused
probe omitted `--run-integration` and skipped six tests; it is not counted as
verification. The complete Make target was rerun with integration enabled.
Sandbox socket restrictions caused an earlier backend run to fail; the authorized
run passed. A temporary automatic-review usage limit prevented one gate attempt;
that attempt was not counted as an application failure or a passing check.

Next.js 16.4.3 emitted a security advisory and interrupted multiple build attempts;
unchanged retries passed. The dependency issue remains a separate follow-up, not
an assertion that this version is secure. No live deployment, large-dataset query
benchmark, live provider integration or optional Kafka rerun is claimed. A full
filesystem secret scan was stopped because it included ignored dependency trees;
the completed scan covered tracked and new source files instead, not Git history.

Complete local logs and exit files: `/private/tmp/attribution-gate/` (not committed).
Numbered backend checkpoints: 5, 125, 63, 50 and 174 tests passed respectively.

## Changed-file inventory

```text
alembic/versions/0015_link_attribution.py
app/api/routes.py
app/api/workspaces.py
app/models/url.py
app/repositories/url_repository.py
app/schemas/url_schema.py
app/services/bio_pages.py
app/services/bulk_links.py
app/services/data_rights.py
app/services/entitlements.py
app/services/link_attribution.py
app/services/url_service.py
docs/adr/0063-link-attribution.md
docs/api-changes.md
docs/claims.md
docs/design-agent-attribution-verification.md
docs/design-port-plan.md
docs/mcp-verification.md
docs/mcp.md
docs/threat-model.md
frontend/app/app/mcp/page.tsx
frontend/app/dashboard/page.tsx
frontend/app/demo/[[...path]]/page.tsx
frontend/components/AppShell.tsx
frontend/components/LinkDetail.tsx
frontend/components/OriginBadge.tsx
frontend/components/URLTable.tsx
frontend/e2e/agent-attribution.spec.ts
frontend/lib/api.ts
frontend/lib/demo-api.ts
frontend/lib/link-attribution.ts
frontend/lib/link-management.ts
frontend/lib/mcp-manifest.json
frontend/tests/link-attribution.test.cjs
mcp-server/mcp_server/api.py
mcp-server/mcp_server/config.py
mcp-server/tests/fixtures/api-contract.json
mcp-server/tests/test_attribution.py
mcp-server/tests/test_protocol.py
scripts/generate_mcp_manifest.py
tests/integration/test_entitlements.py
tests/integration/test_link_attribution.py
tests/integration/test_redis_postgres.py
tests/test_app_assembly.py
tests/test_link_attribution.py
tests/test_mcp_api_contract.py
tests/test_mcp_manifest.py
tests/test_migrations.py
tests/test_routes.py
tests/test_tenancy.py
tests/test_trace_privacy.py
tests/test_url_features.py
tests/test_url_service.py
```
