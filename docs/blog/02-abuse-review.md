---
title: "What happens between a warning and a redirect"
slug: abuse-review
summary: "A warning can go stale while someone reads it. I explain where I check the destination again and how I measured missed detections."
tags: ["abuse","moderation","evaluation"]
sources:
  - app/services/trust.py
  - app/abuse/classifier.py
  - docs/adr/0031-abuse-pipeline.md
  - docs/abuse-pipeline.md
  - docs/trust-controls.md
  - docs/threat-model.md
  - docs/eval-results.md
  - tests/test_trust_controls.py
  - docs/adr/0064-anonymous-quick-shorten.md
---

# What happens between a warning and a redirect

I can block a link while someone is reading the warning I put in front of it. That small timing problem changed the way I thought about abuse review in Relaymark. If the Continue button already contains a working destination, my decision to block the link may arrive too late. I need to make a fresh decision when the visitor actually leaves.

I run the hosted application on free tiers. I cannot assume a model provider will answer every request, that my consumer is always running or that I can afford to call either for every click. A malicious submission can be very cheap for its author and surprisingly expensive for me. I started by separating the work I can do before accepting a link from the work I can afford to finish later.

## A cheap decision before creation

For the normal creation route I require an active verified owner. A programmatic key can act for its verified creator. I considered treating every key as a separate allowance. Anyone who could create another key would then be able to multiply their budget. I charge successful creations against the person across workspaces and keys, with a separate limit for links held by a workspace.

The Free defaults are 20 creations per user per UTC day and 200 links per workspace. An expired link still occupies space until deleted. Deleting it can free space in the workspace, but it cannot undo the work I already paid for today. I test those cases separately because an implementation based on counting surviving rows would conflate them. The optional [anonymous route](03-anonymous-links.md) has a different policy and defaults to off.

I also reject my own configured hosts. One short URL leading to another makes it harder to show a useful destination and can create a loop. I wanted the operator to be able to deny a domain without redeploying and to cover its subdomains without matching unrelated names.

From `app/services/trust.py`

```python
def destination_denied(db: Session, url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower().rstrip(".")
    domains = (
        set(settings.PRODUCT_HOSTS)
        | {urlsplit(settings.PUBLIC_WEB_URL).hostname or ""}
        | set(db.scalars(select(DeniedDomain.domain)))
    )
    return any(
        domain and (host == domain or host.endswith("." + domain)) for domain in domains
    )
```

The dot in that suffix comparison is doing real work. A host that merely ends in the same letters should remain distinct. I normalize case and strip the terminal dot before comparing. The check is only as complete as the host list I configure. Adding another public alias without updating the list can leave a gap.

## Deciding when to wait

I could have put every new link in a queue and let it redirect immediately. That leaves a particularly uncomfortable interval for a suspicious link from a brand new account. I could instead have waited for a remote classification before completing every creation. A provider outage would then determine whether someone could create an ordinary link.

I use local analysis during probation. For an account less than 24 hours old, a score reaching the lower threshold can put a verdict on the link as it is created. My heuristics inspect the string without fetching the destination. They can notice properties such as an IP literal or a host mixing scripts. They cannot tell me what a page will serve to a particular visitor tomorrow.

For asynchronous review I keep a record of the work in the same PostgreSQL transaction as the link. An in-memory queue would have left me trying to discover which committed links were never checked after a restart. The relay sends a small event identifying the work. The worker retrieves the destination from the database and ends its read transaction before the potentially slow classification.

```mermaid
flowchart TD
  A[Accept link] --> B[Commit link and review work]
  B --> C[Worker loads destination]
  C --> D[Store verdict under lock]
  E[Visitor follows code] --> F{Current decision}
  D --> F
  F -->|Suspicious| G[Show warning]
  G -->|Continue| H[Recheck code and restrictions]
  F -->|Blocked| I[HTTP 451]
  H -->|Now blocked| I
  H -->|Allowed to proceed| J[Redirect]
```

Diagram description: Review and navigation can overlap, so Continue looks up the code again before a visitor can proceed.

A crash between broker acceptance and outbox cleanup can produce another delivery. I use the verdict's short code as its primary key and avoid overwriting an existing decision on replay. A moderator may have examined the link while the worker was away. Saving an older machine decision over that judgment would be a serious consequence of an otherwise ordinary retry.

## What I allow a model to see

A destination can include private information in a query string. I don't want a classification request to copy that information to another provider. In the combined classifier I reserve optional inference for the interval between the two thresholds. When that path runs I limit the input to a bounded host and path. I exclude the query, fragment, credentials and scheme. The remaining text is still untrusted. Quoting it and escaping the delimiters keeps the data inside the intended field. A path can still reveal sensitive material, which is one reason to keep inference optional.

I validate the returned structure before using it. An unavailable model and an invalid reply both produce a suspicious assessment, with different reasons. I want a reviewer to be able to tell a service failure from the classifier actually finding something concerning. If I disable inference altogether the lexical decision remains available. In that mode an intermediate score stays suspicious. I never interpret the score as the probability that someone will be harmed.

## Taking reports seriously without treating them as proof

A visitor can submit a report without being a customer. I require server-side challenge verification and limit submissions. A report can move a link into suspicious review. That has a cost for innocent publishers. Even a false accusation can put an extra page between someone and a legitimate destination.

I chose a warning for that intermediate state because I wanted a visitor to see the destination host and reasons before deciding. A malicious or blocked verdict returns HTTP 451. The Continue action takes the code and checks expiry, deletion, the denylist and the decision again. I never need to accept a replacement destination from the warning form. Only a platform moderator can make the global review decision.

The test I would show first is `test_probation_warning_continue_and_later_block`. It exercises a change in policy after the initial warning. I also test an older account separately and check that a new denylist entry affects existing redirects. A test limited to submitting a suspicious string would miss all of those transitions.

## Counting the misses

I measured the lexical scorer separately from the whole review system. The source sample contained 100 popularity-labeled benign URLs and 100 feed-labeled malicious URLs. I grouped related domains and kept the older test examples together. That gave me a comparison on the same 64 examples for both scorers.

| Scorer | Detected positives | Missed positives | False positives |
|---|---:|---:|---:|
| Earlier | 3 | 32 | 0 |
| Revised | 13 | 22 | 0 |

Recall rose from 8.5714% to 37.1429% on that comparison. The absence of false positives sounds encouraging until I consider that the negative side contained only 29 examples. The labels came from sources with their own biases. I had reused historical examples and made no live model calls. These results cannot establish how often a real visitor would see the wrong warning.

I would next collect a fresh, independently reviewed sample and reserve it before changing the features again. I would also measure how long a reported link waits for a person to examine it. A better classifier cannot resolve a growing queue on its own. Until I can measure both parts, I care as much about being able to reverse a bad decision promptly as I do about another improvement in recall.

Sources: [app/abuse/classifier.py](../../app/abuse/classifier.py), [app/services/trust.py](../../app/services/trust.py), [docs/adr/0031-abuse-pipeline.md](../../docs/adr/0031-abuse-pipeline.md), [docs/abuse-pipeline.md](../../docs/abuse-pipeline.md), [docs/trust-controls.md](../../docs/trust-controls.md), [docs/threat-model.md](../../docs/threat-model.md), [docs/eval-results.md](../../docs/eval-results.md), [tests/test_trust_controls.py](../../tests/test_trust_controls.py), [docs/adr/0064-anonymous-quick-shorten.md](../../docs/adr/0064-anonymous-quick-shorten.md).
