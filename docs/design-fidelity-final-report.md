# Console reports, 15.14i

Baseline `462018f`, PR #128. References below are under `docs/design-reference/src/pages/app/`. The numbers identify the standing exceptions in AGENTS.md. This is a local comparison of fixture states.

| Item and reference | Port and live bindings | Verdict and deviations |
| --- | --- | --- |
| 1. DashboardPage.tsx, Recent Short Links, 452–596 | Card header, title, description slot, View all links with ArrowRight, six ordered columns, creator, clicks, badges and icon actions. Uses the recent loaded rows. | Partial. Preserve filters, import, click and expiry data, tags and existing mutations (4). Open through the short URL to preserve warning and password checks (3). No invented active verdict or customer name (1). The reference has no separate pagination footer. |
| 2. DashboardPage.tsx, overview | Removed the checklist mount and expanded the retained top-links card into the free space. | Matches the requested removal. No frontend /onboarding route exists. The unused Onboarding source and existing event producers stay because only the dashboard mount was in scope (4). |
| 3. DashboardPage.tsx, Browse All Links, 151 | Parenthesized count from the existing shell workspace_links usage meter. | Matches when usage is available. The meter counts non-deleted workspace links including archived rows at last load. Without it the count says loaded, since search returns pages of 20 and no total (1). Omit unavailable counts during loading and errors (1). |
| 4. DashboardPage.tsx, traffic panel, 290–450 | Activity header, 700 × 180 SVG coordinates, dashed grid, blue gradient, total line, circles, tooltip and legend. Group loaded creation dates into 14 local calendar days. | Partial. Analytics is per code, so no workspace traffic or invocation claims and no request per link (2). Fixed 14-day window replaces the period controls (4). People, API keys, self-reported agents and unknown sources replace fictitious visitor data and sync status (1). Keyboard focus exposes daily values (3). The old sample creation dates can leave the demo window empty. |
| 5. LinksPage.tsx, management table, 335–529 and design-system/Table.tsx | Selection column, six ordered data/action columns, row hover, alias metadata, tags, origin and status, icon actions. Native checkboxes select loaded links for clipboard copying. Search, CSV import and UTM remain in their existing slots. | Partial. Preserve server paging via Load more and real detail, analytics, edit, password, QR, expiry, archive, restore and deletion flows (4). No new bulk deletion contract (2). Native checks, named controls, wrapping actions, touch targets, contrast and stacked narrow cells can change row heights and widths (3). No live open action for sample codes (1). |
| 6. BioPage.tsx, Profile Buttons, 203–280 | Count, title/URL form in a 5/5/2 grid, Plus button and compact title, URL, clicks and Trash2 rows. The separate page Save operation persists changes. | Partial. The reference has no drag or edit controls. Added drag, arrow buttons, inline edit and an empty state per the editor contract (4). Keep keyboard reordering (3). The saved model supplies a short code, so show /s/ and the code. A destination change still requires replacement (2). No real-time claim (1). |
| 7. AnalyticsPage.tsx, SVG, 220–309 | Retained the reference line, point, tooltip and legend treatment with the existing time zone, table, privacy text and empty state. | Matches the chart treatment with a dated fallback (4). On master the demo SVG was 990 × 224 px, with one distinct point height and zero line height. A fresh click produced a 926 × 224 px SVG with a 151.5 px line height. January sample timestamps fell outside the current window. In that case the plot and table now end on the last recorded date and explain the shift. Rolling statistics still end today. |
| 8. AnalyticsPage.tsx, Top Performing Short Links, 430–482 | Card header, table, link, title, monospace clicks and Inspect action. Stable descending sort of a copy of the up-to-100 loaded links, limited to five. | Partial. Unique visitors and period-specific totals are unavailable (2). State the loaded scope and all-time basis (1). Add the requested rank and relative bar, absent in the actual reference file (4). Collapse secondary columns on narrow screens (3). |

## Test changes

Under `frontend/e2e/`, links.spec.ts covers the real short URL, clipboard and keyboard traversal, selection, axe and 320 px. members-audit.spec.ts replaces checklist progress with absence and viewer permissions after switching. entitlements.spec.ts checks the usage count. console-visual.spec.ts checks the truthful chart heading. app-fidelity.spec.ts uses current creation dates and checks sources, marks, empty state and request counts. bio.spec.ts uses the add form and checks edit, reorder and removal. analytics-detail.spec.ts scopes row counts to the original daily table and checks populated and historical paths, ranking, ordering and empty results.

## Gallery

The ignored `fidelity-gallery/i-before/` and `fidelity-gallery/i-after/` contain reference/application pairs at 1440 × 900 and 390 × 844 in both themes, with raw visual.json. Items 1–4 share Dashboard captures and 7–8 share Analytics. The existing harness uses demo pages. Captures do not prove every interactive state. Values are before → after. View is the mean masked first-viewport difference. Strip is the mean over matched strips only. A dash means none paired. Box counts sum the four variants. These are diagnostic measurements only.

| Page | View % | Strip % | Matched strips | Unpaired strips | Within | Outside | Unpaired boxes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Dashboard | 39.56 → 39.15 | 46.42 → 41.26 | 16 → 12 | 12 → 20 | 8 → 8 | 52 → 60 | 674 → 762 |
| Links | 35.20 → 34.13 | 56.31 → 55.23 | 12 → 12 | 4 → 4 | 8 → 8 | 64 → 64 | 1134 → 1782 |
| Bio | 21.87 → 22.12 | — → — | 0 → 0 | 20 → 20 | 8 → 8 | 76 → 72 | 320 → 364 |
| Analytics | 40.79 → 40.33 | — → 49.99 | 0 → 4 | 32 → 28 | 8 → 8 | 52 → 56 | 340 → 408 |

The Onboarding pair was removed by owner decision because the dashboard checklist was removed. The prototype route /onboarding is no longer paired with an application screen. Only the pair and its selector changed in `scripts/fidelity/measure.mjs`. The original 36 pairs became 35, with all other pairs, probes, thresholds and tolerances retained. No application onboarding route was deleted.

First-viewport differences fell on Dashboard, Links and Analytics and rose slightly on Bio. No Bio strips matched. The changes in pair counts and additional unmatched elements prevent a conclusion of overall visual parity. The existing 44 px console targets and extra actions make table rows taller than the reference. Screens include the approved Console label, fixed sidebar, Links used meter when available, truthful plan labels and no top-bar account button (4).

## Local verification

The baseline production suite printed `264 passed (1.6m)` and one skipped. The baseline and final lint and TypeScript checks exited 0. Each unit run printed `# pass 109` and `# fail 0`. The first production builds exited 1 on the existing Next.js 16.4.3 SecurityFatalError. The unchanged repeats exited 0. No dependency upgrade or advisory remediation was performed.

The intermediate runs caught an assertion expecting another fixture's edited title and a missing SVG mark role in the populated chart. The revised profile test checks each saved value. The chart now exposes a group of named daily images. All 47 focused tests passed after these fixes. The four fidelity self-tests passed. No snapshot was refreshed. No hosted account, traffic or data was used.

Final Playwright output was `269 passed (1.8m)` and one skipped. The skipped injected-error case passed separately in the disposable error build (`1 passed (3.4s)`). The standard gallery captured 140 final route/theme/viewport combinations. The populated subdirectories in both gallery folders add full-page captures using local fixtures, including the lower cards. Across the four updated pages, both themes and widths 320, 390 and 1440, the populated verification recorded zero horizontal overflow in all 24 cases.

# Console fidelity, Run 3

I used the JSX in `docs/design-reference/src/pages/app/` as the source for the six ports. The file names below are relative to that folder. The comparison is informational. No tolerance or snapshot changed.

## Shared console

The shell reads the selected workspace's existing usage response once per selection and shares it with Settings and MCP. An explicit retry can repeat a failed read. Missing or invalid figures hide the meter. The cache lasts for the current selection in the mounted shell, so counts can age until a switch or reload. Links used replaces unmeasured monthly redirects (1). Console, fixed sidebar and the existing profile placement follow the approved shell contract (4). Sample labels, permissions, errors, empty states and real navigation remain (4). The prototype state simulator would fabricate request states (1). Local components, keyboard handling, readable contrast and scroll containment replace incompatible controls and styling (3).

## Reference blocks and deviations

