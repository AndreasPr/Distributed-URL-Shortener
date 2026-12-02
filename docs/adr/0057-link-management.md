# 0057: Tenant-scoped link metadata and reversible archiving

## Context

The dashboard only listed the latest 20 links and detail inferred destinations from
100 recent rows. Users need persistent titles/tags, filtering, metadata edits and
a reversible pause without losing analytics or bypassing plan capacity.

## Decision

Migration 0010 adds nullable title/archived_at with no PostgreSQL URL-table rewrite,
and link_tags with (url_id, tag) primary key, cascade deletion, workspace foreign
key and (workspace_id, tag) index. Separate rows work identically in SQLite and
PostgreSQL; no JSON/array-specific search. Enable RLS without public policies and
revoke PUBLIC/anon/authenticated privileges using the established migration style.

Search uses bound, escaped LIKE (explicit ! escape), stable created_at/id descending
order, offset and existing 20/100 default/maximum limits. Tags load in one extra
batch query, not per link. Active filtering means non-archived, not a promise that
expired/blocked links redirect. GET detail is tenant-scoped and includes archives.

PATCH locks the URL row exclusively, reuses delete's ownership and require_edit
rules, changes only model_fields_set, audits without title/destination, commits
once and then invalidates Redis and SingleFlight. Archive returns public 404,
keeps analytics/capacity, and wins before expiry/abuse in status. Positive Redis
hits re-read archived_at alongside expiry/deletion. Restore preserves expiry and
abuse enforcement, rather than promising unconditional redirects.

## Destination editing deliberately deferred

The existing worker reads long_url, rolls back before inference, then calls store
with only short_code. An in-flight result can therefore belong to an old URL.
Deleting a verdict and enqueueing is insufficient: stale inference can insert
first and suppress fresh classification. The outbox also has short_code as its
primary key, so pending re-enqueue requires an explicit lifecycle design.

Per the requested fallback, this PR rejects long_url in PATCH and leaves the
worker unchanged. Future destination editing requires a revision/fingerprint
bound to outbox events, verdicts and conditional stores, preserving creation's
validation/denylist/probation and clearing old admin decisions atomically. Do not
claim destination editing or show that control until this is tested.

## Consequences

Archived links still consume workspace capacity; only deletion frees it. Offset
pagination is deterministic for a fixed dataset, not a snapshot across concurrent
inserts. No counts, new quotas, creator filters, bulk/CSV/password/UTM features or
new dependencies are introduced. Client URL query state is shareable, with debounce,
AbortController and generation guards preventing stale results from replacing new
ones. Demo mirrors metadata/expiry/archive behavior in memory only.
