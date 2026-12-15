# CV claims and evidence

Audit date: 2026-10-28 (America/Chicago); abuse-recall and CI reliability evidence updated 2026-10-29. Baseline audited: `3036e705fb620f5a04bfecb984fc9d928b67a768`.
VERIFIED means evidence supports the **qualified wording below**, not production certification.
PARTIAL means implementation/evidence exists but the broader claim has an important gap.
NOT YET means the proposed outcome has not been demonstrated. Commands run from the root after
[developer setup](developer.md); integration checks require Docker and may need the documented
Docker Desktop socket diagnosis. [Final audit](final-audit.md) records successes and failures.

| CV-safe claim | Status | Repository evidence and limits | Reproduce |
|---|---|---|---|
| Local browser checks cover the 21 indexed public paths, keyboard navigation, static QR downloads and protected health | VERIFIED (local Chromium) | [Public routes](../frontend/e2e/public-routes.spec.ts), [accessibility and metadata](../frontend/e2e/public.spec.ts), [measurements](design-fidelity-public-report.md). No pixel parity, optical scan or hosted claim. | Fixture production build then `cd frontend && npx playwright test e2e/public.spec.ts e2e/public-routes.spec.ts` |
| Keyboard navigation, responsive layout and automated accessibility checks on /, /features and /pricing | VERIFIED (local Chromium) | [Marketing tests](../frontend/e2e/marketing.spec.ts), [scope](design-fidelity-public-report.md). Mocked services, no accessibility certification. | Fixture production build then `cd frontend && npx playwright test e2e/marketing.spec.ts` |
| Seven-day anonymous links with global caps, warning interstitials and tenant isolation, disabled by default | VERIFIED (local tests) | [ADR 0064](adr/0064-anonymous-quick-shorten.md), [backend](../tests/test_anonymous.py), [Redis and PostgreSQL](../tests/integration/test_anonymous.py), [UI](../frontend/e2e/anonymous.spec.ts). Mocked Turnstile, no hosted or per-IP claim. | `make test-integration`, fixture build then `npx playwright test e2e/anonymous.spec.ts` |
| Environment-capped runtime kill switches with cached enforcement and admin audit history | VERIFIED (local tests) | [ADR 0061](adr/0061-runtime-feature-flags.md), [verification](design-kill-switches-verification.md), [unit tests](../tests/test_feature_flags.py), [PostgreSQL tests](../tests/integration/test_feature_flags.py), [browser tests](../frontend/e2e/flags.spec.ts). Seven registered gates; background refresh retains last state on failure. Shared database owner can alter audit triggers; not tamper-proof and not hosted verification. | `make check`; `make test-integration`; fixture build then `npx playwright test e2e/flags.spec.ts` |
| Centralized Free entitlements with tenant-scoped usage and grandfathered member/key caps | VERIFIED (local tests) | [ADR 0060](adr/0060-plans-and-entitlements.md), [verification](design-entitlements-verification.md), [policy tests](../tests/test_entitlements.py), [real PostgreSQL races](../tests/integration/test_entitlements.py), [browser tests](../frontend/e2e/entitlements.spec.ts). Public Free defaults are checked against policy; live overrides appear in usage. No billing or hosted verification claimed. | `make check`; `make test-integration`; fixture build then `npx playwright test e2e/entitlements.spec.ts` |
| Implemented password-gated short links with cache/warning bypass tests and bounded scrypt verification | VERIFIED (local tests only) | [ADR 0059](adr/0059-password-protected-links.md), [evidence](design-password-links-verification.md), [unit tests](../tests/test_link_passwords.py), [Postgres/Redis tests](../tests/integration/test_link_passwords.py), [browser tests](../frontend/e2e/password-links.spec.ts). No cookie; Redis fail-closed limits; suspicious protected links require admin review. Not a hosted deployment or formal timing-security claim. | `make check`; `make test-integration`; fixture build then `npx playwright test e2e/password-links.spec.ts` |
| QR codes are generated in the browser from the short URL; no request is made to any QR service | VERIFIED (local browser tests) | [QR tests](../frontend/e2e/qr.spec.ts): `viewer opens table and detail QR; exports are local, named, nonempty and contrast guarded` and `demo QR encodes only .invalid, marks files and reports download failure` assert zero requests during QR/export with unrelated Next viewport prefetch disabled in fixtures only. Independent decoder round-trips all ECC levels. No physical-camera, separate scan analytics or deployed-branch claim. [Evidence](design-qr-verification.md). | `cd frontend && npm test`; fixture build then `npx playwright test e2e/qr.spec.ts` |
| Implemented tenant-scoped link metadata, search and reversible archiving | PARTIAL | Backend authorization, literal search, migration roundtrip and real Redis archive/restore pass; browser implementation and tests are written but browser verification is pending. Destination editing is excluded. [Evidence](design-link-management-verification.md), [backend tests](../tests/test_link_management.py), [integration tests](../tests/integration/test_link_management.py). | `make check`; `make test-integration`; pending `npx playwright test e2e/link-management.spec.ts` in the frontend fixture environment |
| Built a browser-only interactive demo UI | VERIFIED (local UI only) | [Vercel URL](https://distributed-url-shortener-two.vercel.app/demo), [Playwright tests](../frontend/e2e/demo.spec.ts), [deployment guide](deployment-demo.md). Local browser checks verify sample state only; deployment of this branch is pending. This is not a hosted backend or live telemetry claim. | [Fixture build and browser commands](frontend.md#verification) |
| Built event-driven click analytics with interchangeable Kafka and Redis Streams adapters | VERIFIED | [Adapters](../app/events/), [event tests](../tests/test_event_bus.py); both real adapters exercised in the earlier audit. This follow-up reran PostgreSQL/Redis Streams with Ryuk enabled (443 combined tests, 93.67% coverage); optional Kafka was not rerun. In-memory adapter is for tests. | `make test-integration-slow` |
| Implemented idempotent analytics database effects, commit-before-ack and a dead-letter path | VERIFIED | [Worker](../app/workers/analytics_worker.py), [integration tests](../tests/integration/test_redis_postgres.py). Stable IDs deduplicate effects; publication is not lossless or exactly-once delivery. | `make test-integration-slow` |
| Enforced scoped API keys and atomic Redis token-bucket rate limits | VERIFIED | [Limiter](../app/middleware/rate_limiter.py), [auth tests](../tests/test_auth.py), real Redis Lua integration. Public redirects fail open, writes fail closed during Redis failure. | `make test-integration` |
| Implemented user JWT verification, workspace permissions and trusted-email authorization | PARTIAL | Backend JWT/metadata/role guards are tested with local signing keys, a fake Supabase server and disposable PostgreSQL. Browser cookie/PKCE login, refresh and workspace flows now pass fake-provider Playwright checks; live OAuth/CAPTCHA/email configuration and deployment remain unverified. [Frontend](frontend.md). [Auth](auth.md), [alignment evidence](auth-alignment-verification.md). | `make check`; `make test-integration` |
| Added cache stampede mitigation and graceful Redis fallback | VERIFIED | [Cache tests](../tests/test_cache_strategy.py), real stopped-Redis integration. Local single-flight and leases mitigate overlap; expired leases/fallback can still duplicate DB reads across replicas. | `.venv/bin/python -m pytest tests/test_cache_strategy.py -q`; `make test-integration` |
| Defined SLOs and implemented availability burn-rate alerts | VERIFIED | [SLOs](slo.md), [rules](../prometheus/rules/slo.yml), [rule tests](../prometheus/tests/slo.test.yml). Availability is measured; latency/freshness targets lack complete SLIs. | `make prometheus-check` |
| Demonstrated all 30-day latency, availability and freshness SLOs | NOT YET | No complete 30-day evidence; cache-cohort latency and authoritative freshness denominators remain missing. | Future instrumentation and a retained 30-day observation window; no current command proves this |
| Propagated OpenTelemetry trace context through API, publication and analytics processing with privacy filtering | VERIFIED | [Trace/privacy tests](../tests/test_trace_privacy.py), [observability guide](observability.md). Tests use captured spans/logs; this is not a claim of universal sensitive-data removal or production trace retention. | `.venv/bin/python -m pytest tests/test_trace_privacy.py -q`; follow Jaeger click walkthrough |
| Built a Kubernetes CI deployment gate using kind | VERIFIED | [Workflow](../.github/workflows/k8s-smoke.yml), [successful public CI run](https://github.com/AndreasPr/Distributed-URL-Shortener/actions/runs/40789040984). [Follow-up](loose-ends-verification.md): reproduced a 1-drop failure, fixed VU preallocation without relaxing thresholds, then local kind deploy/smoke/k6 passed (151 iterations, 0 drops/errors, redirect p95 23.64ms). The historical 2-drop failure is retained; this commit has not run on GitHub-hosted runners yet. | `RUN_K6=true bash scripts/kind_smoke.sh` |
| Designed and statically validated AWS Terraform infrastructure without deploying it | VERIFIED | [Modules](../infra/terraform/modules/), [AWS design](aws-design.md). This audit: 185 Checkov passed, 0 failed, 7 documented skips; no AWS resources created. | `make tf-fmt tf-validate tf-lint tf-sec` |
| Added explainable URL abuse features and measured improved recall on a reused public snapshot | PARTIAL | [Results](eval-results.md): same 61 historical examples improved from 9.375% to 40.625% recall. Registered-domain-expanded test (64): TP=13/FP=0/TN=29/FN=22; precision 100%, recall 37.1429%, F1 54.1667%, FPR 0%. Thresholds chosen only on dev. All positives were review flags, no blocks; fake combined results are not live LLM accuracy. Previously seen source snapshot, noisy labels and only 29 benign test examples prevent a generalization claim. | [Split protocol and commands](../eval/splits/README.md), [frozen results](../eval/splits/test-results.json); `make eval EVAL_PROVIDER=fake` is synthetic regression only. Exact public snapshot remains ignored. |
| Exposed authenticated API operations through a read-only-by-default MCP server with structured audit logging | PARTIAL | [MCP tests](../mcp-server/tests/), [guide](mcp.md). Optional GitHub/Slack are off by default; on-demand tools, not continuous monitoring. Global review/activity now requires a verified human platform-admin token, unsupported by the current API-key-only MCP transport; those tools return explicit API failures. Sanitized audit fields limit target reconstruction. | `make mcp-test`; client walkthrough in guide |
| Measured approximately 100 mixed requests/s with p95 8.868ms in one local 10,000-URL load run | PARTIAL | [Performance table](performance.md), local ignored run archives. Mixed workload, two minutes; not redirect-only SLO or capacity limit. Recorded stress/spike p95 values exceed the 500ms gate. Hardware/resource details are incomplete. | `make perf`; `PERF_VARIANT=stress make perf`; `PERF_VARIANT=spike make perf` (results will vary) |
| Ran Redis/worker/broker failure experiments and verified kind worker recovery | VERIFIED | [Chaos table](chaos.md), [retry verification](broker-retry-verification.md). Recorded post-fix broker: 121/121 delivered, no drops; kind worker: 124/124. Historical failures retained. Kafka chaos is not verified and full experiments were not rerun in this audit. | `make chaos` with scoped key and Redis Streams stack; kind worker-only instructions in guide |
| Supports 100 million URLs at 10,000 redirects/s or runs highly available production AWS infrastructure | NOT YET | [Design](design.md) contains sizing hypotheses and future scaling, not a demonstrated service capacity or deployed multi-AZ system. | No existing test establishes this; future capacity/failover work required |

Do not cherry-pick synthetic FakeProvider precision as live-model accuracy, describe successful
redirects as proof of analytics freshness, or describe an ignored local result archive as
available in a fresh clone. Record hardware, configuration and failures beside each result.

### Trust controls (step 15.5)

PARTIAL — verified-owner creation, transactional plan caps, warning/report moderation, audit records and scheduled backend erasure are implemented. Evidence: [policy/tests](trust-controls.md), `tests/test_trust_controls.py`, `tests/integration/test_trust.py`, `frontend/e2e/trust.spec.ts`. Gate results are recorded in [trust-controls verification](trust-controls-verification.md). No claim of live CAPTCHA configuration, legal compliance, complete third-party erasure or production abuse prevention is made. Legal pages are templates; contact/CAPTCHA configuration remains manual.


### Render Free Key Value scope

| Claim | Status | Evidence and reproduction |
|---|---|---|
| Hosted profile uses private Free Key Value, with production transport validation | PARTIAL | `render.yaml`, `app/core/config.py`, `tests/test_hosted_profile.py`; `make check`. Blueprint and guards are local evidence; no live Render deployment/network test. |
| Local Valkey 8 supports required Streams and token-bucket commands | VERIFIED | `tests/integration/test_valkey_compatibility.py`; run `.venv/bin/python -m pytest --run-integration tests/integration/test_valkey_compatibility.py -s -q`. Results in [verification](render-keyvalue-verification.md); local compatibility does not establish hosted persistence or availability. |

Free hosted Streams lose queued events on restart. Historical local broker/chaos
results do not establish durable delivery on Render Free.


### Hosted IP policy

| Claim | Status | Evidence |
|---|---|---|
| Explicit peer-only mode ignores spoofed forwarding headers and avoids shared anonymous bucket lockouts | PARTIAL | `app/core/config.py`, `app/middleware/rate_limiter.py`, `app/api/trust.py`, `render.yaml`, `tests/test_peer_ip_mode.py`; local checks in [verification](peer-ip-mode-verification.md), no live Render test |
| Hosted per-visitor IP attribution or anonymous per-visitor rate limiting | NOT YET | Deliberately not provided in peer_only mode; principal quotas, verified-owner creation and report CAPTCHA remain |

### Hosted cloud observability

| Claim | Status | Evidence and reproduction |
|---|---|---|
| OTLP traces and bounded-cardinality metrics, privacy filtering and safe exporter diagnostics | VERIFIED (offline) | `app/observability/`, `tests/test_cloud_observability.py`; `make check`. Head sampling plus independent error summaries, not recovery of unsampled error traces. |
| Grafana Cloud hosted dashboards, alerts and email delivery | PARTIAL | `grafana/cloud/` contains dashboard and provisioning templates; [import steps](../grafana/cloud/README.md). Live ingestion, import compatibility and notifications require operator verification. |
| Hosted stdout logs available in Grafana Cloud | NOT YET | No log exporter; stdout remains in Render. |
| Hosted always-on 99.9% availability | NOT YET | Free-tier sleep/cold starts; hosted objectives are best effort. Hourly one-probe Synthetic Monitoring is a manual setup, not a completed live check. |

### Free-tier reliability

| Claim | Status | Evidence |
|---|---|---|
| Bounded cold-start readiness UX without replaying writes | PARTIAL | `frontend/lib/reliability.ts`, `frontend/tests/reliability.test.cjs`, `frontend/e2e/reliability.spec.ts`; live cold starts remain operator verification. |
| Dependency health and opt-in monitoring / quota issues | PARTIAL | `scripts/hosted_monitor.py`, uptime/quota workflows, `tests/test_free_tier_reliability.py`; provider billing-only limits remain manual; no uptime guarantee. |
| Encrypted logical backup and disposable PostgreSQL restore | PARTIAL | `scripts/backup.py`, `scripts/backup_restore_drill.sh`, [drill results](backup-restore-verification.md). Local synthetic recovery is distinct from hosted Supabase restoration. |
| Admission kill switches preserve redirects | PARTIAL | `app/services/reliability.py`, classifier/provider guards and tests; Supabase signup configuration is separately manual. |

## Bulk import and UTM (step 15.13c)

| Claim | Status | Evidence and reproduction | Limits |
|---|---|---|---|
| Atomic, quota-aware bulk link creation with browser CSV preview and creation-only UTM | PARTIAL | tests/test_bulk_links.py, tests/integration/test_bulk_links.py, tests/test_trace_privacy.py; make check and make test-integration. frontend/tests/bulk-import.test.cjs and frontend/e2e/bulk-import.spec.ts; make frontend-check and npm run test:e2e. [Verification](design-bulk-import-verification.md), [ADR 0058](adr/0058-bulk-link-creation.md). | Bulk tests pass with fake browser API and disposable PostgreSQL/Redis; no live import claim. Latest full browser gate has an existing analytics resize failure. Next security advisory unresolved despite a successful build retry. Preview can become stale; ambiguous commits are not automatically retried. |


### Link-in-bio (step 15.13g)

| Claim | Status | Evidence and reproduction | Limits |
|---|---|---|---|
| Bio pages reuse workspace-scoped short links, quotas and the abuse outbox | VERIFIED locally | `tests/test_bio_pages.py`, `tests/integration/test_bio_pages.py`; `make test-integration` | No hosted deployment measured; real PostgreSQL validates migration and concurrent caps |
| Public bio pages make no browser request outside their own origin | VERIFIED locally | `frontend/e2e/bio.spec.ts`; `npx playwright test e2e/bio.spec.ts` with the CI fixture environment | Signed-in and signed-out production-build visits; server fetch calls the configured public bio API without credentials; clicking a report/home link leaves this surface |
| Bio short-link proxy preserves 307/Location | VERIFIED locally | `frontend/e2e/bio-proxy.spec.ts` | Temporary loopback HTTPS upstream, not live Render or Vercel; no TLS validation bypass |

Views are approximate Redis counters, not unique visitors; bots are not filtered.
No uploads, indexing promise, verified-identity badge or new destination bypass.

### Creation attribution — step 15.13h

| Claim | Status | Evidence and limits | Reproduce |
| --- | --- | --- | --- |
| A user-session request cannot record an agent origin; API-key origins and labels are informational and self-reported | VERIFIED (local automated tests) | [Rule and HTTP path matrix](../tests/test_link_attribution.py), [span privacy](../tests/test_trace_privacy.py), [MCP transport tests](../mcp-server/tests/test_protocol.py). Covers single, bulk and bio creation, workspace isolation and immutable response fields. Does not identify a real agent, attribute clicks or prove hosted deployment. | `.venv/bin/pytest tests/test_link_attribution.py tests/test_trace_privacy.py --no-cov`; `make mcp-test` |
