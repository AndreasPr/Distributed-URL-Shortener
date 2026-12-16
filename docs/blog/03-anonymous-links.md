---
title: "How I limited anonymous links without a visitor IP"
slug: anonymous-links
summary: "I used separate global budgets for attempts and creations, then worked through what happens when a shared limit is exhausted."
tags: ["Redis","Turnstile","privacy"]
sources:
  - app/services/anonymous.py
  - docs/adr/0064-anonymous-quick-shorten.md
  - docs/design-anonymous-shorten-verification.md
  - docs/threat-model.md
  - tests/test_anonymous.py
  - app/middleware/hardening.py
---

# How I limited anonymous links without a visitor IP

I wanted a visitor to be able to make a short link without creating an account. My first question was how many links to allow per person. I had to abandon that question before I could design the endpoint. On my deployment on free tiers I could see the address of the proxy talking to the application. I had no reliable way to turn that into the address of the visitor.

Putting a limit on the address I could see would give unrelated visitors the same allowance. Trusting an incoming address header without knowing which proxy supplied it would let a caller choose the identity I used to enforce the limit. A cookie would give me a convenient browser identifier that someone could throw away. I decided to control how much work the entire feature could cause and accept that I could not promise everyone a fair share.

## An explicit exception

I kept the ordinary creation endpoint tied to a verified owner. Allowing a missing credential to quietly select an anonymous path would make a broken integration look like a successful one. The caller could receive a working link and later discover it was absent from their workspace and would expire.

I gave quick links a separate `POST /shorten/anonymous` contract. The visitor supplies a destination and a Turnstile response. The server determines origin and ownership. I don't try to recognize a customer from stray credentials on the request. A quick link lasts seven days and there is no operation to claim it later.

I left the feature disabled by default. The deployment must permit anonymous creation before the runtime control can make it available. The general link creation switch and read-only mode can also close it. The landing card needs an affirmative status and challenge configuration. Knowing that configuration exists tells me nothing about whether the challenge provider can answer right now. I keep that failure separate from the decision to display the form.

## Where I charge for work

I wanted malformed input to be cheap to reject. I also wanted to avoid paying for an unlimited number of remote challenge checks. Those goals are easier to reconcile once I specify what an attempt actually means. The input must pass validation before the attempt window applies. I return a fixed validation error without field names or submitted values. Even a field name can contain something a caller meant to keep private.

I allow 60 validly shaped attempts per minute globally by default. I reserve an attempt before asking Turnstile to verify the submission. I check both the hostname and the expected action. A challenge meant for a report should not be interchangeable with one for creating a link. A rejected challenge spends the attempt but never reaches the creation counters.

Then I check the creation windows together. The defaults are ten per minute and 200 per UTC day. I could increment the minute counter, inspect the daily allowance and compensate if the second check failed. A crash could leave a charge for a reservation I never intended to make. Concurrent callers could also race between checking a value and changing it.

From `app/services/anonymous.py`

```python
# Check all windows before incrementing either creation counter.
RESERVE = """
for i,key in ipairs(KEYS) do
  if tonumber(redis.call('GET',key) or '0') >= tonumber(ARGV[2*i-1]) then return i end
end
for i,key in ipairs(KEYS) do
  if redis.call('INCR',key)==1 then redis.call('EXPIRE',key,ARGV[2*i]) end
end
return 0
"""
```

The first loop inspects every requested window. If any window is full, it returns its position before making a change. Only after all of them pass does the next loop increment the counters and set expiry on first use. Running both loops in a Redis script keeps another request from slipping between them. This atomicity stops at Redis. I deliberately made no promise to roll back a reservation when a later database operation fails.

```mermaid
flowchart TD
  A[Validate input] --> B[Reserve an attempt]
  B --> C{Challenge accepted?}
  C -->|No| D[Stop before creation budgets]
  C -->|Yes| E[Reserve minute and day together]
  E --> F{Destination screening}
  F -->|Denied| G[Keep reservation]
  F -->|Gray| H[Create with warning]
  F -->|Low risk| I[Create short link]
```

Diagram description: A valid challenge unlocks a paired reservation, and a subsequent denial still consumes that capacity.

## The uncomfortable part of the policy

If a caller passes the challenge and then submits a denied host, I keep the reservation. Otherwise an unlimited stream of denied destinations could repeatedly exercise the more expensive path. A genuine visitor can also lose capacity to a transient failure after reserving. I can explain that cost up front. A refund mechanism across separate stores would give me another recovery problem.

A high heuristic score rejects the destination. For a gray result I save a warning before allowing the link to be used. I still use the usual asynchronous review process. I did not want the time or expense of an extra live model call to become the price of admitting every visitor.

An unavailable Redis store closes anonymous admission with a service error. That choice differs from what I want for an existing public redirect. When I cannot account for new work, I stop accepting it. Free Redis state can disappear on restart or eviction, so even a correct script cannot enforce an uninterrupted daily allowance across every possible failure. Fixed windows can also allow a burst across a boundary.

There is another boundary I would explain to someone operating this service. My counters use windows derived from the current time. When a minute ends the next request belongs to a different window, even if it arrives almost immediately after the previous one. I return a retry interval based on the exhausted window. A person seeing that response may never have used the service before. The message has to describe a global limit. Telling that visitor they personally submitted too many links would be an accusation I could not support.

## Keeping moderation possible

I put anonymous links in a reserved workspace with no members. Tenant lists and usage queries should never pick up those rows. I also refuse to issue a key or assign a plan to that workspace through the normal services. It would be a mistake to apply the same exclusion to every administrative query. A report on an anonymous link would then be invisible to the only people who could take it down.

Platform moderators still see the item with an Anonymous label. The per-code activity view omits it. Once a link expires, an existing row can return 410. After the cleanup job removes the row the answer becomes 404. I test those states separately because both are reasonable answers for the same code at different points in its life.

## What I could verify

The recorded browser run passed all 12 anonymous scenarios. The focused backend run covering anonymous creation, authentication boundaries and trace privacy passed 83 tests. I checked that a successful creation increments both the platform creation counter and the anonymous subset. Adding the two would double count quick links. I also checked refusals separately so a full budget does not look like a successful creation.

Those are fixture and application results. I did not measure an attack against a live free service or demonstrate that real visitors would always obtain a link. One determined caller can spend shared capacity. The feature also consumes room in my [metrics budget](05-series-budget.md) even when it is switched off.

Before enabling it I would rehearse a full daily window with synthetic submissions, including a store restart, and review the moderation workload produced by gray results. The decision I would want to make afterward is whether the convenience of a temporary link justifies sharing that limited capacity with strangers.

Sources: [app/services/anonymous.py](../../app/services/anonymous.py), [docs/adr/0064-anonymous-quick-shorten.md](../../docs/adr/0064-anonymous-quick-shorten.md), [docs/design-anonymous-shorten-verification.md](../../docs/design-anonymous-shorten-verification.md), [docs/threat-model.md](../../docs/threat-model.md), [tests/test_anonymous.py](../../tests/test_anonymous.py), [app/middleware/hardening.py](../../app/middleware/hardening.py).
