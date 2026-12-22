# 0070 — Budget hosted request counters and latency separately

## Context

ADR 0045 bounded hosted telemetry per process and resource. By ADR 0064,
48 registered templates and `other` cost 49 × 5 × 8 + 32 = 1,992 series.
Ten billing and webhook reservations would raise that to 2,392. The ceiling
is 2,000 and we require at least 150 spare series.

## Options

All rows include the ten reservations, `other` and the fixed allowance.

| Cloud option | Series | Trade-off |
| --- | ---: | --- |
| Keep all dimensions | 59 × 5 × 8 + 32 = 2,392 | Exceeds the ceiling |
| Keep two finite boundaries | 59 × 5 × 6 + 32 = 1,802 | Coarser redirect percentiles |
| Group 48 current templates into 34 labels | 45 × 5 × 8 + 32 = 1,832 | Loses endpoint detail |
| Combine responses into three classes | 59 × 3 × 8 + 32 = 1,448 | Loses redirect distinctions |
| Keep status on counters only | 59 × 12 + 32 = 740 | Loses hosted latency by status class |

## Decision

Export request counts by route and status class. Export latency by route
with finite boundaries at 0.025, 0.1, 0.5 and 2 seconds. Unknown templates
remain `other`. Keep local Prometheus unchanged.

Each route costs 12 series. Five counters, five buckets including +Inf,
one sum and one count give 59 × 5 + 59 × 5 + 59 + 59 + 32 = 740.
The 1,260-series margin applies to one resource. Replicas and overlapping
old and new series during deployment can increase account-wide usage.

## Consequences

The hosted redirect p95 panel and alert already aggregate buckets by
`le` for `/{code}`. The 5xx panel and alert still use the counter.
Private dashboards configured directly in Grafana Cloud were not verified.
Queries filtering hosted latency by status class lose that capability.

`RESERVED_BILLING_TEMPLATES` in `app/observability/cloud_metrics.py`
contains provisional names only. Reservations install no handlers or
runtime labels. A new distinct template must consume a reserved slot.
Remove the corresponding reservation, increment `MAX_ROUTES` and update
the allowance test in `tests/test_cloud_observability.py` in the same
change. Keep implemented plus reserved templates at 58. Review this
budget before adding a route outside the reservations. Methods sharing
an existing path template consume no additional slot.