| Reference → route | Copied structure, classes and icons | Real binding and retained differences |
| --- | --- | --- |
| BioPage.tsx → /app/bio | Studio heading, seven/five column grid, profile identity card, button rows and mobile mockup frame | Profile, theme, ordered links and preview use the editor and public renderer (4). Keyboard reorder remains (3). Keep draft, publish, unpublish, deletion, counts and approximate views (4). No stock avatar (3), unsupported social fields (2) or edge claims (1). |
| AnalyticsPage.tsx → /analytics | Heading, range controls, panel, legend and inline SVG grid, blue line and points | Per-link timestamps drive local calendar windows of 7, 30 and 90 days (4). Keep the code selector and real counts (4) and accessible value table (3). Omit unsupported custom and sub-day controls, geography, workspace rankings and agent breakdown (2) and simulated latency (1). No new library. Detail keeps its original chart. |
| McpPage.tsx → /app/mcp | Bot header, one-to-two card columns, setup panel and Zap manifest table | Existing configuration, manifest, scopes and access replace sample definitions (4). Workspace creation origins replace invented invocation numbers (1). The existing Not built yet note covers unsupported interactivity (2). Keyboard users can focus the scrolling table (3). |
| settings/KeysPage.tsx → /app/keys | Token heading, Generate New Key trigger, table headings, identifiers and action slots | Real prefixes, scopes, status and dates plus create, copy once and revoke (4). Never present a prefix as a reusable secret (3). No unsupported environment or per-key allowance (2). |
| settings/MembersPage.tsx → /app/settings/members | Members heading, invite dialog, active and pending table cards | Real roles, join dates, ownership checks and removal confirmations (4). Missing identities stay undisclosed (3). Invitations are recorded without claiming delivery (1). No unsupported resend, revoke or seat controls (2). |
| settings/AccountPage.tsx → /account | UserCheck profile header and grid, FileJson export card, rose danger panel and ShieldAlert confirmation | Existing display-name update, identity, export, session actions, typed confirmation and actual purge terms (4). Read-only email and no avatar editor (2). Local icon replaces external photo (3). No unsupported compliance or permanent deletion claim (1). |

## Browser coverage

All paths below are in `frontend/e2e/`.

- `app-fidelity.spec.ts` allows the one shared usage read alongside the existing dashboard requests.
- `entitlements.spec.ts` checks sharing across navigation, missing figures and workspace changes, and follows the new key and invite triggers.
- `bio.spec.ts` covers the editor at phone width and both themes alongside editing and publishing.
- `analytics-detail.spec.ts` tests ranges and checks the standalone SVG while preserving detail chart checks.
- `agent-attribution.spec.ts` checks shared usage on the manifest page alongside tools and origins.
- `account-keys.spec.ts` follows the key trigger and new focus heading, opens the deletion dialog and checks the profile update payload. Secret handling and global sign-out still have their own checks.
- `members-audit.spec.ts` opens and closes the owner invitation dialog, checks visibility after switching workspaces and exercises the new heading and narrow layout.
- `auth.spec.ts` opens the deletion confirmation before its disabled-state assertion and dismisses it before testing sign-out.

- `readiness.spec.ts` still requires a visible Bio preview heading, now named Live Mobile Mockup. The first full pass caught a lost heading, restored as an h2.

## Local measurement

Before uses the retained merge-base gallery from PR #126 (`3829fda`). After uses this branch. See the ignored `fidelity-gallery/run3-before/` and `fidelity-gallery/run3-after/` directories for side-by-side PNGs and raw measurements. Each page has light and dark captures at 1440×900 and 390×844. The harness compares demo Bio, Analytics and MCP and signed-in settings fixtures. Values are before → after. View is mean masked first-viewport difference, strip is mean matched-strip difference. A dash means no matching strips. Counts sum all four variants. Unpaired elements are excluded from scores.

| Screen | View % | Strip % | Paired strips | Unpaired strips | Within | Outside | Unpaired boxes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Bio | 27.01 → 21.87 | — → — | 0 → 0 | 20 → 20 | 7 → 8 | 75 → 76 | 262 → 320 |
| Analytics | 50.66 → 40.79 | — → — | 0 → 0 | 32 → 32 | 7 → 8 | 35 → 52 | 350 → 340 |
| MCP | 46.22 → 46.48 | — → — | 0 → 0 | 28 → 28 | 7 → 8 | 35 → 52 | 398 → 400 |
| Keys | 42.18 → 40.23 | 50.05 → 50.05 | 4 → 4 | 24 → 16 | 9 → 9 | 63 → 75 | 306 → 294 |
| Members | 33.34 → 35.16 | 50.05 → 50.05 | 4 → 4 | 20 → 16 | 9 → 9 | 59 → 75 | 360 → 336 |
| Account | 23.11 → 19.86 | 50.05 → 73.06 | 4 → 8 | 32 → 24 | 9 → 13 | 59 → 79 | 316 → 300 |

I would call Bio and Account close in their main card arrangement, with visible differences in preview styling, session controls and profile fields. Keys and Members match the header and table slots, but the local gallery has empty tables against populated reference rows. Their populated interactions are exercised separately in Playwright. Analytics matches the chart treatment, with different selector, series and lower panels. MCP matches the grid and manifest layout, with different attribution and setup card heights. None is a complete visual match. View differences increased for Members and MCP. Box failures rose on every page and the matcher leaves many elements unpaired. These results do not establish pixel parity.

## Verification excerpts

Baseline and final lint and TypeScript exited 0. Both unit runs printed `# pass 109` and `# fail 0`. Both initial production builds exited 1 with Next.js 16.4.3 SecurityFatalError. The unchanged repeats exited 0. No dependency change or advisory remediation. The clean-copy frontend gate also passed before the final preview heading correction.

Baseline Playwright printed `258 passed (1.6m)`, one skipped. A focused intermediate run found a stale Recharts assertion and non-keyboard-scrollable MCP table. The first full pass printed 262 passed, one failed (Bio heading) and one skipped. After the heading fix the production suite printed `263 passed (1.5m)`, one skipped. The injected error-boundary test printed `1 passed (3.6s)` in its own disposable build before the heading correction. No snapshot files changed. Local fixtures do not verify live accounts or production data.

# Console fidelity, Run 2b

