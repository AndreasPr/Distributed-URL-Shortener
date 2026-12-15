# 0063 — Informational link creation attribution

## Context

Links identify their owning workspace and creator but not the authentication channel
used to create them. MCP calls the API over HTTP with API keys and never follows
redirects. Its status tool does not record clicks. Any earlier proposal to label
MCP-fetched clicks as agent traffic was incorrect: there is no such click path.

## Decision

Store nullable `urls.created_via` (human, api, agent) and `agent_label`. NULL means
Unknown, including historical rows; no backfill or inference. A single helper uses
the authenticated Principal: user sessions always record human, ignoring headers.
API keys record api unless `X-Relaymark-Client` is exactly `mcp`, then agent.
Operator HTTP clients using API keys consequently record api without that header.
The CLI has no link-creation command and is unchanged. Other creation paths without
request attribution retain NULL. The helper serves shorten, bulk and bio creation.

The optional agent label is NFC normalized, trimmed, ASCII allowlisted and bounded
to 40 characters. Invalid labels are silently dropped. Only agent rows retain it.
The label and origin are self-reported by API-key holders, never identity proof.
Neither field participates in authorization, billing, quotas or abuse decisions.
No PATCH field is provided. No label is placed in telemetry, audit or public bio
responses. Private list/detail/create/bulk responses and personal exports expose it.

Filtering and non-deleted workspace counts use existing endpoints and the existing
workspace index. There is no new API route or metrics budget change. No new index
was added: disposable PostgreSQL plans used `ix_urls_workspace_deleted` for the
workspace filter and grouped counts. Tiny-fixture plans do not prove a speedup. Migration 0015 adds nullable fields and a CHECK, preserving RLS and
privilege hardening; normal startup/deploy migrations apply it automatically.

The MCP UI displays a generated tool manifest, private-client setup placeholders,
real informational counts and explicitly unavailable future capabilities. It never
pretends to register hosted agents or provide per-agent permissions/click analytics.

## Consequences

A caller can impersonate an agent label; a human using a key can claim agent origin.
Historical attribution cannot be recovered. Labels must contain no personal data or
secrets. Existing authorization, creation quotas and redirect analytics stay separate.
The standalone MCP package validates labels independently with identical test vectors;
it must not import backend database/configuration modules.

Approved supporting edits: URLResponse adds optional response fields; the existing
workspace bio handler forwards headers; migration-head assertions advance to 0015.
