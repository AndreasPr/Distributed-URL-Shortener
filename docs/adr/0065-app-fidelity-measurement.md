# 0065 — App fidelity measurement and loaded-link statistics

**Status** Accepted

## Context
The prototype uses simulated workspace history. The dashboard already loads a filtered link list and health. Reference code must stay out of the application.

## Decision
Run the prototype in a scratch directory outside the repository. The local Playwright tool in `scripts/fidelity/` blocks third-party requests, uses a loopback fixture without real credentials, never imports from `docs/design-reference` and runs outside CI. Pair visible elements by role and order. Compare only matching nonempty text. A pass requires height within 8% of the reference and identical font size and weight.

Calculate clicks on listed links, seven-day expiries, agent-created links and the top links by clicks from the loaded rows only. Show the scope and loaded count. Count only explicit agent attribution. Keep workspace-wide counts on Settings usage and MCP.

## Consequences
These probes measure selected layout properties. Different text and missing counterparts limit coverage, and passing probes cannot establish pixel parity. Dashboard summaries change with filters and pagination, require no extra request and do not represent workspace totals.
