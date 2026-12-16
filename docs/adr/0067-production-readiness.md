# 0067 — Production page conventions

**Status** Accepted

## Context

A single demo description obscured the public product. Visitors could lose workspace navigation on an invalid app URL. Shipping the workspace UI to marketing visitors also increased startup cost.

## Decision

- Use the shared branded system page with a home link and React reset for public, auth and app boundaries. Keep actual service state in the existing reliability banner. Scope the signed-in missing page to the protected `/app` segment. Keep redirect responses separate.
- Give slow segments route-shaped, motion-safe skeletons. Exercise them by delaying real screens in a disposable production build.
- Default to noindex. Opt catalog pages into canonical, social and search metadata. Maintain committed source dates alongside content, never a build timestamp. Keep structured data limited to product facts and dated articles.
- Use Chromium CDP on a throttled mobile viewport. Gate landing CLS below 0.05 and transferred JavaScript below 300,000 bytes. Track LCP below 2.5 seconds as a local target. See [measurement method](../web-performance.md).
- Fail the security contact test at 30 days or less remaining. Renew the fixed expiry in the security.txt handler before then. Use the abuse form when no valid contact address is configured.

## Consequences

Code splitting adds requests on some routes. Local timings vary and cannot establish field performance. Editorial dates and the security contact need maintenance. The global fallback can replace providers, so it cannot promise current API status.
