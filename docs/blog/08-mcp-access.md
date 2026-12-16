---
title: "What I let an AI agent do with a short link"
slug: mcp-access
summary: "I put MCP tools behind the existing HTTP API, separated permission from attribution and found a stale claim about admin access."
tags: ["MCP","authorization","testing"]
sources:
  - mcp-server/mcp_server/app.py
  - docs/mcp.md
  - docs/mcp-verification.md
  - docs/adr/0014-mcp-http-boundary.md
  - docs/adr/0063-link-attribution.md
  - docs/design-agent-attribution-verification.md
  - mcp-server/tests/test_protocol.py
  - mcp-server/tests/test_attribution.py
  - app/api/routes.py
  - app/api/auth.py
  - app/services/link_attribution.py
  - docs/trust-controls.md
  - docs/hosted-limits.md
---

# What I let an AI agent do with a short link

I wanted an agent to tell me whether a short link still worked. The most obvious way to find out was also a bad experiment. Following the link would generate the very click I might ask the agent to explain next. It could also take the client to an arbitrary destination. I needed a way to inspect a link without acting like a visitor.

I exposed a status lookup through a Model Context Protocol server. The request goes through my authenticated HTTP API. It can report the lifecycle of a code and its verdict without opening the destination or publishing a click. That small distinction shaped how I decided which other operations to offer.

## Why I removed direct storage access

An earlier implementation read storage directly and inspected rate limiter state. It counted accepted requests as if they were rejections. Some source failures could turn into zeros. A confident answer saying there was no unusual activity could therefore mean either a real observation or an inability to read the source.

I considered keeping that approach and updating the queries. It would have left a second implementation of application policy outside the API. Each change to workspace membership, link visibility or the meaning of an activity counter would have required another review of a separate client. It would also have put storage access into a process whose job was to expose a few specific operations.

I chose a local standard input and output transport. I keep the core server on demand. Running it does not start a continuous monitoring service or automatically send anyone a report. The application runs on free tiers, and I have no reason to spend quota polling when nobody has asked a question.

The distinction between no result and a failed source survives the trip back to the caller. I return structured data, an error and source status. An optional integration can be skipped. A failed integration should be identifiable as failed. I want someone reading an answer to be able to tell which evidence was actually available.

## Two independent decisions before a write

I separate the local operator's willingness to permit a side effect from the authority of the credential. I can configure a client to inspect status and analytics with a read scope. If someone later supplies a more powerful credential, the default local restriction still prevents a write. Enabling local writes does not give a read credential permission to create anything.

From `mcp-server/mcp_server/app.py`

```python
        safe_args = {
            k: v
            for k, v in args.items()
            if k in {"limit", "offset", "window_minutes", "decision"}
        }
        if write and not settings.MCP_ALLOW_WRITE:
            raise api.APIError("read_only")
        if source == "github" and not settings.MCP_GITHUB_ENABLED:
            raise api.APIError("github_disabled")
        if source == "slack" and not settings.MCP_SLACK_POST_ENABLED:
            raise api.APIError("slack_disabled")
```

The names in the first part of that excerpt are the arguments I am prepared to log after validation. I prefer selecting a small set over trying to identify every dangerous string a future tool might accept. A field called a short code can still contain arbitrary input when a request fails validation. The standard output stream belongs to the protocol. I send structured audit records separately to standard error.

The bottom part shows another decision I wanted to keep independent. Looking up repository context and posting to Slack have their own switches. A message that leaves the local process should require a deliberate choice. A local write setting alone should never silently turn a request for analysis into a notification to other people.

```mermaid
flowchart TD
  A[Tool call] --> B[Validate arguments]
  B --> C[Check local policy]
  C -->|Allowed core operation| D[Authenticated HTTP request]
  D --> E[API checks authority and workspace]
  E --> F[Bound and validate result]
  C -->|Denied| G[Structured failure]
  F --> H[Protocol response]
  G --> H
  H --> I[Restricted audit fields on stderr]
```