Baseline `4f9e398` (PR #125). This section supersedes the ordinal strip
scores below. The earlier reports are retained as historical evidence.

## What was paired incorrectly

I measured the same production build before changing its styling. The
prototype adds a Page View Mode simulator to each of these screens.
Pairing sections by position shifted the following comparisons.

| Screen | Old pairings in reference → app order | Correct comparison |
| --- | --- | --- |
| Dashboard | Simulator → header, header → statistics, statistics → traffic, traffic → top links and onboarding. Recent links was paired correctly. | Header, statistics, traffic and recent links. Keep the simulator, onboarding block and health outside the mean. |
| Links | Simulator → header and header → the entire filters and table card. The reference filters and table were left over. | Header, filter controls and table independently. |
| Detail | Simulator → breadcrumb, breadcrumb → title, summary → metadata alone, tabs → tabs, volume → combined analytics, referrers → edit controls, lifecycle → deletion. | Breadcrumb, complete summary and tabs. Standalone prototype charts have no matching standalone app sections. |

The repaired measurements on unchanged code reduce the mean from 69.82%
to 53.22% on Dashboard, 92.61% to 60.50% on Links and 75.95% to 61.97%
on Detail. The 99.76% Links worst strip falls to 94.73%. Pairing explains
part of the problem. At 390 px the reference table is 577 px high and
the app list is 8,696 px high. The larger canvas still penalizes every
extra row and expanded mobile action.

The tool uses section names for these views, headings or landmarks
elsewhere, then occurrence order within a matching name. When no heading
or role is available, anonymous blocks match by order. This remains a
heuristic, especially for different page purposes and repeated anonymous
containers. The gallery stores raw pairs, individual scores, unmatched
sides and heights. A separate untouched box matcher still compares DOM
role paths. The informational thresholds are unchanged.

## Console results

Four variants per page, two themes at 1440×900 and 390×844. View is the
average masked first viewport. Mean and worst use all matched strips.
The separate sidebar row uses eight desktop crops from Dashboard, Links,
Detail and Settings. Each crop compares one 256×900 aside landmark in
the side-by-side PNG, including text, so its viewport and strip means
coincide. The drawer is closed on phones. Sidebar boxes include only
desktop aside descendants and their root. Settings is included because
it supplies the meter. These are local fixture comparisons.


| Screen | View % | Mean % | Worst % | Within | Outside | Unpaired boxes |
|---|---|---|---|---|---|---|
| Dashboard | 39.75 → 39.89 | 53.22 → 46.44 | 84.61 → 84.57 | 7 | 51 | 676 |
| Links | 32.69 → 35.53 | 60.50 → 56.32 | 94.73 → 94.34 | 7 | 67 → 63 | 1128 → 1136 |
| Detail | 46.43 → 48.24 | 61.97 → 52.28 | 85.34 → 69.58 | 7 | 47 | 324 |
| Settings | 45.06 → 44.72 | 50.15 | 57.85 | 7 → 8 | 39 → 40 | 374 → 372 |
| Sidebar | 21.49 → 20.65 | 21.49 → 20.65 | 30.14 → 27.48 | 8 → 9 | 32 → 33 | 516 → 514 |


All three page means improved, but all three viewport differences increased.
The 1440 px statistics band fell from 174 to 142 px against 125 px, and
the Detail summary fell from 475 to 306 px against 134 px. Changing those
heights shifts the sections below them. A first pass without a table
surface raised Links viewport difference to 62.37%. Restoring the bordered
surface reduced it to 35.53%, still above 32.69%. On phones the table
shrank from 8,696 to 8,226 px, but filters grew from 292 to 326 px compared
with the 174 px reference. Four fewer Links misses coincide with eight
more unmatched boxes. This does not establish four repaired controls.
The sidebar gained one match and one miss. No page reached parity.

## Adaptations and remaining work

| Area | Reason |
| --- | --- |
| Links used | (1) Monthly redirects have no real limit. Display the workspace_links stock meter above the profile, including archived links as reported by entitlements. |
| Availability | (4) Only show data published by the mounted Settings usage view for the current workspace. There is no new usage request on Dashboard or Links and no cached sample used for real workspaces. MCP remains untouched. |
| Meter colour | (3) Use stronger text contrast for the count labels and honour reduced motion. |
| Simulator | (4) Live states follow actual requests. The prototype-only simulator offsets all later cards and controls. |
| Dashboard labels | (1) Keep scoped clicks, unarchived links, real expiries and self-reported agent creations. Their wrapping affects statistics height. |
| Traffic | (2) The panel shows attribution counts and explains missing history. No simulated time series or period switch. |
| Dashboard extras | (4) Preserve onboarding, top links, real status, filtering and import. |
| Links | (4) Keep active-by-default filters, tags, loaded count and all returned rows. The reference table uses fewer and different records. |
| Mobile rows | (3) Preserve the readable stacked layout, actionable text and keyboard access. |
| Inputs and buttons | (3) Retain the console minimum 44 px touch targets where the reference uses smaller controls. |
| Detail | (4) Preserve status, expiry, review, destination, attribution, ownership actions and the real analytics block. |
| Navigation | (4) Keep the approved Console label, fixed width, single MCP entry and profile placement, with no top-bar account control. |
| Pricing | (1) Keep truthful placeholders. |

### Reading residual box differences

The ledger includes every failed structural pair for the three requested
screens and the Settings sidebar, in both themes and sizes. Matching is
unchanged at 2 px or 5% for dimensions and exact computed paint. For
example, a reference simulator button and a real header action can both
be `/main-1/card-1/button-1`. Shrinking the real control to the simulator
size would reproduce the wrong component. Unpaired boxes lack a counterpart
and have no property delta.

| Probe family | Interpretation and disposition |
| --- | --- |
| /aside-1 and descendants | Different icon geometry, profile, action order and selected workspace paint. The nav wrapper shifts structural keys. Retain existing account controls (4). Icon geometry and paint remain open. |
| /header-1 and descendants | Existing console breadcrumb, theme and search controls (4). Header inset, shadow and border differences remain open. |
| /main-1 | Content length, mobile stacking, actual records and unavailable data (3, 4). Background mismatch remains open. |
| /main-1/card-* | Simulator offset and different card grouping (4). The first probe on each page is not a semantic pair. Card shadows, radii, gaps and colour differences on meaningful pairs remain open. |
| /main-1/button-* and icons | Detail tabs and real action buttons have different roles (4). Links controls retain touch height (3). Icon offsets and remaining horizontal sizing differences remain open. |
| /main-1/badge-* | Actual loaded count wording (4). Residual width and position differences remain open. |

Open items are not approved exceptions. The probe set does not measure
every CSS property or guarantee pixel parity. In particular a structurally
unpaired table cannot establish equal row heights.

## Run 2b verification

| Local command | PR #125 | Run 2b |
| --- | --- | --- |
| npm run lint | Exit 0 | Exit 0 |
| npx tsc --noEmit | Exit 0 | Exit 0 |
| npm test | 109 passed | 109 passed |
| npm run build | Exit 1, unchanged retry 0 | Exit 1, unchanged retry 0 |
| npm run test:e2e | 256 passed, 1 skipped | 258 passed, 1 skipped |
| Isolated injected server error | Skipped in standard build | 1 passed |
| make frontend-check | Separate gates above | Exit 0 |

Next.js 16.4.3 raised SecurityFatalError in both first builds. A successful
repeat does not fix the advisory. No dependency changed. No hosted
requests were necessary for the browser fixtures.

The four `node --test scripts/fidelity/visual.test.mjs` tests pass.
Identical images score 0%, the five-pixel shift 1.14%, the different
page 94.99%. The new test matches two sections across different heights
and preserves a middle orphan. The first attempt returned three orphans
instead of one on the existing anonymous single-article test. Normalizing
the bare main fallback fixed it without changing that assertion.

In `frontend/e2e/entitlements.spec.ts`, the existing sample count now
checks seven bars in the usage section and one separately in the sidebar.
Two new theme tests supply 19 of 80 via the workspace endpoint fixture,
check 24%, raw ARIA range and text, missing usage, and one request.
Snapshots, thresholds, CI settings and dependencies are unchanged.

## Repaired 36-screen comparison

Single values are unchanged at the precision shown. Arrows run from PR #125 to Run 2b. Orphans count unmatched bands on both sides and their summed heights in CSS pixels. A dash means no valid pairs. An orphan has no equivalent pixels to score. Its full height counts as unmatched, outside the paired mean.

| Screen | View % | Mean % | Worst % | Pairs | Orphans | Unmatched px | Within | Outside | Unpaired boxes |
|---|---|---|---|---|---|---|---|---|---|
| Flags | 98.36 | — | — | 0 | 28 | 4232 | 0 | 16 | 246 |
| Customers | 95.15 | 99.92 | 100 | 4 | 16 | 5802 | 0 | 16 | 342 |
| Overview | 95.13 | 99.25 | 100 | 4 | 20 | 6552 | 0 | 24 | 334 |
| Queue | 94.74 | — | — | 0 | 24 | 3324 | 0 | 16 | 332 |
| PublicBio | 82.64 | — | — | 0 | 16 | 8906 | 0 | 16 | 210 |
| Onboarding | 61.26 → 62.16 | — | — | 0 | 28 | 17164 → 17288 | 0 | 0 | 498 |
| Webhooks | 55.39 | 50.05 | 57.85 | 4 | 24 | 5604 | 9 | 63 | 322 |
| Billing | 51.10 | 50.05 | 57.85 | 4 | 24 | 10798 | 9 | 63 | 424 |
| Analytics | 50.66 | — | — | 0 | 32 | 13566 | 7 | 35 | 350 |
| Detail | 46.43 → 48.24 | 61.97 → 52.28 | 85.34 → 69.58 | 12 | 24 | 11432 → 11400 | 7 | 47 | 324 |
| MCP | 46.22 | — | — | 0 | 28 | 13666 | 7 | 35 | 398 |
| Status | 45.38 | — | — | 0 | 32 | 9114 | 4 | 56 | 106 |
| Settings | 45.06 → 44.72 | 50.15 | 57.85 | 4 | 24 | 13224 | 7 → 8 | 39 → 40 | 374 → 372 |
| Usage | 45.06 → 44.72 | 50.15 | 57.85 | 4 | 24 | 13224 | 7 → 8 | 39 → 40 | 374 → 372 |
| Audit | 44.57 | 50.05 | 57.85 | 4 | 20 | 4730 | 9 | 59 | 296 |
| Keys | 42.18 | 50.05 | 57.85 | 4 | 24 | 3958 | 9 | 63 | 306 |
| Signup | 40.63 | 96.13 | 96.46 | 4 | 12 | 1304 | 0 | 0 | 112 |
| Dashboard | 39.75 → 39.89 | 53.22 → 46.44 | 84.61 → 84.57 | 16 | 12 | 2474 | 7 | 51 | 676 |
| Login | 38.78 | 96.67 | 96.88 | 4 | 12 | 1304 | 0 | 0 | 112 |
| Links | 32.69 → 35.53 | 60.50 → 56.32 | 94.73 → 94.34 | 12 | 4 | 282 | 7 | 67 → 63 | 1128 → 1136 |
| Members | 33.34 | 50.05 | 57.85 | 4 | 20 | 7082 | 9 | 59 | 360 |
| docs | 32.23 | 53.64 | 64.67 | 2 | 8 | 12698 | 4 | 88 | 346 |
| developers | 31.52 | 64.26 | 72.06 | 4 | 32 | 12194 | 8 | 84 | 198 |
| Report | 31.16 | — | — | 0 | 32 | 5208 | 4 | 56 | 74 |
| Bio | 27.01 | — | — | 0 | 20 | 10154 | 7 | 75 | 262 |
| Account | 23.11 | 50.05 | 57.85 | 4 | 32 | 8702 | 9 | 59 | 316 |
| contact | 21.84 | 24.10 | 44.91 | 4 | 16 | 4142 | 4 | 68 | 70 |
| use-cases | 21.50 | — | — | 0 | 24 | 18874 | 4 | 80 | 254 |
| qr-codes | 16.05 | — | — | 0 | 32 | 15592 | 4 | 76 | 258 |
| changelog | 15.83 | — | — | 0 | 16 | 20666 | 4 | 96 | 202 |
| Landing | 14.81 | 27.13 | 91.61 | 24 | 8 | 4408 | 42 | 210 | 354 |
| features | 12.30 | 40.06 | 42.14 | 4 | 48 | 20026 | 28 | 176 | 150 |
| security | 11.64 | — | — | 0 | 28 | 10258 | 14 | 102 | 34 |
| blog | 10.39 | — | — | 0 | 20 | 6670 | 8 | 80 | 30 |
| about | 7.29 | 44.37 | 72.99 | 4 | 32 | 9128 | 4 | 96 | 42 |
| pricing | 5.59 | 38.66 | 94.65 | 20 | 0 | 0 | 8 | 56 | 622 |

## Strip inventory

Each pair lists the reference and app heights in pixels and the difference percentage. Repeated names represent order within one landmark type. Unpaired sections are separate.

### PR #125

| Capture | Reference → app (px) and difference | Unpaired reference | Unpaired app |
|---|---|---|---|
| Dashboard-dark-1440 | dashboard header 146 → dashboard header 156 (37.90%) · statistics 125 → statistics 174 (30.77%) · traffic 405 → traffic 222 (66.11%) · recent links 483 → recent links 1207 (66.72%) | simulator 50 | top links and onboarding 258, health 166 |
| Dashboard-dark-390 | dashboard header 238 → dashboard header 252 (44.42%) · statistics 546 → statistics 648 (33.47%) · traffic 445 → traffic 324 (63.11%) · recent links 527 → recent links 2759 (84.61%) | simulator 91 | top links and onboarding 506, health 166 |
| Dashboard-light-1440 | dashboard header 146 → dashboard header 156 (37.89%) · statistics 125 → statistics 174 (30.39%) · traffic 405 → traffic 222 (66.09%) · recent links 483 → recent links 1207 (65.88%) | simulator 50 | top links and onboarding 258, health 166 |
| Dashboard-light-390 | dashboard header 238 → dashboard header 252 (44.36%) · statistics 546 → statistics 648 (33.11%) · traffic 445 → traffic 324 (62.88%) · recent links 527 → recent links 2759 (83.75%) | simulator 91 | top links and onboarding 506, health 166 |
| Detail-dark-1440 | breadcrumb 16 → breadcrumb 44 (69.58%) · link summary 134 → link summary 475 (85.34%) · tabs 29 → tabs 45 (40.49%) | simulator 50, link click volume over time 345, top referrers 293, link lifecycle & routing history 362 | analytics 1002, actions 112 |
| Detail-dark-390 | breadcrumb 16 → breadcrumb 44 (64.78%) · link summary 218 → link summary 471 (67.70%) · tabs 29 → tabs 45 (47.12%) | simulator 91, link click volume over time 368, top referrers 841, link lifecycle & routing history 430 | analytics 1710, actions 112 |
| Detail-light-1440 | breadcrumb 16 → breadcrumb 44 (69.58%) · link summary 134 → link summary 475 (85.34%) · tabs 29 → tabs 45 (38.88%) | simulator 50, link click volume over time 345, top referrers 293, link lifecycle & routing history 362 | analytics 1002, actions 112 |
| Detail-light-390 | breadcrumb 16 → breadcrumb 44 (64.78%) · link summary 218 → link summary 471 (67.70%) · tabs 29 → tabs 45 (42.35%) | simulator 91, link click volume over time 368, top referrers 841, link lifecycle & routing history 430 | analytics 1710, actions 112 |
| Links-dark-1440 | links header 44 → links header 44 (40.29%) · filters 86 → filters 64 (51.16%) · table 585 → table 3358 (86.11%) | simulator 50 | — |
| Links-dark-390 | links header 152 → links header 148 (35.01%) · filters 174 → filters 292 (57.05%) · table 577 → table 8696 (94.73%) | simulator 91 | — |
| Links-light-1440 | links header 44 → links header 44 (39.49%) · filters 86 → filters 64 (50.94%) · table 585 → table 3358 (85.59%) | simulator 50 | — |
| Links-light-390 | links header 152 → links header 148 (34.16%) · filters 174 → filters 292 (56.72%) · table 577 → table 8696 (94.69%) | simulator 91 | — |

### Run 2b

| Capture | Reference → app (px) and difference | Unpaired reference | Unpaired app |
|---|---|---|---|
| Dashboard-dark-1440 | dashboard header 146 → dashboard header 156 (38.00%) · statistics 125 → statistics 142 (13.46%) · traffic 405 → traffic 367 (56.35%) · recent links 483 → recent links 1306 (69.01%) | simulator 50 | top links and onboarding 258, health 166 |
| Dashboard-dark-390 | dashboard header 238 → dashboard header 252 (44.26%) · statistics 546 → statistics 552 (6.79%) · traffic 445 → traffic 345 (61.70%) · recent links 527 → recent links 2684 (82.38%) | simulator 91 | top links and onboarding 506, health 166 |
| Dashboard-light-1440 | dashboard header 146 → dashboard header 156 (37.99%) · statistics 125 → statistics 142 (13.42%) · traffic 405 → traffic 367 (53.81%) · recent links 483 → recent links 1306 (68.81%) | simulator 50 | top links and onboarding 258, health 166 |
| Dashboard-light-390 | dashboard header 238 → dashboard header 252 (44.21%) · statistics 546 → statistics 552 (6.79%) · traffic 445 → traffic 345 (61.53%) · recent links 527 → recent links 2684 (84.57%) | simulator 91 | top links and onboarding 506, health 166 |
| Detail-dark-1440 | breadcrumb 16 → breadcrumb 44 (69.58%) · link summary 134 → link summary 306 (61.12%) · tabs 29 → tabs 45 (40.46%) | simulator 50, link click volume over time 345, top referrers 293, link lifecycle & routing history 362 | analytics 986, actions 112 |
| Detail-dark-390 | breadcrumb 16 → breadcrumb 44 (64.78%) · link summary 218 → link summary 302 (33.66%) · tabs 29 → tabs 45 (47.12%) | simulator 91, link click volume over time 368, top referrers 841, link lifecycle & routing history 430 | analytics 1710, actions 112 |
| Detail-light-1440 | breadcrumb 16 → breadcrumb 44 (69.58%) · link summary 134 → link summary 306 (61.10%) · tabs 29 → tabs 45 (39.17%) | simulator 50, link click volume over time 345, top referrers 293, link lifecycle & routing history 362 | analytics 986, actions 112 |
| Detail-light-390 | breadcrumb 16 → breadcrumb 44 (64.78%) · link summary 218 → link summary 302 (33.66%) · tabs 29 → tabs 45 (42.35%) | simulator 91, link click volume over time 368, top referrers 841, link lifecycle & routing history 430 | analytics 1710, actions 112 |
| Links-dark-1440 | links header 44 → links header 44 (39.39%) · filters 86 → filters 98 (23.07%) · table 585 → table 3603 (86.76%) | simulator 50 | — |
| Links-dark-390 | links header 152 → links header 148 (34.35%) · filters 174 → filters 326 (50.15%) · table 577 → table 8226 (94.34%) | simulator 91 | — |
| Links-light-1440 | links header 44 → links header 44 (38.59%) · filters 86 → filters 98 (34.90%) · table 585 → table 3603 (86.36%) | simulator 50 | — |
| Links-light-390 | links header 152 → links header 148 (33.50%) · filters 174 → filters 326 (60.08%) · table 577 → table 8226 (94.34%) | simulator 91 | — |

## Box probe ledger

Paths are identical on the reference and app sides. Each cell gives the property names followed by reference → app. Equal value pairs share a group. Numeric dimensions are CSS pixels. Border names denote colour in paint and width in geometry. Computed colours and shadows use the dictionary below. A combined row means the same miss in both runs. Pairing uses the original structural box keys, including false matches.

| Run | Capture | Pair | Outside properties |
|---|---|---|---|
| Both | Dashboard-dark-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · background C1 → C2 · borderTop, borderRight, borderBottom, borderLeft none → C3 |
| Both | Dashboard-dark-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Dashboard-dark-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Dashboard-dark-1440 | /header-1 | paddingTop, paddingBottom 0 → 5 · background C4 → C5 |
| Both | Dashboard-dark-1440 | /header-1/button-2 | paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 |
| Both | Dashboard-dark-1440 | /header-1/nav-1 | width 131.15625 → 188.859375 |
| Before | Dashboard-dark-1440 | /main-1 | height 1369.15625 → 2367.140625 · background C2 → C6 |
| After | Dashboard-dark-1440 | /main-1 | height 1369.15625 → 2578.5 · background C2 → C6 |
| Both | Dashboard-dark-1440 | /main-1/card-1 | height 50 → 156 · paddingTop, paddingBottom 8 → 20 · paddingRight, paddingLeft 12 → 20 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C7 → C8 · shadow none → C9 |
| Before | Dashboard-dark-1440 | /main-1/card-1/button-1 | width 79.796875 → 140.21875 · height 24 → 28 · left 1006.578125 → 1105.8125 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Dashboard-dark-1440 | /main-1/card-1/button-1 | width 79.796875 → 145.953125 · height 24 → 28 · left 1006.578125 → 1093.890625 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Dashboard-dark-1440 | /main-1/card-1/button-2 | width 119.421875 → 132.96875 · height 24 → 44 · left 1090.375 → 1254.03125 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · background C2 → C11 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Dashboard-dark-1440 | /main-1/card-1/button-2 | width 119.421875 → 139.15625 · height 24 → 44 · left 1090.375 → 1247.84375 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · background C2 → C11 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Dashboard-dark-1440 | /main-1/card-2 | height 146 → 1207.140625 · top 162 → 994 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 24 · rowGap, columnGap 0 → 16 · shadow C9 → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| After | Dashboard-dark-1440 | /main-1/card-2 | height 146 → 98 · left 288 → 309 · top 162 → 1196 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 12 → 8 · rowGap, columnGap 0 → 12 |
| Before | Dashboard-dark-1440 | /main-1/card-3 | width 268 → 1120 · height 124.65625 → 166 · top 332 → 2225.140625 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| After | Dashboard-dark-1440 | /main-1/card-3 | width 268 → 1120 · height 124.65625 → 166 · top 332 → 2436.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| Both | Dashboard-dark-390 | /header-1 | paddingTop, paddingBottom 0 → 5 · background C4 → C5 |
| Both | Dashboard-dark-390 | /header-1/button-1 | width, height 30 → 38 · top 12.5 → 8.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 6 → 0 |
| Both | Dashboard-dark-390 | /header-1/button-1/icon-1 | left 23 → 27 |
| Both | Dashboard-dark-390 | /header-1/button-2 | left 288 → 336 · paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 |
| Both | Dashboard-dark-390 | /header-1/button-2/icon-1 | left 299 → 347 |
| Both | Dashboard-dark-390 | /header-1/nav-1 | width 131.15625 → 188.859375 · left 58 → 66 |
| Before | Dashboard-dark-390 | /main-1 | height 1974.78125 → 4806.8125 · background C2 → C6 |
| After | Dashboard-dark-390 | /main-1 | height 1974.78125 → 4657.375 · background C2 → C6 |
| Both | Dashboard-dark-390 | /main-1/card-1 | height 90.65625 → 252 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C7 → C8 · shadow none → C9 |
| Before | Dashboard-dark-390 | /main-1/card-1/button-1 | width 79.796875 → 140.21875 · height 24 → 28 · top 117.65625 → 147 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Dashboard-dark-390 | /main-1/card-1/button-1 | width 79.796875 → 145.953125 · height 24 → 28 · top 117.65625 → 147 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Dashboard-dark-390 | /main-1/card-1/button-2 | width 93.59375 → 132.96875 · height 40 → 44 · left 116.796875 → 181.21875 · top 109.65625 → 147 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · background C2 → C11 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Dashboard-dark-390 | /main-1/card-1/button-2 | width 93.59375 → 139.15625 · height 40 → 44 · left 116.796875 → 186.953125 · top 109.65625 → 147 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · background C2 → C11 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Dashboard-dark-390 | /main-1/card-2 | height 238 → 2758.8125 · top 186.65625 → 1898 · rowGap, columnGap 0 → 16 · shadow C9 → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| After | Dashboard-dark-390 | /main-1/card-2 | width 358 → 316 · height 238 → 326 · left 16 → 37 · top 186.65625 → 1912 · TopLeft, TopRight, BottomLeft, BottomRight 12 → 8 · rowGap, columnGap 0 → 12 |
| Before | Dashboard-dark-390 | /main-1/card-3 | height 124.65625 → 166 · top 448.65625 → 4680.8125 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| After | Dashboard-dark-390 | /main-1/card-3 | height 124.65625 → 166 · top 448.65625 → 4531.375 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| Both | Dashboard-light-1440 | /aside-1 | borderRight C14 → C15 |
| Both | Dashboard-light-1440 | /aside-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Dashboard-light-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · background C18 → C2 · borderTop, borderRight, borderBottom, borderLeft none → C15 |
| Both | Dashboard-light-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Dashboard-light-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Dashboard-light-1440 | /header-1 | paddingTop, paddingBottom 0 → 5 · borderBottom C14 → C15 |
| Both | Dashboard-light-1440 | /header-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Dashboard-light-1440 | /header-1/button-2 | paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Dashboard-light-1440 | /header-1/nav-1 | width 131.15625 → 188.859375 |
| Before | Dashboard-light-1440 | /main-1 | height 1369.15625 → 2367.140625 · background C2 → C19 |
| After | Dashboard-light-1440 | /main-1 | height 1369.15625 → 2578.5 · background C2 → C19 |
| Both | Dashboard-light-1440 | /main-1/card-1 | height 50 → 156 · paddingTop, paddingBottom 8 → 20 · paddingRight, paddingLeft 12 → 20 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C20 → C21 · shadow none → C9 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Dashboard-light-1440 | /main-1/card-1/button-1 | width 79.796875 → 140.21875 · height 24 → 28 · left 1006.578125 → 1105.8125 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Dashboard-light-1440 | /main-1/card-1/button-1 | width 79.796875 → 145.953125 · height 24 → 28 · left 1006.578125 → 1093.890625 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Dashboard-light-1440 | /main-1/card-1/button-2 | width 119.421875 → 132.96875 · height 24 → 44 · left 1090.375 → 1254.03125 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · background C2 → C22 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Dashboard-light-1440 | /main-1/card-1/button-2 | width 119.421875 → 139.15625 · height 24 → 44 · left 1090.375 → 1247.84375 · top 101 → 112 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · background C2 → C22 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Dashboard-light-1440 | /main-1/card-2 | height 146 → 1207.140625 · top 162 → 994 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 24 · rowGap, columnGap 0 → 16 · shadow C9 → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| After | Dashboard-light-1440 | /main-1/card-2 | height 146 → 98 · left 288 → 309 · top 162 → 1196 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 12 → 8 · rowGap, columnGap 0 → 12 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Dashboard-light-1440 | /main-1/card-3 | width 268 → 1120 · height 124.65625 → 166 · top 332 → 2225.140625 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| After | Dashboard-light-1440 | /main-1/card-3 | width 268 → 1120 · height 124.65625 → 166 · top 332 → 2436.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| Both | Dashboard-light-390 | /header-1 | paddingTop, paddingBottom 0 → 5 · borderBottom C14 → C15 |
| Both | Dashboard-light-390 | /header-1/button-1 | width, height 30 → 38 · top 12.5 → 8.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 6 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Dashboard-light-390 | /header-1/button-1/icon-1 | left 23 → 27 |
| Both | Dashboard-light-390 | /header-1/button-2 | left 288 → 336 · paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Dashboard-light-390 | /header-1/button-2/icon-1 | left 299 → 347 |
| Both | Dashboard-light-390 | /header-1/nav-1 | width 131.15625 → 188.859375 · left 58 → 66 |
| Before | Dashboard-light-390 | /main-1 | height 1974.78125 → 4806.8125 · background C2 → C19 |
| After | Dashboard-light-390 | /main-1 | height 1974.78125 → 4657.375 · background C2 → C19 |
| Both | Dashboard-light-390 | /main-1/card-1 | height 90.65625 → 252 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C20 → C21 · shadow none → C9 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Dashboard-light-390 | /main-1/card-1/button-1 | width 79.796875 → 140.21875 · height 24 → 28 · top 117.65625 → 147 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Dashboard-light-390 | /main-1/card-1/button-1 | width 79.796875 → 145.953125 · height 24 → 28 · top 117.65625 → 147 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Dashboard-light-390 | /main-1/card-1/button-2 | width 93.59375 → 132.96875 · height 40 → 44 · left 116.796875 → 181.21875 · top 109.65625 → 147 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · background C2 → C22 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Dashboard-light-390 | /main-1/card-1/button-2 | width 93.59375 → 139.15625 · height 40 → 44 · left 116.796875 → 186.953125 · top 109.65625 → 147 · paddingTop, paddingBottom 4 → 0 · paddingRight, paddingLeft 10 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 4 → 8 · rowGap, columnGap 0 → 4 · background C2 → C22 · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Dashboard-light-390 | /main-1/card-2 | height 238 → 2758.8125 · top 186.65625 → 1898 · rowGap, columnGap 0 → 16 · shadow C9 → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| After | Dashboard-light-390 | /main-1/card-2 | width 358 → 316 · height 238 → 326 · left 16 → 37 · top 186.65625 → 1912 · TopLeft, TopRight, BottomLeft, BottomRight 12 → 8 · rowGap, columnGap 0 → 12 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Dashboard-light-390 | /main-1/card-3 | height 124.65625 → 166 · top 448.65625 → 4680.8125 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| After | Dashboard-light-390 | /main-1/card-3 | height 124.65625 → 166 · top 448.65625 → 4531.375 · paddingTop, paddingRight, paddingBottom, paddingLeft 20 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 0 → 16 · shadow C9 → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| Both | Detail-dark-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · borderTop, borderRight, borderBottom, borderLeft none → C3 |
| Both | Detail-dark-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Detail-dark-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Detail-dark-1440 | /header-1 | background C4 → C5 |
| Both | Detail-dark-1440 | /header-1/button-2 | paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 |
| Both | Detail-dark-1440 | /header-1/nav-1 | width 175.640625 → 192.515625 |
| Before | Detail-dark-1440 | /main-1 | height 1436.96875 → 1838 · background C2 → C6 |
| After | Detail-dark-1440 | /main-1 | height 1436.96875 → 1653 · background C2 → C6 |
| Before | Detail-dark-1440 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 288 → 495.84375 · top 360 → 655 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| After | Detail-dark-1440 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 288 → 447.84375 · top 360 → 486 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| Before | Detail-dark-1440 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 473.53125 → 336 · top 360 → 1750 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Detail-dark-1440 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 473.53125 → 288 · top 360 → 1565 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Detail-dark-1440 | /main-1/card-1 | width 1120 → 1024 · height 50 → 419 · left 288 → 336 · top 88 → 212 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C7 → C8 · borderTop, borderRight, borderBottom, borderLeft C3 → C25 |
| After | Detail-dark-1440 | /main-1/card-1 | height 50 → 306 · top 88 → 156 · paddingTop, paddingBottom 8 → 24 · paddingRight, paddingLeft 12 → 24 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C7 → C8 · shadow none → C9 |
| Before | Detail-dark-1440 | /main-1/card-1/button-1 | width 79.796875 → 57.1875 · height 24 → 44 · left 1006.578125 → 353 · top 101 → 265 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C8 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Detail-dark-1440 | /main-1/card-1/button-1 | width 79.796875 → 54.171875 · height 24 → 28 · left 1006.578125 → 431.796875 · top 101 → 183 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Both | Detail-dark-390 | /header-1 | background C4 → C5 |
| Both | Detail-dark-390 | /header-1/button-1 | width, height 30 → 38 · top 12.5 → 8.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 6 → 0 |
| Both | Detail-dark-390 | /header-1/button-1/icon-1 | left 23 → 27 |
| Both | Detail-dark-390 | /header-1/button-2 | left 288 → 336 · paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 |
| Both | Detail-dark-390 | /header-1/button-2/icon-1 | left 299 → 347 |
| Both | Detail-dark-390 | /header-1/nav-1 | width 175.640625 → 192.515625 · left 58 → 66 |
| Before | Detail-dark-390 | /main-1 | height 2168.625 → 2510 · background C2 → C6 |
| After | Detail-dark-390 | /main-1 | height 2168.625 → 2341 · background C2 → C6 |
| Before | Detail-dark-390 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 16 → 175.84375 · top 468.65625 → 635 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| After | Detail-dark-390 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 16 → 175.84375 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| Before | Detail-dark-390 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 201.53125 → 16 · top 468.65625 → 2438 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Detail-dark-390 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 201.53125 → 16 · top 468.65625 → 2269 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C26 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Detail-dark-390 | /main-1/card-1 | height 90.65625 → 419 · top 72 → 192 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C7 → C8 · borderTop, borderRight, borderBottom, borderLeft C3 → C25 |
| After | Detail-dark-390 | /main-1/card-1 | height 90.65625 → 302 · top 72 → 140 · paddingTop, paddingBottom 8 → 24 · paddingRight, paddingLeft 12 → 24 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C7 → C8 · shadow none → C9 |
| Before | Detail-dark-390 | /main-1/card-1/button-1 | width 79.796875 → 57.1875 · height 24 → 44 · top 117.65625 → 245 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C8 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Detail-dark-390 | /main-1/card-1/button-1 | width 79.796875 → 54.171875 · height 24 → 28 · left 33 → 141.328125 · top 117.65625 → 165 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Both | Detail-light-1440 | /aside-1 | borderRight C14 → C15 |
| Both | Detail-light-1440 | /aside-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Detail-light-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · borderTop, borderRight, borderBottom, borderLeft none → C15 |
| Both | Detail-light-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Detail-light-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Detail-light-1440 | /header-1 | borderBottom C14 → C15 |
| Both | Detail-light-1440 | /header-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Detail-light-1440 | /header-1/button-2 | paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Detail-light-1440 | /header-1/nav-1 | width 175.640625 → 192.515625 |
| Before | Detail-light-1440 | /main-1 | height 1436.96875 → 1838 · background C2 → C19 |
| After | Detail-light-1440 | /main-1 | height 1436.96875 → 1653 · background C2 → C19 |
| Before | Detail-light-1440 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 288 → 495.84375 · top 360 → 655 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| After | Detail-light-1440 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 288 → 447.84375 · top 360 → 486 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| Before | Detail-light-1440 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 473.53125 → 336 · top 360 → 1750 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Detail-light-1440 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 473.53125 → 288 · top 360 → 1565 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Detail-light-1440 | /main-1/card-1 | width 1120 → 1024 · height 50 → 419 · left 288 → 336 · top 88 → 212 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C20 → C21 · borderTop, borderRight, borderBottom, borderLeft C14 → C10 |
| After | Detail-light-1440 | /main-1/card-1 | height 50 → 306 · top 88 → 156 · paddingTop, paddingBottom 8 → 24 · paddingRight, paddingLeft 12 → 24 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C20 → C21 · shadow none → C9 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Detail-light-1440 | /main-1/card-1/button-1 | width 79.796875 → 57.1875 · height 24 → 44 · left 1006.578125 → 353 · top 101 → 265 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C21 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Detail-light-1440 | /main-1/card-1/button-1 | width 79.796875 → 54.171875 · height 24 → 28 · left 1006.578125 → 431.796875 · top 101 → 183 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Both | Detail-light-390 | /header-1 | borderBottom C14 → C15 |
| Both | Detail-light-390 | /header-1/button-1 | width, height 30 → 38 · top 12.5 → 8.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 6 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Detail-light-390 | /header-1/button-1/icon-1 | left 23 → 27 |
| Both | Detail-light-390 | /header-1/button-2 | left 288 → 336 · paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Detail-light-390 | /header-1/button-2/icon-1 | left 299 → 347 |
| Both | Detail-light-390 | /header-1/nav-1 | width 175.640625 → 192.515625 · left 58 → 66 |
| Before | Detail-light-390 | /main-1 | height 2168.625 → 2510 · background C2 → C19 |
| After | Detail-light-390 | /main-1 | height 2168.625 → 2341 · background C2 → C19 |
| Before | Detail-light-390 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 16 → 175.84375 · top 468.65625 → 635 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| After | Detail-light-390 | /main-1/button-1 | width 169.53125 → 41.84375 · height 28 → 44 · left 16 → 175.84375 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderLeft none → C10 · borderBottom C27 → C10 |
| Before | Detail-light-390 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 201.53125 → 16 · top 468.65625 → 2438 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| After | Detail-light-390 | /main-1/button-2 | width 126.078125 → 47.390625 · height 28 → 44 · left 201.53125 → 16 · top 468.65625 → 2269 · paddingRight, paddingLeft 0 → 10 · paddingBottom 10 → 0 · TopLeft, TopRight, BottomLeft, BottomRight 0 → 8 · background C2 → C19 · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Before | Detail-light-390 | /main-1/card-1 | height 90.65625 → 419 · top 72 → 192 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C20 → C21 · borderTop, borderRight, borderBottom, borderLeft C14 → C10 |
| After | Detail-light-390 | /main-1/card-1 | height 90.65625 → 302 · top 72 → 140 · paddingTop, paddingBottom 8 → 24 · paddingRight, paddingLeft 12 → 24 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 0 · background C20 → C21 · shadow none → C9 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Detail-light-390 | /main-1/card-1/button-1 | width 79.796875 → 57.1875 · height 24 → 44 · top 117.65625 → 245 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C21 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Detail-light-390 | /main-1/card-1/button-1 | width 79.796875 → 54.171875 · height 24 → 28 · left 33 → 141.328125 · top 117.65625 → 165 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 4 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C10 |
| Both | Links-dark-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · borderTop, borderRight, borderBottom, borderLeft none → C3 |
| Both | Links-dark-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Links-dark-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Links-dark-1440 | /header-1 | paddingTop, paddingBottom 0 → 5 · background C4 → C5 |
| Both | Links-dark-1440 | /header-1/button-2 | paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 |
| Both | Links-dark-1440 | /header-1/nav-1 | width 138.390625 → 156.265625 |
| Before | Links-dark-1440 | /main-1 | height 901.40625 → 3760.140625 · background C2 → C6 |
| After | Links-dark-1440 | /main-1 | height 901.40625 → 3972.5 · background C2 → C6 |
| Before | Links-dark-1440 | /main-1/badge-1 | width 47.484375 → 76.53125 · height 16 → 24 · top 168 → 90 · rowGap, columnGap 4 → 0 · background C28 → C29 · borderTop, borderRight, borderBottom, borderLeft C3 → none |
| After | Links-dark-1440 | /main-1/badge-1 | width 47.484375 → 61.703125 · top 168 → 94 · rowGap, columnGap 4 → 0 · background C28 → C29 · borderTop, borderRight, borderBottom, borderLeft C3 → none |
| Before | Links-dark-1440 | /main-1/button-1 | width 129.375 → 115.875 · height 36 → 44 · top 166 → 88 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| After | Links-dark-1440 | /main-1/button-1 | height 36 → 44 · top 166 → 88 · rowGap, columnGap 8 → 4 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| Before | Links-dark-1440 | /main-1/button-1/icon-1 | top 176 → 103 |
| After | Links-dark-1440 | /main-1/button-1/icon-1 | top 176 → 102 |
| Before | Links-dark-1440 | /main-1/button-2 | height 36 → 44 · top 166 → 88 · paddingRight, paddingLeft 16 → 10 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| After | Links-dark-1440 | /main-1/button-2 | height 36 → 44 · top 166 → 88 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| Both | Links-dark-1440 | /main-1/button-2/icon-1 | top 176 → 102 |
| Before | Links-dark-1440 | /main-1/button-3 | width 156.765625 → 146.125 · height 36 → 44 · top 166 → 88 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C27 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Links-dark-1440 | /main-1/button-3 | height 36 → 44 · top 166 → 88 · rowGap, columnGap 8 → 4 · background C27 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Links-dark-1440 | /main-1/button-3/icon-1 | top 176 → 103 |
| After | Links-dark-1440 | /main-1/button-3/icon-1 | top 176 → 102 |
| Before | Links-dark-1440 | /main-1/card-1 | height 50 → 3628.140625 · top 88 → 156 · paddingTop, paddingBottom 8 → 24 · paddingRight, paddingLeft 12 → 24 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 16 · background C7 → C8 · shadow none → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| After | Links-dark-1440 | /main-1/card-1 | height 50 → 98 · top 88 → 156 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · background C7 → C8 · shadow none → C9 |
| Before | Links-dark-1440 | /main-1/card-1/button-1 | width 79.796875 → 1070 · height 24 → 44 · left 1006.578125 → 313 · top 101 → 3715.140625 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C8 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Both | Links-dark-390 | /header-1 | paddingTop, paddingBottom 0 → 5 · background C4 → C5 |
| Both | Links-dark-390 | /header-1/button-1 | width, height 30 → 38 · top 12.5 → 8.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 6 → 0 |
| Both | Links-dark-390 | /header-1/button-1/icon-1 | left 23 → 27 |
| Both | Links-dark-390 | /header-1/button-2 | left 288 → 336 · paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 |
| Both | Links-dark-390 | /header-1/button-2/icon-1 | left 299 → 347 |
| Both | Links-dark-390 | /header-1/nav-1 | width 138.390625 → 156.265625 · left 58 → 66 |
| Before | Links-dark-390 | /main-1 | height 1098.0625 → 9422.25 · background C2 → C6 |
| After | Links-dark-390 | /main-1 | height 1098.0625 → 8936.25 · background C2 → C6 |
| Before | Links-dark-390 | /main-1/badge-1 | width 47.484375 → 76.53125 · height 16 → 24 · top 192.65625 → 74 · rowGap, columnGap 4 → 0 · background C28 → C29 · borderTop, borderRight, borderBottom, borderLeft C3 → none |
| After | Links-dark-390 | /main-1/badge-1 | width 47.484375 → 61.703125 · top 192.65625 → 78 · rowGap, columnGap 4 → 0 · background C28 → C29 · borderTop, borderRight, borderBottom, borderLeft C3 → none |
| Before | Links-dark-390 | /main-1/button-1 | width 129.375 → 115.875 · height 36 → 44 · top 258.65625 → 124 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| After | Links-dark-390 | /main-1/button-1 | height 36 → 44 · top 258.65625 → 124 · rowGap, columnGap 8 → 4 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| Before | Links-dark-390 | /main-1/button-1/icon-1 | left 33 → 27 · top 268.65625 → 139 |
| After | Links-dark-390 | /main-1/button-1/icon-1 | top 268.65625 → 138 |
| Before | Links-dark-390 | /main-1/button-2 | height 36 → 44 · left 153.375 → 139.875 · top 258.65625 → 124 · paddingRight, paddingLeft 16 → 10 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| After | Links-dark-390 | /main-1/button-2 | height 36 → 44 · top 258.65625 → 124 · background C2 → C8 · borderTop, borderRight, borderBottom, borderLeft C30 → C10 |
| Before | Links-dark-390 | /main-1/button-2/icon-1 | left 170.375 → 150.875 · top 268.65625 → 138 |
| After | Links-dark-390 | /main-1/button-2/icon-1 | top 268.65625 → 138 |
| Before | Links-dark-390 | /main-1/button-3 | width 156.765625 → 146.125 · height 36 → 44 · top 302.65625 → 176 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C27 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Links-dark-390 | /main-1/button-3 | height 36 → 44 · top 302.65625 → 176 · rowGap, columnGap 8 → 4 · background C27 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Links-dark-390 | /main-1/button-3/icon-1 | left 32 → 27 · top 312.65625 → 191 |
| After | Links-dark-390 | /main-1/button-3/icon-1 | top 312.65625 → 190 |
| Before | Links-dark-390 | /main-1/card-1 | height 90.65625 → 9218.25 · top 72 → 244 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 16 · background C7 → C8 · shadow none → C12 · borderTop, borderRight, borderBottom, borderLeft C3 → C13 |
| After | Links-dark-390 | /main-1/card-1 | height 90.65625 → 326 · top 72 → 244 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · background C7 → C8 · shadow none → C9 |
| Before | Links-dark-390 | /main-1/card-1/button-1 | width 79.796875 → 324 · height 24 → 44 · top 117.65625 → 9401.25 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C8 → C11 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Both | Links-light-1440 | /aside-1 | borderRight C14 → C15 |
| Both | Links-light-1440 | /aside-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Links-light-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · borderTop, borderRight, borderBottom, borderLeft none → C15 |
| Both | Links-light-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Links-light-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Links-light-1440 | /header-1 | paddingTop, paddingBottom 0 → 5 · borderBottom C14 → C15 |
| Both | Links-light-1440 | /header-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Links-light-1440 | /header-1/button-2 | paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Links-light-1440 | /header-1/nav-1 | width 138.390625 → 156.265625 |
| Before | Links-light-1440 | /main-1 | height 901.40625 → 3760.140625 · background C2 → C19 |
| After | Links-light-1440 | /main-1 | height 901.40625 → 3972.5 · background C2 → C19 |
| Before | Links-light-1440 | /main-1/badge-1 | width 47.484375 → 76.53125 · height 16 → 24 · top 168 → 90 · rowGap, columnGap 4 → 0 · background C31 → C32 · borderTop, borderRight, borderBottom, borderLeft C14 → none |
| After | Links-light-1440 | /main-1/badge-1 | width 47.484375 → 61.703125 · top 168 → 94 · rowGap, columnGap 4 → 0 · background C31 → C32 · borderTop, borderRight, borderBottom, borderLeft C14 → none |
| Before | Links-light-1440 | /main-1/button-1 | width 129.375 → 115.875 · height 36 → 44 · top 166 → 88 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| After | Links-light-1440 | /main-1/button-1 | height 36 → 44 · top 166 → 88 · rowGap, columnGap 8 → 4 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| Before | Links-light-1440 | /main-1/button-1/icon-1 | top 176 → 103 |
| After | Links-light-1440 | /main-1/button-1/icon-1 | top 176 → 102 |
| Before | Links-light-1440 | /main-1/button-2 | height 36 → 44 · top 166 → 88 · paddingRight, paddingLeft 16 → 10 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| After | Links-light-1440 | /main-1/button-2 | height 36 → 44 · top 166 → 88 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| Both | Links-light-1440 | /main-1/button-2/icon-1 | top 176 → 102 |
| Before | Links-light-1440 | /main-1/button-3 | width 156.765625 → 146.125 · height 36 → 44 · top 166 → 88 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C27 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Links-light-1440 | /main-1/button-3 | height 36 → 44 · top 166 → 88 · rowGap, columnGap 8 → 4 · background C27 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Links-light-1440 | /main-1/button-3/icon-1 | top 176 → 103 |
| After | Links-light-1440 | /main-1/button-3/icon-1 | top 176 → 102 |
| Before | Links-light-1440 | /main-1/card-1 | height 50 → 3628.140625 · top 88 → 156 · paddingTop, paddingBottom 8 → 24 · paddingRight, paddingLeft 12 → 24 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 16 · background C20 → C21 · shadow none → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| After | Links-light-1440 | /main-1/card-1 | height 50 → 98 · top 88 → 156 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · background C20 → C21 · shadow none → C9 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Links-light-1440 | /main-1/card-1/button-1 | width 79.796875 → 1070 · height 24 → 44 · left 1006.578125 → 313 · top 101 → 3715.140625 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C21 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Both | Links-light-390 | /header-1 | paddingTop, paddingBottom 0 → 5 · borderBottom C14 → C15 |
| Both | Links-light-390 | /header-1/button-1 | width, height 30 → 38 · top 12.5 → 8.5 · paddingTop, paddingRight, paddingBottom, paddingLeft 6 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Links-light-390 | /header-1/button-1/icon-1 | left 23 → 27 |
| Both | Links-light-390 | /header-1/button-2 | left 288 → 336 · paddingTop, paddingRight, paddingBottom, paddingLeft 8 → 0 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Links-light-390 | /header-1/button-2/icon-1 | left 299 → 347 |
| Both | Links-light-390 | /header-1/nav-1 | width 138.390625 → 156.265625 · left 58 → 66 |
| Before | Links-light-390 | /main-1 | height 1098.0625 → 9422.25 · background C2 → C19 |
| After | Links-light-390 | /main-1 | height 1098.0625 → 8936.25 · background C2 → C19 |
| Before | Links-light-390 | /main-1/badge-1 | width 47.484375 → 76.53125 · height 16 → 24 · top 192.65625 → 74 · rowGap, columnGap 4 → 0 · background C31 → C32 · borderTop, borderRight, borderBottom, borderLeft C14 → none |
| After | Links-light-390 | /main-1/badge-1 | width 47.484375 → 61.703125 · top 192.65625 → 78 · rowGap, columnGap 4 → 0 · background C31 → C32 · borderTop, borderRight, borderBottom, borderLeft C14 → none |
| Before | Links-light-390 | /main-1/button-1 | width 129.375 → 115.875 · height 36 → 44 · top 258.65625 → 124 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| After | Links-light-390 | /main-1/button-1 | height 36 → 44 · top 258.65625 → 124 · rowGap, columnGap 8 → 4 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| Before | Links-light-390 | /main-1/button-1/icon-1 | left 33 → 27 · top 268.65625 → 139 |
| After | Links-light-390 | /main-1/button-1/icon-1 | top 268.65625 → 138 |
| Before | Links-light-390 | /main-1/button-2 | height 36 → 44 · left 153.375 → 139.875 · top 258.65625 → 124 · paddingRight, paddingLeft 16 → 10 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| After | Links-light-390 | /main-1/button-2 | height 36 → 44 · top 258.65625 → 124 · background C2 → C21 · borderTop, borderRight, borderBottom, borderLeft C33 → C10 |
| Before | Links-light-390 | /main-1/button-2/icon-1 | left 170.375 → 150.875 · top 268.65625 → 138 |
| After | Links-light-390 | /main-1/button-2/icon-1 | top 268.65625 → 138 |
| Before | Links-light-390 | /main-1/button-3 | width 156.765625 → 146.125 · height 36 → 44 · top 302.65625 → 176 · paddingRight, paddingLeft 16 → 10 · rowGap, columnGap 8 → 4 · background C27 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| After | Links-light-390 | /main-1/button-3 | height 36 → 44 · top 302.65625 → 176 · rowGap, columnGap 8 → 4 · background C27 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Before | Links-light-390 | /main-1/button-3/icon-1 | left 32 → 27 · top 312.65625 → 191 |
| After | Links-light-390 | /main-1/button-3/icon-1 | top 312.65625 → 190 |
| Before | Links-light-390 | /main-1/card-1 | height 90.65625 → 9218.25 · top 72 → 244 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · TopLeft, TopRight, BottomLeft, BottomRight 8 → 12 · rowGap, columnGap 10 → 16 · background C20 → C21 · shadow none → C23 · borderTop, borderRight, borderBottom, borderLeft C14 → C24 |
| After | Links-light-390 | /main-1/card-1 | height 90.65625 → 326 · top 72 → 244 · paddingTop, paddingBottom 8 → 16 · paddingRight, paddingLeft 12 → 16 · background C20 → C21 · shadow none → C9 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Before | Links-light-390 | /main-1/card-1/button-1 | width 79.796875 → 324 · height 24 → 44 · top 117.65625 → 9401.25 · paddingTop, paddingBottom 4 → 0 · rowGap, columnGap 0 → 6 · background C21 → C22 · shadow C9 → none · borderTop, borderRight, borderBottom, borderLeft none → C2 |
| Both | Settings-dark-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · borderTop, borderRight, borderBottom, borderLeft none → C3 |
| Both | Settings-dark-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| Both | Settings-dark-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |
| Both | Settings-light-1440 | /aside-1 | borderRight C14 → C15 |
| Both | Settings-light-1440 | /aside-1/button-1 | background C16 → C17 · borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Settings-light-1440 | /aside-1/button-2 | width 231 → 28 · height 32 → 28 · left 12 → 215 · top 165 → 860 · paddingTop, paddingBottom 8 → 0 · paddingRight, paddingLeft 12 → 0 · borderTop, borderRight, borderBottom, borderLeft none → C15 |
| Both | Settings-light-1440 | /aside-1/button-2/icon-1 | left 24 → 222 · top 173 → 867 |
| After | Settings-light-1440 | /aside-1/card-1 | borderTop, borderRight, borderBottom, borderLeft C14 → C15 |
| Both | Settings-light-1440 | /aside-1/icon-1 | width, height 16 → 32 · left, top 24 → 16 |

### Computed paint values

- C1 `oklab(0.282 -0.00327904 -0.0909409 / 0.4)`
- C2 `rgba(0, 0, 0, 0)`
- C3 `oklab(0.999994 0.0000455678 0.0000200868 / 0.1)`
- C4 `oklab(0.135129 0.000419982 -0.00934917 / 0.95)`
- C5 `lab(2.20073 0.155039 -1.66189 / 0.95)`
- C6 `rgb(7, 8, 12)`
- C7 `oklab(0.16211 0.00259976 -0.0167582 / 0.8)`
- C8 `rgb(15, 17, 26)`
- C9 `rgba(0, 0, 0, 0) 0px 0px 0px 0px, rgba(0, 0, 0, 0) 0px 0px 0px 0px, rgba(0, 0, 0, 0) 0px 0px 0px 0px, rgba(0, 0, 0, 0) 0px 0px 0px 0px, rgba(0, 0, 0, 0.05) 0px 1px 2px 0px`
- C10 `rgb(148, 163, 184)`
- C11 `rgb(147, 197, 253)`
- C12 `rgba(0, 0, 0, 0.4) 0px 1px 3px 0px`
- C13 `rgba(255, 255, 255, 0.1)`
- C14 `oklch(0.929 0.013 255.508)`
- C15 `lab(91.7353 -0.998765 -4.76968)`
- C16 `oklch(0.984 0.003 247.858)`
- C17 `lab(98.1434 -0.369519 -1.05966)`
- C18 `oklch(0.97 0.014 254.604)`
- C19 `rgb(248, 250, 252)`
- C20 `oklab(0.999994 0.0000455677 0.0000200868 / 0.8)`
- C21 `rgb(255, 255, 255)`
- C22 `rgb(29, 78, 216)`
- C23 `rgba(15, 23, 42, 0.07) 0px 1px 3px 0px`
- C24 `rgb(226, 232, 240)`
- C25 `rgb(100, 116, 139)`
- C26 `oklab(0.710649 -0.00800472 -0.0341742 / 0.3)`
- C27 `oklch(0.546 0.245 262.881)`
- C28 `oklab(0.999994 0.0000455678 0.0000200868 / 0.05)`
- C29 `rgb(20, 24, 36)`
- C30 `oklab(0.999994 0.0000455678 0.0000200868 / 0.15)`
- C31 `oklch(0.968 0.007 247.896)`
- C32 `rgb(241, 245, 249)`
- C33 `oklch(0.869 0.022 252.894)`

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
