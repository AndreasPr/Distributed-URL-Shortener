---
title: "All 24 design checks passed. They covered three titles."
slug: design-fidelity
summary: "I measured typography and geometry against a reference and found that the missing comparisons mattered more than the pass rate."
tags: ["Playwright","accessibility","design"]
sources:
  - scripts/fidelity/measure.mjs
  - docs/adr/0063-link-attribution.md
  - scripts/fidelity/README.md
  - docs/design-fidelity-public-report.md
  - docs/design-fidelity-app-report.md
  - docs/adr/0065-app-fidelity-measurement.md
  - docs/adr/0066-single-palette-and-brand-mark.md
  - frontend/components/Brand.tsx
  - frontend/e2e/brand.spec.ts
  - docs/hosted-limits.md
---

# All 24 design checks passed. They covered three titles.

Every comparable element in my application layout report passed. Then I counted how many distinct pieces of text those comparisons represented. I had measured three titles. I could have described that run as perfect and still known very little about the visual quality of my dashboard.

I had a design reference and a working Next.js application for Relaymark. The reference could assume a convenient history of workspace activity. My application had to render the records a customer could actually access, including an empty workspace and a viewer who could not change anything. To use the reference responsibly I needed to separate a visual disagreement from a difference in what I could truthfully put on the page.

## What I wanted from a comparison

I can put two browser windows side by side and decide that one feels too dense. That is a useful starting observation, but a poor instruction for the next edit. Should I change the font size, reduce the card padding or give the heading enough width to stay on one line? Changing all three makes it difficult to learn which adjustment helped.

I considered comparing screenshots of the whole reference against the application. An extra line of honest product copy near the top could move every section below it. A pixel difference would correctly describe the displacement while telling me very little about whether I had built the wrong type scale. I still value screenshots of the application against itself for regressions. I wanted a different instrument for comparing pages that intentionally disagree.

I ran the reference in a scratch directory outside the application. The local comparison uses Playwright, blocks third-party requests and uses a loopback identity fixture for the working application. I kept the reference out of the production dependency graph and the comparison out of continuous integration. Nothing in a deployed page needs to execute the reference in order to render.

## Pairing elements before judging them

I collect visible landmarks, sections and headings. I use the element's role and position in the sequence to pair it with the corresponding observation from the other side. A heading with an explicit accessibility role and level can participate too. I normalize whitespace so incidental line breaks in the source don't invalidate an otherwise meaningful comparison.

I record the bounding rectangle and computed styles, including line height, padding and spacing. Recording something does not automatically make it a condition of passing. I wanted a small rule I could explain to someone looking at an unexpected result.

From `scripts/fidelity/measure.mjs`

```javascript
            const x = left.get(key),
              y = right.get(key);
            const status =
              !x || !y
                ? "single"
                : !x.text || x.text !== y.text
                  ? "text differs"
                  : Math.abs(y.height - x.height) <= 0.08 * x.height &&
                      x.size === y.size &&
                      x.weight === y.weight
                    ? "within"
                    : "outside";
```

A comparable pair needs identical nonempty text. I allow height to vary by up to eight percent of the reference height and require the same computed font size and weight. A missing counterpart gets a separate category. Different or empty text gets another. Neither one earns credit for looking plausible.

```mermaid
flowchart TD
  A[Pair by role and order] --> B{Both present?}
  B -->|No| C[Single]
  B -->|Yes| D{Same nonempty text?}
  D -->|No| E[Inspect content difference]
  D -->|Yes| F[Compare height and typography]
  F --> G[Within or outside tolerance]
```

Diagram description: The comparison separates absent and differently worded elements before applying its geometry and type checks.

## Reading the denominator

The application report contained 228 pairs. Of those, 204 had different or empty text. The remaining 24 were within tolerance. Another 626 observations had no partner. At desktop and phone widths in light and dark themes, the same settings heading appeared across four pages. Login and signup supplied the other distinct titles.

I had treated each viewport and theme as a useful independent place for something to go wrong. They are useful for that purpose. They do not turn one repeated heading into many different kinds of content. On the dashboard, all 16 pairs were in the different-text category. I had zero comparable results for that screen, so there was no basis for declaring it visually correct from this test.

The broader public comparison answered a different question. It allowed unlike text and exposed where content or geometry changed the page. The documentation page moved from 36 of 120 observations within tolerance to 62 of 128. Pricing moved from 50 of 108 to 68 of 108. The changed denominator on the documentation page is important. Changing the structure also changes the set of things available to measure.

I reviewed the outstanding items by section. A runnable example needs space for a copy control. An account limit can need more than one line on a narrow screen. A paid subscription control that cannot actually buy anything has no business occupying a matching rectangle. I recorded those reasons rather than shortening necessary instructions to improve a fraction.

## A dashboard number I refused to copy

The reference suggested a history of clicks across the workspace. I already had a list of links with click counts. Adding those values would be easy. Calling the result monthly traffic would require a time window and coverage that the list didn't supply.

I used the loaded rows for the click sum, upcoming expiries, explicit agent attribution and a chart ranking links by clicks. I show the scope and the number of loaded links. Filtering or paging can change those cards. The figures for the whole workspace stay where I already fetch usage. I deploy on free tiers where the API can sleep and database capacity is limited. Keeping these calculations in the browser avoids an additional request as the dashboard opens, including when the backend has just woken up.

This is where a visual comparison helped me decide what to do even though the text could never match. I could keep a chart in the intended location, use real values and give it a title that explained the smaller question it answered. When a filter changes the count, the reader can check it against the rows on screen.

I made another deliberate distinction for the agent count. A link can have a recorded agent origin, an ordinary API origin, a human origin or no historical attribution. Counting everything outside the human category would let missing data inflate a number that looked precise. I count explicit agent rows and describe the collection the count came from. That is why I want a reviewer to look at the card with an empty list as well as a populated one. Both states should make clear what question the number answers. I describe the limits of that attribution in [the MCP article](08-mcp-access.md).

## A failure that height cannot catch

During the design migration I had scoped the new palette to wrappers. A dialog mounted through a portal could land under the document body instead. It could have the correct dimensions and typography and still inherit the old accent. The same problem showed up around standalone boundaries and sample screens.

I moved the shared palette to the root and dark theme while retaining component styling hooks. I also used one brand component for the mark across sizes and image outputs. User-selected bio and QR colors remain independent. I check browser paint and accessibility separately because no amount of height matching will detect the wrong color or an invisible focus ring.

My next improvement would be stable semantic pairings for the important controls on each screen. An extra section near the top can disturb every later ordinal match. I would measure how many intended elements were actually paired before evaluating the pass rate. The question I now ask first is simple. Which part of the page could be badly wrong while this report stays green?

Sources: [docs/adr/0063-link-attribution.md](../../docs/adr/0063-link-attribution.md), [scripts/fidelity/measure.mjs](../../scripts/fidelity/measure.mjs), [scripts/fidelity/README.md](../../scripts/fidelity/README.md), [docs/design-fidelity-public-report.md](../../docs/design-fidelity-public-report.md), [docs/design-fidelity-app-report.md](../../docs/design-fidelity-app-report.md), [docs/adr/0065-app-fidelity-measurement.md](../../docs/adr/0065-app-fidelity-measurement.md), [docs/adr/0066-single-palette-and-brand-mark.md](../../docs/adr/0066-single-palette-and-brand-mark.md), [frontend/components/Brand.tsx](../../frontend/components/Brand.tsx), [frontend/e2e/brand.spec.ts](../../frontend/e2e/brand.spec.ts), [docs/hosted-limits.md](../../docs/hosted-limits.md).
