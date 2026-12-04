# 0059 — Password-protected short links

## Context

A password field is ineffective if another public route exposes the destination.
The redirect cache, single-flight waiters, warning host endpoint and warning
continuation all need the same protection. Hosted callers share a proxy address,
so per-IP throttling cannot be the primary password-guessing control.

## Decision

Store only a versioned scrypt hash and its setting timestamp in PostgreSQL. Use
Python hashlib.scrypt, N=2**15, r=8, p=1, a random 16-byte salt, 32-byte derived key,
64 MiB maxmem, and hmac.compare_digest. These KDF parameters are fixed, not arbitrary
configuration. One verification on the development machine measured **58.01 ms** on
2026-12-03: below the rough 100–300 ms target, not an invented target result. A
nonblocking semaphore admits at most two simultaneous KDF operations per process;
saturation returns 503. Both hashing and verification share it. No dependency added.

Accept 6–128 Unicode characters, at most 512 UTF-8 bytes, without trimming or
composition rules. Reject invalid Unicode surrogates. Field values are excluded
from Pydantic serialization/repr; validation errors never echo submitted passwords.
Bulk imports reject the password field explicitly, including null (BulkRow inherits
URLCreate). The flag PASSWORD_LINKS_ENABLED gates setting/changing in one helper;
removing protection and unlocking existing protected links remain possible.

There is no unlock cookie, bearer token or server session. POST /unlock/{code}
checks the supplied password, reruns redirect policy, and returns redirect_url.
The browser validates HTTP(S)/no credentials then navigates. Someone who knows the
password can learn/share the destination; this is a sharing gate, not DRM.

Order:

1. Missing/deleted/archived: 404; expired: 410.
2. Denied destination, malicious verdict or admin block: 451.
3. Protected link without verification: 307 to PUBLIC_WEB_URL/unlock/code, no-store,
   no destination/host disclosure and no click.
4. Correct password: rerun policy. Suspicious without admin allow returns **451
   review_required**, not the ordinary warning page. Admin allow permits the
   redirect; block wins even with the correct password.
5. Exactly one click event is attempted on successful resolution; prompts/failures
   attempt none before publication. The existing post-publication expiry check can
   still return 410 if expiry passes during enqueueing; that already-enqueued event
   cannot be retracted. Event delivery retains best-effort/drop semantics.

Fresh lifecycle queries include only a protected boolean, never the hash. Every
resolve caller rechecks lifecycle after single-flight, including waiters. PostgreSQL
shared URL locks serialize resolution against password edits/deletion/archive.
This adds lifecycle reads: a coalesced destination load is not a claim of one total
SQL query per request group. GET /warnings and POST warning continue return the
same missing-link 404 for protected links, before revealing host/reasons.

Redis Lua atomically admits attempts and updates failures across API replicas:
five failures lock for 30 seconds, doubling each additional five up to 900 seconds.
Locked requests return Retry-After without hashing. A global fixed-minute cap of
60 verifications limits arbitrary-code requests; a trusted per-IP bucket remains
optional. Redis failure refuses unlock with 503; there is no in-process fallback.
Unknown/deleted/archived/unprotected codes perform the same-cost dummy KDF then
return the same 404 body, subject to admission limits.

Counters use a digest of code plus hash generation, not the password/hash itself.
Changing a password creates a new generation so an old in-flight attempt cannot
lock the replacement. Success clears counters; edit clears the old generation
before commit, then evicts Redis and single-flight caches after commit. Failed
counter clearing aborts the password edit. Failure history expires after 24 idle
hours. The global cap uses fixed minutes (boundary bursts remain possible).

## Consequences and limits

- Attackers can temporarily deny unlock by exhausting a link or global budget.
  Owners can change/remove passwords to reset per-link history; global limits
  remain shared. Redis restart loses counters. Password hashes remain in Postgres.
- Timing is mitigated, not proven indistinguishable under network/DB contention.
  Explicit 410/451 and public password prompts reveal lifecycle/protection states.
- One process bounds KDF memory; multiple replicas each have their own semaphore.
- Protected links still undergo normal abuse screening, outbox/probation and
  moderation. Passwords do not bypass review or create entitlement exemptions.
- Authenticated authorized workspace reads, admin review and user exports retain
  destination access. No serializer/export exposes a password or hash.
- Future preview pages, AI summaries, audio briefs and any other feature exposing
  destinations must treat protected links as **non-public** and reuse this policy.
- Migration 0011 is additive, preserves URL RLS/revokes, and runs through existing
  Alembic deployment hooks; no manual data step. Downgrading removes protection:
  do not downgrade while serving protected links.

## Approved supporting changes

The user approved app/core/config.py solely for bounded password settings, and
app/observability/cloud_metrics.py only following a real cardinality test failure.
The assertion reported 42 routes versus MAX_ROUTES 41. MAX_ROUTES increases to 42;
the calculated bound is 1,967, below the unchanged 2,000 ceiling. No label set,
histogram bucket or other limit changes. Exact changed lines and gate evidence are
in [verification](../design-password-links-verification.md).