Diagram description: The local process can decline a call before the application independently checks what the caller is allowed to do.

## A tool description can be wrong

While reviewing this design I found a useful discrepancy. The tool guide lists an admin API scope beside the global queue, review and activity operations. The current API routes depend on `require_platform_admin`. That function requires a verified human session with platform authority. An API key cannot meet that condition just by having admin scope.

I take the backend check as authoritative. I expect an ordinary key-based invocation of those operations to be refused, even if a protocol fixture demonstrates a successful example. A catalog entry describes what a client can ask for. It cannot grant permission. I would reconcile the guide and the advertised capabilities before recommending those tools to an operator.

Creation uses the existing `POST /shorten` endpoint. It still needs appropriate write permission, an eligible verified owner and remaining allowance. I chose to carry the normal [workspace restrictions](06-workspace-isolation.md) through the integration rather than setting aside a special class of unlimited agent actions.

That distinction also affects what I want an agent to say after a refusal. A forbidden queue lookup conveys no information about whether there are pending reports. Returning an empty collection would allow the caller to conclude that no action was needed. The guide's later authentication note explicitly documents the 403 response. I would move that qualification next to the tool names so somebody skimming the table sees the restriction before configuring access.

The same reasoning applies to rate limits. I separate a count of actual attributable rejections from a count of persisted clicks. A busy link can have many successful visits without a single rejection. I would hesitate to call that suspicious solely because a bucket changed rapidly. The activity check is an on-demand signal and leaves the persistent moderation decision to the review workflow.

## Recording who made the link

I wanted someone looking at a long list of links to be able to distinguish a manually created link from one created through automation. I initially had to separate two questions. How was the link created? Who clicked it later? A status lookup doesn't generate a click, and creating a link through MCP tells me nothing about the identity of its eventual visitor.

A session records human origin. A key records API origin unless the caller sends the exact MCP client marker. In that case I record agent origin and can accept a short optional label. I normalize and bound the label to 40 characters and drop invalid values. Historical links without a recorded origin stay unknown.

The holder of the credential can choose the marker. I describe the result as self-reported, keep it out of authorization and avoid using it to calculate different quotas. It would be a serious design error to give a caller a better allowance for claiming to be an agent.

## What crossed the test boundary

I recorded an API contract using isolated handlers and replayed it through HTTP mocks and actual in-process MCP sessions. The protocol tests exercise denied writes, invalid arguments, oversized replies, partial failures and upstream errors that must not leak their bodies. They also check that extra fields from the API do not simply pass through to the client.

The recorded attribution verification reports 51 MCP tests passing. The dispatch code caps serialized results at 262,144 bytes. I care about the negative tests as much as the successful calls because an integration that exposes an entire upstream error can undo careful filtering on the success path.

That test record does not establish live authorization for every tool, prove a remote notification was delivered or certify what a model will do with untrusted text. I would next add a contract test that sends the actual machine principal through each advertised route and compares the result against the capability description. I want a change in backend policy to make an outdated promise fail during review, before someone relies on it during an incident.

Sources: [mcp-server/mcp_server/app.py](../../mcp-server/mcp_server/app.py), [docs/mcp.md](../../docs/mcp.md), [docs/mcp-verification.md](../../docs/mcp-verification.md), [docs/adr/0014-mcp-http-boundary.md](../../docs/adr/0014-mcp-http-boundary.md), [docs/adr/0063-link-attribution.md](../../docs/adr/0063-link-attribution.md), [docs/design-agent-attribution-verification.md](../../docs/design-agent-attribution-verification.md), [mcp-server/tests/test_protocol.py](../../mcp-server/tests/test_protocol.py), [mcp-server/tests/test_attribution.py](../../mcp-server/tests/test_attribution.py), [app/api/routes.py](../../app/api/routes.py), [app/api/auth.py](../../app/api/auth.py), [app/services/link_attribution.py](../../app/services/link_attribution.py), [docs/trust-controls.md](../../docs/trust-controls.md), [docs/hosted-limits.md](../../docs/hosted-limits.md).
