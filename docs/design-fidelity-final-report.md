# Console fidelity, run 2

Baseline `82bc419` (PR #124). Run 1 and the earlier route inventory follow this section.

## Repaired baseline

Run `npm run fidelity:gallery` with the local production build and fixtures
described below. For measurements only, both sides hide service status,
demo notices and cookie notices, then restore them for interaction shots.
Text and media masks still preserve layout. The first viewport uses an
independent screenshot at 1440×900 or 390×844. For strips, unwrap single
layout containers in main, group overlapping top-level children into
horizontal bands and pair by order. Align each pair at its top edge on the
larger canvas. Excess height counts as different. A single-screen fallback
uses the body when there is no main. Raw scores and boundaries are in
`fidelity-gallery/visual.json`. The gallery remains local and informational.

The table sorts by worst viewport first. Viewport and secondary full-page
percentages average four variants. Mean and worst cover all matched strips
in those variants. Box counts are within/outside/unpaired. Bands show
paired/unpaired. Unpaired bands are reported separately and excluded from
the mean. Different hierarchy and copy wrapping still affect the scores.

| Screen | View % | Mean % | Worst % | Full % | Boxes | Bands |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Flags | 98.36 | 99.86 | 100.00 | 98.56 | 0/16/246 | 12/4 |
| Customers | 95.15 | 95.94 | 100.00 | 96.39 | 0/16/342 | 12/0 |
| Overview | 95.13 | 95.60 | 100.00 | 96.48 | 0/24/334 | 12/4 |
| Queue | 94.74 | 96.27 | 100.00 | 95.39 | 0/16/332 | 12/0 |
| PublicBio | 82.64 | 91.08 | 100.00 | 92.64 | 0/16/210 | 4/8 |
| Onboarding | 57.13 | 99.34 | 99.62 | 89.10 | 0/0/450 | 4/16 |
| Webhooks | 55.39 | 73.02 | 98.94 | 65.11 | 9/63/322 | 12/8 |
| Billing | 51.10 | 71.41 | 99.61 | 80.55 | 9/63/424 | 12/8 |
| Analytics | 50.66 | 86.51 | 97.43 | 60.85 | 7/35/350 | 12/8 |
| Detail | 46.43 | 75.95 | 99.59 | 57.02 | 7/47/324 | 28/0 |
| MCP | 46.22 | 87.58 | 99.06 | 66.44 | 7/35/398 | 12/4 |
| Status | 45.38 | 58.81 | 100.00 | 62.62 | 4/56/106 | 16/0 |
| Usage | 45.06 | 67.65 | 99.46 | 59.02 | 7/39/374 | 12/8 |
| Settings | 45.06 | 67.65 | 99.46 | 59.02 | 7/39/374 | 12/8 |
| Audit | 44.57 | 71.08 | 98.84 | 53.28 | 9/59/296 | 12/4 |
| Dashboard | 42.41 | 71.58 | 91.20 | 69.44 | 7/47/636 | 20/0 |
| Keys | 42.18 | 72.08 | 98.38 | 49.35 | 9/63/306 | 12/8 |
| Signup | 40.63 | 96.13 | 96.46 | 40.63 | 0/0/112 | 4/12 |
| Login | 38.78 | 96.67 | 96.88 | 38.78 | 0/0/112 | 4/12 |
| Links | 35.92 | 93.32 | 99.90 | 87.85 | 7/39/1168 | 8/8 |
| Members | 33.34 | 71.97 | 99.04 | 46.08 | 9/59/360 | 12/4 |
| docs | 32.23 | 38.45 | 64.67 | 41.18 | 4/88/346 | 6/0 |
| developers | 31.52 | 31.44 | 72.06 | 31.83 | 8/84/198 | 20/0 |
| Report | 31.16 | 88.09 | 99.05 | 43.94 | 4/56/74 | 12/8 |
| Bio | 27.01 | 80.26 | 99.80 | 47.48 | 7/75/262 | 8/4 |
| Account | 23.11 | 71.87 | 99.16 | 35.13 | 9/59/316 | 12/16 |
| contact | 21.84 | 24.21 | 46.89 | 30.11 | 4/68/70 | 12/0 |
| use-cases | 21.50 | 37.79 | 94.07 | 50.03 | 4/80/254 | 12/0 |
| qr-codes | 16.05 | 45.22 | 84.92 | 48.87 | 4/76/258 | 16/0 |
| changelog | 15.83 | 42.22 | 66.68 | 54.94 | 4/96/202 | 8/0 |
| Landing | 14.81 | 27.09 | 91.61 | 32.47 | 42/210/354 | 28/0 |
| features | 12.30 | 28.18 | 45.38 | 32.45 | 28/176/150 | 28/0 |
| security | 11.64 | 38.29 | 97.96 | 43.27 | 14/102/34 | 12/4 |
| blog | 10.39 | 67.72 | 95.29 | 17.51 | 8/80/30 | 8/4 |
| about | 7.29 | 37.39 | 94.90 | 35.09 | 4/96/42 | 20/0 |
| pricing | 5.59 | 38.66 | 94.65 | 21.77 | 8/56/622 | 20/0 |

**Self-test.** An identical capture scored 0% on every measure. Moving the
same page 5 px scored 1.14% in the viewport and 0% after alignment. The
different page scored 94.99% in the viewport. Three tests passed with
`node --test scripts/fidelity/visual.test.mjs`.

**Regression check.** I built pre-Run-1 master (27be4b4) and measured
Status and Security using the same repaired script as PR #124. Status
stayed at 45.38% viewport and 58.81% mean strip. Its secondary full-page
difference rose from 52.14% to 62.62%. The shorter footer changes page
height outside main. Security improved from 35.71% to 11.64% viewport
and 57.10% to 38.29% mean, despite a secondary full-page increase from
37.59% to 43.27%. Neither regressed on the two primary measures. Protected
health checks remain (4), and security content omits unsupported claims
(1). No page changes were necessary for this check.

**Limits.** Admin overview and customers are placeholders (2). Flags and
Queue compare real permission-gated layouts with prototype data (4).
PublicBio, onboarding, Settings and Usage compare different page purposes
or embedded panels (4). Login and signup use the real authentication flow
(3) with no matching box hierarchy. Billing and Webhooks lack the prototype
backend (2). These comparisons are diagnostic only. Exact colour comparison
also flags background differences across large flat areas. The scores do
not establish that structurally paired sections express the same content.

## Console comparison after Run 2

Each arrow reads baseline → final. A single value means both runs round to
the same value. The first four measurements cover the entire screen pair
across light and dark at both sizes, including the shell. Strips cover main
content. Box counts read within/outside/unpaired. The last column separately
compares the first 256×900 pixels on each side of the desktop gallery PNGs
in both themes, including visible text, plus the desktop `/aside-1` box tree.
It is supplementary to the masked scores. A closed mobile drawer has no
persistent sidebar. “n/a” means there was no paired desktop aside in both
themes. In particular the prototype onboarding and admin layouts do not
provide that pairing. Settings uses the prototype Usage comparison.

| Screen | View % | Mean % | Worst % | Boxes | Desktop sidebar % (boxes) |
|---|---:|---:|---:|---|---|
| Dashboard | 42.41 → 39.75 | 71.58 → 69.82 | 91.20 → 95.26 | 7/47/636 → 7/51/676 | 20.43 (2/8/130) |
| Links | 35.92 → 32.69 | 93.32 → 92.61 | 99.90 → 99.76 | 7/39/1168 → 7/67/1128 | 20.37 (2/8/130) |
| Detail | 46.43 | 75.95 | 99.59 | 7/47/324 | 20.52 (2/8/128) |
| Onboarding | 57.13 → 61.26 | 99.34 → 96.80 | 99.62 → 99.29 | 0/0/450 → 0/0/498 | n/a (0/0/66) |
| Analytics | 50.66 | 86.51 | 97.43 | 7/35/350 | 20.91 (2/8/128) |
| Bio | 27.01 | 80.26 | 99.80 | 7/75/262 | 20.76 (2/8/128) |
| MCP | 46.22 | 87.58 | 99.06 | 7/35/398 | 20.95 (2/8/128) |
| Settings | 45.06 | 67.65 | 99.46 | 7/39/374 | 24.63 (2/8/128) |
| Usage | 45.06 | 67.65 | 99.46 | 7/39/374 | 24.63 (2/8/128) |
| Account | 23.11 | 71.87 | 99.16 | 9/59/316 | 22.32 (4/12/134) |
| Keys | 42.18 | 72.08 | 98.38 | 9/63/306 | 21.34 (4/12/134) |
| Members | 33.34 | 71.97 | 99.04 | 9/59/360 | 21.13 (4/12/134) |
| Audit | 44.57 | 71.08 | 98.84 | 9/59/296 | 25.06 (4/12/134) |
| Queue | 94.74 | 96.27 | 100.00 | 0/16/332 | n/a (0/0/102) |
| Flags | 98.36 | 99.86 | 100.00 | 0/16/246 | n/a (0/0/102) |
| Billing | 51.10 | 71.41 | 99.61 | 9/63/424 | 20.88 (4/12/134) |
| Webhooks | 55.39 | 73.02 | 98.94 | 9/63/322 | 21.06 (4/12/134) |
| Customers | 95.15 | 95.94 | 100.00 | 0/16/342 | n/a (0/0/102) |
| Overview | 95.13 | 95.60 | 100.00 | 0/24/334 | n/a (0/0/102) |

**Targets missed.** Every console pair exceeds both 3% viewport and 5%
mean strip. The Dashboard and Links viewport averages improved, while
the Dashboard worst strip and the embedded onboarding viewport got
worse. The dashboard's four cards wrap differently and the attribution
panel is shorter than the prototype time series. The prototype's page
state simulator is absent (4, production states follow requests). Links
has a fourth filter and taller management rows. The real detail page
remains unchanged, including its different section order and geometry.
There is no measured sidebar improvement. The missing meter, navigation
grouping and sample identity affect the account area. The remaining
differences in spacing, panel heights, row geometry and colour are open
visual work, not approved exemptions. Box pairing by hierarchy also
leaves many probes unmatched. No visual parity claim follows from the
passing functional checks.

### Deliberate differences

| Area | Reason |
| --- | --- |
| Monthly Redirects | (2) Neither the workspace usage response nor the plan catalog supplies monthly redirects used and allowed. There is no meter, populated state or populated-state test. |
| Plan | (4) Show the selected workspace plan when supplied. Omit it when missing and mark demo data Sample. |
| Clicks | (1) Sum lifetime click counts on loaded links. There is no monthly aggregate in those rows. |
| Active | (4) Count unarchived rows within the current selection. This describes archive state only, without asserting redirect availability. |
| Latency | (1) Show the next seven days of expiries instead of unsupported anycast telemetry. |
| Agents | (1) Count loaded links marked agent and identify attribution as self-reported. There is no invocation counter. |
| Traffic | (2) Give an explicit unavailable message for monthly history. The bars represent creation sources, with per-link click history linked through the real workflow. |
| Demo | (4) Keep the separate anonymous sample exercise and local-only creation alongside the console quick form. |
| Recent links | (4) Preserve top links, onboarding, health, filtering, import and working management actions on the dashboard. |
| Domain | (2) The client has one configured short base. Show it as read-only and label demo output as sample. |
| Metadata | (4) The create request accepts destination, alias, expiry and password. Title and tags remain in editing. |
| Advanced options | (4) Retain all existing UTM fields, replacement policy and preview, local expiry time and password restrictions. |
| Filters | (4) Retain Active as the initial selection and the existing archive, tag and origin queries. All Statuses and All Creators are selectable. |
| Tables and dialogs | (3) Preserve accessible labels, keyboard dialogs, visible focus and mobile actions. |
| CSV | (4) Keep the existing file validation, preview and confirmation flow. |
| Navigation | (4) Keep the approved Console label, fixed sidebar, single MCP page and account placement. |
| Pricing and legal | (1) Keep truthful placeholders and omit unapproved legal content. |

### Browser coverage

`console-visual.spec.ts` exercises a supplied plan, absent redirect quota,
dashboard navigation, cards, recent heading, quick POST and success with a
fixture, creator and status filters, campaign preview, random slug and CSV
chooser. Existing mixed-origin, row-count, creator permissions and
no-extra-request checks still apply.

| Existing spec | Reason for selector change |
| --- | --- |
| app-fidelity | Links trigger, destination, submit and the new advanced disclosure for UTM preview |
| auth | Dashboard trigger and form labels for the rate-limit flow |
| entitlements | Renamed dashboard trigger and form fields for quota denial |
| flags | Open advanced options for the password control |
| links | Destination, alias and creation labels in viewer, error and sample tests |
| password-links | Open advanced options and use the renamed fields in real and sample flows |
| shell | Match the two page-specific triggers and shared destination field in keyboard tests |

No snapshot, tolerance or CI gate changed. The first browser pass exposed a
duplicate demo input ID and a stale UTM interaction in both themes. The
dashboard now uses its own ID and the test opens Advanced Options.

### Local verification

| Check | Baseline | Final |
| --- | --- | --- |
| ESLint and TypeScript | Both exit 0 | Both exit 0 |
| Unit tests | 109 passed | 109 passed |
| Production build | Advisory exit 1, unchanged repeat exit 0 | Advisory exit 1, unchanged repeat exit 0 |
| Full Playwright | 254 passed, 1 skipped | 256 passed, 1 skipped |
| Isolated injected server error | Skipped in default build | 1 passed in disposable build |
| Clean make frontend-check | Separate checks above | Exit 0 |
| Metric tests | 3 passed on repaired tool | 3 passed |

The successful repeats do not address the Next.js 16.4.3 security warning.
No dependency changed. Browser tests use the local identity fixture,
intercepted calls and in-memory samples. They do not establish hosted
behaviour. No Run 3 page implementation changed.

# Relaymark screen comparison

## Visual clone, run 1

Base `27be4b4` (PR #123). The older comparison below uses a different baseline
and different probes. The [route inventory](#route-inventory-and-deviations)
still describes the product decisions. Only the marketing surfaces were
restyled. Console and workspace work in runs 2 and 3 has not started.

### How to read the scores

Run `npm run fidelity:gallery` from `frontend` with the three local processes
described under [Measurement](#measurement). Use the default gallery mode,
without the older flag that drops four routes. The reference runs in a
scratch copy. Both browsers block external traffic. Fixture sign-in and
intercepted API responses supply data. No live site or account is involved.

Each row combines light and dark at 1440×900 and 390×844. Lowest visual
agreement comes first, sorted by baseline pixel difference. The percentage
is total differing pixels divided by total compared pixels across all four
renders. Full pages align at the top left. Extra height counts as a difference.
Text is transparent and media are flat boxes. Wrapping, card counts, margins,
and heights still move later content. A one-channel difference counts.
`fidelity-gallery/visual.json` contains the four individual percentages,
12-column by 8-row percentage grids, box measurements and property misses.
The matching `*-heat.png` files show differing pixels in red.

**Box order is paired / within / outside / unpaired.** Pairing uses role and
ordinal under the nearest measured ancestor, never label text. Dimensions,
absolute position, padding, gaps, border widths, corner radii and SVG sizes
allow 2 px or 5% of the reference, whichever is larger. Computed background,
shadow and visible border colours must match exactly. Unpaired counts include
both sides. Different landmark nesting can prevent even similar components
from pairing. Zero paired is inconclusive. These selectors cannot identify
every unmarked custom container. No score affects CI.

| Screen | Different pixels %, before → after | Boxes, before → after |
| --- | ---: | ---: |
| Flags | 97.02 → 97.02 | 16/0/16/254 → 16/0/16/254 |
| Customers | 93.99 → 93.99 | 16/0/16/350 → 16/0/16/350 |
| Queue | 93.97 → 93.97 | 16/0/16/340 → 16/0/16/340 |
| Overview | 93.92 → 93.92 | 24/0/24/342 → 24/0/24/342 |
| PublicBio | 90.81 → 90.81 | 16/0/16/210 → 16/0/16/210 |
| Onboarding | 89.36 → 89.36 | 0/0/0/454 → 0/0/0/454 |
| Links | 87.55 → 87.55 | 46/7/39/1172 → 46/7/39/1172 |
| Billing | 80.81 → 80.81 | 58/0/58/460 → 58/0/58/460 |
| changelog | 69.23 → 57.26 | 100/0/100/142 → 100/0/100/210 |
| Dashboard | 68.96 → 68.96 | 54/7/47/640 → 54/7/47/640 |
| MCP | 65.28 → 65.28 | 42/7/35/402 → 42/7/35/402 |
| Analytics | 61.37 → 61.37 | 42/7/35/354 → 42/7/35/354 |
| Settings | 60.52 → 60.52 | 46/7/39/378 → 46/7/39/378 |
| Usage | 60.52 → 60.52 | 46/7/39/378 → 46/7/39/378 |
| Webhooks | 60.01 → 60.01 | 58/0/58/358 → 58/0/58/358 |
| Detail | 59.92 → 59.92 | 54/7/47/328 → 54/7/47/328 |
| features | 57.59 → 33.26 | 204/18/186/146 → 204/20/184/158 |
| Audit | 57.57 → 57.57 | 54/0/54/332 → 54/0/54/332 |
| use-cases | 55.56 → 42.14 | 100/0/100/214 → 84/0/84/262 |
| Landing | 53.23 → 28.95 | 232/34/198/374 → 252/68/184/362 |
| docs | 51.73 → 43.01 | 92/0/92/298 → 92/0/92/354 |
| Bio | 50.66 → 50.66 | 82/7/75/266 → 82/7/75/266 |
| Status | 49.88 → 59.93 | 60/0/60/114 → 60/0/60/114 |
| Keys | 49.71 → 49.71 | 58/0/58/342 → 58/0/58/342 |
| developers | 48.83 → 32.38 | 84/4/80/198 → 92/4/88/206 |
| Members | 47.43 → 47.43 | 54/0/54/396 → 54/0/54/396 |
| qr-codes | 46.46 → 45.90 | 80/0/80/250 → 80/0/80/266 |
| Report | 41.39 → 39.54 | 60/0/60/82 → 60/0/60/82 |
| about | 39.07 → 33.41 | 100/0/100/50 → 100/0/100/50 |
| security | 38.59 → 41.36 | 116/0/116/42 → 116/12/104/42 |
| Account | 38.20 → 38.20 | 54/0/54/352 → 54/0/54/352 |
| pricing | 37.28 → 21.97 | 64/0/64/614 → 64/2/62/630 |
| contact | 36.07 → 31.09 | 68/0/68/82 → 72/0/72/78 |
| blog | 33.23 → 16.17 | 88/0/88/38 → 88/2/86/38 |
| Signup | 31.52 → 31.52 | 0/0/0/120 → 0/0/0/120 |
| Login | 30.85 → 30.85 | 0/0/0/120 → 0/0/0/120 |

### Remaining misses by screen

The last column identifies the most frequent mismatched box properties,
counting each box once per property family. These are measured symptoms.
They do not establish that every pixel miss is caused by those properties.
The state count covers only files referenced by this run, excluding stale captures.

| Screen | Views below 3% (of 4) | State shots | Most frequent differences |
| --- | ---: | ---: | --- |
| Flags | 0 | 40 | top (16), height (12), left (12) |
| Customers | 0 | 40 | top (16), height (12), left (12) |
| Queue | 0 | 56 | top (16), height (12), left (12) |
| Overview | 0 | 28 | top (24), left (20), height (16) |
| PublicBio | 0 | 34 | height (16), padding (12), top (12) |
| Onboarding | 0 | 36 | No matching structural keys |
| Links | 0 | 88 | padding (20), top (20), border (18) |
| Billing | 0 | 48 | top (48), height (36), width (30) |
| changelog | 0 | 36 | top (94), height (80), border (58) |
| Dashboard | 0 | 96 | top (28), border (26), height (26) |
| MCP | 0 | 56 | top (16), left (14), padding (12) |
| Analytics | 0 | 80 | top (16), border (14), height (14) |
| Settings | 0 | 60 | top (20), height (18), padding (16) |
| Usage | 0 | 60 | top (20), height (18), padding (16) |
| Webhooks | 0 | 44 | top (48), height (36), width (28) |
| Detail | 0 | 76 | top (28), border (26), height (26) |
| features | 0 | 40 | top (136), height (96), border (82) |
| Audit | 0 | 72 | top (44), height (32), columnGap (24) |
| use-cases | 0 | 52 | top (84), height (62), width (46) |
| Landing | 0 | 56 | height (118), border (92), background (72) |
| docs | 0 | 40 | top (92), height (60), border (46) |
| Bio | 0 | 64 | border (54), left (54), height (52) |
| Status | 0 | 36 | top (60), height (44), left (22) |
| Keys | 0 | 64 | top (48), height (36), width (28) |
| developers | 0 | 44 | top (86), height (62), border (42) |
| Members | 0 | 72 | top (44), height (32), columnGap (24) |
| qr-codes | 0 | 64 | top (76), height (60), left (40) |
| Report | 0 | 64 | top (60), height (44), left (20) |
| about | 0 | 40 | top (100), height (76), border (46) |
| security | 0 | 40 | top (92), height (72), border (46) |
| Account | 0 | 76 | top (44), height (28), columnGap (24) |
| pricing | 0 | 52 | top (52), height (42), left (26) |
| contact | 0 | 52 | top (70), height (50), width (30) |
| blog | 0 | 40 | top (76), height (66), border (46) |
| Signup | 0 | 24 | No matching structural keys |
| Login | 0 | 24 | No matching structural keys |

Capture inventory across all four variants per screen (counts, not pass rates)

- **reference** card-focus 24, card-hover 64, empty 52, input-focus 52, input-hover 52, loading 52, nav-focus 132, nav-hover 132, open 86, populated 52, primary-focus 124, primary-hover 124.
- **actual** card-focus 44, card-hover 88, input-focus 52, input-hover 52, nav-focus 144, nav-hover 144, open 104, primary-focus 112, primary-hover 112.
- **lists** empty 32, pending 32, populated 32.

**The target was missed on all 36 screens.** None of the 144 variants fell
below 3%. Of 2,300 structurally paired boxes, 164 passed all property checks.
The four admin views, public bio, and onboarding have substantial structural
differences. Login, signup and onboarding had no pairable box paths.
Unchanged app values are baselines for future work, not a parity claim.

Two scores regressed. In light desktop Status, the real main area remained
1,036 px tall against 1,323 px in the reference. The compact footer fell from
485 to 317 px against 385 px, increasing the missing area at the bottom.
On light mobile Security, the main area fell from 1,700 to 1,550 px against
2,054 px, and the footer fell from 1,005 to 700 px against 769 px. These
height differences contribute to the result. They do not explain every
changed pixel. All desktop marketing pages using the fixture banner also
start the main area 37 px lower than a reference with no banner.

Follow-up work should check the footer's overall height without restoring
the oversized link padding, security card density, QR layout, documentation
section heights and use-case panels. Keep the protected health contract.
Run 2 (dashboard, links and sidebar) and run 3 (bio, analytics, MCP,
keys, members and account) remain unstarted. The test-only synchronization
below makes no change to account UI.

### Decisions and remaining differences

These reasons explain intentional differences only. They do not excuse
remaining paint or geometry misses. See the route inventory for individual
unsupported features and real contracts.

| Surface | Difference kept and reason |
| --- | --- |
| Shared chrome | 4. The real reliability banner occupies space above the header and moves all subsequent boxes. Console stays the primary label. |
| Navigation | 3. Actions that navigate retain link semantics. Buttons and main controls retain keyboard focus indicators and 44 px targets. Footer text links use compact line spacing. |
| Landing | 4. Real anonymous availability, API examples and sample panels control height. The copy action confirms a successful clipboard write for two seconds and provides a fallback on denial. |
| Landing and Features | 3. Darker light-theme text shades protect contrast on small labels. Decorative tiles use the reference hues. |
| Pricing and landing plans | 2. The real Free limits and planned tiers replace prices, paid features and discounts. Contact links go to /contact. Annual billing stays unavailable. |
| QR | 4. Static SVG, PNG, preview and clipboard actions retain the existing generator, contrast controls and error handling. |
| Use cases | 1. Real workflows and sample scenarios replace invented outcomes. |
| Developers | 4. Radix keyboard tabs expose the four working examples. The generated tool list determines how many tiles are present. |
| Docs | 4. Sidebar links double as the table of contents for six real sections. There is no invented spec version. |
| Blog and changelog | 1. Real categories and merged changes replace estimates, avatars and sample versions. |
| About and security | 1. No fabricated people, credentials or trust marks. |
| Contact | 2. Real report and configured contact paths replace simulated form submission. |
| Status, report and authentication | 3, 4. Real sign-in, CAPTCHA and service checks remain. No auth or server changes. |
| Bio and onboarding | 4. A public fixture profile and the embedded onboarding checklist have different hierarchies from their reference marketing and standalone screens. |
| Admin and remaining console | 2, 4. The real shell and fixtures retain current functionality, planned placeholders, no collapse or top-bar account control, and one MCP destination. No legal pages added. |

### Verification record

The baseline gallery initially encountered a drawer covering the simulator.
The completed run captures simulator states first. Signup's reference resets
to login on reload. Its baseline was recaptured against master after the
adapter was corrected to select signup again for mobile.

The state manifest in each JSON row records available hover and keyboard
focus shots, open menus and simulator states. Keyboard focus is recorded
only if Tab returned to the target with visible focus. A card can use a
focusable descendant. A missing capture is not evidence that the state
is inaccessible. Menu and simulator captures exercise visual states through
DOM activation. Playwright tests separately exercise keyboard behaviour.
Dashboard, Links, Keys, Audit, Members, Queue, Flags and Analytics also
have pending, empty and populated response captures at both sizes and
themes. A pending request does not imply a visible skeleton. Static lists
and nested lists without their own fixture are not comprehensively covered.

- Added `visual-public.spec.ts` for landing Copy and Copied, developer tab
  navigation, documentation anchors, QR copying and invalid-input actions.
- Changed only the planned-tier case in `marketing.spec.ts` to check a real
  contact destination, missing checkout controls and no price numbers.
- Added two local `visual.test.mjs` checks for pairing and tolerances.
- The first edited browser run had 250 passes, four privacy image failures
  and one conditional skip. Reviewed the four diffs against fresh master
  captures. No comparison threshold changed.

| Refreshed privacy image | Reason |
| --- | --- |
| privacy-light-1280.png | White marketing canvas and compact footer reduce height from 2412 to 2245 px. |
| privacy-dark-1280.png | Compact footer reduces height from 2412 to 2245 px. |
| privacy-light-390.png | White canvas and stacked compact columns reduce height from 3882 to 3577 px. |
| privacy-dark-390.png | Stacked compact columns reduce height from 3882 to 3577 px. |

**Test synchronization.** After the final public adjustments, two full runs
each had 253 passes, one conditional skip and one failure at the global
sign-out dialog. Traces put click initiation 74 and 84 ms before the
profile request began. In `frontend/e2e/account-keys.spec.ts` the test now
waits for the fixture email to become visible within the Profile region
before clicking. Existing assertions, timeouts, production files and
Playwright settings are unchanged by this fix. The complete spec ran with
`--repeat-each=10 --workers=1 --max-failures=1`. All 120 tests passed in
2.6 minutes, including all ten sign-out cases.

The synthetic mask check used the project's inline style policy. Changing
only the text and SVG paint produced zero differences. A 10×20 px rectangle
outside the media mask changed exactly 200 pixels and one entire grid cell.
A stricter experimental nonce-only **style** policy blocked screenshot
styles. The script does not establish masking under that different policy.
A rectangle initially overlapping the mask changed only its uncovered area.

| Check | Base | Final |
| --- | --- | --- |
| ESLint and TypeScript | exit 0 | exit 0 |
| Unit suite | 109 passed | 109 passed |
| Production build | exit 1 then 0 | exit 1 then 0 |
| Clean make frontend-check | — | exit 0 |
| Isolated injected-error build test | separate fixture | 1 passed |
| Structural comparison tests | new | 2 passed |
| Gallery | 144 comparisons | 144 comparisons, 1,894 state captures |
| Full Playwright | 250 passed, 1 skipped | 254 passed, 1 skipped, exit 0 |

Next.js 16.4.3 reported a security advisory on the first build attempts.
Unchanged retries succeeded. The advisory remains unresolved. Fixture
logs also included broken pipes during browser navigation. The final
ordinary suite used six workers and no retries. The conditional skip is
the injected server-error test, which passed in a separate production
build. No live services or deployed behaviour were verified.

## Previous console destination pass

Baseline master was 5914d56. This is a local layout comparison with a
fixture identity provider. Reference content is design input only.

## Route inventory and deviations

Reason codes follow AGENTS.md. **1** means the claim is unverifiable,
**2** means the backend lacks the capability, **3** covers accessibility,
security or CSP, **4** preserves an existing application contract.

| Prototype | Application | Decision |
| --- | --- | --- |
| / | / | 1, 4. Real copy and flag-controlled creation replace the simulated result and endorsements. |
| /features | /features | 1. Only documented capabilities and labeled samples. |
| /use-cases | /use-cases | 1. Actual workflows replace customer stories and fabricated revenue. |
| /pricing | /pricing | 2. Show real free quotas and planned tiers without purchase controls. |
| /docs | /docs | 4. Existing API signatures and working example controls. |
| /developers | /developers | 4. Keep the actual API and MCP setup. |
| /blog | /blog and /blog/[slug] | 1. Existing engineering articles determine card count. |
| /changelog | /changelog | 1. Real release history determines timeline height. |
| /about | /about | 1. No invented team or company statistics. |
| /contact | /contact | 2. Existing contact paths in place of a submission service. |
| /security | /security | 1. No sample public key or unverified certifications. |
| /status | /health | 4. Signed-in dependency checks, no invented uptime history. |
| /report | /report/[code] | 3, 4. Requires a code and Turnstile. |
| /qr-codes | /qr-codes | 4. Preserve working local generation and download controls. |
| /link-in-bio | /#bio and /app/bio | 4. The prototype mixes a marketing pitch and editor. Actual editing requires a session. |
| /bio/:handle | /bio/[handle] | 3. The published profile stands alone without marketing or authenticated requests. |
| /login | /login and /signup | 3, 4. Separate real authentication flows and CAPTCHA. |
| /onboarding | /dashboard checklist | 4. Checklist and progress live in the workspace. |
| /app | /dashboard | 1. Loaded-link cards and ranking replace fabricated trends and edge data. |
| /app/links | /links | 4. Keep actual query filters, actions and pagination. |
| /app/links/:id | /links/[code] | 4. Real status, destination disclosure rules and per-link analytics. |
| /app/analytics | /analytics | 2. Per-link selection instead of simulated workspace traffic and geography. |
| /app/bio | /app/bio | 4. Real profile fields, warning states and constrained preview. |
| /app/mcp | /app/mcp | 2. One AI Agent MCP item. Local client configuration, manifest, copy and attribution remain. One “Not built yet” note replaces the simulator, hosted registration, per-agent permissions and agent click counts. No fabricated gateway status or live agents. |
| /app/settings/account | /account | 3. Preserve verification, export, sign-out and deletion confirmation. |
| /app/settings, /app/keys, /app/settings/keys | /app/keys | 3. Real scopes, one-time secret and revocation. |
| /app/members, /app/settings/members | /app/settings/members | 4. Actual role and invitation semantics. |
| /app/usage, /app/settings/usage | /settings#usage | 4. Meter section and real plan declarations. Appearance at /settings has no direct prototype. |
| /app/settings/audit | /app/settings/audit | 4. Actual event list and access checks. |
| /app/webhooks, /app/settings/webhooks | /app/settings/webhooks | 2. Under development. API keys are available, webhook registration and delivery are absent. |
| /app/billing, /app/settings/billing | /app/settings/billing | 2. Under development. Link to workspace usage without checkout or invoices. |
| /admin | /app/admin/overview | 2, 3. Platform-admin preview links to service health. No cluster telemetry. |
| /admin/customers | /app/admin/customers | 2, 3. Platform-admin preview links to review. No customer records or simulated controls. |
| /admin/flagged | /flagged | 3. Existing platform review queue unchanged. |
| /admin/flags | /app/admin/flags | 3. Existing platform controls unchanged. |
| /admin/preview | Skipped | 4. Design showcase only. |
| /legal/terms, /legal/privacy, /legal/aup, /legal/cookies, /legal/subprocessors | /terms, /privacy, /aup, /cookies, /subprocessors | 4. Existing pages unchanged. |
| /legal/refunds | — | not created, needs owner or legal decision |
| /legal/dpa | — | not created, needs owner or legal decision |
| /design-system, /app/design-system | /design | 4. Shared gallery. |
| /404, wildcard, /500 | Existing not-found and error boundaries | 4. Actual error states rather than demo routes. |
| /429, /maintenance, /expired-link, /blocked-link | Existing rate-limit, unavailable, expiry and blocking responses | 4. Triggered by actual request outcomes. |
| /email-verification-needed, /verify-email | Existing verification UI and /auth/callback | 3. Preserve the session and provider contract. |

The admin prefix already contains /app/admin/flags. No /app/admin index,
proxy exemption, role change or new server endpoint was added. The two
admin links are isolated in platform navigation. The existing identity
check renders the same inline 403 message for non-admins. This is a UI
state, not a new HTTP authorization boundary. No admin data is loaded by
the preview components. The demo omits destinations that would require
leaving its local sample session (4).

## Measurement

Follow [the local setup](../scripts/fidelity/README.md) through starting
the isolated Vite reference, fixture identity provider and production Next
server. From the checkout's frontend directory run `npm run fidelity:gallery`.
Inspect the ignored repository-root `fidelity-gallery/` folder. PNG names
are screen-theme-width, reference on the left and app on the right.
The JSON is local and includes fixture text. Never publish it. Stop the
three processes as in the setup guide. No package installation is added
to the project. The existing non-gallery comparison and CI guard remain.

For the baseline I used the same adapter with --baseline against the
unmodified production build. It omits the four absent pages. I captured
both themes at 1440×900 and 390×844. The gallery uses the existing sample
renderers for Dashboard, Links, Detail, Analytics, Bio editor, MCP,
Appearance, Usage and Onboarding. Usage and Onboarding probes are limited
to their relevant sections. Settings compares to the closest reference
usage screen. The protected previews, keys, account, members, audit and
health use signed-in fixtures. Moderation uses the real page components
with the test identity marked platform admin and empty responses, never
live customer records.

The first two ratios use the existing tolerance on landmarks and headings
paired by element role and document order. Equal nonempty normalized text,
height within 8%, identical font size and weight. A second comparison
checks font size and weight on **every paired heading**, including different
text. This exposes typography mismatches hidden by copy changes. 0/0 means
no comparable pair. A dash means the route did not exist. Neither measure
is a pixel score. A new match can change the denominator.

| Screen | Before | After | Heading style before | Heading style after | Different text after | Unpaired after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Account | 4/4 | 4/4 | 4/8 | 8/8 | 16 | 46 |
| Analytics | 0/0 | 0/0 | 4/4 | 4/4 | 16 | 50 |
| Audit | 4/4 | 4/4 | 4/8 | 8/8 | 16 | 14 |
| Billing | — | 4/4 | — | 4/4 | 12 | 42 |
| Bio | 0/0 | 0/0 | 4/8 | 4/8 | 20 | 22 |
| Customers | — | 4/4 | — | 4/4 | 8 | 18 |
| Dashboard | 0/0 | 0/0 | 4/4 | 4/4 | 16 | 66 |
| Detail | 0/0 | 0/0 | 2/4 | 4/4 | 16 | 54 |
| Flags | 0/0 | 0/0 | 4/4 | 4/4 | 12 | 30 |
| Keys | 4/4 | 4/4 | 4/8 | 8/8 | 16 | 14 |
| Landing | 42/42 | 58/58 | 66/76 | 76/76 | 54 | 24 |
| Links | 0/0 | 0/0 | 4/4 | 4/4 | 16 | 6 |
| Login | 4/4 | 4/4 | 4/4 | 4/4 | 0 | 12 |
| MCP | 0/0 | 0/0 | 4/16 | 16/16 | 28 | 66 |
| Members | 4/4 | 4/4 | 4/8 | 8/8 | 16 | 38 |
| Onboarding | 0/0 | 0/0 | 0/4 | 4/4 | 4 | 4 |
| Overview | — | 4/4 | — | 4/4 | 8 | 14 |
| PublicBio | 0/0 | 0/0 | 0/4 | 0/4 | 12 | 24 |
| Queue | 0/0 | 0/0 | 4/4 | 4/4 | 12 | 14 |
| Report | 2/2 | 2/2 | 4/4 | 4/4 | 10 | 8 |
| Settings | 4/4 | 4/4 | 4/8 | 8/8 | 16 | 54 |
| Signup | 4/4 | 4/4 | 4/4 | 4/4 | 0 | 12 |
| Status | 2/2 | 2/2 | 12/12 | 12/12 | 18 | 32 |
| Usage | 0/0 | 0/0 | 0/4 | 4/4 | 4 | 56 |
| Webhooks | — | 4/4 | — | 8/8 | 16 | 10 |
| about | 2/2 | 2/2 | 36/36 | 36/36 | 54 | 4 |
| blog | 2/2 | 2/2 | 16/16 | 16/16 | 22 | 4 |
| changelog | 2/2 | 2/2 | 24/24 | 24/24 | 30 | 52 |
| contact | 2/2 | 2/2 | 4/4 | 4/4 | 10 | 20 |
| developers | 2/2 | 2/2 | 4/8 | 4/8 | 14 | 52 |
| docs | 26/26 | 26/26 | 24/24 | 24/24 | 34 | 8 |
| features | 2/2 | 6/6 | 20/32 | 32/32 | 58 | 16 |
| pricing | 26/26 | 26/26 | 24/24 | 24/24 | 6 | 40 |
| qr-codes | 2/2 | 2/2 | 8/20 | 8/20 | 26 | 36 |
| security | 2/2 | 2/2 | 36/36 | 36/36 | 50 | 12 |
| use-cases | 2/2 | 2/2 | 20/20 | 20/20 | 26 | 28 |
| Combined | 144/144 | 180/180 | 356/444 | 440/464 | 692 | 1002 |

### Residual comparisons

The first measured implementation had two misses, overview h1 at 390 in
both themes (32px against 64px). Restoring page padding and placing a
truthful Preview badge where live status would appear fixed both. No
equal-text probe is outside tolerance in the last capture.

The supplemental heading test has six different pairs at both widths in
both themes. These are all the mismatches by role and ordinal.

| Screen and probe | Difference and reason |
| --- | --- |
| Bio h3 1 | 4. The first reference card title (14/600) pairs with the display name (14/700). The reference phone name itself uses bold. |
| PublicBio h1 1 | 3, 4. Reference advertises the editor (48 desktop, 30 phone, 800). Published profile shows only the name (30/700) with no editor or account shell. |
| developers h2 1 | 3. Key scopes is an accessible card heading (14/700). The reference uses h3 for these cards before the first h2. The actual MCP section title matches 20/700. |
| qr-codes h2 1 | 3. The working studio starts with h2 (16/600) instead of skipping to h3. The later informational title is 24/700 as in the reference. |
| qr-codes h3 1 | 3, 4. Fixed address (14/700) pairs with the controls heading (16/600), which is an h2 in the app. |
| qr-codes h3 2 | 3, 4. Local generation (14/700) pairs with the preview heading (16/600), also an h2 in the app. |

Other common differences include the service strip and demo banner shifting
content down (4), real plan and identity information instead of reference
totals (1), visible focus and larger touch targets (3), and the protected
console instead of the reference's separate admin shell (4). The four new
destinations omit simulator switches, charts, customer lists, payment
forms and delivery records (1, 2). Existing code captions use the caption
variant so they no longer shift the heading sequence.

## Checks and limits

| Check | Baseline | Final |
| --- | --- | --- |
| ESLint, tsc --noEmit | exit 0 | exit 0 |
| npm test | 109 passed | 109 passed |
| Production build | exit 1 then 0 | exit 1 then 0 |
| npm run test:e2e | 241 passed, 1 skipped | 250 passed, 1 skipped |
| Isolated system error fixture | excluded from ordinary build | 1 passed separately |
| Gallery | 128 PNGs | 144 PNGs |

Next.js 16.4.3 raised its security advisory before the successful retries.
No upgrade was made. An initial scratch unit run lacked repository files
(107 passed, two failed). The complete checkout supplied those files.
The prototype content scan subsequently caught local JSON under frontend.
Moving the ignored gallery to the checkout root fixed that without a test
exemption. The first full implementation run had two brand size failures
(248 passed, one skipped). The isolated error test emitted a fixture
BrokenPipeError during teardown and exited 0.

- agent-attribution.spec.ts follows the single AI Agent MCP navigation item,
  real server heading, Sample heading and one unavailable-capabilities note.
- brand.spec.ts checks 24px on desktop detail and keeps analytics at 20px.
- development.spec.ts adds eight page/theme cases covering navigation,
  real links, title, robots, sitemap, form and number absence, console,
  overflow and axe. One more case checks denied admin access and hidden links.
- demo-light-1280.png and demo-dark-1280.png each passed the existing
  comparison with the relabeled MCP navigation entry. No refresh.
- demo-light-390.png and demo-dark-390.png each passed with the drawer
  closed. No refresh. No other snapshot or tolerance changed.

All listed pairs were captured. The gallery measures default viewport
states, not all hover, focus, populated-table, modal or error permutations.
The existing browser suites exercise interactions but do not prove visual
identity for those states. The 692 different-text and 1,002 unpaired
elements are excluded from the primary score. Further visual review should
prioritize the profile/editor, QR studio, developer cards, dashboard and
analytics hierarchies, and populated administration and settings tables.
No live account, integration or deployment was exercised. CI configuration
was unchanged. The local gallery is separate from CI.
