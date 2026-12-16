---
title: "The route that cost me a histogram bucket"
slug: series-budget
summary: "I traced a failed series budget to one new usage route and checked which latency boundary I could afford to lose."
tags: ["Prometheus","OpenTelemetry","metrics"]
sources:
  - app/observability/cloud_metrics.py
  - docs/adr/0060-plans-and-entitlements.md
  - docs/design-entitlements-verification.md
  - docs/cloud-observability-verification.md
  - docs/design-anonymous-shorten-verification.md
  - tests/test_cloud_observability.py
  - docs/slo.md
  - grafana/cloud/hosted-latency.json
  - docs/adr/0045-hosted-cloud-observability.md
---

# The route that cost me a histogram bucket

I was adding a page where a workspace owner could see how much of the Free plan they had used. The failure that made me reconsider the design came from a test for telemetry. My plan for a read endpoint would have pushed the projected number of exported time series from 1,967 to 2,012. My test requires fewer than 2,000.

There was no new traffic behind those numbers. I had changed how many different requests the application could describe. That was enough to fail the check. I wanted my deployment on free tiers to remain predictable even when someone started exercising rarely used routes, so estimating from a quiet dashboard would have defeated the purpose of the test.

## Why a route costs more than a counter

I keep a Prometheus endpoint for local use. For the hosted system I export a selected set of measurements over OpenTelemetry. I wanted to ask which kinds of requests were failing and where latency was changing. I therefore kept the route template and status class on request counts and duration measurements.

I could have recorded every actual path. On a shortener that means the identifier being looked up becomes part of the measurement identity. Every new link could create another family of time series. It would also expose information in telemetry that I have no reason to put there. I use the route definition and a bounded fallback for unmatched requests. I leave the method out of these labels. That costs me the ability to split different operations sharing the same template by verb.

A histogram makes the cost less obvious. For each combination I need the finite buckets, a bucket covering the rest, a sum and a count. I also record a separate request counter. I then multiply that set by the five status classes. Here is the current budget calculation, after additional routes have been introduced.

From `app/observability/cloud_metrics.py`

```python
MAX_ROUTES = 48
BOUNDS = (0.025, 0.1, 0.5, 2.0)
# Histogram buckets (+Inf included), sum/count and request counter, plus gauges.
SERIES_BUDGET = (MAX_ROUTES + 1) * 5 * (len(BOUNDS) + 4) + 32
```

I read the extra one in the formula as a distinct allowance for the fallback. There is a misleading comment immediately above this excerpt suggesting the fallback is included in the route count. The executable test settles the question. It checks the application's templates separately, then generates observations for those values plus `other`. That difference matters when the remaining margin is small.

```mermaid
flowchart LR
  A[Request] --> B[Route template or other]
  B --> C[Status class]
  C --> D[Request counter]
  C --> E[Duration histogram]
  D --> F[Series estimate]
  E --> F
  G[Fixed allowance] --> F
```

Diagram description: Each route and status pair expands into a counter and a histogram before I add the fixed allowance.

## Choosing what to lose

My first option was to increase the ceiling. That would have made the test pass without telling me whether the new design fit the constraint. I could also have put the new route into the fallback group. I would then have deliberately hidden the one operation I had just added from an operator investigating its failure.

Another option was to merge status classes. The distinction between a client being refused and a server failing is one I use constantly. If an exhausted quota and a database failure move the same graph, I have to start every investigation by finding another source of information. I preferred losing some precision in a particular duration range.

I searched the alert definitions, dashboards, operational documentation, infrastructure settings and tests for each boundary. Searching for a decimal gives a surprising number of irrelevant matches. A retry delay and a fraction used in a cache rule can look like a latency requirement until I read the surrounding expression. I kept a record of which occurrences actually depended on the histogram.

The 0.1 second value corresponded to the cache-hit objective. The 0.5 second value mattered to the hosted latency alert and the miss target. I kept the outer values of 0.025 and 2 seconds. I found no dashboard or alert requiring the interior 0.25 second boundary. Removing it preserved the thresholds I needed to inspect directly.

There is still a cost. If observations cluster between 0.1 and 0.5 seconds, I now have less information about where they fall inside that range. An interpolated percentile can move even when the underlying requests have not changed. I would flag the bucket change when comparing measurements across releases.

## Running the arithmetic twice

| Configuration | Templates | Finite boundaries | Projected series |
|---|---:|---:|---:|
| Before usage | 42 | 5 | 1,967 |
| Usage with unchanged buckets | 43 | 5 | 2,012 |
| Usage with revised buckets | 43 | 4 | 1,792 |
| Current application | 48 | 4 | 1,992 |

The reservation of 32 for the rest of the measurements stays in every row. A boundary is expensive because it appears across every combination. Removing one released enough room to ship the usage endpoint and later additions. It also left me with another decision to make the next time the route inventory changes.

I kept the plan assignment operation in the operator interface rather than exposing a general HTTP plan change. Only Free is active. I didn't want a public surface implying that a customer could activate an unimplemented subscription. That choice made sense independently of the metric count. It would have been poor API design to remove an operation people genuinely needed just to make the multiplication work.

## Checking the estimate against actual instruments

A test that repeated my formula in another file could agree with me even if the SDK emitted a different shape. I create a meter and record a request and a latency for every supported combination. I read the resulting points, check the names of their attributes and count the actual histogram buckets. I add the sum and count for each histogram point and one for a counter point. The test then compares that result plus the fixed allowance with the production formula.

I separately inspect the application's route set. The [anonymous endpoint](03-anonymous-links.md) produced a useful failure when the application reached 48 routes and the allowance was still 47. A disabled feature still has a registered handler. Counting only the routes that happened to receive a request in a test would have missed it.

My treatment of authentication failures illustrates how I make the fixed part of that estimate useful. The local counter can tell me about reasons for failure. When I build the cloud observation I sum the samples for that counter. A change in the breakdown of reasons no longer creates a new set of cloud series. The cost is concrete. If I want to distinguish an increase in one particular cause from a general rise in failures, the aggregate alone cannot answer me.

For worker lag I took a different approach. I explicitly accept the analytics and abuse worker names. I need to know which consumer is behind because the response to delayed click counts is different from the response to delayed review. A process identifier would add another series whenever a process was replaced without helping me choose between those actions.

## What the ceiling cannot guarantee

I can defend 1,992 as the result of the repository's combination test. I cannot present it as a live Grafana billing measurement. The fixed allowance is a design choice. Resource labels from another deployment, extra exporters or unrelated workloads in a shared account can change what a provider actually sees.

I would next measure the non-request instruments with the same care as the request histogram and reconcile that inventory with a provider-side view. Before adding another route I would also ask which graph I would actually use during a failure. That question is more useful to me than finding another decimal to remove.

Sources: [app/observability/cloud_metrics.py](../../app/observability/cloud_metrics.py), [docs/adr/0060-plans-and-entitlements.md](../../docs/adr/0060-plans-and-entitlements.md), [docs/design-entitlements-verification.md](../../docs/design-entitlements-verification.md), [docs/cloud-observability-verification.md](../../docs/cloud-observability-verification.md), [docs/design-anonymous-shorten-verification.md](../../docs/design-anonymous-shorten-verification.md), [tests/test_cloud_observability.py](../../tests/test_cloud_observability.py), [docs/slo.md](../../docs/slo.md), [grafana/cloud/hosted-latency.json](../../grafana/cloud/hosted-latency.json), [docs/adr/0045-hosted-cloud-observability.md](../../docs/adr/0045-hosted-cloud-observability.md).
