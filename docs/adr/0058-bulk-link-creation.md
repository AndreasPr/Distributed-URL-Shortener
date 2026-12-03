# ADR 0058: Browser UTM and atomic bulk link creation

## Context

Bulk creation must preserve verified-owner authorization, tenant isolation, abuse
screening and Free quotas. Per-link commits would leave partially imported batches.
Destinations and CSV cells can contain secrets or spreadsheet formulas. The existing
shorten endpoint does not accept title/tags and remains unchanged.

## Decision

Parse UTF-8 CSV in browser memory only; never send files or introduce multipart or
parsing dependencies. UTM is a pure client-side URL transformation with explicit
replacement and a visible final URL. No destination editing is introduced.

POST /urls/bulk/validate is advisory, uses read-only owner/allowance lookups and
consumes no creation quota. POST /urls/bulk independently validates and reserves
all rows, using the existing repository, outbox and probation logic. User then
workspace locks serialize creation caps. One transaction includes links, tags,
DailyCreation, abuse outbox and one aggregate audit record. Failure rolls back all
of them. Cache eviction and metrics happen only after commit. No migration.

Both routes use the existing permission dependency with a dedicated per-route
bucket (burst 3, refill .05/s); single-create buckets remain unchanged. The global
creation kill switch applies before body validation and database work. Bulk config
is centralized in Settings, with a 100-row absolute ceiling and unchanged Free
20/day and 200/workspace defaults. Bulk JSON is capped at 512 KiB; browser files at
256 KiB. Existing nonbulk body limits remain unchanged.

Responses expose row ordinal, status, fixed error code/message and, on success,
short_code only. Custom aliases become short codes on success, so those public
identifiers necessarily appear in success results; they never appear in errors,
audit details or telemetry. CSV exports quote every cell and neutralize formula
prefixes. SQL parameter values are not telemetry attributes.

## Consequences

Preview can become stale; commit may reject a quota or alias race. No reservation
is made by preview. Unknown network outcomes are not retried automatically: the
client must inspect the list before resubmitting. No idempotency key or undo/import
job is added. Database transaction duration grows with the bounded row count.
The global alias check reveals allocation, as single creation already does, but
never reveals another tenant's destination or metadata. Demo is tab-memory only,
not evidence of database authorization or SSRF enforcement. Authentication may
maintain its existing last-used metadata; preview itself writes no application data.

The user's approved supporting change in app/services/reliability.py matches
creation route templates and reuses the existing response. GET/PATCH/DELETE routes
retain their behavior. Tests cover the switch and near-miss routes.
