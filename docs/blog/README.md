# Relaymark engineering notes

I run Relaymark on free tiers. These essays distinguish local experiments and design checks from deployed behavior. Each article includes links to the implementation and verification records available when I wrote it.

1. [What I retry when a free server wakes up](01-free-tier-reliability.md)
   I separated waiting for the API from replaying a write, then tested what I could recover after losing state.
2. [What happens between a warning and a redirect](02-abuse-review.md)
   A warning can go stale while someone reads it. I explain where I check the destination again and how I measured missed detections.
3. [How I limited anonymous links without a visitor IP](03-anonymous-links.md)
   I used separate global budgets for attempts and creations, then worked through what happens when a shared limit is exhausted.
4. [A kill switch I can still reach during an incident](04-kill-switches.md)
   I kept the recovery path outside runtime restrictions and tested the race between a fresh change and a stale read.
5. [The route that cost me a histogram bucket](05-series-budget.md)
   I traced a failed series budget to one new usage route and checked which latency boundary I could afford to lose.
6. [Where tenant isolation actually happens in my PostgreSQL app](06-workspace-isolation.md)
   I enabled row security and still needed workspace predicates on every private query. The database role explains why.
7. [Why I counted 122 outcomes for 121 redirects](07-click-delivery.md)
   A paused broker exposed an ambiguous write. I followed it from a background queue through database commit and acknowledgement.
8. [What I let an AI agent do with a short link](08-mcp-access.md)
   I put MCP tools behind the existing HTTP API, separated permission from attribution and found a stale claim about admin access.
9. [All 24 design checks passed. They covered three titles.](09-design-fidelity.md)
   I measured typography and geometry against a reference and found that the missing comparisons mattered more than the pass rate.
10. [What I could validate about an AWS design without provisioning it](10-aws-validation.md)
   I separated Terraform checks from local Kubernetes experiments and wrote down which failures neither could detect.

[LinkedIn teasers](linkedin-teasers.md)
