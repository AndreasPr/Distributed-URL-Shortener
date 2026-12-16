# Public site fidelity · 15.14a

The baseline rendered three instances of the generic PublicPage card grid. The new pages share marketing chrome and server-rendered sections. Other public pages retain PublicPage. SessionLink opts into the new initial state only in the marketing header. Existing interactive components still own session, theme, clipboard, QR download, status and Turnstile behavior. Tabs, disclosure controls and the mobile menu hydrate separately.

## Section review

Reasons: **1** false or unverifiable content, **2** missing backend capability, **3** accessibility, CSP or security, **4** real app contract. A row covers both themes. All 25 rows are adapted. No entire section was omitted. The comparison is visual, with no pixel-equality claim.

| Page and prototype section | Status | Reason and visible difference |
|---|---|---|
| Shared layout and type | Adapted | 3,4 · Bundled design font, local icons and v2 colors in place of external resources. Scoped background, card, foreground, border, primary, panel/control radius and card shadow overrides in marketing.css. No new global tokens. Existing reliability strip can offset the whole page. Font metrics and factual text change wrapping and vertical alignment. |
| Header and mobile menu | Adapted | 2,3,4 · Features retained, QR and bio use landing anchors. Actual dashboard, theme control and reserved six-rem Sign in/name slot. No checking text. Collapse below lg to fit real navigation. Console moves into menu on narrow phones. Skip link, focus wrap/return, visible rings, 44px controls, reduced motion and higher contrast replace smaller targets and motion effects. |
| Footer | Adapted | 1,2,4 · Brand plus four link groups. Free availability and hosting note replace service guarantees. Working product anchors, demo, docs, trust and legal destinations replace unsupported blog, compliance, DPA, refund, status and personal links. |
| Landing hero | Adapted | 1,2,4 · Actual product description. Enabled input uses real gated QuickShorten, nonce, CAPTCHA, expiration, copy and local QR download. When disabled the input is absent and signup/demo actions fill the slot. |
| Landing audience selector | Adapted | 3,4 · Local keyboard-operable tabs with stable panel IDs and wrapping controls. |
| Creator row | Adapted | 1,3,4 · Sample bio with initials and illustrative link rows replaces remote portraits and customer endorsements. Demo editor destination. |
| Business row | Adapted | 1,4 · Sample short code, real QR matrix with reserved non-live destination, explicitly a preview. Demo tools replace unsupported routes. |
| Marketing row | Adapted | 1,4 · Sample demo link and actual UTM builder, current CSV allowance. |
| Developer row | Adapted | 2,4 · Actual create request and scoped key example replace unsupported API options. |
| Dark API and MCP panel | Adapted | 2,3,4 · Copyable local CodeBlock, cURL with placeholder key and API origin, JSON-RPC tool call from the manifest, write opt-in noted. Code lengths change panel height. |
| Feature grid | Adapted | 1,2,4 · Six cards describe available tools, with QR and bio fragment targets rather than nonexistent pages. |
| Landing pricing | Adapted | 1,2,4 · Four cards with actual Free defaults and planned tiers. No fictional rates, promotions or purchase controls. |
| Landing FAQ | Adapted | 2,3,4 · Four accessible disclosures on expiry, anonymous links, limits and QR. Full privacy and deletion answers on pricing. |
| Closing action | Adapted | 4 · Current entry points instead of fictitious onboarding. |
| Features introduction | Adapted | 1,4 · Six capabilities with factual lead and matching page title. |
| REST row | Adapted | 2,4 · Actual API key, shorten and bulk operations replace unsupported templates and guarantees. |
| Analytics row | Adapted | 1,4 · Four sample cards based on demo click timestamps, ten-minute bins and bars replace invented live stats. Cards take more height. |
| Events row | Adapted | 2,4 · Background click processing with sample analytics JSON replaces unsupported webhook delivery. |
| MCP row | Adapted | 2,4 · Current tool and arguments replace speculative agent operations. |
| Security row | Adapted | 1,4 · Actual password protection, warnings and reporting replace unsupported guarantees and threat assertions. |
| Monitoring row | Adapted | 1,4 · Signals and units with sample health destination replace invented cluster measurements. |
| Pricing heading and audience controls | Adapted | 1,2,3 · Current availability, keyboard tabs and disabled annual switch marked Planned instead of discount. |
| Pricing tier grid | Adapted | 1,2,4 · Three cards per audience, real Free defaults, Planned tiers without checkout, prices or upgrade buttons. |
| Quota note and comparison | Adapted | 2,3,4 · Actual daily reset and archived-link semantics, fourteen rows with undecided paid limits, keyboard-scrollable table. |
| Pricing FAQ | Adapted | 2,3,4 · Seven disclosures cover availability, expiry including seven-day quick links, API limits, privacy, QR and deletion. |

## Local evidence

Scratch directory on the verification machine: `/private/tmp/fidelity.FWbr8Q`. The reference ran only in a temporary Vite copy. The comparison browser blocked every request outside the respective loopback origin, including status calls and remote images. The visible checking badge in these captures is the server status. The session slot has its own browser test. Files `pair-{before,after}-{landing,features,pricing}-{light,dark}-{1440,1024,768,390}.png` show reference left and production Next right (48 pairs, untracked). Desktop and phone spot checks show different line breaks, pricing card heights, button spacing and downstream offsets explained above. No automated screenshot tolerance, field CLS, live CAPTCHA, live identity provider or hosted performance measurement.

Cold Chromium landing navigation, 1440 light, no interaction, through network idle. Sum of JS resource timing body sizes, excluding HTML, headers and inline scripts. Encoded bytes increased from 298,499 to 302,675 (+4,176, 1.40%). Decoded bytes increased from 990,723 to 1,003,343 (+12,620). These are local transfers, not bundle analyzer figures.

| Check | Result and local logs |
|---|---|
| Baseline production build and full Playwright | Initial Next.js security advisory exit 1, unchanged retry 0. 204 passed, 1 skipped, exit 0 (before.log, retry.log, baseline.log). |
| Development browser checks | Initial failures on tab IDs and nested scroll accessibility. Fixed the markup and scroll owner. No existing spec changed, no sleeps or retries added. |
| Final production build | npm run build exited 1 on the Next.js 16.4.3 security advisory, unchanged retry exited 0 (final-build.log, final-retry.log). The advisory remains unresolved. |
| Full Playwright | 212 passed, 1 skipped, exit 0 (final.log). Eight new cases in e2e/marketing.spec.ts, including mock quick flow, session slot geometry, local navigation after redirects, keyboard, theme, axe, console and phone overflow. |
| Separate injected exception build | Fixture only in scratch app, SYSTEM_ERROR_FIXTURE=true, e2e/system-error.spec.ts 1 passed, exit 0 (fixture.log). |
| make frontend-check | First run exit 2 from a new unit test double wrapping the JSON default export (front.log). Corrected only the mock module shape. Final exit 0, npm test 106 passed, 0 failed, lint and TypeScript passed (check.log). Separate npm run lint and npx tsc --noEmit both exit 0 (lint.log, types.log). |

Existing lucide-react named imports and local QR helpers suffice. No shipped dependency, backend, API, route, CSP or migration changes. Backend checks excluded by scope.

## 15.14b · Public routes

### What changed

The generic card layout, PublicHeader and LegacyFooter are gone. The same Site wraps the three earlier pages and the remaining public routes. The protected health layout is separate from the health component so the demo can still use its own shell. Auth screens, /design, the signed-in navigation and the minimal public bio layout stay separate. No new dependency, API, migration, auth rule or CSP change.

**/health stays sign-in protected by decision (4, real application contract).** It stays out of public navigation and the sitemap. A public status page would need separate approval. The 90-day strip explicitly indicates no historical data and shows no simulated uptime or incidents.

The sitemap and robots handlers already derive entries from publicPaths. The inventory now contains 21 URLs including the three article paths. Dynamic code pages and the 404 are excluded. Blog content is static, with a fixed slug list and generateStaticParams. Next reports dynamic rendering for /blog/[slug] because the shared layout reads a per-request CSP nonce. There is no static HTML export. The missing-page response has no canonical destination.

### Visible differences and limits

Reasons follow the 15.14a legend. The 15.14a table above is historical. The QR navigation now opens /qr-codes. The footer includes Blog, AUP, Cookies and Subprocessors. The header retains the existing session slot. The app uses the local font, accessible controls (including 44px targets), skip links and real reliability state (3,4). The status strip moves content down. The reference comparison blocks remote fonts and avatars. The app uses icons, a local wordmark and real actions. The menu and disclosure structure, icon sizes, control typography, mobile wrapping and footer height consequently differ. No public Status, billing, DPA, refund or independent bio marketing route was introduced (2,4).

- Landing, features and pricing (1–4). Adjusted lead lengths, phone tracking, tier spacing and weights. Slot content remains the real quick-link gate, sample data, event processing and available Free plan. The benchmark used the disabled quick-link state. No price or fabricated success numbers were added to fill gaps.
- Docs and developers (2,3,4). Anchor navigation and six real topics replace unsupported contracts. Keyboard focus replaces a separate active-section tracker. Four examples use cURL, MCP, native Node and Python instead of unavailable SDKs. No fake webhook example. The MCP list comes from the manifest and does not imply all tools are authorized.
- Use cases, About, contact and security (1,2,4). Concrete sample workflows replace revenue projections. Maintainer and story sections replace personal details. Two contact cards use the abuse flow and server-configured mailbox, with no fake form. Actual controls, reporting and dated verification replace fictional certifications, personal addresses and sample PGP key.
- Changelog and blog (1,4). Seventeen selected first-parent merges through #105, with git merge dates and PR links. Commit IDs remain in data. No invented dates, release promises, bylines, portraits or reading metrics. Three filterable posts use real design decisions and verification files. The article share button copies the current URL. Each article is compared with the same reference article template.
- QR (2,3,4). Real static modules replace simulated bits. Optional frame, dots or rounded decoration and brand text stay outside the quiet zone. No overlay on finder patterns, tracking, destination changes or dynamic-code promises. Correction levels and contrast validation reflect the existing encoder. Tests verify local download signatures and PNG dimensions, not optical scan success across devices.
- Policies (1,2,3,4). Draft banner and real provider, storage, retention and abuse text replace contractual guarantees, update dates, notice periods, fictional contacts and payment references. The operator must confirm deployment details. No legal review is implied.
- Report, warning, unlock, 404 (2,3,4). /abuse uses a policy layout with code entry. /report uses the actual category and challenge, no personal fields, SLA or fake ticket. /warn retains the checked continuation. /unlock retains password entry and cooldown. Neither changes terminal HTTP 451 behavior. The 404 retains the real marker and recovery links. For lack of exact counterparts, /abuse and /report use the reference ReportPage and /warn and /unlock use BlockedLinkPage as structural comparisons only.

### Local verification on December 15, 2026

| Gate | Output excerpts and status |
|---|---|
| Baseline at 087a6cf | Initial build exited 1 with Next.js security advisory. Unchanged retry 0. Playwright 212 passed, 1 skipped (59.2s), exit 0. |
| Frontend checks | make frontend-check exit 0. npm test 107 passed, 0 failed. npm run lint and npx tsc --noEmit also passed separately (0). |
| Final isolated production build | Next.js 16.4.3 SecurityFatalError on first invocation (1), unchanged retry (0). Advisory remains unresolved. |
| Full Playwright | 219 passed, 1 skipped (1.3m), exit 0. No test retries. Separate injected-error production build retried after the same advisory. SYSTEM_ERROR_FIXTURE=true e2e/system-error.spec.ts 1 passed (2.2s), exit 0. |
| Earlier iterations | JSX keys and a 404 unit harness import failed first. A QR locator matched explanatory copy too. Two health checks expected main[data-design]. Fixed keys, harness, button targeting and the actual health marker. A scratch measurement login initially timed out on the wrong CORS port. Repeated on the fixture’s expected 3100 port. |
| Scope | No backend checks, real credentials, live provider tests, manual screen reader or deployed performance measurements. |

Existing assertions: trust.spec.ts now identifies the scoped marketing wrapper and main for public pages, keeping the flagged selector. Four intentional privacy snapshots updated, same tolerance, demo images unchanged. public.spec.ts automatically exercises the expanded array. No other existing browser spec changed. public-content.test.cjs now checks the exact expanded set and files backing the retained metadata instead of discarded card fields. system-pages.test.cjs supplies the new Site and metadata imports to the marker harness. New public-routes.spec.ts covers navigation, 320px overflow, console, QR exports, blog, exact sitemap and protected health. Current route inventory tests check local destinations, not remote GitHub availability.

| Cold page, 1440 light | Encoded JS bytes before → after | Decoded JS bytes before → after |
|---|---:|---:|
| / | 302,675 → 295,818 | 1,003,343 → 983,220 |
| /docs | 295,761 → 291,765 | 982,499 → 971,598 |

These are single Chromium resource-timing samples through network idle with off-origin requests blocked, excluding HTML and inline scripts. Scratch only: /private/tmp/fidelity.FWbr8Q (measure.cjs, report.py, jsB.cjs, ref-*, draftB-*, lastB-*, baseB*, lastFixture*). Earlier 15.14a assets remain separate.

### Reading the measurements

Two viewport widths × two themes × 26 page states. Each physical rendering counts separately. Identical theme measurements collapse to **both** in the tables. Headings H are visible h1–h6 in document order. S denotes a distinct section/article or a heading’s enclosing group. Additional code and disclosure titles are separated. @ denotes navigation, forms, tab lists, tables and shared chrome. Within each group we sampled the first paragraph/list item over 30 characters, falling back to the first available, first bordered card surface and first button or styled link where present. These are layout probes, not unique DOM nodes. Initial visible states only. A repeated header, nested group or reused article template can contribute multiple measurements. Groups are paired by slot in source order within type, not by matching wording. This can pair different content or container sizes, particularly in the policies and controls. Single-sided probes are shown but excluded from pair totals. Slot names are abbreviated.

Each measurement is **height, viewport top, font size, weight, line height, letter spacing, P padding, G gap, R radius** in CSS pixels except weight and normal. P and G are recorded on section containers. Group text inherits computed styles unless overridden. The comparison uses heights rounded to tenths of a pixel. Pass requires an absolute height delta no greater than 8% of the reference height plus identical computed font size and weight. Other metrics are diagnostic. Fixed is a subset of within: a failing initial implementation probe became a pass in a corresponding stable heading, section or body slot. New chrome, changed legal section order and ambiguous control samples are not credited as fixes. Fixed is not a count of code edits. Single means no corresponding probe. Outside rows include the adaptation reason. A reason explains the content or control difference, not proof that every pixel of drift is necessary.

All 580 paired heading probes matched font size and weight. 486 also met height tolerance. This report does **not** establish pixel parity. Long-form text length, real controls and substituted content leave significant height differences. The below counts are measurements, not an accessibility score.


| Page | Pairs | Within | Fixed subset | Outside | Single | Adaptation |
|---|---:|---:|---:|---:|---:|---|
| / | 192 | 138 | 12 | 54 | 56 | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| /features | 140 | 78 | 8 | 62 | 52 | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| /pricing | 108 | 50 | 2 | 58 | 50 | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| /docs | 120 | 36 | 4 | 84 | 44 | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| /developers | 108 | 52 | 18 | 56 | 28 | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| /about | 92 | 54 | 24 | 38 | 0 | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| /use-cases | 124 | 44 | 18 | 80 | 0 | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| /contact | 28 | 8 | 2 | 20 | 52 | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| /security | 84 | 50 | 30 | 34 | 16 | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| /changelog | 68 | 20 | 0 | 48 | 136 | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| /qr-codes | 124 | 26 | 4 | 98 | 8 | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| /blog | 64 | 14 | 0 | 50 | 4 | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| /health | 52 | 20 | 0 | 32 | 40 | 1,4 · Protected current checks and controls replace unavailable incident and uptime history. |
| /abuse | 36 | 10 | 2 | 26 | 76 | 3,4 · Code entry and contact details use the policy layout before the report form. |
| /report/test-code | 48 | 8 | 0 | 40 | 8 | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| /warn/test-code | 28 | 2 | 0 | 26 | 8 | 3,4 · Host, reasons, report action and checked continuation instead of a terminal block. |
| /unlock/test-code | 28 | 2 | 0 | 26 | 16 | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| /missing-page | 24 | 2 | 0 | 22 | 8 | 3,4 · In-page recovery links under shared navigation instead of a full-viewport shell. |
| /terms | 152 | 58 | 0 | 94 | 48 | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| /privacy | 140 | 48 | 0 | 92 | 32 | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| /cookies | 88 | 32 | 0 | 56 | 42 | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| /aup | 96 | 34 | 0 | 62 | 40 | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| /subprocessors | 84 | 24 | 0 | 60 | 32 | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| /blog/shared-limits | 32 | 10 | 0 | 22 | 0 | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| /blog/pausing-writes | 32 | 10 | 0 | 22 | 0 | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| /blog/agent-labels | 32 | 10 | 0 | 22 | 0 | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| **Total** | 2124 | 840 | 124 | 1284 | 796 | |

<details><summary>/ · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Short links and QR codes  | Short links and QR codes  | 225 188 60 800 75 -1.5 R0 | 225 225 60 800 75 -1.5 R0 | Pass |  |
| both 1440 | H2 | Tailored tools for how yo | Tailored tools for how yo | 36 828.8 30 700 36 -0.75 R0 | 36 858.8 30 700 36 -0.75 R0 | Pass |  |
| both 1440 | H3 | One clean bio link for al | One clean bio link for al | 64 1079.8 24 700 32 normal R0 | 64 1124.3 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H4 | Sample name | Sample creator | 20 1154.6 14 700 20 normal R0 | 20 1193.8 14 700 20 normal R0 | Pass |  |
| both 1440 | H5 | Building something? Use t | Building something? Use t | 72 1582 30 800 36 -0.75 R0 | 72 1618.3 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | H6 | Everything you need in on | Everything you need in on | 36 2207.2 30 700 36 -0.75 R0 | 36 2221.9 30 700 36 -0.75 R0 | Pass |  |
| both 1440 | H7 | Short Links & Custom Slug | Short Links & Custom Slug | 16 2393.7 16 600 16 -0.4 R0 | 16 2408.4 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H8 | Dynamic QR Codes | Custom QR Codes | 16 2393.7 16 600 16 -0.4 R0 | 16 2408.4 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H9 | Link-in-Bio Pages | Link-in-Bio Pages | 16 2393.7 16 600 16 -0.4 R0 | 16 2408.4 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H10 | UTM Builder & Bulk CSV | UTM Builder & Bulk CSV | 16 2589.2 16 600 16 -0.4 R0 | 16 2584.4 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H11 | Real-Time Analytics | Click Analytics | 16 2589.2 16 600 16 -0.4 R0 | 16 2584.4 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H12 | Abuse & Malware Quarantin | Abuse Review | 16 2589.2 16 600 16 -0.4 R0 | 16 2584.4 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H13 | Simple, Transparent Prici | Simple, Transparent Prici | 36 2807.7 30 700 36 -0.75 R0 | 36 2783.4 30 700 36 -0.75 R0 | Pass |  |
| both 1440 | H14 | Free | Free | 24 2948.7 16 700 24 normal R0 | 24 2924.4 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H15 | Pro | Pro | 24 2948.7 16 700 24 normal R0 | 24 2924.4 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H16 | Team | Team | 24 2948.7 16 700 24 normal R0 | 24 2924.4 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H17 | Developer | Developer | 24 2948.7 16 700 24 normal R0 | 24 2924.4 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H18 | Frequently Asked Question | Frequently Asked Question | 32 3664.2 24 700 32 -0.6 R0 | 32 3549.6 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H19 | Ready to create your firs | Ready to create your firs | 36 4236.7 30 800 36 normal R0 | 36 4102.6 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | S1 | Simple Short Links, Custo | Simple Short Links, Custo | 581.8 105 16 400 24 normal P32 0 0 Gnormal R0 | 571.8 142 16 400 24 normal P32 0 0 Gnormal R0 | Pass |  |
| both 1440 | S1 body | Simple Short Links, Custo | Simple Short Links, Custo | 87.8 437 18 400 29.25 normal R0 | 87.8 474 18 400 29.25 normal R0 | Fixed |  |
| both 1440 | S1 card | Simple Short Links, Custo |  | 82 556.8 16 400 24 normal R16 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | Simple Short Links, Custo | Simple Short Links, Custo | 48 573.8 12 600 16 normal R8 | 44 593.8 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S2 | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 598.3 798.8 16 400 24 normal P0 Gnormal R0 | 607.5 825.8 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 1440 | S2 body | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 40 872.8 14 400 20 normal R0 | 40 902.8 14 400 20 normal R0 | Pass |  |
| both 1440 | S2 card | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 374.3 1022.8 16 400 24 normal R16 | 368.5 1064.8 16 400 24 normal R16 | Pass |  |
| both 1440 | S2 button | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 32 951.8 12 600 16 normal R8 | 44 981.8 12 600 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 556.2 1509 16 400 24 normal P48 Gnormal R24 | 531.7 1545.3 16 400 24 normal P48 Gnormal R24 | Pass |  |
| both 1440 | S3 body | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 45.5 1662 14 400 22.75 normal R0 | 45.5 1698.3 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S3 card | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 197.7 1818.5 12 400 16 normal R8 | 54 1800.8 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S3 button | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 32 1616.8 12 500 16 normal R6 | 44 1647 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S4 | ALL-IN-ONE LINK PLATFORM | ALL-IN-ONE LINK PLATFORM | 518.5 2177.2 16 400 24 normal P0 Gnormal R0 | 482.5 2188.9 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 1440 | S4 body | ALL-IN-ONE LINK PLATFORM | ALL-IN-ONE LINK PLATFORM | 45.5 2251.2 14 400 22.75 normal R0 | 45.5 2265.9 14 400 22.75 normal R0 | Fixed |  |
| both 1440 | S4 card | ALL-IN-ONE LINK PLATFORM | ALL-IN-ONE LINK PLATFORM | 171.5 2328.7 16 400 24 normal R8 | 152 2343.4 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S5 | Simple, Transparent Prici | Simple, Transparent Prici | 744.5 2807.7 16 400 24 normal P0 Gnormal R0 | 654.2 2783.4 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| both 1440 | S5 body | Simple, Transparent Prici | Simple, Transparent Prici | 40 2851.7 14 400 20 normal R0 | 40 2827.4 14 400 20 normal R0 | Pass |  |
| both 1440 | S5 card | Simple, Transparent Prici | Simple, Transparent Prici | 564.5 2923.7 16 400 24 normal R8 | 454.2 2899.4 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S5 button | Simple, Transparent Prici | Simple, Transparent Prici | 36 3427.2 12 500 16 normal R8 | 44 3284.6 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S6 | Frequently Asked Question | Frequently Asked Question | 411.5 3664.2 16 400 24 normal P0 Gnormal R0 | 392 3549.6 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 1440 | S6 body | Frequently Asked Question | Frequently Asked Question | 16 3704.2 12 400 16 normal R0 | 16 3589.6 12 400 16 normal R0 | Pass |  |
| both 1440 | S6 card | Frequently Asked Question | Frequently Asked Question | 133.5 3744.2 16 400 24 normal R8 | 114 3629.6 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 button | Frequently Asked Question | Frequently Asked Question | 52 3745.2 14 500 20 normal R0 | 52 3630.6 14 500 20 -0.4 R0 | Pass |  |
| both 1440 | S7 | Ready to create your firs | Ready to create your firs | 259.5 4187.7 16 400 24 normal P48 Gnormal R24 | 263.5 4053.6 16 400 24 normal P48 Gnormal R24 | Pass |  |
| both 1440 | S7 body | Ready to create your firs | Ready to create your firs | 45.5 4288.7 14 400 22.75 normal R0 | 45.5 4154.6 14 400 22.75 normal R0 | Fixed |  |
| both 1440 | S7 button | Ready to create your firs | Ready to create your firs | 40 4358.2 14 500 20 normal R8 | 44 4224.1 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @FORM1 | @FORM Shorten |  | 48 573.8 16 400 24 normal R0 | — | Single | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| both 1440 | @FORM1 button | Shorten |  | 48 573.8 12 600 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 4487.2 12 400 16 normal R0 | 484.7 4357.1 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 4572.2 12 400 19.5 normal R0 | 58.5 4442.1 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | extra H1 |  | BASH · Create a short lin | — | 14 1886.8 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H2 |  | When do links expire? | — | 52 3630.6 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H3 |  | Can I keep an anonymous l | — | 52 3756.6 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H4 |  | Which limits apply to API | — | 52 3822.6 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H5 |  | Can I download a QR code? | — | 52 3888.6 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 |  | BASH · Create a short lin | — | 157.2 1870.8 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 button |  | BASH · Create a short lin | — | 44 1871.8 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @tablist1 |  | @tablist For Creators | — | 58 974.8 16 400 24 normal R12 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 1440 | @tablist1 button |  | For Creators | — | 44 981.8 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 1440 | @tablist2 |  | @tablist cURL REST API | — | 54 1800.8 16 400 24 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 1440 | @tablist2 button |  | cURL REST API | — | 44 1805.8 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | H1 | Short links and QR codes  | Short links and QR codes  | 150 172 30 800 37.5 -0.75 R0 | 150 209 30 800 37.5 -0.75 R0 | Pass |  |
| both 390 | H2 | Tailored tools for how yo | Tailored tools for how yo | 32 802 24 700 32 -0.6 R0 | 32 868 24 700 32 -1.08 R0 | Pass |  |
| both 390 | H3 | One clean bio link for al | One clean bio link for al | 64 1033 24 700 32 normal R0 | 64 1111 24 700 32 -0.6 R0 | Pass |  |
| both 390 | H4 | Sample name | Sample creator | 20 1522.8 14 700 20 normal R0 | 20 1535.3 14 700 20 normal R0 | Pass |  |
| both 390 | H5 | Building something? Use t | Building something? Use t | 96 1891.3 24 800 32 -0.6 R0 | 96 1903.8 24 800 32 -1.08 R0 | Pass |  |
| both 390 | H6 | Everything you need in on | Everything you need in on | 32 2586.8 24 700 32 -0.6 R0 | 32 2609.9 24 700 32 -1.08 R0 | Fixed |  |
| both 390 | H7 | Short Links & Custom Slug | Short Links & Custom Slug | 16 2758.8 16 600 16 -0.4 R0 | 16 2781.9 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H8 | Dynamic QR Codes | Custom QR Codes | 16 2946.3 16 600 16 -0.4 R0 | 16 2949.9 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H9 | Link-in-Bio Pages | Link-in-Bio Pages | 16 3133.8 16 600 16 -0.4 R0 | 16 3117.9 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H10 | UTM Builder & Bulk CSV | UTM Builder & Bulk CSV | 16 3321.3 16 600 16 -0.4 R0 | 16 3285.9 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H11 | Real-Time Analytics | Click Analytics | 16 3508.8 16 600 16 -0.4 R0 | 16 3453.9 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H12 | Abuse & Malware Quarantin | Abuse Review | 16 3696.3 16 600 16 -0.4 R0 | 16 3621.9 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H13 | Simple, Transparent Prici | Simple, Transparent Prici | 32 3878.8 24 700 32 -0.6 R0 | 32 3784.9 24 700 32 -1.08 R0 | Pass |  |
| both 390 | H14 | Free | Free | 24 4007.8 16 700 24 normal R0 | 24 3913.9 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H15 | Pro | Pro | 24 4486.8 16 700 24 normal R0 | 24 4384.1 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H16 | Team | Team | 24 4965.8 16 700 24 normal R0 | 24 4826.3 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H17 | Developer | Developer | 24 5444.8 16 700 24 normal R0 | 24 5268.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H18 | Frequently Asked Question | Frequently Asked Question | 32 6057.3 24 700 32 -0.6 R0 | 32 5833.8 24 700 32 -1.08 R0 | Pass |  |
| both 390 | H19 | Ready to create your firs | Ready to create your firs | 64 6691.8 24 800 32 normal R0 | 64 6358.3 24 800 32 -1.08 R0 | Pass |  |
| both 390 | S1 | Simple Short Links, Custo | Simple Short Links, Custo | 587 105 16 400 24 normal P16 0 0 Gnormal R0 | 613 142 16 400 24 normal P16 0 0 Gnormal R0 | Pass |  |
| both 390 | S1 body | Simple Short Links, Custo | Simple Short Links, Custo | 104 346 16 400 26 normal R0 | 104 383 16 400 26 normal R0 | Pass |  |
| both 390 | S1 card | Simple Short Links, Custo |  | 130 482 16 400 24 normal R16 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | Simple Short Links, Custo | Simple Short Links, Custo | 48 551 12 600 16 normal R8 | 44 519 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S2 | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 982.3 772 16 400 24 normal P0 Gnormal R0 | 931.8 835 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 390 | S2 body | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 32 842 12 400 16 normal R0 | 32 908 12 400 16 normal R0 | Pass |  |
| both 390 | S2 card | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 770.3 984 16 400 24 normal R16 | 704.8 1062 16 400 24 normal R16 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S2 button | BUILT FOR EVERY WORKFLOW | BUILT FOR EVERY WORKFLOW | 32 913 12 600 16 normal R8 | 44 979 12 600 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 642.5 1834.3 16 400 24 normal P32 Gnormal R24 | 650.2 1846.8 16 400 24 normal P32 Gnormal R24 | Pass |  |
| both 390 | S3 body | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 58.5 1995.3 12 400 19.5 normal R0 | 78 2007.8 12 400 19.5 normal R0 | Outside | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| both 390 | S3 card | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 54 2166.8 16 400 24 normal R8 | 54 2210.8 16 400 24 normal R8 | Pass |  |
| both 390 | S3 button | DEVELOPER & AGENT INFRAST | DEVELOPER & AGENT INFRAST | 32 2077.8 12 500 16 normal R6 | 44 2109.8 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S4 | ALL-IN-ONE LINK PLATFORM | ALL-IN-ONE LINK PLATFORM | 1242 2556.8 16 400 24 normal P0 Gnormal R0 | 1128 2576.9 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| both 390 | S4 body | ALL-IN-ONE LINK PLATFORM | ALL-IN-ONE LINK PLATFORM | 39 2626.8 12 400 19.5 normal R0 | 39 2649.9 12 400 19.5 normal R0 | Pass |  |
| both 390 | S4 card | ALL-IN-ONE LINK PLATFORM | ALL-IN-ONE LINK PLATFORM | 163.5 2697.8 16 400 24 normal R8 | 144 2720.9 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S5 | Simple, Transparent Prici | Simple, Transparent Prici | 2098.5 3878.8 16 400 24 normal P0 Gnormal R0 | 1968.8 3784.9 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 390 | S5 body | Simple, Transparent Prici | Simple, Transparent Prici | 32 3918.8 12 400 16 normal R0 | 32 3824.9 12 400 16 normal R0 | Pass |  |
| both 390 | S5 card | Simple, Transparent Prici | Simple, Transparent Prici | 463 3982.8 16 400 24 normal R8 | 454.2 3888.9 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S5 button | Simple, Transparent Prici | Simple, Transparent Prici | 36 4384.8 12 500 16 normal R8 | 44 4274.1 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S6 | Frequently Asked Question | Frequently Asked Question | 521.5 6057.3 16 400 24 normal P0 Gnormal R0 | 411.5 5833.8 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| both 390 | S6 body | Frequently Asked Question | Frequently Asked Question | 32 6097.3 12 400 16 normal R0 | 32 5873.8 12 400 16 normal R0 | Pass |  |
| both 390 | S6 card | Frequently Asked Question | Frequently Asked Question | 207.5 6153.3 16 400 24 normal R8 | 129.5 5929.8 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 button | Frequently Asked Question | Frequently Asked Question | 48 6154.3 12 500 16 normal R0 | 48 5930.8 12 500 16 -0.4 R0 | Pass |  |
| both 390 | S7 | Ready to create your firs | Ready to create your firs | 320.5 6658.8 16 400 24 normal P32 Gnormal R24 | 328.5 6325.3 16 400 24 normal P32 Gnormal R24 | Pass |  |
| both 390 | S7 body | Ready to create your firs | Ready to create your firs | 58.5 6771.8 12 400 19.5 normal R0 | 58.5 6438.3 12 400 19.5 normal R0 | Fixed |  |
| both 390 | S7 button | Ready to create your firs | Ready to create your firs | 40 6854.3 14 500 20 normal R8 | 44 6520.8 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @FORM1 | @FORM Shorten |  | 104 495 16 400 24 normal R0 | — | Single | 1,4 · Real sample profile, current actions, actual tiers and shorter FAQ answers change wrapping. |
| both 390 | @FORM1 button | Shorten |  | 48 551 12 600 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 7019.3 12 400 16 normal R0 | 1004.9 6693.8 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 7104.3 12 400 19.5 normal R0 | 39 6778.8 12 400 19.5 normal R0 | Pass |  |
| both 390 | extra H1 |  | BASH · Create a short lin | — | 14 2281.8 12 400 normal -0.54 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H2 |  | When do links expire? | — | 48 5930.8 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H3 |  | Can I keep an anonymous l | — | 48 6072.3 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H4 |  | Which limits apply to API | — | 48 6134.3 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H5 |  | Can I download a QR code? | — | 48 6196.3 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 |  | BASH · Create a short lin | — | 183.2 2280.8 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 button |  | BASH · Create a short lin | — | 44 2307.8 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @tablist1 |  | @tablist For Creators | — | 58 972 16 400 24 normal R12 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | @tablist1 button |  | For Creators | — | 44 979 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | @tablist2 |  | @tablist cURL REST API | — | 54 2210.8 16 400 24 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | @tablist2 button |  | cURL REST API | — | 44 2215.8 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |

</details>

<details><summary>/features · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Core Infrastructure Capab | Core Infrastructure Capab | 96 152 48 800 48 -1.2 R0 | 96 191 48 800 48 -1.2 R0 | Pass |  |
| both 1440 | H2 | Deterministic, Idempotent | Create links with the RES | 32 453.5 24 700 32 -0.6 R0 | 32 492.5 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H3 | Real-Time Edge Analytics | See how each link perform | 32 877.9 24 700 32 -0.6 R0 | 32 980.3 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H4 | HMAC-Signed Webhook Pipel | Click analytics in the ba | 32 1266.4 24 700 32 -0.6 R0 | 32 1432.3 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H5 | Native Model Context Prot | Native Model Context Prot | 32 1645 24 700 32 -0.6 R0 | 32 1826.1 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H6 | Enterprise Security & Abu | Control access and report | 32 2064.7 24 700 32 -0.6 R0 | 32 2237.3 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H7 | Continuous Threat Protect | Link protection | 16 2035.2 16 600 16 -0.4 R0 | 16 2208.8 16 600 16 -0.4 R0 | Pass |  |
| both 1440 | H8 | Cluster Transparency & SL | Understand service health | 32 2461.7 24 700 32 -0.6 R0 | 32 2645.3 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | S1 | PLATFORM ARCHITECTURE | PLATFORM ARCHITECTURE | 196.5 113 16 400 24 normal P0 Gnormal R0 | 198.5 150 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 1440 | S1 body | PLATFORM ARCHITECTURE | PLATFORM ARCHITECTURE | 45.5 264 14 400 22.75 normal R0 | 45.5 303 14 400 22.75 normal R0 | Fixed |  |
| both 1440 | S2 | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 293.5 389.5 16 400 24 normal P16 0 0 G32 R0 | 305.5 428.5 16 400 24 normal P16 0 0 G32 R0 | Pass |  |
| both 1440 | S2 body | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 45.5 501.5 14 400 22.75 normal R0 | 45.5 540.5 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S2 card | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 213.7 437.4 12 400 16 normal R8 | 157.2 510.7 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S2 button | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 32 651 12 500 16 normal R6 | 44 690 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 | Click Ingestion Latency | Sample · sample01 | 298.3 763 16 400 24 normal P32 0 0 G32 R0 | 401 814 16 400 24 normal P32 0 0 G32 R0 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 1440 | S3 body | Click Ingestion Latency | Sample · sample01 | 45.5 925.9 14 400 22.75 normal R0 | 45.5 1028.3 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S3 card | Click Ingestion Latency | Sample · sample01 | 124.7 796 16 400 24 normal R8 | 176 847 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S4 | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 342.7 1141.3 16 400 24 normal P32 0 0 G32 R0 | 367 1295 16 400 24 normal P32 0 0 G32 R0 | Pass |  |
| both 1440 | S4 body | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 45.5 1314.4 14 400 22.75 normal R0 | 45.5 1480.3 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S4 card | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 309.7 1174.3 12 400 16 normal R8 | 334 1328 12 400 normal normal R8 | Pass |  |
| both 1440 | S4 button | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 22.7 1183.3 11 400 14.6667 normal R4 | 44 1329 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S5 | JSON | JSON · MCP · Example tool | 333.3 1564 16 400 24 normal P32 0 0 G32 R0 | 295.8 1775 12 400 normal normal P0 Gnormal R8 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 1440 | S5 body | JSON |  | 68.3 1693 14 400 22.75 normal R0 | — | Single | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 1440 | S5 card | JSON |  | 245.7 1624.3 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S5 button | JSON | JSON · MCP · Example tool | 22.7 1633.3 11 400 14.6667 normal R4 | 44 1776 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S6 | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 323.5 1977.2 16 400 24 normal P32 0 0 G32 R0 | 328.8 1742 16 400 24 normal P32 0 0 G32 R0 | Pass |  |
| both 1440 | S6 body | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 45.5 2112.7 14 400 22.75 normal R0 | 45.5 1874.1 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S6 card | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 290.5 2010.2 16 400 24 normal R8 | 295.8 1775 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 button | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 32 2262.2 12 500 16 normal R6 | 44 1776 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S7 | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 230.5 2380.7 16 400 24 normal P32 0 0 G32 R0 | 333.5 2150.8 16 400 24 normal P32 0 0 G32 R0 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 1440 | S7 body | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 45.5 2509.7 14 400 22.75 normal R0 | 45.5 2285.3 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S7 card | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 185.7 2419.6 12 400 16 normal R8 | 300.5 2183.8 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S7 button | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 32 2579.2 12 500 16 normal R6 | 44 2434.8 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2659.2 12 400 16 normal R0 | 484.7 2877.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2744.2 12 400 19.5 normal R0 | 58.5 2962.5 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | extra H1 |  | BASH · Create a short lin | — | 14 526.7 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H2 |  | JSON · Sample · Click ana | — | 14 1344 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H3 |  | JSON · MCP · Example tool | — | 14 1791 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 |  | BASH · Create a short lin | — | 157.2 510.7 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 button |  | BASH · Create a short lin | — | 44 511.7 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | extra S3 |  | JSON · Sample · Click ana | — | 334 1328 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S3 button |  | JSON · Sample · Click ana | — | 44 1329 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S8 |  | SECTION 06 · OBSERVABILIT | — | 265.3 2564.3 16 400 24 normal P32 0 0 G32 R0 | Single | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 1440 | S8 body |  | SECTION 06 · OBSERVABILIT | — | 68.3 2693.3 14 400 22.75 normal R0 | Single | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 1440 | S8 card |  | SECTION 06 · OBSERVABILIT | — | 185.7 2620.5 12 400 16 normal R8 | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S8 button |  | SECTION 06 · OBSERVABILIT | — | 44 2785.5 12 500 16 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | H1 | Core Infrastructure Capab | Core Infrastructure Capab | 72 152 30 800 36 -0.75 R0 | 72 191 30 800 36 -0.75 R0 | Pass |  |
| both 390 | H2 | Deterministic, Idempotent | Create links with the RES | 64 452.3 24 700 32 -0.6 R0 | 32 491.3 24 700 32 -0.6 R0 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | H3 | Real-Time Edge Analytics | See how each link perform | 32 1165.4 24 700 32 -0.6 R0 | 32 1111.9 24 700 32 -0.6 R0 | Pass |  |
| both 390 | H4 | HMAC-Signed Webhook Pipel | Click analytics in the ba | 64 1864.9 24 700 32 -0.6 R0 | 64 1787 24 700 32 -0.6 R0 | Pass |  |
| both 390 | H5 | Native Model Context Prot | Native Model Context Prot | 64 2611.4 24 700 32 -0.6 R0 | 64 2548.5 24 700 32 -0.6 R0 | Pass |  |
| both 390 | H6 | Enterprise Security & Abu | Control access and report | 64 3369.4 24 700 32 -0.6 R0 | 64 3323.8 24 700 32 -0.6 R0 | Pass |  |
| both 390 | H7 | Continuous Threat Protect | Link protection | 16 3728.9 16 600 16 -0.4 R0 | 16 3663.3 16 600 16 -0.4 R0 | Pass |  |
| both 390 | H8 | Cluster Transparency & SL | Understand service health | 64 4162.9 24 700 32 -0.6 R0 | 32 4087.8 24 700 32 -0.6 R0 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S1 | PLATFORM ARCHITECTURE | PLATFORM ARCHITECTURE | 195.3 113 16 400 24 normal P0 Gnormal R0 | 197.3 150 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 390 | S1 body | PLATFORM ARCHITECTURE | PLATFORM ARCHITECTURE | 68.3 240 14 400 22.75 normal R0 | 68.3 279 14 400 22.75 normal R0 | Fixed |  |
| both 390 | S2 | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 616.2 388.3 16 400 24 normal P16 0 0 G32 R0 | 523.7 427.3 16 400 24 normal P16 0 0 G32 R0 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S2 body | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 58.5 532.3 12 400 19.5 normal R0 | 58.5 539.3 12 400 19.5 normal R0 | Pass |  |
| both 390 | S2 card | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 213.7 790.8 12 400 16 normal R8 | 157.2 793.8 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S2 button | SECTION 01 · DEVELOPER AP | SECTION 01 · DEVELOPER AP | 32 726.8 12 500 16 normal R6 | 44 717.8 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 | Click Ingestion Latency | Sample · sample01 | 619.5 1084.4 16 400 24 normal P32 0 0 G32 R0 | 595.1 1030.9 16 400 24 normal P32 0 0 G32 R0 | Pass |  |
| both 390 | S3 body | Click Ingestion Latency | Sample · sample01 | 58.5 1213.4 12 400 19.5 normal R0 | 58.5 1159.9 12 400 19.5 normal R0 | Pass |  |
| both 390 | S3 card | Click Ingestion Latency | Sample · sample01 | 124.7 1391.9 16 400 24 normal R8 | 151.8 1306.4 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 666.5 1783.9 16 400 24 normal P32 0 0 G32 R0 | 681.5 1706 16 400 24 normal P32 0 0 G32 R0 | Pass |  |
| both 390 | S4 body | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 58.5 1944.9 12 400 19.5 normal R0 | 58.5 1867 12 400 19.5 normal R0 | Pass |  |
| both 390 | S4 card | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 319 2131.4 12 400 16 normal R8 | 334 2053.5 12 400 normal normal R8 | Pass |  |
| both 390 | S4 button | SECTION 03 · EVENT STREAM | SECTION 03 · EVENT PROCES | 22.7 2145 11 400 14.6667 normal R4 | 44 2054.5 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S5 | JSON | JSON · MCP · Example tool | 678 2530.4 16 400 24 normal P32 0 0 G32 R0 | 295.8 2867 12 400 normal normal P0 Gnormal R8 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S5 body | JSON |  | 78 2691.4 12 400 19.5 normal R0 | — | Single | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S5 card | JSON |  | 255 2953.4 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S5 button | JSON | JSON · MCP · Example tool | 22.7 2967 11 400 14.6667 normal R4 | 44 2868 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S6 | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 713.5 3288.4 16 400 24 normal P32 0 0 G32 R0 | 695.3 2467.5 16 400 24 normal P32 0 0 G32 R0 | Pass |  |
| both 390 | S6 body | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 58.5 3449.4 12 400 19.5 normal R0 | 58.5 2628.5 12 400 19.5 normal R0 | Pass |  |
| both 390 | S6 card | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 294 3707.9 16 400 24 normal R8 | 295.8 2867 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 button | SECTION 05 · SECURITY & G | JSON · MCP · Example tool | 32 3643.9 12 500 16 normal R6 | 44 2868 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S7 | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 493.2 4081.9 16 400 24 normal P32 0 0 G32 R0 | 684 3242.8 16 400 24 normal P32 0 0 G32 R0 | Outside | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S7 body | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 58.5 4242.9 12 400 19.5 normal R0 | 58.5 3403.8 12 400 19.5 normal R0 | Pass |  |
| both 390 | S7 card | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 185.7 4389.4 12 400 16 normal R8 | 284.5 3642.3 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S7 button | SECTION 06 · EDGE OBSERVA | SECTION 05 · SECURITY & G | 32 4325.4 12 500 16 normal R6 | 44 3566.3 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 4623 12 400 16 normal R0 | 1004.9 4547.4 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 4708 12 400 19.5 normal R0 | 39 4632.4 12 400 19.5 normal R0 | Pass |  |
| both 390 | extra H1 |  | BASH · Create a short lin | — | 14 809.8 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H2 |  | JSON · Sample · Click ana | — | 14 2069.5 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H3 |  | JSON · MCP · Example tool | — | 14 2883 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 |  | BASH · Create a short lin | — | 157.2 793.8 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 button |  | BASH · Create a short lin | — | 44 794.8 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | extra S3 |  | JSON · Sample · Click ana | — | 334 2053.5 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S3 button |  | JSON · Sample · Click ana | — | 44 2054.5 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S8 |  | SECTION 06 · OBSERVABILIT | — | 492.7 4006.8 16 400 24 normal P32 0 0 G32 R0 | Single | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S8 body |  | SECTION 06 · OBSERVABILIT | — | 78 4135.8 12 400 19.5 normal R0 | Single | 1,2,4 · Sample click bars, actual code panels, event processing and signal units replace simulated metrics. |
| both 390 | S8 card |  | SECTION 06 · OBSERVABILIT | — | 185.7 4313.8 12 400 16 normal R8 | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S8 button |  | SECTION 06 · OBSERVABILIT | — | 44 4237.8 12 500 16 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |

</details>

<details><summary>/pricing · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Plans for individuals, bu | Plans for individuals, bu | 96 152 48 800 48 -1.2 R0 | 96 191 48 800 48 -1.2 R0 | Pass |  |
| both 1440 | H2 | Free | Free | 24 504.5 16 700 24 normal R0 | 24 563.5 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H3 | Pro | Pro | 24 504.5 16 700 24 normal R0 | 24 563.5 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H4 | Team | Team | 24 504.5 16 700 24 normal R0 | 24 563.5 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H5 | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 28 1251.6 20 700 28 -0.5 R0 | 28 1308.5 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H6 | Pricing & Quota FAQs | Pricing & Quota FAQs | 32 2061.1 24 700 32 -0.6 R0 | 32 2071.9 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | S1 | CLEAR & HONEST PRICING | CLEAR & HONEST PRICING | 302.5 113 16 400 24 normal P0 Gnormal R0 | 198.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S1 body | CLEAR & HONEST PRICING | CLEAR & HONEST PRICING | 45.5 264 14 400 22.75 normal R0 | 45.5 303 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S1 button | CLEAR & HONEST PRICING |  | 28 338.5 12 600 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S2 | Free | Available now | 536.5 479.5 16 400 24 normal P24 Gnormal R8 | 552.2 538.5 14 400 20 normal P24 G0 R8 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S2 body | Free | Available now | 16 532.5 12 500 16 normal R0 | 39 615.5 12 500 19.5 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S2 button | Free | Available now | 36 955 12 500 16 normal R8 | 44 1021.7 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 | Most Popular | Pro | 536.5 479.5 16 400 24 normal P24 Gnormal R8 | 552.2 538.5 14 400 20 normal P24 G0 R8 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S3 body | Most Popular | Pro | 16 532.5 12 500 16 normal R0 | 39 615.5 12 500 19.5 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S3 button | Most Popular |  | 36 955 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S4 | Team | Team | 536.5 479.5 16 400 24 normal P24 Gnormal R8 | 552.2 538.5 14 400 20 normal P24 G0 R8 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S4 body | Team | Team | 16 532.5 12 500 16 normal R0 | 39 615.5 12 500 19.5 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 1440 | S4 button | Team |  | 36 955 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S5 | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 729.5 1251.6 16 400 24 normal P0 Gnormal R0 | 699.5 1308.5 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 1440 | S5 body | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 16 1279.6 12 400 16 normal R0 | 16 1344.5 12 400 16 normal R0 | Pass |  |
| both 1440 | S5 card | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 669.5 1311.6 16 400 24 normal R8 | 631.5 1376.5 16 400 24 normal R8 | Pass |  |
| both 1440 | S6 | Pricing & Quota FAQs | Pricing & Quota FAQs | 559.5 2045.1 16 400 24 normal P16 0 0 Gnormal R0 | 570.5 2071.9 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 1440 | S6 body | Pricing & Quota FAQs | Pricing & Quota FAQs | 16 2101.1 12 400 16 normal R0 | 16 2111.9 12 400 16 normal R0 | Pass |  |
| both 1440 | S6 card | Pricing & Quota FAQs | Pricing & Quota FAQs | 133.5 2141.1 16 400 24 normal R8 | 94.5 2151.9 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 button | Pricing & Quota FAQs | Pricing & Quota FAQs | 52 2142.1 14 500 20 normal R0 | 52 2152.9 14 500 20 -0.4 R0 | Pass |  |
| both 1440 | @TABLE1 | @TABLE FEATURE OR CAPABIL | @TABLE FEATURE OR CAPABIL | 665.5 1313.6 12 400 16 normal R0 | 629.5 1377.5 12 400 17.1429 normal R0 | Pass |  |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2652.6 12 400 16 normal R0 | 484.7 2690.4 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2737.6 12 400 19.5 normal R0 | 58.5 2775.4 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | extra H1 |  | Can I upgrade today? | — | 52 2152.9 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H2 |  | When do links expire? | — | 52 2259.4 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H3 |  | Can I keep an anonymous l | — | 52 2325.4 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H4 |  | Which limits apply to API | — | 52 2391.4 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H5 |  | What data is kept about m | — | 52 2457.4 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H6 |  | Can I download a QR code? | — | 52 2523.4 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H7 |  | What happens when I delet | — | 52 2589.4 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | @tablist1 |  | @tablist Personal & Busin | — | 58 372.5 16 400 24 normal R12 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 1440 | @tablist1 button |  | Personal & Business | — | 44 379.5 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | H1 | Plans for individuals, bu | Plans for individuals, bu | 72 152 30 800 36 -0.75 R0 | 72 191 30 800 36 -1.35 R0 | Fixed |  |
| both 390 | H2 | Free | Free | 24 519.3 16 700 24 normal R0 | 24 562.3 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H3 | Pro | Pro | 24 1030.8 16 700 24 normal R0 | 24 1138.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H4 | Team | Team | 24 1591.3 16 700 24 normal R0 | 24 1588.7 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H5 | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 28 2400 20 700 28 -0.5 R0 | 28 2225.5 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H6 | Pricing & Quota FAQs | Pricing & Quota FAQs | 32 3369.5 24 700 32 -0.6 R0 | 32 2989 24 700 32 -0.6 R0 | Pass |  |
| both 390 | S1 | CLEAR & HONEST PRICING | CLEAR & HONEST PRICING | 317.3 113 16 400 24 normal P0 Gnormal R0 | 197.3 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S1 body | CLEAR & HONEST PRICING | CLEAR & HONEST PRICING | 68.3 240 14 400 22.75 normal R0 | 68.3 279 14 400 22.75 normal R0 | Pass |  |
| both 390 | S1 card | CLEAR & HONEST PRICING |  | 54 332.3 16 400 24 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | CLEAR & HONEST PRICING |  | 44 337.3 12 600 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S2 | Free | Available now | 487.5 494.3 16 400 24 normal P24 Gnormal R8 | 552.2 537.3 14 400 20 normal P24 G0 R8 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S2 body | Free | Available now | 16 547.3 12 500 16 normal R0 | 39 614.3 12 500 19.5 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S2 button | Free | Available now | 36 920.8 12 500 16 normal R8 | 44 1020.5 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 | Most Popular | Pro | 536.5 1005.8 16 400 24 normal P24 Gnormal R8 | 426.2 1113.5 14 400 20 normal P24 G0 R8 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S3 body | Most Popular | Pro | 16 1058.8 12 500 16 normal R0 | 39 1190.5 12 500 19.5 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S3 button | Most Popular |  | 36 1481.3 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S4 | Team | Team | 528.5 1566.3 16 400 24 normal P24 Gnormal R8 | 426.2 1563.7 14 400 20 normal P24 G0 R8 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S4 body | Team | Team | 16 1619.3 12 500 16 normal R0 | 39 1640.7 12 500 19.5 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S4 button | Team |  | 36 2033.8 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S5 | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 889.5 2400 16 400 24 normal P0 Gnormal R0 | 699.5 2225.5 16 400 24 normal P0 Gnormal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S5 body | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 32 2428 12 400 16 normal R0 | 16 2261.5 12 400 16 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S5 card | Side-by-Side Feature Comp | Side-by-Side Feature Comp | 813.5 2476 16 400 24 normal R8 | 631.5 2293.5 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 | Pricing & Quota FAQs | Pricing & Quota FAQs | 677.5 3353.5 16 400 24 normal P16 0 0 Gnormal R0 | 562 2989 16 400 24 normal P0 Gnormal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S6 body | Pricing & Quota FAQs | Pricing & Quota FAQs | 32 3409.5 12 400 16 normal R0 | 16 3029 12 400 16 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | S6 card | Pricing & Quota FAQs | Pricing & Quota FAQs | 207.5 3465.5 16 400 24 normal R8 | 110 3069 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 button | Pricing & Quota FAQs | Pricing & Quota FAQs | 48 3466.5 12 500 16 normal R0 | 48 3070 12 500 16 -0.4 R0 | Pass |  |
| both 390 | @TABLE1 | @TABLE FEATURE OR CAPABIL | @TABLE FEATURE OR CAPABIL | 809.5 2478 12 400 16 normal R0 | 629.5 2294.5 12 400 17.1429 normal R0 | Outside | 1,2,4 · Disabled billing, real quota copy, separate audience controls and no checkout. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 4079 12 400 16 normal R0 | 1004.9 3599 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 4164 12 400 19.5 normal R0 | 39 3684 12 400 19.5 normal R0 | Pass |  |
| both 390 | extra H1 |  | Can I upgrade today? | — | 48 3070 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H2 |  | When do links expire? | — | 48 3192 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H3 |  | Can I keep an anonymous l | — | 48 3254 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H4 |  | Which limits apply to API | — | 48 3316 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H5 |  | What data is kept about m | — | 48 3378 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H6 |  | Can I download a QR code? | — | 48 3440 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H7 |  | What happens when I delet | — | 48 3502 16 400 24 -0.4 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | @tablist1 |  | @tablist Personal & Busin | — | 58 371.3 16 400 24 normal R12 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | @tablist1 button |  | Personal & Business | — | 44 378.3 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |

</details>

<details><summary>/docs · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Quickstart Guide | Quickstart | 36 137 30 700 36 -0.75 R0 | 36 183 30 700 36 -0.75 R0 | Pass |  |
| both 1440 | H2 | Authentication & Headers | Authentication | 28 813.7 20 700 28 -0.5 R0 | 28 695.7 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H3 | API Reference Sample | API reference | 28 1151.8 20 700 28 -0.5 R0 | 28 1001.2 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H4 | Model Context Protocol (M | MCP guide | 28 1563.8 20 700 28 -0.5 R0 | 28 1451.7 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H5 | Rate Limits & Quotas | Rate limits and quotas | 28 2094.4 20 700 28 -0.5 R0 | 28 2037 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H6 | HTTP Status & Error Codes | Error codes | 28 2403.9 20 700 28 -0.5 R0 | 28 2310.5 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | S1 | GETTING STARTED | 1 / 6 | 635.7 105 16 400 24 normal P0 Gnormal R0 | 439.7 142 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S1 body | GETTING STARTED | 1 / 6 | 20 177 14 400 20 normal R0 | 45.5 235 14 400 22.75 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S1 card | GETTING STARTED | 1 / 6 | 197.7 305.4 12 400 16 normal R8 | 157.2 296.5 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | GETTING STARTED | 1 / 6 | 22.7 314.4 11 400 14.6667 normal R4 | 44 297.5 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S2 | Authentication & Headers | 2 / 6 | 290.2 788.7 16 400 24 normal P24 0 0 Gnormal R0 | 257.5 629.7 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S2 body | Authentication & Headers | 2 / 6 | 16 845.7 12 400 16 normal R0 | 19.5 739.7 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S2 card | Authentication & Headers |  | 85.7 993.2 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S2 button | Authentication & Headers |  | 22.7 1002.2 11 400 14.6667 normal R4 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 | API Reference Sample | 3 / 6 | 344 1126.8 16 400 24 normal P24 0 0 Gnormal R0 | 402.5 935.2 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S3 body | API Reference Sample | 3 / 6 | 16 1183.8 12 400 16 normal R0 | 19.5 1045.2 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S3 card | API Reference Sample | 3 / 6 | 77 1215.8 16 400 24 normal R8 | 197 1080.7 12 400 16 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S4 | ANTHROPIC MCP SPEC | 4 / 6 | 502.5 1518.8 16 400 24 normal P24 0 0 Gnormal R0 | 537.3 1385.7 16 400 24 normal P24 0 0 Gnormal R0 | Fixed |  |
| both 1440 | S4 body | ANTHROPIC MCP SPEC | 4 / 6 | 16 1595.8 12 400 16 normal R0 | 19.5 1495.7 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S4 card | ANTHROPIC MCP SPEC | 4 / 6 | 245.7 1663.7 12 400 16 normal R8 | 295.8 1531.2 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S4 button | ANTHROPIC MCP SPEC | 4 / 6 | 22.7 1672.7 11 400 14.6667 normal R4 | 44 1532.2 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S5 | Rate Limits & Quotas | 5 / 6 | 261.5 2069.4 16 400 24 normal P24 0 0 Gnormal R0 | 225.5 1971 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S5 body | Rate Limits & Quotas | 5 / 6 | 16 2126.4 12 400 16 normal R0 | 19.5 2081 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S5 card | Rate Limits & Quotas |  | 172.5 2158.4 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 | HTTP Status & Error Codes | 6 / 6 | 486.5 2378.9 16 400 24 normal P24 0 0 Gnormal R0 | 451.5 2244.5 16 400 24 normal P24 0 0 Gnormal R0 | Pass |  |
| both 1440 | S6 body | HTTP Status & Error Codes | 6 / 6 | 16 2435.9 12 400 16 normal R0 | 19.5 2354.5 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | S6 card | HTTP Status & Error Codes | 6 / 6 | 397.5 2467.9 16 400 24 normal R8 | 246 2390 12 400 16 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @NAV1 | @NAV Quickstart Guide | @NAV ON THIS PAGE | 212 133.5 16 400 24 normal R0 | 304 142 14 400 20 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button | Quickstart Guide | ON THIS PAGE | 32 133.5 12 600 16 normal R8 | 44 162 14 400 20 normal R6 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @TABLE1 | @TABLE WORKSPACE PLAN	BUR |  | 170.5 2159.4 12 400 16 normal R0 | — | Single | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | @TABLE2 | @TABLE STATUS CODE	DIAGNO |  | 395.5 2468.9 12 400 16 normal R0 | — | Single | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2905.4 12 400 16 normal R0 | 484.7 2736 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2990.4 12 400 19.5 normal R0 | 58.5 2821 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | extra H1 |  | BASH · Create a short lin | — | 14 312.5 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra H2 |  | JSON · MCP tool call | — | 14 1547.2 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 |  | BASH · Create a short lin | — | 157.2 296.5 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 button |  | BASH · Create a short lin | — | 44 297.5 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | extra S3 |  | JSON · MCP tool call | — | 295.8 1531.2 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S3 button |  | JSON · MCP tool call | — | 44 1532.2 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | H1 | Quickstart Guide | Quickstart | 32 474.5 24 700 32 -0.6 R0 | 32 519 24 700 32 -0.6 R0 | Pass |  |
| both 390 | H2 | Authentication & Headers | Authentication | 28 1198.2 20 700 28 -0.5 R0 | 28 1080.7 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H3 | API Reference Sample | API reference | 28 1619.8 20 700 28 -0.5 R0 | 28 1445.2 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H4 | Model Context Protocol (M | MCP guide | 28 2095.8 20 700 28 -0.5 R0 | 28 2030.7 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H5 | Rate Limits & Quotas | Rate limits and quotas | 28 2709.9 20 700 28 -0.5 R0 | 28 2675 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H6 | HTTP Status & Error Codes | Error codes | 28 3035.4 20 700 28 -0.5 R0 | 28 3027.5 20 700 28 -0.5 R0 | Pass |  |
| both 390 | S1 | GETTING STARTED | 1 / 6 | 682.7 442.5 16 400 24 normal P0 Gnormal R0 | 488.7 478 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S1 body | GETTING STARTED | 1 / 6 | 32 510.5 12 400 16 normal R0 | 58.5 567 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S1 card | GETTING STARTED | 1 / 6 | 197.7 689.9 12 400 16 normal R8 | 157.2 641.5 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | GETTING STARTED | 1 / 6 | 22.7 698.9 11 400 14.6667 normal R4 | 44 642.5 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S2 | Authentication & Headers | 2 / 6 | 373.7 1173.2 16 400 24 normal P24 0 0 Gnormal R0 | 316.5 1014.7 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S2 body | Authentication & Headers | 2 / 6 | 32 1230.2 12 400 16 normal R0 | 58.5 1124.7 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S2 card | Authentication & Headers |  | 85.7 1461.2 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S2 button | Authentication & Headers |  | 22.7 1470.2 11 400 14.6667 normal R4 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 | API Reference Sample | 3 / 6 | 408 1594.8 16 400 24 normal P24 0 0 Gnormal R0 | 537.5 1379.2 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S3 body | API Reference Sample | 3 / 6 | 32 1651.8 12 400 16 normal R0 | 58.5 1489.2 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S3 card | API Reference Sample | 3 / 6 | 93 1699.8 16 400 24 normal R8 | 293 1563.7 12 400 16 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 | ANTHROPIC MCP SPEC | 4 / 6 | 586 2050.8 16 400 24 normal P24 0 0 Gnormal R0 | 596.3 1964.7 16 400 24 normal P24 0 0 Gnormal R0 | Fixed |  |
| both 390 | S4 body | ANTHROPIC MCP SPEC | 4 / 6 | 32 2127.8 12 400 16 normal R0 | 58.5 2074.7 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S4 card | ANTHROPIC MCP SPEC | 4 / 6 | 245.7 2231.2 12 400 16 normal R8 | 295.8 2149.2 12 400 normal normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 button | ANTHROPIC MCP SPEC | 4 / 6 | 22.7 2240.2 11 400 14.6667 normal R4 | 44 2150.2 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S5 | Rate Limits & Quotas | 5 / 6 | 277.5 2684.9 16 400 24 normal P24 0 0 Gnormal R0 | 304.5 2609 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S5 body | Rate Limits & Quotas | 5 / 6 | 32 2741.9 12 400 16 normal R0 | 58.5 2719 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S5 card | Rate Limits & Quotas |  | 172.5 2789.9 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 | HTTP Status & Error Codes | 6 / 6 | 678.5 3010.4 16 400 24 normal P24 0 0 Gnormal R0 | 591 2961.5 16 400 24 normal P24 0 0 Gnormal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S6 body | HTTP Status & Error Codes | 6 / 6 | 32 3067.4 12 400 16 normal R0 | 39 3071.5 12 400 19.5 normal R0 | Outside | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | S6 card | HTTP Status & Error Codes | 6 / 6 | 573.5 3115.4 16 400 24 normal R8 | 366 3126.5 12 400 16 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @NAV1 | @NAV Quickstart Guide | @NAV ON THIS PAGE | 212 133.5 16 400 24 normal R0 | 304 142 14 400 20 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button | Quickstart Guide | ON THIS PAGE | 32 133.5 12 600 16 normal R8 | 44 162 14 400 20 normal R6 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @TABLE1 | @TABLE WORKSPACE PLAN	BUR |  | 170.5 2790.9 12 400 16 normal R0 | — | Single | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | @TABLE2 | @TABLE STATUS CODE	DIAGNO |  | 571.5 3116.4 12 400 16 normal R0 | — | Single | 2,4 · Real requests, scoped keys and error handling replace speculative SDK examples. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3728.9 12 400 16 normal R0 | 1004.9 3592.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3813.9 12 400 19.5 normal R0 | 39 3677.5 12 400 19.5 normal R0 | Pass |  |
| both 390 | extra H1 |  | BASH · Create a short lin | — | 14 657.5 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra H2 |  | JSON · MCP tool call | — | 14 2165.2 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 |  | BASH · Create a short lin | — | 157.2 641.5 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 button |  | BASH · Create a short lin | — | 44 642.5 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | extra S3 |  | JSON · MCP tool call | — | 295.8 2149.2 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S3 button |  | JSON · MCP tool call | — | 44 2150.2 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |

</details>

<details><summary>/developers · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Programmable link routing | Build link workflows with | 96 152 48 800 48 -1.2 R0 | 96 191 48 800 48 -1.2 R0 | Fixed |  |
| both 1440 | H2 | Anycast Edge Routing | Key scopes | 20 881.7 14 700 20 normal R0 | 20 897.2 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H3 | Model Context Protocol (M | Bulk creation | 20 881.7 14 700 20 normal R0 | 20 897.2 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H4 | HMAC Signed Webhooks | Attribution | 20 881.7 14 700 20 normal R0 | 20 897.2 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H5 | Automated Safe Browsing | Separate credentials | 20 881.7 14 700 20 normal R0 | 20 897.2 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H6 | Turn your AI assistant in | Connect your AI assistant | 28 1133.7 20 700 28 -0.5 R0 | 28 1113.2 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H7 | Ready to build with Relay | Build your first integrat | 28 1412.4 20 700 28 normal R0 | 28 1504.2 20 700 28 -0.5 R0 | Fixed |  |
| both 1440 | S1 | ENGINEERED FOR WORKERS &  | Developer tools | 263 113 16 400 24 normal P0 Gnormal R0 | 273 150 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 1440 | S1 body | ENGINEERED FOR WORKERS &  | Developer tools | 52 264 16 400 26 normal R0 | 52 303 16 400 26 normal R0 | Pass |  |
| both 1440 | S1 button | ENGINEERED FOR WORKERS &  | Developer tools | 36 340 12 500 16 normal R8 | 44 379 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S2 | Anycast Edge Routing | Key scopes | 208 808.7 16 400 24 normal P0 Gnormal R8 | 192 832.2 16 400 24 normal P20 Gnormal R8 | Fixed |  |
| both 1440 | S2 body | Anycast Edge Routing | Key scopes | 78 913.7 12 400 19.5 normal R0 | 58.5 925.2 12 400 19.5 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 1440 | S3 | Model Context Protocol (M | Bulk creation | 208 808.7 16 400 24 normal P0 Gnormal R8 | 192 832.2 16 400 24 normal P20 Gnormal R8 | Fixed |  |
| both 1440 | S3 body | Model Context Protocol (M | Bulk creation | 78 913.7 12 400 19.5 normal R0 | 78 925.2 12 400 19.5 normal R0 | Pass |  |
| both 1440 | S4 | HMAC Signed Webhooks | Attribution | 208 808.7 16 400 24 normal P0 Gnormal R8 | 192 832.2 16 400 24 normal P20 Gnormal R8 | Fixed |  |
| both 1440 | S4 body | HMAC Signed Webhooks | Attribution | 78 913.7 12 400 19.5 normal R0 | 78 925.2 12 400 19.5 normal R0 | Pass |  |
| both 1440 | S5 | Automated Safe Browsing | Separate credentials | 208 808.7 16 400 24 normal P0 Gnormal R8 | 192 832.2 16 400 24 normal P20 Gnormal R8 | Fixed |  |
| both 1440 | S5 body | Automated Safe Browsing | Separate credentials | 78 913.7 12 400 19.5 normal R0 | 58.5 925.2 12 400 19.5 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 1440 | S6 | STANDARDIZED PROTOCOL | Connect your AI assistant | 267.8 1080.7 16 400 24 normal P32 Gnormal R16 | 352 1088.2 16 400 24 normal P24 Gnormal R8 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 1440 | S6 body | STANDARDIZED PROTOCOL | Connect your AI assistant | 40 1165.7 14 400 20 normal R0 | 20 1165.2 14 400 20 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 1440 | S6 card | STANDARDIZED PROTOCOL | Connect your AI assistant | 85.8 1229.7 12 400 16 normal R12 | 58 1209.2 12 400 16 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 button | STANDARDIZED PROTOCOL |  | 32 1143.7 12 500 16 normal R6 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S7 | Ready to build with Relay | Build your first integrat | 112 1412.4 16 400 24 normal P0 Gnormal R0 | 88 1504.2 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 1440 | S7 body | Ready to build with Relay |  | 16 1456.4 12 400 16 normal R0 | — | Single | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 1440 | S7 button | Ready to build with Relay | Build your first integrat | 36 1488.4 12 500 16 normal R8 | 44 1548.2 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 1572.4 12 400 16 normal R0 | 484.7 1640.2 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1657.4 12 400 19.5 normal R0 | 58.5 1725.2 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | extra H1 |  | BASH · Create a link | — | 14 610 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 |  | BASH · Create a link | — | 157.2 594 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 1440 | extra S1 button |  | BASH · Create a link | — | 44 595 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @tablist1 |  | @tablist cURL | — | 58 504 16 400 24 normal R12 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 1440 | @tablist1 button |  | cURL | — | 44 511 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | H1 | Programmable link routing | Build link workflows with | 108 152 30 800 36 -0.75 R0 | 72 191 30 800 36 -0.75 R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | H2 | Anycast Edge Routing | Key scopes | 20 988.7 14 700 20 normal R0 | 20 945.4 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H3 | Model Context Protocol (M | Bulk creation | 20 1201.2 14 700 20 normal R0 | 20 1122.4 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H4 | HMAC Signed Webhooks | Attribution | 20 1413.7 14 700 20 normal R0 | 20 1318.9 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H5 | Automated Safe Browsing | Separate credentials | 20 1645.7 14 700 20 normal R0 | 20 1515.4 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H6 | Turn your AI assistant in | Connect your AI assistant | 56 1894.2 20 700 28 -0.5 R0 | 56 1692.4 20 700 28 -0.5 R0 | Fixed |  |
| both 390 | H7 | Ready to build with Relay | Build your first integrat | 28 2512.2 20 700 28 normal R0 | 28 2599.4 20 700 28 -0.5 R0 | Fixed |  |
| both 390 | S1 | ENGINEERED FOR WORKERS &  | Developer tools | 362 113 16 400 24 normal P0 Gnormal R0 | 321.3 150 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S1 body | ENGINEERED FOR WORKERS &  | Developer tools | 91 276 14 400 22.75 normal R0 | 68.3 279 14 400 22.75 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S1 button | ENGINEERED FOR WORKERS &  | Developer tools | 36 391 12 500 16 normal R8 | 44 371.3 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S2 | Anycast Edge Routing | Key scopes | 188.5 915.7 16 400 24 normal P0 Gnormal R8 | 153 880.4 16 400 24 normal P20 Gnormal R8 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S2 body | Anycast Edge Routing | Key scopes | 58.5 1020.7 12 400 19.5 normal R0 | 39 973.4 12 400 19.5 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S3 | Model Context Protocol (M | Bulk creation | 188.5 1128.2 16 400 24 normal P0 Gnormal R8 | 172.5 1057.4 16 400 24 normal P20 Gnormal R8 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S3 body | Model Context Protocol (M | Bulk creation | 58.5 1233.2 12 400 19.5 normal R0 | 58.5 1150.4 12 400 19.5 normal R0 | Pass |  |
| both 390 | S4 | HMAC Signed Webhooks | Attribution | 208 1340.7 16 400 24 normal P0 Gnormal R8 | 172.5 1253.9 16 400 24 normal P20 Gnormal R8 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S4 body | HMAC Signed Webhooks | Attribution | 78 1445.7 12 400 19.5 normal R0 | 58.5 1346.9 12 400 19.5 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S5 | Automated Safe Browsing | Separate credentials | 188.5 1572.7 16 400 24 normal P0 Gnormal R8 | 153 1450.4 16 400 24 normal P20 Gnormal R8 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S5 body | Automated Safe Browsing | Separate credentials | 58.5 1677.7 12 400 19.5 normal R0 | 39 1543.4 12 400 19.5 normal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S6 | STANDARDIZED PROTOCOL | Connect your AI assistant | 623 1825.2 16 400 24 normal P32 Gnormal R16 | 868 1667.4 16 400 24 normal P24 Gnormal R8 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S6 body | STANDARDIZED PROTOCOL | Connect your AI assistant | 64 1954.2 12 400 16 normal R0 | 64 1772.4 12 400 16 normal R0 | Pass |  |
| both 390 | S6 card | STANDARDIZED PROTOCOL | Connect your AI assistant | 103.6 2090.2 12 400 16 normal R12 | 58 1860.4 12 400 16 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 button | STANDARDIZED PROTOCOL |  | 32 2034.2 12 500 16 normal R6 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S7 | Ready to build with Relay | Build your first integrat | 128 2512.2 16 400 24 normal P0 Gnormal R0 | 88 2599.4 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S7 body | Ready to build with Relay |  | 32 2556.2 12 400 16 normal R0 | — | Single | 2,4 · Native requests and nine manifest tools replace fictional SDKs and webhooks. |
| both 390 | S7 button | Ready to build with Relay | Build your first integrat | 36 2604.2 12 500 16 normal R8 | 44 2643.4 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 2688.2 12 400 16 normal R0 | 1004.9 2735.4 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 2773.2 12 400 19.5 normal R0 | 39 2820.4 12 400 19.5 normal R0 | Pass |  |
| both 390 | extra H1 |  | BASH · Create a link | — | 14 658.3 12 400 normal -0.3 R0 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 |  | BASH · Create a link | — | 157.2 642.3 12 400 normal normal R8 | Single | 3,4 · Code panel or disclosure semantics add a separate heading or section. |
| both 390 | extra S1 button |  | BASH · Create a link | — | 44 643.3 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @tablist1 |  | @tablist cURL | — | 58 552.3 16 400 24 normal R12 | Single | 3,4 · Radix tablist instead of plain buttons. |
| both 390 | @tablist1 button |  | cURL | — | 44 559.3 12 600 16 normal R8 | Single | 3,4 · Radix tablist instead of plain buttons. |

</details>

<details><summary>/about · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Built by a developer who  | About Relaymark | 80 148 36 800 40 -0.9 R0 | 40 187 36 800 40 -0.9 R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 1440 | H2 | The Story Behind Relaymar | Why we built Relaymark | 28 333.5 18 700 28 normal R0 | 28 309.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | Operating Principles | Our principles | 28 685 18 700 28 normal R0 | 28 631.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H4 | Sub-12ms Global P95 | Keep links useful | 20 770 14 600 20 normal R0 | 20 724.8 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H5 | Clean HTTP Headers | Make access explicit | 20 770 14 600 20 normal R0 | 20 724.8 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H6 | Native MCP Protocols | Explain warnings | 20 911 14 600 20 normal R0 | 20 873.8 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H7 | No Surprise Invoices | Show limits | 20 911 14 600 20 normal R0 | 20 873.8 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H8 | WHO BUILDS IT | WHO BUILDS RELAYMARK | 20 1087.5 14 700 20 0.7 R0 | 20 1030.8 14 700 20 0.7 R0 | Pass |  |
| both 1440 | H9 | Author | Relaymark maintainers | 24 1123.5 16 700 24 normal R0 | 24 1091.8 16 700 24 -0.4 R0 | Fixed |  |
| both 1440 | S1 | ORIGIN & VALUES | Our story | 172.5 113 16 400 24 normal P0 Gnormal R0 | 111.8 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 1440 | S1 body | ORIGIN & VALUES | Our story | 45.5 240 14 400 22.75 normal R0 | 22.8 239 14 400 22.75 normal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 1440 | S2 | The Story Behind Relaymar | Why we built Relaymark | 303.5 333.5 14 400 22.75 normal P0 Gnormal R0 | 274 309.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 1440 | S2 body | The Story Behind Relaymar | Why we built Relaymark | 91 377.5 14 400 22.75 normal R0 | 45.5 353.8 14 400 22.75 normal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 1440 | S3 | Operating Principles | Our principles | 329.5 685 16 400 24 normal P0 Gnormal R0 | 326 631.8 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 1440 | S3 body | Operating Principles | Our principles | 39 798 12 400 19.5 normal R0 | 39 752.8 12 400 19.5 normal R0 | Pass |  |
| both 1440 | S3 card | Operating Principles | Our principles | 125 729 16 400 24 normal R8 | 133 675.8 16 400 24 normal R8 | Pass |  |
| both 1440 | S4 | WHO BUILDS IT | WHO BUILDS RELAYMARK | 237.5 1062.5 16 400 24 normal P24 Gnormal R12 | 176 1005.8 16 400 24 normal P24 Gnormal R12 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 1440 | S4 body | WHO BUILDS IT | WHO BUILDS RELAYMARK | 16 1151.5 12 400 16 normal R0 | 16 1115.8 12 400 16 normal R0 | Pass |  |
| both 1440 | S4 card | WHO BUILDS IT | WHO BUILDS RELAYMARK | 64 1125.5 16 400 24 normal R3.35544e+07 | 90 1066.8 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 1444 12 400 16 normal R0 | 484.7 1321.8 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1529 12 400 19.5 normal R0 | 58.5 1406.8 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Built by a developer who  | About Relaymark | 72 148 30 800 36 -0.75 R0 | 36 187 30 800 36 -0.75 R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 390 | H2 | The Story Behind Relaymar | Why we built Relaymark | 28 348.3 18 700 28 normal R0 | 28 328.5 18 700 28 -0.45 R0 | Pass |  |
| both 390 | H3 | Operating Principles | Our principles | 28 764.8 18 700 28 normal R0 | 28 702.5 18 700 28 -0.45 R0 | Pass |  |
| both 390 | H4 | Sub-12ms Global P95 | Keep links useful | 20 849.8 14 600 20 normal R0 | 20 795.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H5 | Clean HTTP Headers | Make access explicit | 20 990.8 14 600 20 normal R0 | 20 944.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H6 | Native MCP Protocols | Explain warnings | 20 1131.8 14 600 20 normal R0 | 20 1093.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H7 | No Surprise Invoices | Show limits | 20 1272.8 14 600 20 normal R0 | 20 1242.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H8 | WHO BUILDS IT | WHO BUILDS RELAYMARK | 20 1449.3 14 700 20 0.7 R0 | 20 1399.5 14 700 20 0.7 R0 | Pass |  |
| both 390 | H9 | Author | Relaymark maintainers | 24 1565.3 16 700 24 normal R0 | 24 1460.5 16 700 24 -0.4 R0 | Fixed |  |
| both 390 | S1 | ORIGIN & VALUES | Our story | 187.3 113 16 400 24 normal P0 Gnormal R0 | 130.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 390 | S1 body | ORIGIN & VALUES | Our story | 68.3 232 14 400 22.75 normal R0 | 45.5 235 14 400 22.75 normal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 390 | S2 | The Story Behind Relaymar | Why we built Relaymark | 368.5 348.3 12 400 19.5 normal P0 Gnormal R0 | 326 328.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 390 | S2 body | The Story Behind Relaymar | Why we built Relaymark | 136.5 392.3 12 400 19.5 normal R0 | 58.5 372.5 12 400 19.5 normal R0 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 390 | S3 | Operating Principles | Our principles | 611.5 764.8 16 400 24 normal P0 Gnormal R0 | 624 702.5 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 390 | S3 body | Operating Principles | Our principles | 39 877.8 12 400 19.5 normal R0 | 39 823.5 12 400 19.5 normal R0 | Pass |  |
| both 390 | S3 card | Operating Principles | Our principles | 125 808.8 16 400 24 normal R8 | 133 746.5 16 400 24 normal R8 | Pass |  |
| both 390 | S4 | WHO BUILDS IT | WHO BUILDS RELAYMARK | 372.5 1424.3 16 400 24 normal P24 Gnormal R12 | 192 1374.5 16 400 24 normal P24 Gnormal R12 | Outside | 1,4 · Maintainer mark and workflow story replace personal biography and network claims. |
| both 390 | S4 body | WHO BUILDS IT | WHO BUILDS RELAYMARK | 32 1593.3 12 400 16 normal R0 | 32 1484.5 12 400 16 normal R0 | Pass |  |
| both 390 | S4 card | WHO BUILDS IT | WHO BUILDS RELAYMARK | 64 1485.3 16 400 24 normal R3.35544e+07 | 106 1435.5 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1940.8 12 400 16 normal R0 | 1004.9 1706.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 2025.8 12 400 19.5 normal R0 | 39 1791.5 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/use-cases · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Built for every link your | A smaller link, a clearer | 96 152 48 800 48 -1.2 R0 | 48 191 48 800 48 -1.2 R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 1440 | H2 | Social Media & Influencer | Social media campaigns | 28 413 20 700 28 -0.5 R0 | 28 378 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H3 | Email Marketing & Newslet | Email newsletters | 28 762.5 20 700 28 -0.5 R0 | 28 705.3 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H4 | Print Media & Packaging | Print and packaging | 28 1112 20 700 28 -0.5 R0 | 28 1032.6 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H5 | Live Events & Conferences | Live events | 28 1461.5 20 700 28 -0.5 R0 | 28 1359.8 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | H6 | Have a unique campaign in | Ready to share your first | 28 1843 20 700 28 normal R0 | 28 1719.1 20 700 28 -0.5 R0 | Pass |  |
| both 1440 | S1 | REAL-WORLD USE CASES | Use cases | 203 113 16 400 24 normal P0 Gnormal R0 | 131 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 1440 | S1 body | REAL-WORLD USE CASES | Use cases | 52 264 16 400 26 normal R0 | 26 255 16 400 26 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 1440 | S2 | Social Media & Influencer | Social media campaigns | 309.5 380 16 400 24 normal P0 Gnormal R8 | 287.3 345 16 400 24 normal P32 G32 R8 | Fixed |  |
| both 1440 | S2 body | Social Media & Influencer | Social media campaigns | 16 441 12 400 16 normal R0 | 16 406 12 400 16 normal R0 | Fixed |  |
| both 1440 | S2 card | Social Media & Influencer | Social media campaigns | 221.9 413 16 400 24 normal R12 | 221.3 378 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S2 button | Social Media & Influencer | Social media campaigns | 32 581.9 12 500 16 normal R6 | 44 532.8 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 | Email Marketing & Newslet | Email newsletters | 309.5 729.5 16 400 24 normal P0 Gnormal R8 | 287.3 672.3 16 400 24 normal P32 G32 R8 | Fixed |  |
| both 1440 | S3 body | Email Marketing & Newslet | Email newsletters | 16 790.5 12 400 16 normal R0 | 16 733.3 12 400 16 normal R0 | Fixed |  |
| both 1440 | S3 card | Email Marketing & Newslet | Email newsletters | 221.9 762.5 16 400 24 normal R12 | 221.3 705.3 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S3 button | Email Marketing & Newslet | Email newsletters | 32 931.4 12 500 16 normal R6 | 44 860 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S4 | Print Media & Packaging | Print and packaging | 309.5 1079 16 400 24 normal P0 Gnormal R8 | 287.3 999.6 16 400 24 normal P32 G32 R8 | Fixed |  |
| both 1440 | S4 body | Print Media & Packaging | Print and packaging | 16 1140 12 400 16 normal R0 | 16 1060.6 12 400 16 normal R0 | Fixed |  |
| both 1440 | S4 card | Print Media & Packaging | Print and packaging | 221.9 1112 16 400 24 normal R12 | 221.3 1032.6 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S4 button | Print Media & Packaging | Print and packaging | 32 1280.9 12 500 16 normal R6 | 44 1187.3 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S5 | Live Events & Conferences | Live events | 309.5 1428.5 16 400 24 normal P0 Gnormal R8 | 287.3 1326.8 16 400 24 normal P32 G32 R8 | Fixed |  |
| both 1440 | S5 body | Live Events & Conferences | Live events | 16 1489.5 12 400 16 normal R0 | 16 1387.8 12 400 16 normal R0 | Fixed |  |
| both 1440 | S5 card | Live Events & Conferences | Live events | 221.9 1461.5 16 400 24 normal R12 | 221.3 1359.8 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S5 button | Live Events & Conferences | Live events | 32 1630.4 12 500 16 normal R6 | 44 1514.6 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S6 | Have a unique campaign in | Ready to share your first | 231.5 1802 16 400 24 normal P40 Gnormal R16 | 231.5 1678.1 16 400 24 normal P40 Gnormal R16 | Fixed |  |
| both 1440 | S6 body | Have a unique campaign in | Ready to share your first | 45.5 1887 14 400 22.75 normal R0 | 45.5 1763.1 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S6 button | Have a unique campaign in | Ready to share your first | 36 1956.5 12 500 16 normal R8 | 44 1824.6 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2081.5 12 400 16 normal R0 | 484.7 1957.6 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2166.5 12 400 19.5 normal R0 | 58.5 2042.6 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Built for every link your | A smaller link, a clearer | 72 152 30 800 36 -0.75 R0 | 72 191 30 800 36 -0.75 R0 | Pass |  |
| both 390 | H2 | Social Media & Influencer | Social media campaigns | 56 441.3 20 700 28 -0.5 R0 | 28 413.5 20 700 28 -0.5 R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | H3 | Email Marketing & Newslet | Email newsletters | 28 1206.3 20 700 28 -0.5 R0 | 28 1003.8 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H4 | Print Media & Packaging | Print and packaging | 28 1991.3 20 700 28 -0.5 R0 | 28 1562.1 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H5 | Live Events & Conferences | Live events | 28 2776.2 20 700 28 -0.5 R0 | 28 2100.8 20 700 28 -0.5 R0 | Pass |  |
| both 390 | H6 | Have a unique campaign in | Ready to share your first | 56 3534.5 20 700 28 normal R0 | 28 2671.6 20 700 28 -0.5 R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S1 | REAL-WORLD USE CASES | Use cases | 195.3 113 16 400 24 normal P0 Gnormal R0 | 174.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S1 body | REAL-WORLD USE CASES | Use cases | 68.3 240 14 400 22.75 normal R0 | 45.5 279 14 400 22.75 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S2 | Social Media & Influencer | Social media campaigns | 725.1 372.3 16 400 24 normal P0 Gnormal R8 | 550.3 388.5 16 400 24 normal P24 G32 R8 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S2 body | Social Media & Influencer | Social media campaigns | 16 497.3 12 400 16 normal R0 | 32 441.5 12 400 16 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S2 card | Social Media & Influencer | Social media campaigns | 253.1 819.3 16 400 24 normal R12 | 237.3 676.5 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S2 button | Social Media & Influencer | Social media campaigns | 32 1019.3 12 500 16 normal R6 | 44 600.5 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 | Email Marketing & Newslet | Email newsletters | 744.9 1137.3 16 400 24 normal P0 Gnormal R8 | 518.3 978.8 16 400 24 normal P24 G32 R8 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S3 body | Email Marketing & Newslet | Email newsletters | 32 1234.3 12 400 16 normal R0 | 16 1031.8 12 400 16 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S3 card | Email Marketing & Newslet | Email newsletters | 270.9 1586.3 16 400 24 normal R12 | 221.3 1250.8 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 button | Email Marketing & Newslet | Email newsletters | 32 1804.3 12 500 16 normal R6 | 44 1174.8 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S4 | Print Media & Packaging | Print and packaging | 744.9 1922.3 16 400 24 normal P0 Gnormal R8 | 498.8 1537.1 16 400 24 normal P24 G32 R8 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S4 body | Print Media & Packaging | Print and packaging | 32 2019.3 12 400 16 normal R0 | 16 1590.1 12 400 16 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S4 card | Print Media & Packaging | Print and packaging | 270.9 2371.3 16 400 24 normal R12 | 221.3 1789.6 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 button | Print Media & Packaging | Print and packaging | 32 2589.2 12 500 16 normal R6 | 44 1713.6 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S5 | Live Events & Conferences | Live events | 730.3 2707.2 16 400 24 normal P0 Gnormal R8 | 498.8 2075.8 16 400 24 normal P24 G32 R8 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S5 body | Live Events & Conferences | Live events | 32 2804.2 12 400 16 normal R0 | 16 2128.8 12 400 16 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S5 card | Live Events & Conferences | Live events | 256.3 3156.2 16 400 24 normal R12 | 221.3 2328.3 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S5 button | Live Events & Conferences | Live events | 32 3359.5 12 500 16 normal R6 | 44 2252.3 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S6 | Have a unique campaign in | Ready to share your first | 276 3501.5 16 400 24 normal P32 Gnormal R16 | 209 2638.6 16 400 24 normal P32 Gnormal R16 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S6 body | Have a unique campaign in | Ready to share your first | 78 3606.5 12 400 19.5 normal R0 | 39 2715.6 12 400 19.5 normal R0 | Outside | 1,2 · Sample workflows replace fabricated campaign outcomes and conversion estimates. |
| both 390 | S6 button | Have a unique campaign in | Ready to share your first | 36 3708.5 12 500 16 normal R8 | 44 2770.6 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3825.5 12 400 16 normal R0 | 1004.9 2895.6 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3910.5 12 400 19.5 normal R0 | 39 2980.6 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/contact · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Get in touch with enginee | Contact the operator. | 36 144 30 800 36 -0.75 R0 | 36 187 30 800 36 -0.75 R0 | Fixed |  |
| both 1440 | S1 | DIRECT DEVELOPER SUPPORT | Get in touch | 737.7 65 16 400 24 normal P48 24 Gnormal R0 | 130.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S1 body | DIRECT DEVELOPER SUPPORT | Get in touch | 40 188 14 400 20 normal R0 | 45.5 235 14 400 22.75 normal R0 | Outside | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S1 card | DIRECT DEVELOPER SUPPORT |  | 66.7 260 12 400 16 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | DIRECT DEVELOPER SUPPORT |  | 36 693.7 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @FORM1 | @FORM Full Name * |  | 346 383.7 16 400 24 normal R0 | — | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | @FORM1 card | Full Name * |  | 106 557.7 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @FORM1 button | Full Name * |  | 36 693.7 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 802.7 12 400 16 normal R0 | 484.7 680.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 887.7 12 400 19.5 normal R0 | 58.5 765.5 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | H2 |  | Report a link | — | 20 471.5 14 700 20 -0.35 R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | H3 |  | Privacy and abuse mailbox | — | 20 471.5 14 700 20 -0.35 R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S2 |  | Report a link | — | 226 406.5 14 400 20 normal P24 Gnormal R8 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S2 body |  | Report a link | — | 40 507.5 14 400 20 normal R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S2 button |  | Report a link | — | 44 563.5 12 500 16 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 |  | Privacy and abuse mailbox | — | 226 406.5 14 400 20 normal P24 Gnormal R8 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S3 body |  | Privacy and abuse mailbox | — | 40 507.5 14 400 20 normal R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 1440 | S3 button |  | Privacy and abuse mailbox | — | 44 563.5 12 500 16 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | H1 | Get in touch with enginee | Contact the operator. | 72 144 30 800 36 -0.75 R0 | 36 187 30 800 36 -0.75 R0 | Outside | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S1 | DIRECT DEVELOPER SUPPORT | Get in touch | 904.3 65 16 400 24 normal P48 16 Gnormal R0 | 124 150 16 400 24 normal P0 Gnormal R0 | Outside | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S1 body | DIRECT DEVELOPER SUPPORT | Get in touch | 48 224 12 400 16 normal R0 | 39 235 12 400 19.5 normal R0 | Outside | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S1 card | DIRECT DEVELOPER SUPPORT |  | 113.3 304 12 400 16 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | DIRECT DEVELOPER SUPPORT |  | 36 860.3 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @FORM1 | @FORM Full Name * |  | 422 474.3 16 400 24 normal R0 | — | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | @FORM1 card | Full Name * |  | 106 724.3 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @FORM1 button | Full Name * |  | 36 860.3 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 969.3 12 400 16 normal R0 | 1004.9 936 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1054.3 12 400 19.5 normal R0 | 39 1021 12 400 19.5 normal R0 | Pass |  |
| both 390 | H2 |  | Report a link | — | 20 485 14 700 20 -0.35 R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | H3 |  | Privacy and abuse mailbox | — | 20 727 14 700 20 -0.35 R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S2 |  | Report a link | — | 226 420 14 400 20 normal P24 Gnormal R8 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S2 body |  | Report a link | — | 40 521 14 400 20 normal R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S2 button |  | Report a link | — | 44 577 12 500 16 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 |  | Privacy and abuse mailbox | — | 226 662 14 400 20 normal P24 Gnormal R8 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S3 body |  | Privacy and abuse mailbox | — | 40 763 14 400 20 normal R0 | Single | 2,4 · Real channel cards and mailbox fallback replace an unsupported form. |
| both 390 | S3 button |  | Privacy and abuse mailbox | — | 44 819 12 500 16 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |

</details>

<details><summary>/security · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Security Practices & Gove | Controls, with clear boun | 40 148 36 800 40 -0.9 R0 | 40 187 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | CORE SECURITY CONTROLS | SECURITY PRACTICES | 24 293.5 16 700 24 0.8 R0 | 24 332.5 16 700 24 0.8 R0 | Pass |  |
| both 1440 | H3 | Encryption In-Transit & A | Session checks | 20 354.5 14 600 20 normal R0 | 20 425.5 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H4 | Argon2id Password Key Has | Workspace permissions | 20 354.5 14 600 20 normal R0 | 20 425.5 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H5 | Automated Threat Intellig | Password links | 20 499 14 600 20 normal R0 | 20 574.5 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H6 | HMAC-SHA256 Signed Webhoo | Destination checks | 20 499 14 600 20 normal R0 | 20 574.5 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H7 | Zero Egress Tracking Scri | Abuse review | 20 643.5 14 600 20 normal R0 | 20 723.5 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H8 | Least-Privilege Scoped AP | Request limits | 20 643.5 14 600 20 normal R0 | 20 723.5 14 600 20 -0.35 R0 | Fixed |  |
| both 1440 | H9 | Vulnerability Disclosure  | Responsible disclosure | 28 824 18 700 28 normal R0 | 28 880.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | SECURITY & TRUST | Security | 132.5 113 16 400 24 normal P0 Gnormal R0 | 134.5 150 16 400 24 normal P0 Gnormal R0 | Pass |  |
| both 1440 | S1 body | SECURITY & TRUST | Security | 45.5 200 14 400 22.75 normal R0 | 45.5 239 14 400 22.75 normal R0 | Fixed |  |
| both 1440 | S2 | CORE SECURITY CONTROLS | SECURITY PRACTICES | 457.5 293.5 16 400 24 normal P0 Gnormal R0 | 475 332.5 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 1440 | S2 body | CORE SECURITY CONTROLS | SECURITY PRACTICES | 58.5 382.5 12 400 19.5 normal R0 | 39 453.5 12 400 19.5 normal R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 1440 | S2 card | CORE SECURITY CONTROLS | SECURITY PRACTICES | 128.5 333.5 16 400 24 normal R8 | 133 376.5 16 400 24 normal R8 | Pass |  |
| both 1440 | S3 | Vulnerability Disclosure  | Responsible disclosure | 529.2 799 16 400 24 normal P24 Gnormal R12 | 170 855.5 12 400 16 normal P24 Gnormal R8 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 1440 | S3 body | Vulnerability Disclosure  | Responsible disclosure | 39 856 12 400 19.5 normal R0 | 16 924.5 12 400 16 normal R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 1440 | S3 card | Vulnerability Disclosure  |  | 181.7 1121.5 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S3 button | Vulnerability Disclosure  | Responsible disclosure | 22.7 1130.5 11 400 14.6667 normal R4 | 44 956.5 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 1376.2 12 400 16 normal R0 | 484.7 1257.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1461.2 12 400 19.5 normal R0 | 58.5 1342.5 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | H10 |  | How we verify this | — | 28 1073.5 18 700 28 -0.45 R0 | Single | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 1440 | S4 |  | How we verify this | — | 136 1073.5 14 400 20 normal P0 Gnormal R0 | Single | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 1440 | S4 body |  | How we verify this | — | 40 1113.5 14 400 20 normal R0 | Single | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | H1 | Security Practices & Gove | Controls, with clear boun | 72 148 30 800 36 -0.75 R0 | 72 187 30 800 36 -0.75 R0 | Pass |  |
| both 390 | H2 | CORE SECURITY CONTROLS | SECURITY PRACTICES | 24 319 16 700 24 0.8 R0 | 24 377.5 16 700 24 0.8 R0 | Pass |  |
| both 390 | H3 | Encryption In-Transit & A | Session checks | 20 380 14 600 20 normal R0 | 20 470.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H4 | Argon2id Password Key Has | Workspace permissions | 20 544 14 600 20 normal R0 | 20 619.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H5 | Automated Threat Intellig | Password links | 20 708 14 600 20 normal R0 | 20 768.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H6 | HMAC-SHA256 Signed Webhoo | Destination checks | 20 872 14 600 20 normal R0 | 20 917.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H7 | Zero Egress Tracking Scri | Abuse review | 20 1036 14 600 20 normal R0 | 20 1066.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H8 | Least-Privilege Scoped AP | Request limits | 20 1180.5 14 600 20 normal R0 | 20 1215.5 14 600 20 -0.35 R0 | Fixed |  |
| both 390 | H9 | Vulnerability Disclosure  | Responsible disclosure | 56 1380.5 18 700 28 normal R0 | 28 1372.5 18 700 28 -0.45 R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S1 | SECURITY & TRUST | Security | 158 113 16 400 24 normal P0 Gnormal R0 | 179.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S1 body | SECURITY & TRUST | Security | 39 232 12 400 19.5 normal R0 | 58.5 271 12 400 19.5 normal R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S2 | CORE SECURITY CONTROLS | SECURITY PRACTICES | 988.5 319 16 400 24 normal P0 Gnormal R0 | 922 377.5 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 390 | S2 body | CORE SECURITY CONTROLS | SECURITY PRACTICES | 78 408 12 400 19.5 normal R0 | 39 498.5 12 400 19.5 normal R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S2 card | CORE SECURITY CONTROLS | SECURITY PRACTICES | 148 359 16 400 24 normal R8 | 133 421.5 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 | Vulnerability Disclosure  | Responsible disclosure | 715.5 1355.5 16 400 24 normal P24 Gnormal R12 | 202 1347.5 12 400 16 normal P24 Gnormal R8 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S3 body | Vulnerability Disclosure  | Responsible disclosure | 78 1440.5 12 400 19.5 normal R0 | 48 1416.5 12 400 16 normal R0 | Outside | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S3 card | Vulnerability Disclosure  |  | 191 1855 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 button | Vulnerability Disclosure  | Responsible disclosure | 22.7 1868.7 11 400 14.6667 normal R4 | 44 1480.5 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 2119 12 400 16 normal R0 | 1004.9 1821.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 2204 12 400 19.5 normal R0 | 39 1906.5 12 400 19.5 normal R0 | Pass |  |
| both 390 | H10 |  | How we verify this | — | 28 1597.5 18 700 28 -0.45 R0 | Single | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S4 |  | How we verify this | — | 176 1597.5 14 400 20 normal P0 Gnormal R0 | Single | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |
| both 390 | S4 body |  | How we verify this | — | 80 1637.5 14 400 20 normal R0 | Single | 1,4 · Actual controls, disclosure channel and dated checks replace guarantees and sample PGP. |

</details>

<details><summary>/changelog · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Changelog & Release Notes | What’s new in Relaymark | 40 148 36 800 40 -0.9 R0 | 40 187 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | MCP Specification 2024-11 | A new home for links, fea | 24 348.5 16 700 24 normal R0 | 24 333.8 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H3 | Agent vs Human Traffic At | Seven-day quick links whe | 24 651.5 16 700 24 normal R0 | 24 473.8 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H4 | Custom Webhook Delivery E | See which links came from | 24 935 16 700 24 normal R0 | 24 613.8 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H5 | Multi-Domain Apex Support | Publish a link-in-bio pag | 24 1218.5 16 700 24 normal R0 | 24 753.8 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | H6 | Complete Anycast Edge Rew | Clearer messages when cre | 24 1502 16 700 24 normal R0 | 24 893.8 16 700 24 -0.4 R0 | Pass |  |
| both 1440 | S1 | PRODUCT EVOLUTION | Changelog | 132.5 113 16 400 24 normal P0 Gnormal R0 | 111.8 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S1 body | PRODUCT EVOLUTION | Changelog | 45.5 200 14 400 22.75 normal R0 | 22.8 239 14 400 22.75 normal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S2 | v2.4.1 | 2026-12-15 | 263 293.5 16 400 24 normal P0 Gnormal R0 | 100 309.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S2 body | v2.4.1 |  | 39 376.5 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S2 card | v2.4.1 |  | 229 327.5 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S3 | v2.4.0 | 2026-12-15 | 243.5 596.5 16 400 24 normal P0 Gnormal R0 | 100 449.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S3 body | v2.4.0 |  | 19.5 679.5 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S3 card | v2.4.0 |  | 209.5 630.5 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S4 | v2.3.0 | 2026-12-14 | 243.5 880 16 400 24 normal P0 Gnormal R0 | 100 589.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S4 body | v2.3.0 |  | 19.5 963 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S4 card | v2.3.0 |  | 209.5 914 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S5 | v2.2.0 | 2026-12-09 | 243.5 1163.5 16 400 24 normal P0 Gnormal R0 | 100 729.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S5 body | v2.2.0 |  | 19.5 1246.5 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S5 card | v2.2.0 |  | 209.5 1197.5 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 | v2.0.0 | 2026-12-08 | 243.5 1447 16 400 24 normal P0 Gnormal R0 | 100 869.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S6 body | v2.0.0 |  | 19.5 1530 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S6 card | v2.0.0 |  | 209.5 1481 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 1738.5 12 400 16 normal R0 | 484.7 2697.8 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1823.5 12 400 19.5 normal R0 | 58.5 2782.8 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | H7 |  | Track your Free plan usag | — | 24 1033.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H8 |  | Protect links with a pass | — | 24 1173.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H9 |  | Build campaign URLs and i | — | 24 1313.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H10 |  | Edit and archive your lin | — | 24 1453.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H11 |  | Download QR codes as SVG  | — | 24 1593.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H12 |  | Report suspicious links a | — | 24 1733.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H13 |  | Manage workspace members  | — | 24 1873.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H14 |  | Manage your account and A | — | 24 2013.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H15 |  | Explore click history for | — | 24 2153.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H16 |  | Find and filter your link | — | 24 2293.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H17 |  | Sign in to your account | — | 24 2433.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | H18 |  | Organize links in workspa | — | 24 2573.8 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S7 |  | 2026-12-04 | — | 100 1009.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S8 |  | 2026-12-03 | — | 100 1149.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S9 |  | 2026-12-03 | — | 100 1289.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S10 |  | 2026-12-02 | — | 100 1429.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S11 |  | 2026-11-30 | — | 100 1569.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S12 |  | 2026-11-30 | — | 100 1709.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S13 |  | 2026-11-30 | — | 100 1849.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S14 |  | 2026-11-27 | — | 100 1989.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S15 |  | 2026-11-23 | — | 100 2129.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S16 |  | 2026-11-21 | — | 100 2269.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S17 |  | 2026-11-04 | — | 100 2409.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 1440 | S18 |  | 2026-11-04 | — | 100 2549.8 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H1 | Changelog & Release Notes | What’s new in Relaymark | 72 148 30 800 36 -0.75 R0 | 36 187 30 800 36 -0.75 R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H2 | MCP Specification 2024-11 | A new home for links, fea | 48 374 16 700 24 normal R0 | 24 326.5 16 700 24 -0.4 R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H3 | Agent vs Human Traffic At | Seven-day quick links whe | 48 818 16 700 24 normal R0 | 24 466.5 16 700 24 -0.4 R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H4 | Custom Webhook Delivery E | See which links came from | 48 1223 16 700 24 normal R0 | 24 606.5 16 700 24 -0.4 R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H5 | Multi-Domain Apex Support | Publish a link-in-bio pag | 48 1628 16 700 24 normal R0 | 24 746.5 16 700 24 -0.4 R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H6 | Complete Anycast Edge Rew | Clearer messages when cre | 48 2033 16 700 24 normal R0 | 48 886.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | S1 | PRODUCT EVOLUTION | Changelog | 158 113 16 400 24 normal P0 Gnormal R0 | 104.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S1 body | PRODUCT EVOLUTION | Changelog | 39 232 12 400 19.5 normal R0 | 19.5 235 12 400 19.5 normal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S2 | v2.4.1 | 2026-12-15 | 404 319 16 400 24 normal P0 Gnormal R0 | 100 302.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S2 body | v2.4.1 |  | 78 426 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S2 card | v2.4.1 |  | 370 353 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 | v2.4.0 | 2026-12-15 | 365 763 16 400 24 normal P0 Gnormal R0 | 100 442.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S3 body | v2.4.0 |  | 39 870 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S3 card | v2.4.0 |  | 331 797 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 | v2.3.0 | 2026-12-14 | 365 1168 16 400 24 normal P0 Gnormal R0 | 100 582.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S4 body | v2.3.0 |  | 39 1275 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S4 card | v2.3.0 |  | 331 1202 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S5 | v2.2.0 | 2026-12-09 | 365 1573 16 400 24 normal P0 Gnormal R0 | 100 722.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S5 body | v2.2.0 |  | 39 1680 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S5 card | v2.2.0 |  | 331 1607 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 | v2.0.0 | 2026-12-08 | 384.5 1978 16 400 24 normal P0 Gnormal R0 | 124 862.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Outside | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S6 body | v2.0.0 |  | 58.5 2085 12 400 19.5 normal R0 | — | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S6 card | v2.0.0 |  | 350.5 2012 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 2410.5 12 400 16 normal R0 | 1004.9 2762.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 2495.5 12 400 19.5 normal R0 | 39 2847.5 12 400 19.5 normal R0 | Pass |  |
| both 390 | H7 |  | Track your Free plan usag | — | 24 1050.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H8 |  | Protect links with a pass | — | 24 1190.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H9 |  | Build campaign URLs and i | — | 24 1330.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H10 |  | Edit and archive your lin | — | 24 1470.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H11 |  | Download QR codes as SVG  | — | 24 1610.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H12 |  | Report suspicious links a | — | 48 1750.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H13 |  | Manage workspace members  | — | 48 1914.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H14 |  | Manage your account and A | — | 24 2078.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H15 |  | Explore click history for | — | 24 2218.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H16 |  | Find and filter your link | — | 24 2358.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H17 |  | Sign in to your account | — | 24 2498.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | H18 |  | Organize links in workspa | — | 24 2638.5 16 700 24 -0.4 R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S7 |  | 2026-12-04 | — | 100 1026.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S8 |  | 2026-12-03 | — | 100 1166.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S9 |  | 2026-12-03 | — | 100 1306.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S10 |  | 2026-12-02 | — | 100 1446.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S11 |  | 2026-11-30 | — | 100 1586.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S12 |  | 2026-11-30 | — | 124 1726.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S13 |  | 2026-11-30 | — | 124 1890.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S14 |  | 2026-11-27 | — | 100 2054.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S15 |  | 2026-11-23 | — | 100 2194.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S16 |  | 2026-11-21 | — | 100 2334.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S17 |  | 2026-11-04 | — | 100 2474.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |
| both 390 | S18 |  | 2026-11-04 | — | 100 2614.5 16 400 24 normal P0 0 0 28 Gnormal R0 | Single | 1,4 · Git dates and PR links replace invented releases and feature descriptions. |

</details>

<details><summary>/qr-codes · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Custom QR codes designed  | Custom QR codes | 96 152 48 800 48 -1.2 R0 | 48 191 48 800 48 -1.2 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | H2 | QR Code Appearance & Rout | Customize your code | 16 405 16 600 16 -0.4 R0 | 24 370 16 600 24 -0.4 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | H3 | Real-Time High-Res Previe | Live preview | 16 405 16 600 16 -0.4 R0 | 24 370 16 600 24 -0.4 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | H4 | Why teams choose dynamic  | Before you print | 32 1228 24 700 32 -0.6 R0 | 32 1075 24 700 32 -0.6 R0 | Pass |  |
| both 1440 | H5 | Update Targets Anytime | Fixed address | 20 1401 14 700 20 normal R0 | 20 1236 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H6 | Vector Precision for Prin | Local generation | 20 1401 14 700 20 normal R0 | 20 1236 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H7 | Built-in Scan Analytics | Test the result | 20 1401 14 700 20 normal R0 | 20 1236 14 700 20 -0.35 R0 | Pass |  |
| both 1440 | H8 | Ready to track scans acro | Need a short address too? | 28 1621.5 18 700 28 normal R0 | 28 1422 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | DYNAMIC QR CODE STUDIO | QR studio | 203 113 16 400 24 normal P0 Gnormal R0 | 131 150 16 400 24 normal P0 Gnormal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S1 body | DYNAMIC QR CODE STUDIO | QR studio | 52 264 16 400 26 normal R0 | 26 255 16 400 26 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S2 | QR Code Appearance & Rout | Customize your code | 638 380 16 400 24 normal P0 Gnormal R0 | 666 345 14 400 20 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S2 body | QR Code Appearance & Rout | Customize your code | 19.5 427 12 400 19.5 normal R0 | 16 506 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S2 card | QR Code Appearance & Rout |  | 638 380 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S2 button | QR Code Appearance & Rout | Customize your code | 38 622 12 400 16 normal R8 | 44 574 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 | Real-Time High-Res Previe | Live preview | 719 380 16 400 24 normal P0 Gnormal R0 | 604 345 16 400 24 normal P0 Gnormal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S3 body | Real-Time High-Res Previe | Live preview | 19.5 427 12 400 19.5 normal R0 | 50 899 12 400 16 normal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S3 card | Real-Time High-Res Previe | Live preview | 585 380 16 400 24 normal R8 | 538 345 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S3 button | Real-Time High-Res Previe | Live preview | 36 831.5 12 500 16 normal R8 | 44 722 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S4 | Why teams choose dynamic  | Before you print | 60 1228 16 400 24 normal P0 Gnormal R0 | 60 1075 16 400 24 normal P0 Gnormal R0 | Fixed |  |
| both 1440 | S4 body | Why teams choose dynamic  | Before you print | 20 1268 14 400 20 normal R0 | 20 1115 14 400 20 normal R0 | Fixed |  |
| both 1440 | S5 | Update Targets Anytime | Fixed address | 188.5 1328 16 400 24 normal P0 Gnormal R8 | 166 1159 16 400 24 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S5 body | Update Targets Anytime | Fixed address | 58.5 1433 12 400 19.5 normal R0 | 16 1268 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S6 | Vector Precision for Prin | Local generation | 188.5 1328 16 400 24 normal P0 Gnormal R8 | 166 1159 16 400 24 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S6 body | Vector Precision for Prin | Local generation | 58.5 1433 12 400 19.5 normal R0 | 32 1268 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S7 | Built-in Scan Analytics | Test the result | 188.5 1328 16 400 24 normal P0 Gnormal R8 | 166 1159 16 400 24 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S7 body | Built-in Scan Analytics | Test the result | 58.5 1433 12 400 19.5 normal R0 | 32 1268 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S8 | Ready to track scans acro | Need a short address too? | 130 1580.5 16 400 24 normal P40 G24 R16 | 154 1389 16 400 24 normal P32 Gnormal R12 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S8 body | Ready to track scans acro |  | 16 1653.5 12 400 16 normal R0 | — | Single | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 1440 | S8 button | Ready to track scans acro | Need a short address too? | 36 1627.5 12 500 16 normal R8 | 44 1466 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 1758.5 12 400 16 normal R0 | 484.7 1591 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1843.5 12 400 19.5 normal R0 | 58.5 1676 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Custom QR codes designed  | Custom QR codes | 72 152 30 800 36 -0.75 R0 | 36 191 30 800 36 -0.75 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | H2 | QR Code Appearance & Rout | Customize your code | 16 416 16 600 16 -0.4 R0 | 24 377.5 16 600 24 -0.4 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | H3 | Real-Time High-Res Previe | Live preview | 16 1280 16 600 16 -0.4 R0 | 24 1263.5 16 600 24 -0.4 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | H4 | Why teams choose dynamic  | Before you print | 64 2160.3 24 700 32 -0.6 R0 | 32 1922.5 24 700 32 -0.6 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | H5 | Update Targets Anytime | Fixed address | 20 2377.3 14 700 20 normal R0 | 20 2103.5 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H6 | Vector Precision for Prin | Local generation | 20 2589.8 14 700 20 normal R0 | 20 2269.5 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H7 | Built-in Scan Analytics | Test the result | 20 2802.3 14 700 20 normal R0 | 20 2451.5 14 700 20 -0.35 R0 | Pass |  |
| both 390 | H8 | Ready to track scans acro | Need a short address too? | 56 3014.8 18 700 28 normal R0 | 28 2637.5 18 700 28 -0.45 R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S1 | DYNAMIC QR CODE STUDIO | QR studio | 218 113 16 400 24 normal P0 Gnormal R0 | 138.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S1 body | DYNAMIC QR CODE STUDIO | QR studio | 91 240 14 400 22.75 normal R0 | 45.5 243 14 400 22.75 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S2 | QR Code Appearance & Rout | Customize your code | 832 395 16 400 24 normal P0 Gnormal R0 | 854 352.5 14 400 20 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S2 body | QR Code Appearance & Rout | Customize your code | 39 438 12 400 19.5 normal R0 | 32 513.5 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S2 card | QR Code Appearance & Rout |  | 832 395 16 400 24 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S2 button | QR Code Appearance & Rout | Customize your code | 38 661 12 400 16 normal R8 | 44 597.5 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 | Real-Time High-Res Previe | Live preview | 772.3 1259 16 400 24 normal P0 Gnormal R0 | 620 1238.5 16 400 24 normal P0 Gnormal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S3 body | Real-Time High-Res Previe | Live preview | 39 1302 12 400 19.5 normal R0 | 66 1792.5 12 400 16 normal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S3 card | Real-Time High-Res Previe | Live preview | 609 1259 16 400 24 normal R8 | 538 1238.5 16 400 24 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 button | Real-Time High-Res Previe | Live preview | 36 1718 12 500 16 normal R8 | 44 1615.5 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S4 | Why teams choose dynamic  | Before you print | 104 2160.3 16 400 24 normal P0 Gnormal R0 | 80 1922.5 16 400 24 normal P0 Gnormal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S4 body | Why teams choose dynamic  | Before you print | 32 2232.3 12 400 16 normal R0 | 40 1962.5 14 400 20 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S5 | Update Targets Anytime | Fixed address | 188.5 2304.3 16 400 24 normal P0 Gnormal R8 | 150 2026.5 16 400 24 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S5 body | Update Targets Anytime | Fixed address | 58.5 2409.3 12 400 19.5 normal R0 | 16 2135.5 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S6 | Vector Precision for Prin | Local generation | 188.5 2516.8 16 400 24 normal P0 Gnormal R8 | 166 2192.5 16 400 24 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S6 body | Vector Precision for Prin | Local generation | 58.5 2621.8 12 400 19.5 normal R0 | 32 2301.5 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S7 | Built-in Scan Analytics | Test the result | 188.5 2729.3 16 400 24 normal P0 Gnormal R8 | 166 2374.5 16 400 24 normal P24 Gnormal R8 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S7 body | Built-in Scan Analytics | Test the result | 58.5 2834.3 12 400 19.5 normal R0 | 32 2483.5 12 400 16 normal R0 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S8 | Ready to track scans acro | Need a short address too? | 218 2981.8 16 400 24 normal P32 G24 R16 | 154 2604.5 16 400 24 normal P32 Gnormal R12 | Outside | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S8 body | Ready to track scans acro |  | 32 3074.8 12 400 16 normal R0 | — | Single | 2,3 · Real static generator, safe frame and contrast controls replace simulated center overlay and dynamic routing. |
| both 390 | S8 button | Ready to track scans acro | Need a short address too? | 36 3130.8 12 500 16 normal R8 | 44 2681.5 12 500 16 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3247.8 12 400 16 normal R0 | 1004.9 2806.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3332.8 12 400 19.5 normal R0 | 39 2891.5 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/blog · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Technical Writing & Bench | Engineering notes | 40 148 36 800 40 -0.9 R0 | 40 187 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | Achieving Sub-12ms Edge R | Why quick links share a g | 28 369.5 18 700 28 normal R0 | 28 434.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | Why Link Shorteners Need  | How we tell an API call f | 28 572 18 700 28 normal R0 | 28 621.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H4 | Designing a Zero-Bloat We | How we pause writes witho | 28 774.5 18 700 28 normal R0 | 28 807.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | ENGINEERING WRITING | Blog | 171 113 16 400 24 normal P0 Gnormal R0 | 111.8 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S1 body | ENGINEERING WRITING | Blog | 40 200 14 400 20 normal R0 | 22.8 239 14 400 22.75 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S1 button | ENGINEERING WRITING |  | 24 260 12 600 16 normal R6 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S2 | Engineering | Abuse prevention | 186.5 316 16 400 24 normal P24 Gnormal R8 | 170.5 385.8 16 400 24 normal P24 Gnormal R8 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S2 body | Engineering | Abuse prevention | 39 401.5 12 400 19.5 normal R0 | 19.5 474.8 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S3 | AI & Protocols | Automation | 186.5 518.5 16 400 24 normal P24 Gnormal R8 | 170.5 572.3 16 400 24 normal P24 Gnormal R8 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S3 body | AI & Protocols | Automation | 39 604 12 400 19.5 normal R0 | 19.5 661.3 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S4 | Architecture | Reliability | 186.5 721 16 400 24 normal P24 Gnormal R8 | 170.5 758.8 16 400 24 normal P24 Gnormal R8 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | S4 body | Architecture | Reliability | 39 806.5 12 400 19.5 normal R0 | 19.5 847.8 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 955.5 12 400 16 normal R0 | 484.7 977.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1040.5 12 400 19.5 normal R0 | 58.5 1062.3 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Technical Writing & Bench | Engineering notes | 72 148 30 800 36 -0.75 R0 | 36 187 30 800 36 -0.75 R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | H2 | Achieving Sub-12ms Edge R | Why quick links share a g | 56 393.5 18 700 28 normal R0 | 28 479.5 18 700 28 -0.45 R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | H3 | Why Link Shorteners Need  | How we tell an API call f | 84 663 18 700 28 normal R0 | 56 685.5 18 700 28 -0.45 R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | H4 | Designing a Zero-Bloat We | How we pause writes witho | 84 960.5 18 700 28 normal R0 | 56 900 18 700 28 -0.45 R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S1 | ENGINEERING WRITING | Blog | 195 113 16 400 24 normal P0 Gnormal R0 | 104.5 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S1 body | ENGINEERING WRITING | Blog | 32 232 12 400 16 normal R0 | 19.5 235 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S1 button | ENGINEERING WRITING |  | 24 284 12 600 16 normal R6 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S2 | Engineering | Abuse prevention | 253.5 340 16 400 24 normal P24 Gnormal R8 | 190 430.5 16 400 24 normal P24 Gnormal R8 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S2 body | Engineering | Abuse prevention | 78 453.5 12 400 19.5 normal R0 | 39 519.5 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S3 | AI & Protocols | Automation | 281.5 609.5 16 400 24 normal P24 Gnormal R8 | 198.5 636.5 16 400 24 normal P24 Gnormal R8 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S3 body | AI & Protocols | Automation | 78 751 12 400 19.5 normal R0 | 19.5 753.5 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S4 | Architecture | Reliability | 262 907 16 400 24 normal P24 Gnormal R8 | 218 851 16 400 24 normal P24 Gnormal R8 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | S4 body | Architecture | Reliability | 58.5 1048.5 12 400 19.5 normal R0 | 39 968 12 400 19.5 normal R0 | Outside | 1,4 · Three real articles with categories and source links, no invented authors or dates. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1217 12 400 16 normal R0 | 1004.9 1117 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1302 12 400 19.5 normal R0 | 39 1202 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/health · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Relaymark System Status | System Health | 36 143 30 800 36 -0.75 R0 | 36 150 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | H2 | INFRASTRUCTURE SERVICES | INFRASTRUCTURE | 20 329 14 700 20 0.7 R0 | 20 328 14 700 20 0.7 R0 | Pass |  |
| both 1440 | H3 | INCIDENT HISTORY & POSTMO | CURRENT CONTROLS | 20 944.8 14 700 20 0.7 R0 | 20 921 14 700 20 0.7 R0 | Pass |  |
| both 1440 | H4 | Brief Latency Increase on |  | 20 1001.8 14 700 20 normal R0 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | H5 | Scheduled Maintenance: Re |  | 20 1203.3 14 700 20 normal R0 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S1 | SYSTEM RELIABILITY | System Health | 176 113 16 400 24 normal P0 Gnormal R0 | 138 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S1 body | SYSTEM RELIABILITY | System Health | 32 187 12 400 16 normal R0 | 16 202 12 400 16 normal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S1 card | SYSTEM RELIABILITY | System Health | 54 235 14 400 20 normal R12 | 54 234 14 400 20 normal R12 | Pass |  |
| both 1440 | S2 | INFRASTRUCTURE SERVICES | INFRASTRUCTURE | 397.3 329 16 400 24 normal P0 Gnormal R0 | 326 328 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S2 body | INFRASTRUCTURE SERVICES |  | 14.7 396 11 400 14.6667 normal R0 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S2 card | INFRASTRUCTURE SERVICES | INFRASTRUCTURE | 66.7 361 12 400 16 normal R8 | 86 364 16 400 24 normal R12 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S3 | INCIDENT HISTORY & POSTMO | CURRENT CONTROLS | 395.5 944.8 16 400 24 normal P0 Gnormal R0 | 190 900 16 400 24 normal P20 Gnormal R12 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S3 card | INCIDENT HISTORY & POSTMO |  | 185.5 980.8 16 400 24 normal R8 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S4 | Brief Latency Increase on |  | 185.5 980.8 16 400 24 normal P20 Gnormal R8 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S5 | Scheduled Maintenance: Re |  | 158 1182.3 16 400 24 normal P20 Gnormal R8 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 1388.3 12 400 16 normal R0 | 484.7 1138 12 400 16 normal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1473.3 12 400 19.5 normal R0 | 58.5 1223 12 400 19.5 normal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | history H |  | UPTIME HISTORY | — | 20 715 14 700 20 0.7 R0 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | history |  | UPTIME HISTORY | — | 166 694 14 400 20 normal R12 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | history body |  | UPTIME HISTORY | — | 20 747 14 400 20 normal R0 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 1440 | S3 body |  | CURRENT CONTROLS | — | 24 949 16 400 24 normal R0 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | H1 | Relaymark System Status | System Health | 36 143 30 800 36 -0.75 R0 | 36 150 30 800 36 -0.75 R0 | Pass |  |
| both 390 | H2 | INFRASTRUCTURE SERVICES | INFRASTRUCTURE | 20 341 14 700 20 0.7 R0 | 20 328 14 700 20 0.7 R0 | Pass |  |
| both 390 | H3 | INCIDENT HISTORY & POSTMO | CURRENT CONTROLS | 20 1140.8 14 700 20 0.7 R0 | 20 1145 14 700 20 0.7 R0 | Pass |  |
| both 390 | H4 | Brief Latency Increase on |  | 40 1197.8 14 700 20 normal R0 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | H5 | Scheduled Maintenance: Re |  | 40 1579.8 14 700 20 normal R0 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S1 | SYSTEM RELIABILITY | System Health | 188 113 16 400 24 normal P0 Gnormal R0 | 138 150 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S1 body | SYSTEM RELIABILITY | System Health | 32 187 12 400 16 normal R0 | 16 202 12 400 16 normal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S1 card | SYSTEM RELIABILITY | System Health | 66 235 12 400 16 normal R12 | 54 234 14 400 20 normal R12 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S2 | INFRASTRUCTURE SERVICES | INFRASTRUCTURE | 581.3 341 16 400 24 normal P0 Gnormal R0 | 530 328 16 400 24 normal P0 Gnormal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S2 body | INFRASTRUCTURE SERVICES |  | 29.3 408 11 400 14.6667 normal R0 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S2 card | INFRASTRUCTURE SERVICES | INFRASTRUCTURE | 109.3 373 12 400 16 normal R8 | 86 364 16 400 24 normal R12 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S3 | INCIDENT HISTORY & POSTMO | CURRENT CONTROLS | 678.5 1140.8 16 400 24 normal P0 Gnormal R0 | 190 1124 16 400 24 normal P20 Gnormal R12 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S3 card | INCIDENT HISTORY & POSTMO |  | 366 1176.8 16 400 24 normal R8 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S4 | Brief Latency Increase on |  | 366 1176.8 16 400 24 normal P20 Gnormal R8 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S5 | Scheduled Maintenance: Re |  | 260.5 1558.8 16 400 24 normal P20 Gnormal R8 | — | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1867.3 12 400 16 normal R0 | 1004.9 1362 12 400 16 normal R0 | Outside | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1952.3 12 400 19.5 normal R0 | 39 1447 12 400 19.5 normal R0 | Pass |  |
| both 390 | history H |  | UPTIME HISTORY | — | 20 919 14 700 20 0.7 R0 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | history |  | UPTIME HISTORY | — | 186 898 14 400 20 normal R12 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | history body |  | UPTIME HISTORY | — | 40 951 14 400 20 normal R0 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |
| both 390 | S3 body |  | CURRENT CONTROLS | — | 24 1173 16 400 24 normal R0 | Single | 1,4 · Signed-in current checks and controls replace invented incidents and uptime. |

</details>

<details><summary>/abuse · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Report Link Abuse or Phis | Abuse and privacy contact | 36 143 30 800 36 -0.75 R0 | 36 256 30 800 36 -0.75 R0 | Fixed |  |
| both 1440 | S1 | TRUST & SAFETY | Abuse and privacy contact | 906.8 65 16 400 24 normal P48 24 Gnormal R0 | 95.8 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S1 body | TRUST & SAFETY | Abuse and privacy contact | 40 187 14 400 20 normal R0 | 22.8 304 14 400 22.75 normal R0 | Outside | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S1 card | TRUST & SAFETY |  | 89.8 259 12 400 16 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | TRUST & SAFETY |  | 36 862.8 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @FORM1 | @FORM Suspicious Short Li | @FORM Short code  | 493 405.8 16 400 24 normal R0 | 66.8 558.5 14 400 22.75 normal R0 | Outside | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | @FORM1 body | Suspicious Short Link * |  | 16.5 471.8 11 400 16.5 normal R0 | — | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | @FORM1 card | Suspicious Short Link * |  | 74 700.8 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @FORM1 button | Suspicious Short Link * | Short code  | 36 862.8 12 500 16 normal R8 | 44 581.3 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 971.8 12 400 16 normal R0 | 484.7 1130.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1056.8 12 400 19.5 normal R0 | 58.5 1215.5 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | H2 |  | 1. Report a link | — | 35 476.8 18 700 28 -0.45 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | H3 |  | 2. Contact | — | 35 665.3 18 700 28 -0.45 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | H4 |  | 3. What to include | — | 35 775 18 700 28 -0.45 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | H5 |  | 4. Privacy | — | 35 907.5 18 700 28 -0.45 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S2 |  | 1. Report a link | — | 148.5 476.8 14 400 22.75 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S2 body |  | 1. Report a link | — | 22.8 523.8 14 400 22.75 normal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S2 button |  | 1. Report a link | — | 44 581.3 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | S3 |  | 2. Contact | — | 69.8 665.3 14 400 22.75 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S3 body |  | 2. Contact | — | 22.8 712.3 14 400 22.75 normal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S4 |  | 3. What to include | — | 92.5 775 14 400 22.75 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S4 body |  | 3. What to include | — | 45.5 822 14 400 22.75 normal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | S5 |  | 4. Privacy | — | 91 907.5 14 400 22.75 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 1440 | @NAV1 |  | @NAV Terms of use | — | 53 383.8 16 400 24 normal R0 | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button |  | Terms of use | — | 44 383.8 12 500 16 normal R8 | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 |  | @NAV CONTENTS | — | 201 476.8 12 400 16 normal R0 | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | H1 | Report Link Abuse or Phis | Abuse and privacy contact | 72 143 30 800 36 -0.75 R0 | 72 240 30 800 36 -0.75 R0 | Pass |  |
| both 390 | S1 | TRUST & SAFETY | Abuse and privacy contact | 1033 65 16 400 24 normal P48 16 Gnormal R0 | 128.5 240 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S1 body | TRUST & SAFETY | Abuse and privacy contact | 32 223 12 400 16 normal R0 | 19.5 324 12 400 19.5 normal R0 | Outside | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S1 card | TRUST & SAFETY |  | 125.5 287 12 400 16 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | TRUST & SAFETY |  | 36 982.3 12 500 16 normal R8 | — | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @FORM1 | @FORM Suspicious Short Li | @FORM Short code  | 555.5 469.5 16 400 24 normal R0 | 63.5 944 12 400 19.5 normal R0 | Outside | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | @FORM1 body | Suspicious Short Link * |  | 33 535.5 11 400 16.5 normal R0 | — | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | @FORM1 card | Suspicious Short Link * |  | 74 797.5 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @FORM1 button | Suspicious Short Link * | Short code  | 36 982.3 12 500 16 normal R8 | 44 963.5 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1098 12 400 16 normal R0 | 1004.9 1514 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1183 12 400 19.5 normal R0 | 39 1599 12 400 19.5 normal R0 | Pass |  |
| both 390 | H2 |  | 1. Report a link | — | 31 830.5 16 700 24 -0.4 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | H3 |  | 2. Contact | — | 31 1047.5 16 700 24 -0.4 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | H4 |  | 3. What to include | — | 31 1169.5 16 700 24 -0.4 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | H5 |  | 4. Privacy | — | 31 1311 16 700 24 -0.4 R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S2 |  | 1. Report a link | — | 177 830.5 12 400 19.5 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S2 body |  | 1. Report a link | — | 58.5 873.5 12 400 19.5 normal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S2 button |  | 1. Report a link | — | 44 963.5 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | S3 |  | 2. Contact | — | 82 1047.5 12 400 19.5 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S3 body |  | 2. Contact | — | 39 1090.5 12 400 19.5 normal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S4 |  | 3. What to include | — | 101.5 1169.5 12 400 19.5 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S4 body |  | 3. What to include | — | 58.5 1212.5 12 400 19.5 normal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | S5 |  | 4. Privacy | — | 87 1311 12 400 19.5 normal P0 Gnormal R0 | Single | 3,4 · Code entry and contact details use the policy layout before the report form. |
| both 390 | @NAV1 |  | @NAV Terms of use | — | 157 400.5 16 400 24 normal R0 | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button |  | Terms of use | — | 44 400.5 12 500 16 normal R8 | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 |  | @NAV CONTENTS | — | 201 597.5 12 400 16 normal R0 | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |

</details>

<details><summary>/report/test-code · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Report Link Abuse or Phis | Report a link | 36 143 30 800 36 -0.75 R0 | 36 150 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | S1 | TRUST & SAFETY | Report a link | 906.8 65 16 400 24 normal P48 24 Gnormal R0 | 688 102 16 400 24 normal P48 24 Gnormal R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 1440 | S1 body | TRUST & SAFETY | Report a link | 40 187 14 400 20 normal R0 | 20 218 14 400 20 normal R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 1440 | S1 card | TRUST & SAFETY | Report a link | 89.8 259 12 400 16 normal R12 | 54 270 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | TRUST & SAFETY | Report a link | 36 862.8 12 500 16 normal R8 | 44 601 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @FORM1 | @FORM Suspicious Short Li | @FORM Report details | 493 405.8 16 400 24 normal R0 | 310 356 16 400 24 normal R8 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 1440 | @FORM1 body | Suspicious Short Link * | Report details | 16.5 471.8 11 400 16.5 normal R0 | 20 481 14 400 20 normal R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 1440 | @FORM1 card | Suspicious Short Link * |  | 74 700.8 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @FORM1 button | Suspicious Short Link * | Report details | 36 862.8 12 500 16 normal R8 | 44 601 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 971.8 12 400 16 normal R0 | 484.7 790 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 1056.8 12 400 19.5 normal R0 | 58.5 875 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | H2 |  | Report details | — | 28 377 18 700 28 -0.45 R0 | Single | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 390 | H1 | Report Link Abuse or Phis | Report a link | 72 143 30 800 36 -0.75 R0 | 36 150 30 800 36 -0.75 R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 390 | S1 | TRUST & SAFETY | Report a link | 1033 65 16 400 24 normal P48 16 Gnormal R0 | 744 102 16 400 24 normal P48 16 Gnormal R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 390 | S1 body | TRUST & SAFETY | Report a link | 32 223 12 400 16 normal R0 | 16 218 12 400 16 normal R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 390 | S1 card | TRUST & SAFETY | Report a link | 125.5 287 12 400 16 normal R12 | 74 266 14 400 20 normal R12 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | TRUST & SAFETY | Report a link | 36 982.3 12 500 16 normal R8 | 44 657 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @FORM1 | @FORM Suspicious Short Li | @FORM Report details | 555.5 469.5 16 400 24 normal R0 | 350 372 16 400 24 normal R8 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 390 | @FORM1 body | Suspicious Short Link * | Report details | 33 535.5 11 400 16.5 normal R0 | 40 497 14 400 20 normal R0 | Outside | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |
| both 390 | @FORM1 card | Suspicious Short Link * |  | 74 797.5 12 400 16 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @FORM1 button | Suspicious Short Link * | Report details | 36 982.3 12 500 16 normal R8 | 44 657 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1098 12 400 16 normal R0 | 1004.9 846 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1183 12 400 19.5 normal R0 | 39 931 12 400 19.5 normal R0 | Pass |  |
| both 390 | H2 |  | Report details | — | 28 393 18 700 28 -0.45 R0 | Single | 2,3,4 · Category-only request and real challenge slot replace personal fields and fake confirmation. |

</details>

<details><summary>/warn/test-code · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | This link was disabled fo | Review this destination | 36 355.4 30 800 36 -0.75 R0 | 36 226 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | S1 | Relaymark Trust & Safety | Review this destination | 900 0 16 400 24 normal P0 Gnormal R0 | 538 102 14 400 20 normal P48 16 Gnormal R0 | Outside | 3,4 · Host, reasons, report action and checked continuation instead of a terminal block. |
| both 1440 | S1 body | Relaymark Trust & Safety | Review this destination | 68.3 403.4 14 400 22.75 normal R0 | 40 282 14 400 20 normal R0 | Outside | 3,4 · Host, reasons, report action and checked continuation instead of a terminal block. |
| both 1440 | S1 card | Relaymark Trust & Safety | Review this destination | 97 495.6 12 400 16 normal R12 | 54 370 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | Relaymark Trust & Safety | Review this destination | 36 624.6 12 500 16 normal R8 | 44 484 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark Trust & | @HEADER Relaymark | 28 24 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER HTTP 451 Unavaila | @FOOTER Relaymark | 16 860 12 400 16 normal R0 | 484.7 640 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @HEADER1 button |  | Relaymark | — | 44 47 14 500 20 normal R8 | Single | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 body |  | Relaymark | — | 58.5 725 12 400 19.5 normal R0 | Single | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | This link was disabled fo | Review this destination | 72 284.3 30 800 36 -0.75 R0 | 36 226 30 800 36 -0.75 R0 | Outside | 3,4 · Host, reasons, report action and checked continuation instead of a terminal block. |
| both 390 | S1 | Relaymark Trust & Safety | Review this destination | 900 0 16 400 24 normal P0 Gnormal R0 | 538 102 14 400 20 normal P48 16 Gnormal R0 | Outside | 3,4 · Host, reasons, report action and checked continuation instead of a terminal block. |
| both 390 | S1 body | Relaymark Trust & Safety | Review this destination | 91 368.3 14 400 22.75 normal R0 | 40 282 14 400 20 normal R0 | Outside | 3,4 · Host, reasons, report action and checked continuation instead of a terminal block. |
| both 390 | S1 card | Relaymark Trust & Safety | Review this destination | 116.5 483.3 12 400 16 normal R12 | 54 370 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | Relaymark Trust & Safety | Review this destination | 36 631.8 12 500 16 normal R8 | 44 484 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark Trust & | @HEADER Relaymark | 28 24 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER HTTP 451 Unavaila | @FOOTER Relaymark | 32 844 12 400 16 normal R0 | 1004.9 640 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @HEADER1 button |  | Relaymark | — | 44 47 14 500 20 normal R8 | Single | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 body |  | Relaymark | — | 39 725 12 400 19.5 normal R0 | Single | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |

</details>

<details><summary>/unlock/test-code · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | This link was disabled fo | Password protected link | 36 355.4 30 800 36 -0.75 R0 | 36 150 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | S1 | Relaymark Trust & Safety | Password protected link | 900 0 16 400 24 normal P0 Gnormal R0 | 442 102 14 400 20 normal P48 16 Gnormal R0 | Outside | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 1440 | S1 body | Relaymark Trust & Safety | Password protected link | 68.3 403.4 14 400 22.75 normal R0 | 40 206 14 400 20 normal R0 | Outside | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 1440 | S1 card | Relaymark Trust & Safety | Password protected link | 97 495.6 12 400 16 normal R12 | 166 266 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S1 button | Relaymark Trust & Safety | Password protected link | 36 624.6 12 500 16 normal R8 | 44 307 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark Trust & | @HEADER Relaymark | 28 24 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER HTTP 451 Unavaila | @FOOTER Relaymark | 16 860 12 400 16 normal R0 | 484.7 544 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FORM1 |  | @FORM Link password | — | 166 266 14 400 20 normal R8 | Single | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 1440 | @FORM1 button |  | Link password | — | 44 307 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 button |  | Relaymark | — | 44 47 14 500 20 normal R8 | Single | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 body |  | Relaymark | — | 58.5 629 12 400 19.5 normal R0 | Single | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | This link was disabled fo | Password protected link | 72 284.3 30 800 36 -0.75 R0 | 36 150 30 800 36 -0.75 R0 | Outside | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 390 | S1 | Relaymark Trust & Safety | Password protected link | 900 0 16 400 24 normal P0 Gnormal R0 | 462 102 14 400 20 normal P48 16 Gnormal R0 | Outside | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 390 | S1 body | Relaymark Trust & Safety | Password protected link | 91 368.3 14 400 22.75 normal R0 | 60 206 14 400 20 normal R0 | Outside | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 390 | S1 card | Relaymark Trust & Safety | Password protected link | 116.5 483.3 12 400 16 normal R12 | 166 286 14 400 20 normal R8 | Outside | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S1 button | Relaymark Trust & Safety | Password protected link | 36 631.8 12 500 16 normal R8 | 44 327 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark Trust & | @HEADER Relaymark | 28 24 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER HTTP 451 Unavaila | @FOOTER Relaymark | 32 844 12 400 16 normal R0 | 1004.9 564 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FORM1 |  | @FORM Link password | — | 166 286 14 400 20 normal R8 | Single | 3,4 · Password entry and cooldown replace the block template. No distinct reference unlock screen. |
| both 390 | @FORM1 button |  | Link password | — | 44 327 14 500 20 normal R8 | Single | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 button |  | Relaymark | — | 44 47 14 500 20 normal R8 | Single | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 body |  | Relaymark | — | 39 649 12 400 19.5 normal R0 | Single | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |

</details>

<details><summary>/missing-page · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Page or shortlink does no | Page not found | 36 415.9 30 800 36 -0.75 R0 | 36 212 30 800 36 -0.75 R0 | Pass |  |
| both 1440 | S1 | Relaymark | 404 | 900 0 16 400 24 normal P0 Gnormal R0 | 320 102 16 400 24 normal P32 G20 R0 | Outside | 3,4 · In-page recovery links under shared navigation instead of a full-viewport shell. |
| both 1440 | S1 body | Relaymark | 404 | 68.3 463.9 14 400 22.75 normal R0 | 20 268 14 400 20 normal R0 | Outside | 3,4 · In-page recovery links under shared navigation instead of a full-viewport shell. |
| both 1440 | S1 button | Relaymark | 404 | 36 564.1 12 500 16 normal R8 | 44 308 14 500 20 normal R6 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 28 24 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark Edge Ro | @FOOTER Relaymark | 16 860 12 400 16 normal R0 | 484.7 452.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @HEADER1 button |  | Relaymark | — | 44 47 14 500 20 normal R8 | Single | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 body |  | Relaymark | — | 58.5 537.3 12 400 19.5 normal R0 | Single | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Page or shortlink does no | Page not found | 72 373.9 30 800 36 -0.75 R0 | 36 202 30 800 36 -0.75 R0 | Outside | 3,4 · In-page recovery links under shared navigation instead of a full-viewport shell. |
| both 390 | S1 | Relaymark | 404 | 900 0 16 400 24 normal P0 Gnormal R0 | 320 102 16 400 24 normal P16 G20 R0 | Outside | 3,4 · In-page recovery links under shared navigation instead of a full-viewport shell. |
| both 390 | S1 body | Relaymark | 404 | 68.3 457.9 14 400 22.75 normal R0 | 40 258 14 400 20 normal R0 | Outside | 3,4 · In-page recovery links under shared navigation instead of a full-viewport shell. |
| both 390 | S1 button | Relaymark | 404 | 36 558.1 12 500 16 normal R8 | 44 318 14 500 20 normal R6 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 28 24 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark Edge Ro | @FOOTER Relaymark | 16 860 12 400 16 normal R0 | 1004.9 422 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @HEADER1 button |  | Relaymark | — | 44 47 14 500 20 normal R8 | Single | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 body |  | Relaymark | — | 39 507 12 400 19.5 normal R0 | Single | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |

</details>

<details><summary>/terms · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Terms of Service | Terms of use | 40 290.7 36 800 40 -0.9 R0 | 40 256 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | 1. Acceptance of Terms &  | 1. Scope | 35 522.2 18 700 28 normal R0 | 35 480.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | 2. Services & Anycast Rou | 2. Sharing links | 35 813.5 18 700 28 normal R0 | 35 578.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H4 | 3. Workspaces, Account Se | 3. Responsible use | 35 1003.5 18 700 28 normal R0 | 35 676.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H5 | 4. Autonomous AI Agents & | 4. Automation | 35 1216.3 18 700 28 normal R0 | 35 808.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H6 | 5. Enforced Quotas & Fair | 5. Creating links | 35 1462.2 18 700 28 normal R0 | 35 906.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H7 | 6. Custom Domains & Intel | 6. Ownership | 35 1652.2 18 700 28 normal R0 | 35 1061.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H8 | 7. Subscriptions, Fees &  | 7. Payment | 35 1864.9 18 700 28 normal R0 | 35 1159.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H9 | 8. Suspension & Account T | 8. Suspension | 35 2110.8 18 700 28 normal R0 | 35 1257.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H10 | 9. Disclaimer of Warranti | 9. Review and availabilit | 35 2278 18 700 28 normal R0 | 35 1355 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H11 | 10. Limitation of Liabili | 10. Service limits | 35 2463.2 18 700 28 normal R0 | 35 1487.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H12 | 11. Governing Law & Dispu | 11. Disputes | 35 2692.2 18 700 28 normal R0 | 35 1585.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H13 | 12. Legal Inquiries & Ame | 12. Contact | 35 2903.3 18 700 28 normal R0 | 35 1683 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | TERMS & CONDITIONS | Terms of use | 150.5 262.7 16 400 24 normal P0 0 24 Gnormal R0 | 99.8 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S1 body | TERMS & CONDITIONS | Terms of use | 45.5 342.7 14 400 22.75 normal R0 | 22.8 308 14 400 22.75 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S2 | 1. Acceptance of Terms &  | 1. Scope | 251.4 522.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 480.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S2 body | 1. Acceptance of Terms &  |  | 68.3 569.2 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S3 | 2. Services & Anycast Rou | 2. Sharing links | 150 813.5 14 400 22.75 normal P0 Gnormal R0 | 57.8 578.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S3 body | 2. Services & Anycast Rou |  | 45.5 860.5 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S4 | 3. Workspaces, Account Se | 3. Responsible use | 172.8 1003.5 14 400 22.75 normal P0 Gnormal R0 | 92.5 676.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S4 body | 3. Workspaces, Account Se | 3. Responsible use | 68.3 1050.5 14 400 22.75 normal R0 | 45.5 723.3 14 400 22.75 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S5 | 4. Autonomous AI Agents & | 4. Automation | 205.9 1216.3 14 400 22.75 normal P0 Gnormal R0 | 57.8 808.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S5 body | 4. Autonomous AI Agents & |  | 45.5 1263.3 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S6 | 5. Enforced Quotas & Fair | 5. Creating links | 150 1462.2 14 400 22.75 normal P0 Gnormal R0 | 115.3 906.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S6 body | 5. Enforced Quotas & Fair | 5. Creating links | 68.3 1509.2 14 400 22.75 normal R0 | 68.3 953.5 14 400 22.75 normal R0 | Pass |  |
| both 1440 | S7 | 6. Custom Domains & Intel | 6. Ownership | 172.8 1652.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 1061.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S7 body | 6. Custom Domains & Intel |  | 68.3 1699.2 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S8 | 7. Subscriptions, Fees &  | 7. Payment | 205.9 1864.9 14 400 22.75 normal P0 Gnormal R0 | 57.8 1159.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S8 body | 7. Subscriptions, Fees &  |  | 45.5 1911.9 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S9 | 8. Suspension & Account T | 8. Suspension | 127.3 2110.8 14 400 22.75 normal P0 Gnormal R0 | 57.8 1257.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S9 body | 8. Suspension & Account T |  | 45.5 2157.8 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S10 | 9. Disclaimer of Warranti | 9. Review and availabilit | 145.1 2278 14 400 22.75 normal P0 Gnormal R0 | 92.5 1355 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S10 body | 9. Disclaimer of Warranti | 9. Review and availabilit | 68.3 2354.9 14 400 22.75 normal R0 | 45.5 1402 14 400 22.75 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S11 | 10. Limitation of Liabili | 10. Service limits | 189 2463.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 1487.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S11 body | 10. Limitation of Liabili |  | 68.3 2510.2 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S11 card | 10. Limitation of Liabili |  | 61.8 2590.4 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S12 | 11. Governing Law & Dispu | 11. Disputes | 171.1 2692.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 1585.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S12 body | 11. Governing Law & Dispu |  | 68.3 2739.2 14 400 22.75 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S13 | 12. Legal Inquiries & Ame | 12. Contact | 127.3 2903.3 14 400 22.75 normal P0 Gnormal R0 | 91 1683 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 1440 | S13 body | 12. Legal Inquiries & Ame | 12. Contact | 45.5 2950.3 14 400 22.75 normal R0 | 44 1730 14 400 22.75 normal R0 | Pass |  |
| both 1440 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 445.2 16 400 24 normal R0 | 53 387.8 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button | Terms of Service | Terms of use | 28 445.2 12 600 16 normal R8 | 44 387.8 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 | @NAV 01. | @NAV CONTENTS | 380 568.2 16 400 24 normal R0 | 553 480.8 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 button | 01. |  | 28 568.2 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 3167.5 12 400 16 normal R0 | 484.7 1906 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 3252.5 12 400 19.5 normal R0 | 58.5 1991 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Terms of Service | Terms of use | 36 347.8 30 800 36 -0.75 R0 | 36 256 30 800 36 -0.75 R0 | Pass |  |
| both 390 | H2 | 1. Acceptance of Terms &  | 1. Scope | 31 1100.8 16 700 24 normal R0 | 31 1162.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H3 | 2. Services & Anycast Rou | 2. Sharing links | 31 1503.1 16 700 24 normal R0 | 31 1272.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H4 | 3. Workspaces, Account Se | 3. Responsible use | 31 1773.6 16 700 24 normal R0 | 31 1382.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H5 | 4. Autonomous AI Agents & | 4. Automation | 55 2025.9 16 700 24 normal R0 | 31 1524 16 700 24 -0.4 R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | H6 | 5. Enforced Quotas & Fair | 5. Creating links | 31 2412.1 16 700 24 normal R0 | 31 1634 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H7 | 6. Custom Domains & Intel | 6. Ownership | 55 2682.6 16 700 24 normal R0 | 31 1814.5 16 700 24 -0.4 R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | H8 | 7. Subscriptions, Fees &  | 7. Payment | 31 2977.4 16 700 24 normal R0 | 31 1905 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H9 | 8. Suspension & Account T | 8. Suspension | 31 3281.1 16 700 24 normal R0 | 31 1995.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H10 | 9. Disclaimer of Warranti | 9. Review and availabilit | 31 3512.6 16 700 24 normal R0 | 31 2105.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H11 | 10. Limitation of Liabili | 10. Service limits | 31 3761.9 16 700 24 normal R0 | 31 2266.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H12 | 11. Governing Law & Dispu | 11. Disputes | 31 4034.1 16 700 24 normal R0 | 31 2376.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H13 | 12. Legal Inquiries & Ame | 12. Contact | 31 4289.4 16 700 24 normal R0 | 31 2486.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | S1 | TERMS & CONDITIONS | Terms of use | 159.5 319.8 16 400 24 normal P0 0 24 Gnormal R0 | 92.5 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S1 body | TERMS & CONDITIONS | Terms of use | 58.5 395.8 12 400 19.5 normal R0 | 19.5 304 12 400 19.5 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S2 | 1. Acceptance of Terms &  | 1. Scope | 362.3 1100.8 12 400 19.5 normal P0 Gnormal R0 | 70 1162.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S2 body | 1. Acceptance of Terms &  |  | 118.1 1143.8 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S2 card | 1. Acceptance of Terms &  |  | 79.6 1383.4 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 | 2. Services & Anycast Rou | 2. Sharing links | 230.5 1503.1 12 400 19.5 normal P0 Gnormal R0 | 70 1272.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S3 body | 2. Services & Anycast Rou |  | 78 1546.1 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S4 | 3. Workspaces, Account Se | 3. Responsible use | 212.4 1773.6 12 400 19.5 normal P0 Gnormal R0 | 101.5 1382.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S4 body | 3. Workspaces, Account Se | 3. Responsible use | 97.9 1816.6 12 400 19.5 normal R0 | 58.5 1425.5 12 400 19.5 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S5 | 4. Autonomous AI Agents & | 4. Automation | 346.1 2025.9 12 400 19.5 normal P0 Gnormal R0 | 70 1524 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S5 body | 4. Autonomous AI Agents & |  | 97.5 2092.9 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S5 card | 4. Autonomous AI Agents & |  | 79.6 2292.4 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 | 5. Enforced Quotas & Fair | 5. Creating links | 230.5 2412.1 12 400 19.5 normal P0 Gnormal R0 | 140.5 1634 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S6 body | 5. Enforced Quotas & Fair | 5. Creating links | 117 2455.1 12 400 19.5 normal R0 | 97.5 1677 12 400 19.5 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S7 | 6. Custom Domains & Intel | 6. Ownership | 254.9 2682.6 12 400 19.5 normal P0 Gnormal R0 | 50.5 1814.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S7 body | 6. Custom Domains & Intel |  | 117.4 2749.6 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S8 | 7. Subscriptions, Fees &  | 7. Payment | 263.6 2977.4 12 400 19.5 normal P0 Gnormal R0 | 50.5 1905 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S8 body | 7. Subscriptions, Fees &  |  | 58.5 3020.4 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S8 card | 7. Subscriptions, Fees &  |  | 79.6 3161.4 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S9 | 8. Suspension & Account T | 8. Suspension | 191.5 3281.1 12 400 19.5 normal P0 Gnormal R0 | 70 1995.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S9 body | 8. Suspension & Account T |  | 97.5 3324.1 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S10 | 9. Disclaimer of Warranti | 9. Review and availabilit | 209.4 3512.6 12 400 19.5 normal P0 Gnormal R0 | 121 2105.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S10 body | 9. Disclaimer of Warranti | 9. Review and availabilit | 136.5 3585.4 12 400 19.5 normal R0 | 78 2148.5 12 400 19.5 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S11 | 10. Limitation of Liabili | 10. Service limits | 232.1 3761.9 12 400 19.5 normal P0 Gnormal R0 | 70 2266.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S11 body | 10. Limitation of Liabili |  | 97.5 3804.9 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S11 card | 10. Limitation of Liabili |  | 79.6 3914.4 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S12 | 11. Governing Law & Dispu | 11. Disputes | 215.4 4034.1 12 400 19.5 normal P0 Gnormal R0 | 70 2376.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S12 body | 11. Governing Law & Dispu |  | 98.6 4077.1 12 400 19.5 normal R0 | — | Single | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S12 card | 11. Governing Law & Dispu |  | 61.8 4187.7 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S13 | 12. Legal Inquiries & Ame | 12. Contact | 173 4289.4 12 400 19.5 normal P0 Gnormal R0 | 131 2486.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | S13 body | 12. Legal Inquiries & Ame | 12. Contact | 78 4332.4 12 400 19.5 normal R0 | 88 2529.5 12 400 19.5 normal R0 | Outside | 1,2,4 · Operator template and real usage rules replace billing, jurisdiction and warranty promises. |
| both 390 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 511.3 16 400 24 normal R0 | 157 380.5 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button | Terms of Service | Terms of use | 28 511.3 12 600 16 normal R8 | 44 380.5 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 | @NAV 01. | @NAV CONTENTS | 380 634.3 16 400 24 normal R0 | 553 577.5 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 button | 01. |  | 28 634.3 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 4631.4 12 400 16 normal R0 | 1004.9 2733.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 4716.4 12 400 19.5 normal R0 | 39 2818.5 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/privacy · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Privacy Policy | Privacy notice | 40 290.7 36 800 40 -0.9 R0 | 40 256 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | 1. Data Controller Identi | 1. Operator | 35 522.2 18 700 28 normal R0 | 35 480.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | 2. Information We Collect | 2. Data we store | 35 768 18 700 28 normal R0 | 35 578.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H4 | 3. Legal Bases for Proces | 3. Purpose | 35 998.8 18 700 28 normal R0 | 35 756.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H5 | 4. IP Address Truncation  | 4. Cookies | 35 1223.5 18 700 28 normal R0 | 35 877 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H6 | 5. Subprocessors & Third- | 5. Service providers | 35 1413.5 18 700 28 normal R0 | 35 1009.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H7 | 6. International Data Tra | 6. Locations | 35 1580.8 18 700 28 normal R0 | 35 1187.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H8 | 7. Data Retention Schedul | 7. Retention | 35 1769.2 18 700 28 normal R0 | 35 1285.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H9 | 8. Data Subject Rights (G | 8. Your rights | 35 1936.4 18 700 28 normal R0 | 35 1486 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H10 | 9. Technical & Organizati | 9. Access controls | 35 2080.9 18 700 28 normal R0 | 35 1639.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H11 | 10. Data Protection Offic | 10. Privacy questions | 35 2213.4 18 700 28 normal R0 | 35 1737.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | DATA PRIVACY & GDPR | Privacy notice | 150.5 262.7 16 400 24 normal P0 0 24 Gnormal R0 | 99.8 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S1 body | DATA PRIVACY & GDPR | Privacy notice | 45.5 342.7 14 400 22.75 normal R0 | 22.8 308 14 400 22.75 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S2 | 1. Data Controller Identi | 1. Operator | 205.9 522.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 480.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S2 body | 1. Data Controller Identi |  | 45.5 569.2 14 400 22.75 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S3 | 2. Information We Collect | 2. Data we store | 190.8 768 14 400 22.75 normal P0 Gnormal R0 | 138 578.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S3 body | 2. Information We Collect | 2. Data we store | 22.8 815 14 400 22.75 normal R0 | 91 625.5 14 400 22.75 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S4 | 3. Legal Bases for Proces | 3. Purpose | 184.8 998.8 14 400 22.75 normal P0 Gnormal R0 | 80.5 756.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S4 body | 3. Legal Bases for Proces |  | 22.8 1045.8 14 400 22.75 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S5 | 4. IP Address Truncation  | 4. Cookies | 150 1223.5 14 400 22.75 normal P0 Gnormal R0 | 92.5 877 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S5 body | 4. IP Address Truncation  | 4. Cookies | 68.3 1270.5 14 400 22.75 normal R0 | 45.5 924 14 400 22.75 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S6 | 5. Subprocessors & Third- | 5. Service providers | 127.3 1413.5 14 400 22.75 normal P0 Gnormal R0 | 138 1009.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S6 body | 5. Subprocessors & Third- | 5. Service providers | 45.5 1460.5 14 400 22.75 normal R0 | 91 1056.5 14 400 22.75 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S7 | 6. International Data Tra | 6. Locations | 148.4 1580.8 14 400 22.75 normal P0 Gnormal R0 | 57.8 1187.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S7 body | 6. International Data Tra |  | 45.5 1627.8 14 400 22.75 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S8 | 7. Data Retention Schedul | 7. Retention | 127.3 1769.2 14 400 22.75 normal P0 Gnormal R0 | 160.8 1285.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S8 body | 7. Data Retention Schedul | 7. Retention | 45.5 1816.2 14 400 22.75 normal R0 | 113.8 1332.3 14 400 22.75 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S9 | 8. Data Subject Rights (G | 8. Your rights | 104.5 1936.4 14 400 22.75 normal P0 Gnormal R0 | 113.8 1486 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S9 body | 8. Data Subject Rights (G | 8. Your rights | 22.8 1983.4 14 400 22.75 normal R0 | 66.8 1533 14 400 22.75 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S10 | 9. Technical & Organizati | 9. Access controls | 92.5 2080.9 14 400 22.75 normal P0 Gnormal R0 | 57.8 1639.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S10 body | 9. Technical & Organizati |  | 45.5 2127.9 14 400 22.75 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S11 | 10. Data Protection Offic | 10. Privacy questions | 147.5 2213.4 14 400 22.75 normal P0 Gnormal R0 | 57.8 1737.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S11 body | 10. Data Protection Offic |  | 22.8 2260.4 14 400 22.75 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 1440 | S11 card | 10. Data Protection Offic |  | 65.8 2295.2 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 445.2 16 400 24 normal R0 | 53 387.8 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button | Terms of Service | Terms of use | 28 445.2 12 500 16 normal R8 | 44 387.8 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 | @NAV 01. | @NAV CONTENTS | 316 568.2 16 400 24 normal R0 | 465 480.8 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 button | 01. |  | 28 568.2 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2497.9 12 400 16 normal R0 | 484.7 1927.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2582.9 12 400 19.5 normal R0 | 58.5 2012.3 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Privacy Policy | Privacy notice | 36 347.8 30 800 36 -0.75 R0 | 36 272 30 800 36 -0.75 R0 | Pass |  |
| both 390 | H2 | 1. Data Controller Identi | 1. Operator | 31 1036.8 16 700 24 normal R0 | 31 1090.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H3 | 2. Information We Collect | 2. Data we store | 31 1359.9 16 700 24 normal R0 | 31 1200.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H4 | 3. Legal Bases for Proces | 3. Purpose | 55 1707.3 16 700 24 normal R0 | 31 1439.5 16 700 24 -0.4 R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | H5 | 4. IP Address Truncation  | 4. Cookies | 55 2033.3 16 700 24 normal R0 | 31 1569 16 700 24 -0.4 R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | H6 | 5. Subprocessors & Third- | 5. Service providers | 31 2308.7 16 700 24 normal R0 | 31 1730 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H7 | 6. International Data Tra | 6. Locations | 31 2540.2 16 700 24 normal R0 | 31 1988.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H8 | 7. Data Retention Schedul | 7. Retention | 31 2792.8 16 700 24 normal R0 | 31 2098.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H9 | 8. Data Subject Rights (G | 8. Your rights | 31 3024.3 16 700 24 normal R0 | 31 2396 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H10 | 9. Technical & Organizati | 9. Access controls | 31 3237.3 16 700 24 normal R0 | 31 2601 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H11 | 10. Data Protection Offic | 10. Privacy questions | 31 3398.3 16 700 24 normal R0 | 31 2711 16 700 24 -0.4 R0 | Pass |  |
| both 390 | S1 | DATA PRIVACY & GDPR | Privacy notice | 159.5 319.8 16 400 24 normal P0 0 24 Gnormal R0 | 92.5 272 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S1 body | DATA PRIVACY & GDPR | Privacy notice | 58.5 395.8 12 400 19.5 normal R0 | 19.5 320 12 400 19.5 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S2 | 1. Data Controller Identi | 1. Operator | 283.1 1036.8 12 400 19.5 normal P0 Gnormal R0 | 70 1090.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S2 body | 1. Data Controller Identi |  | 58.5 1079.8 12 400 19.5 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S2 card | 1. Data Controller Identi |  | 79.6 1240.3 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 | 2. Information We Collect | 2. Data we store | 307.4 1359.9 12 400 19.5 normal P0 Gnormal R0 | 199 1200.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S3 body | 2. Information We Collect | 2. Data we store | 19.5 1402.9 12 400 19.5 normal R0 | 156 1243.5 12 400 19.5 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S4 | 3. Legal Bases for Proces | 3. Purpose | 286 1707.3 12 400 19.5 normal P0 Gnormal R0 | 89.5 1439.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S4 body | 3. Legal Bases for Proces |  | 39 1774.3 12 400 19.5 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S5 | 4. IP Address Truncation  | 4. Cookies | 235.4 2033.3 12 400 19.5 normal P0 Gnormal R0 | 121 1569 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S5 body | 4. IP Address Truncation  | 4. Cookies | 117.4 2100.3 12 400 19.5 normal R0 | 78 1612 12 400 19.5 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S6 | 5. Subprocessors & Third- | 5. Service providers | 191.5 2308.7 12 400 19.5 normal P0 Gnormal R0 | 218.5 1730 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S6 body | 5. Subprocessors & Third- | 5. Service providers | 78 2351.7 12 400 19.5 normal R0 | 175.5 1773 12 400 19.5 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S7 | 6. International Data Tra | 6. Locations | 212.6 2540.2 12 400 19.5 normal P0 Gnormal R0 | 70 1988.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S7 body | 6. International Data Tra |  | 78 2583.2 12 400 19.5 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S7 card | 6. International Data Tra |  | 79.6 2673.2 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S8 | 7. Data Retention Schedul | 7. Retention | 191.5 2792.8 12 400 19.5 normal P0 Gnormal R0 | 257.5 2098.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S8 body | 7. Data Retention Schedul | 7. Retention | 78 2835.8 12 400 19.5 normal R0 | 214.5 2141.5 12 400 19.5 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S9 | 8. Data Subject Rights (G | 8. Your rights | 173 3024.3 12 400 19.5 normal P0 Gnormal R0 | 165 2396 12 400 19.5 normal P0 Gnormal R0 | Pass |  |
| both 390 | S9 body | 8. Data Subject Rights (G | 8. Your rights | 58.5 3067.3 12 400 19.5 normal R0 | 122 2439 12 400 19.5 normal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S10 | 9. Technical & Organizati | 9. Access controls | 121 3237.3 12 400 19.5 normal P0 Gnormal R0 | 70 2601 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S10 body | 9. Technical & Organizati |  | 78 3280.3 12 400 19.5 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S11 | 10. Data Protection Offic | 10. Privacy questions | 176 3398.3 12 400 19.5 normal P0 Gnormal R0 | 50.5 2711 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S11 body | 10. Data Protection Offic |  | 19.5 3441.3 12 400 19.5 normal R0 | — | Single | 1,4 · Actual storage and retention replace jurisdictional guarantees and fictional contacts. |
| both 390 | S11 card | 10. Data Protection Offic |  | 101.5 3472.8 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 511.3 16 400 24 normal R0 | 157 396.5 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button | Terms of Service | Terms of use | 28 511.3 12 500 16 normal R8 | 44 396.5 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 | @NAV 01. | @NAV CONTENTS | 316 634.3 16 400 24 normal R0 | 465 593.5 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 button | 01. |  | 28 634.3 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3743.3 12 400 16 normal R0 | 1004.9 2877.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3828.3 12 400 19.5 normal R0 | 39 2962.5 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/cookies · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Cookie Policy | Cookies and local storage | 40 290.7 36 800 40 -0.9 R0 | 40 256 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | 1. Zero Tracking on Redir | 1. Redirects | 35 522.2 18 700 28 normal R0 | 35 480.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | 2. Dashboard & Session St | 2. Sign-in | 35 760 18 700 28 normal R0 | 35 578.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H4 | 3. Technical Cookie & Sto | 3. Theme | 35 956 18 700 28 normal R0 | 35 699 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H5 | 4. Third-Party Cookies (S | 4. Third parties | 35 1421.5 18 700 28 normal R0 | 35 796.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H6 | 5. Managing Browser Prefe | 5. Your controls | 35 1611.5 18 700 28 normal R0 | 35 917.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H7 | 6. Legal Compliance & Fut | 6. Changes | 35 1801.5 18 700 28 normal R0 | 35 1015 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | COOKIE DISCLOSURE & EPRIV | Cookies and local storage | 150.5 262.7 16 400 24 normal P0 0 24 Gnormal R0 | 99.8 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S1 body | COOKIE DISCLOSURE & EPRIV | Cookies and local storage | 45.5 342.7 14 400 22.75 normal R0 | 22.8 308 14 400 22.75 normal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S2 | 1. Zero Tracking on Redir | 1. Redirects | 197.9 522.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 480.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S2 body | 1. Zero Tracking on Redir |  | 39.4 606.2 12 400 19.5 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S2 card | 1. Zero Tracking on Redir |  | 93.4 569.2 14 400 22.75 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S3 | 2. Dashboard & Session St | 2. Sign-in | 156 760 14 400 22.75 normal P0 Gnormal R0 | 80.5 578.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S3 body | 2. Dashboard & Session St |  | 45.5 807 14 400 22.75 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S4 | 3. Technical Cookie & Sto | 3. Theme | 425.5 956 14 400 22.75 normal P0 Gnormal R0 | 57.8 699 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S4 body | 3. Technical Cookie & Sto |  | 16 1007 12 400 16 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S4 card | 3. Technical Cookie & Sto |  | 342.5 1039 14 400 22.75 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S5 | 4. Third-Party Cookies (S | 4. Third parties | 150 1421.5 14 400 22.75 normal P0 Gnormal R0 | 80.5 796.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S5 body | 4. Third-Party Cookies (S |  | 45.5 1468.5 14 400 22.75 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S6 | 5. Managing Browser Prefe | 5. Your controls | 150 1611.5 14 400 22.75 normal P0 Gnormal R0 | 57.8 917.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S6 body | 5. Managing Browser Prefe |  | 45.5 1658.5 14 400 22.75 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S7 | 6. Legal Compliance & Fut | 6. Changes | 148.4 1801.5 14 400 22.75 normal P0 Gnormal R0 | 57.8 1015 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | S7 body | 6. Legal Compliance & Fut |  | 45.5 1848.5 14 400 22.75 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 445.2 16 400 24 normal R0 | 53 387.8 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button | Terms of Service | Terms of use | 28 445.2 12 500 16 normal R8 | 44 387.8 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 | @NAV 01. | @NAV CONTENTS | 188 568.2 16 400 24 normal R0 | 289 480.8 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 button | 01. |  | 28 568.2 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @TABLE1 | @TABLE IDENTIFIER	PROVIDE |  | 340.5 1040 12 400 16 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2086.9 12 400 16 normal R0 | 484.7 1204.8 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2171.9 12 400 19.5 normal R0 | 58.5 1289.8 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Cookie Policy | Cookies and local storage | 36 371.8 30 800 36 -0.75 R0 | 72 256 30 800 36 -0.75 R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | H2 | 1. Zero Tracking on Redir | 1. Redirects | 31 932.8 16 700 24 normal R0 | 31 934.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H3 | 2. Dashboard & Session St | 2. Sign-in | 31 1238.2 16 700 24 normal R0 | 31 1044.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H4 | 3. Technical Cookie & Sto | 3. Theme | 31 1515.8 16 700 24 normal R0 | 31 1193.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H5 | 4. Third-Party Cookies (S | 4. Third parties | 31 2217.3 16 700 24 normal R0 | 31 1303.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H6 | 5. Managing Browser Prefe | 5. Your controls | 31 2448.8 16 700 24 normal R0 | 31 1433 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H7 | 6. Legal Compliance & Fut | 6. Changes | 31 2680.3 16 700 24 normal R0 | 31 1543 16 700 24 -0.4 R0 | Pass |  |
| both 390 | S1 | COOKIE DISCLOSURE & EPRIV | Cookies and local storage | 183.5 319.8 16 400 24 normal P0 0 24 Gnormal R0 | 128.5 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S1 body | COOKIE DISCLOSURE & EPRIV | Cookies and local storage | 58.5 419.8 12 400 19.5 normal R0 | 19.5 340 12 400 19.5 normal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S2 | 1. Zero Tracking on Redir | 1. Redirects | 265.4 932.8 12 400 19.5 normal P0 Gnormal R0 | 70 934.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S2 body | 1. Zero Tracking on Redir |  | 97.9 1012.8 12 400 19.5 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S2 card | 1. Zero Tracking on Redir |  | 151.9 975.8 12 400 19.5 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S3 | 2. Dashboard & Session St | 2. Sign-in | 237.6 1238.2 12 400 19.5 normal P0 Gnormal R0 | 109 1044.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S3 body | 2. Dashboard & Session St |  | 59.3 1281.2 12 400 19.5 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S4 | 3. Technical Cookie & Sto | 3. Theme | 661.5 1515.8 12 400 19.5 normal P0 Gnormal R0 | 70 1193.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S4 body | 3. Technical Cookie & Sto |  | 32 1562.8 12 400 16 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S4 card | 3. Technical Cookie & Sto |  | 566.5 1610.8 12 400 19.5 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S5 | 4. Third-Party Cookies (S | 4. Third parties | 191.5 2217.3 12 400 19.5 normal P0 Gnormal R0 | 89.5 1303.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S5 body | 4. Third-Party Cookies (S |  | 78 2260.3 12 400 19.5 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S6 | 5. Managing Browser Prefe | 5. Your controls | 191.5 2448.8 12 400 19.5 normal P0 Gnormal R0 | 70 1433 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S6 body | 5. Managing Browser Prefe |  | 78 2491.8 12 400 19.5 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S7 | 6. Legal Compliance & Fut | 6. Changes | 193.1 2680.3 12 400 19.5 normal P0 Gnormal R0 | 70 1543 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S7 body | 6. Legal Compliance & Fut |  | 58.5 2723.3 12 400 19.5 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | S7 card | 6. Legal Compliance & Fut |  | 79.6 2793.8 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 535.3 16 400 24 normal R0 | 157 416.5 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button | Terms of Service | Terms of use | 28 535.3 12 500 16 normal R8 | 44 416.5 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 | @NAV 01. | @NAV CONTENTS | 188 658.3 16 400 24 normal R0 | 289 613.5 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 button | 01. |  | 28 658.3 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @TABLE1 | @TABLE IDENTIFIER	PROVIDE |  | 564.5 1611.8 12 400 16 normal R0 | — | Single | 1,4 · Session cookies and theme preference replace fictional billing and tracking inventory. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3042.4 12 400 16 normal R0 | 1004.9 1729 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3127.4 12 400 19.5 normal R0 | 39 1814 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/aup · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Acceptable Use Policy (AU | Acceptable use | 40 290.7 36 800 40 -0.9 R0 | 40 256 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | 1. Purpose & Scope of Pol | 1. Scope | 35 522.2 18 700 28 normal R0 | 35 480.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | 2. Strictly Prohibited Co | 2. Your destinations | 35 712.2 18 700 28 normal R0 | 35 578.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H4 | 3. Autonomous AI Agents & | 3. Automation | 35 1134.5 18 700 28 normal R0 | 35 676.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H5 | 4. Automated Scanning & T | 4. Safety checks | 35 1359.3 18 700 28 normal R0 | 35 774 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H6 | 5. Immediate Takedown & S | 5. Takedowns | 35 1613.5 18 700 28 normal R0 | 35 871.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H7 | 6. Abuse Reporting & Take | 6. Reporting | 35 1844.3 18 700 28 normal R0 | 35 992.3 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H8 | 7. Customer Responsibilit | 7. Your responsibility | 35 2011.5 18 700 28 normal R0 | 35 1090 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | ACCEPTABLE USE & ABUSE PO | Acceptable use | 150.5 262.7 16 400 24 normal P0 0 24 Gnormal R0 | 99.8 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S1 body | ACCEPTABLE USE & ABUSE PO | Acceptable use | 45.5 342.7 14 400 22.75 normal R0 | 22.8 308 14 400 22.75 normal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S2 | 1. Purpose & Scope of Pol | 1. Scope | 150 522.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 480.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S2 body | 1. Purpose & Scope of Pol |  | 45.5 569.2 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S3 | 2. Strictly Prohibited Co | 2. Your destinations | 382.4 712.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 578.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S3 body | 2. Strictly Prohibited Co |  | 22.8 759.2 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S4 | 3. Autonomous AI Agents & | 3. Automation | 184.8 1134.5 14 400 22.75 normal P0 Gnormal R0 | 57.8 676.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S4 body | 3. Autonomous AI Agents & |  | 45.5 1181.5 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S5 | 4. Automated Scanning & T | 4. Safety checks | 214.3 1359.3 14 400 22.75 normal P0 Gnormal R0 | 57.8 774 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S5 body | 4. Automated Scanning & T |  | 45.5 1406.3 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S5 card | 4. Automated Scanning & T |  | 77.8 1467.8 14 400 22.75 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S6 | 5. Immediate Takedown & S | 5. Takedowns | 190.8 1613.5 14 400 22.75 normal P0 Gnormal R0 | 80.5 871.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S6 body | 5. Immediate Takedown & S |  | 22.8 1660.5 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S7 | 6. Abuse Reporting & Take | 6. Reporting | 127.3 1844.3 14 400 22.75 normal P0 Gnormal R0 | 57.8 992.3 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S7 body | 6. Abuse Reporting & Take |  | 45.5 1891.3 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S8 | 7. Customer Responsibilit | 7. Your responsibility | 148.4 2011.5 14 400 22.75 normal P0 Gnormal R0 | 57.8 1090 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | S8 body | 7. Customer Responsibilit |  | 45.5 2058.5 14 400 22.75 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 1440 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 445.2 16 400 24 normal R0 | 53 387.8 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button | Terms of Service | Terms of use | 28 445.2 12 500 16 normal R8 | 44 387.8 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 | @NAV 01. | @NAV CONTENTS | 220 568.2 16 400 24 normal R0 | 333 480.8 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 button | 01. |  | 28 568.2 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2296.9 12 400 16 normal R0 | 484.7 1279.8 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2381.9 12 400 19.5 normal R0 | 58.5 1364.8 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Acceptable Use Policy (AU | Acceptable use | 72 371.8 30 800 36 -0.75 R0 | 36 256 30 800 36 -0.75 R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | H2 | 1. Purpose & Scope of Pol | 1. Scope | 31 1000.8 16 700 24 normal R0 | 31 942.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H3 | 2. Strictly Prohibited Co | 2. Your destinations | 31 1271.3 16 700 24 normal R0 | 31 1052.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H4 | 3. Autonomous AI Agents & | 3. Automation | 55 1907.8 16 700 24 normal R0 | 31 1162.5 16 700 24 -0.4 R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | H5 | 4. Automated Scanning & T | 4. Safety checks | 31 2272.8 16 700 24 normal R0 | 31 1272.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H6 | 5. Immediate Takedown & S | 5. Takedowns | 31 2677.9 16 700 24 normal R0 | 31 1382.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H7 | 6. Abuse Reporting & Take | 6. Reporting | 31 3024.9 16 700 24 normal R0 | 31 1512 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H8 | 7. Customer Responsibilit | 7. Your responsibility | 31 3257.4 16 700 24 normal R0 | 31 1622 16 700 24 -0.4 R0 | Pass |  |
| both 390 | S1 | ACCEPTABLE USE & ABUSE PO | Acceptable use | 219.5 319.8 16 400 24 normal P0 0 24 Gnormal R0 | 92.5 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S1 body | ACCEPTABLE USE & ABUSE PO | Acceptable use | 58.5 455.8 12 400 19.5 normal R0 | 19.5 304 12 400 19.5 normal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S2 | 1. Purpose & Scope of Pol | 1. Scope | 230.5 1000.8 12 400 19.5 normal P0 Gnormal R0 | 70 942.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S2 body | 1. Purpose & Scope of Pol |  | 78 1043.8 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S3 | 2. Strictly Prohibited Co | 2. Your destinations | 596.5 1271.3 12 400 19.5 normal P0 Gnormal R0 | 70 1052.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S3 body | 2. Strictly Prohibited Co |  | 39 1314.3 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S3 card | 2. Strictly Prohibited Co |  | 79.6 1788.2 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 | 3. Autonomous AI Agents & | 3. Automation | 325 1907.8 12 400 19.5 normal P0 Gnormal R0 | 70 1162.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S4 body | 3. Autonomous AI Agents & |  | 78 1974.8 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S5 | 4. Automated Scanning & T | 4. Safety checks | 365.1 2272.8 12 400 19.5 normal P0 Gnormal R0 | 70 1272.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S5 body | 4. Automated Scanning & T |  | 58.5 2315.8 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S5 card | 4. Automated Scanning & T |  | 59.9 2390.3 12 400 19.5 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S6 | 5. Immediate Takedown & S | 5. Takedowns | 307 2677.9 12 400 19.5 normal P0 Gnormal R0 | 89.5 1382.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S6 body | 5. Immediate Takedown & S |  | 58.5 2720.9 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S7 | 6. Abuse Reporting & Take | 6. Reporting | 192.5 3024.9 12 400 19.5 normal P0 Gnormal R0 | 70 1512 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S7 body | 6. Abuse Reporting & Take |  | 79 3067.9 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S8 | 7. Customer Responsibilit | 7. Your responsibility | 232.1 3257.4 12 400 19.5 normal P0 Gnormal R0 | 70 1622 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S8 body | 7. Customer Responsibilit |  | 97.5 3300.4 12 400 19.5 normal R0 | — | Single | 1,4 · Actual restrictions and review procedures replace invented takedown deadlines. |
| both 390 | S8 card | 7. Customer Responsibilit |  | 79.6 3409.9 11 400 17.875 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 571.3 16 400 24 normal R0 | 157 380.5 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button | Terms of Service | Terms of use | 28 571.3 12 500 16 normal R8 | 44 380.5 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 | @NAV 01. | @NAV CONTENTS | 220 694.3 16 400 24 normal R0 | 333 577.5 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 button | 01. |  | 28 694.3 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3658.6 12 400 16 normal R0 | 1004.9 1808 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3743.6 12 400 19.5 normal R0 | 39 1893 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/subprocessors · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Third-Party Subprocessors | Subprocessors | 40 290.7 36 800 40 -0.9 R0 | 40 256 36 800 40 -0.9 R0 | Pass |  |
| both 1440 | H2 | 1. Third-Party Subprocess | 1. Overview | 35 522.2 18 700 28 normal R0 | 35 480.8 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H3 | 2. Authorized Subprocesso | 2. Hosting and storage | 28 712.2 18 700 28 normal R0 | 35 578.5 18 700 28 -0.45 R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | H4 | 3. Security Vetting & Due | 3. Security and monitorin | 35 1457.5 18 700 28 normal R0 | 35 927 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H5 | 4. 30-Day Notice & Object | 4. Optional services | 35 1688.3 18 700 28 normal R0 | 35 1047.5 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | H6 | 5. Subprocessor Notificat | 5. Deployment differences | 35 1878.3 18 700 28 normal R0 | 35 1168 18 700 28 -0.45 R0 | Pass |  |
| both 1440 | S1 | SUBPROCESSOR REGISTRY & D | Subprocessors | 150.5 262.7 16 400 24 normal P0 0 24 Gnormal R0 | 99.8 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S1 body | SUBPROCESSOR REGISTRY & D | Subprocessors | 45.5 342.7 14 400 22.75 normal R0 | 22.8 308 14 400 22.75 normal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S2 | 1. Third-Party Subprocess | 1. Overview | 150 522.2 14 400 22.75 normal P0 Gnormal R0 | 57.8 480.8 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S2 body | 1. Third-Party Subprocess |  | 45.5 569.2 14 400 22.75 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S3 | 2. Authorized Subprocesso | 2. Hosting and storage | 705.4 712.2 14 400 22.75 normal P0 Gnormal R0 | 308.5 578.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S3 body | 2. Authorized Subprocesso |  | 16 763.2 12 400 16 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S3 card | 2. Authorized Subprocesso |  | 562.5 795.2 14 400 22.75 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | S4 | 3. Security Vetting & Due | 3. Security and monitorin | 190.8 1457.5 14 400 22.75 normal P0 Gnormal R0 | 80.5 927 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S4 body | 3. Security Vetting & Due |  | 22.8 1504.5 14 400 22.75 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S5 | 4. 30-Day Notice & Object | 4. Optional services | 150 1688.3 14 400 22.75 normal P0 Gnormal R0 | 80.5 1047.5 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S5 body | 4. 30-Day Notice & Object |  | 45.5 1735.3 14 400 22.75 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S6 | 5. Subprocessor Notificat | 5. Deployment differences | 151.6 1878.3 14 400 22.75 normal P0 Gnormal R0 | 57.8 1168 14 400 22.75 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S6 body | 5. Subprocessor Notificat |  | 22.8 1925.3 14 400 22.75 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | S6 card | 5. Subprocessor Notificat |  | 69.9 1960 14 400 22.75 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 1440 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 445.2 16 400 24 normal R0 | 53 387.8 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV1 button | Terms of Service | Terms of use | 28 445.2 12 500 16 normal R8 | 44 387.8 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 | @NAV 01. | @NAV CONTENTS | 156 568.2 16 400 24 normal R0 | 245 480.8 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @NAV2 button | 01. |  | 28 568.2 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 1440 | @TABLE1 | @TABLE VENDOR	PURPOSE	DAT | @TABLE Provider	Role | 560.5 796.2 12 400 16 normal R0 | 261.5 625.5 14 400 22.75 normal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 2166.9 12 400 16 normal R0 | 484.7 1357.8 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 2251.9 12 400 19.5 normal R0 | 58.5 1442.8 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Third-Party Subprocessors | Subprocessors | 72 371.8 30 800 36 -0.75 R0 | 36 256 30 800 36 -0.75 R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | H2 | 1. Third-Party Subprocess | 1. Overview | 31 936.8 16 700 24 normal R0 | 31 854.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H3 | 2. Authorized Subprocesso | 2. Hosting and storage | 24 1187.8 16 700 24 normal R0 | 31 964.5 16 700 24 -0.4 R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | H4 | 3. Security Vetting & Due | 3. Security and monitorin | 31 2763.6 16 700 24 normal R0 | 31 1309 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H5 | 4. 30-Day Notice & Object | 4. Optional services | 31 3071.6 16 700 24 normal R0 | 31 1438.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | H6 | 5. Subprocessor Notificat | 5. Deployment differences | 31 3323.6 16 700 24 normal R0 | 31 1587.5 16 700 24 -0.4 R0 | Pass |  |
| both 390 | S1 | SUBPROCESSOR REGISTRY & D | Subprocessors | 219.5 319.8 16 400 24 normal P0 0 24 Gnormal R0 | 92.5 256 16 400 24 normal P0 0 24 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S1 body | SUBPROCESSOR REGISTRY & D | Subprocessors | 58.5 455.8 12 400 19.5 normal R0 | 19.5 304 12 400 19.5 normal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S2 | 1. Third-Party Subprocess | 1. Overview | 211 936.8 12 400 19.5 normal P0 Gnormal R0 | 70 854.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S2 body | 1. Third-Party Subprocess |  | 58.5 979.8 12 400 19.5 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S3 | 2. Authorized Subprocesso | 2. Hosting and storage | 1535.8 1187.8 12 400 19.5 normal P0 Gnormal R0 | 304.5 964.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S3 body | 2. Authorized Subprocesso |  | 48 1258.8 12 400 16 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S3 card | 2. Authorized Subprocesso |  | 1323 1322.8 12 400 19.5 normal R8 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | S4 | 3. Security Vetting & Due | 3. Security and monitorin | 268 2763.6 12 400 19.5 normal P0 Gnormal R0 | 89.5 1309 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S4 body | 3. Security Vetting & Due |  | 39 2806.6 12 400 19.5 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S5 | 4. 30-Day Notice & Object | 4. Optional services | 212 3071.6 12 400 19.5 normal P0 Gnormal R0 | 109 1438.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S5 body | 4. 30-Day Notice & Object |  | 58.5 3114.6 12 400 19.5 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S6 | 5. Subprocessor Notificat | 5. Deployment differences | 205.9 3323.6 12 400 19.5 normal P0 Gnormal R0 | 89.5 1587.5 12 400 19.5 normal P0 Gnormal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S6 body | 5. Subprocessor Notificat |  | 39 3366.6 12 400 19.5 normal R0 | — | Single | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | S6 card | 5. Subprocessor Notificat |  | 111.9 3417.6 12 400 19.5 normal R12 | — | Single | 3,4 · Local bordered surface sizes to its real contents and controls. |
| both 390 | @NAV1 | @NAV Terms of Service | @NAV Terms of use | 28 571.3 16 400 24 normal R0 | 157 380.5 16 400 24 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV1 button | Terms of Service | Terms of use | 28 571.3 12 500 16 normal R8 | 44 380.5 12 500 16 normal R8 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 | @NAV 01. | @NAV CONTENTS | 156 694.3 16 400 24 normal R0 | 245 577.5 12 400 16 normal R0 | Outside | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @NAV2 button | 01. |  | 28 694.3 12 400 16 normal R4 | — | Single | 2,3,4 · Real destination list with keyboard targets and wrapping. |
| both 390 | @TABLE1 | @TABLE VENDOR	PURPOSE	DAT | @TABLE Provider	Role | 1321 1323.8 12 400 16 normal R0 | 261.5 1007.5 12 400 19.5 normal R0 | Outside | 1,2 · Real provider inventory and optional processing replace contract and notification promises. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 3698.4 12 400 16 normal R0 | 1004.9 1793 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 3783.4 12 400 19.5 normal R0 | 39 1878 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/blog/shared-limits · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Achieving Sub-12ms Edge R | Why quick links share a g | 90 189 36 800 45 -0.9 R0 | 40 250 36 800 40 -0.9 R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 1440 | S1 | Back to all engineering a | Back to blog | 748.3 113 16 400 24 normal P0 Gnormal R0 | 739.3 102 16 400 24 normal P48 24 Gnormal R0 | Pass |  |
| both 1440 | S1 body | Back to all engineering a | Back to blog | 45.5 291 14 400 22.75 normal R0 | 20 306 14 400 20 normal R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 1440 | S1 button | Back to all engineering a | Back to blog | 16 113 12 400 16 normal R0 | 44 342 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 909.3 12 400 16 normal R0 | 484.7 841.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 994.3 12 400 19.5 normal R0 | 58.5 926.3 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Achieving Sub-12ms Edge R | Why quick links share a g | 90 189 24 800 30 -0.6 R0 | 64 250 24 800 32 -0.6 R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 390 | S1 | Back to all engineering a | Back to blog | 972.5 113 16 400 24 normal P0 Gnormal R0 | 965.3 102 16 400 24 normal P48 16 Gnormal R0 | Pass |  |
| both 390 | S1 body | Back to all engineering a | Back to blog | 91 291 14 400 22.75 normal R0 | 40 330 14 400 20 normal R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 390 | S1 button | Back to all engineering a | Back to blog | 16 113 12 400 16 normal R0 | 44 386 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1133.5 12 400 16 normal R0 | 1004.9 1067.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1218.5 12 400 19.5 normal R0 | 39 1152.3 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/blog/pausing-writes · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Achieving Sub-12ms Edge R | How we pause writes witho | 90 189 36 800 45 -0.9 R0 | 40 250 36 800 40 -0.9 R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 1440 | S1 | Back to all engineering a | Back to blog | 748.3 113 16 400 24 normal P0 Gnormal R0 | 739.3 102 16 400 24 normal P48 24 Gnormal R0 | Pass |  |
| both 1440 | S1 body | Back to all engineering a | Back to blog | 45.5 291 14 400 22.75 normal R0 | 20 306 14 400 20 normal R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 1440 | S1 button | Back to all engineering a | Back to blog | 16 113 12 400 16 normal R0 | 44 342 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 909.3 12 400 16 normal R0 | 484.7 841.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 994.3 12 400 19.5 normal R0 | 58.5 926.3 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Achieving Sub-12ms Edge R | How we pause writes witho | 90 189 24 800 30 -0.6 R0 | 64 250 24 800 32 -0.6 R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 390 | S1 | Back to all engineering a | Back to blog | 972.5 113 16 400 24 normal P0 Gnormal R0 | 942.5 102 16 400 24 normal P48 16 Gnormal R0 | Pass |  |
| both 390 | S1 body | Back to all engineering a | Back to blog | 91 291 14 400 22.75 normal R0 | 40 330 14 400 20 normal R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 390 | S1 button | Back to all engineering a | Back to blog | 16 113 12 400 16 normal R0 | 44 386 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1133.5 12 400 16 normal R0 | 1004.9 1044.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1218.5 12 400 19.5 normal R0 | 39 1129.5 12 400 19.5 normal R0 | Pass |  |

</details>

<details><summary>/blog/agent-labels · measurements</summary>

| View | Slot | Reference | App | Reference px | App px | Result | Explanation |
|---|---|---|---|---|---|---|---|
| both 1440 | H1 | Achieving Sub-12ms Edge R | How we tell an API call f | 90 189 36 800 45 -0.9 R0 | 40 250 36 800 40 -0.9 R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 1440 | S1 | Back to all engineering a | Back to blog | 748.3 113 16 400 24 normal P0 Gnormal R0 | 739.3 102 16 400 24 normal P48 24 Gnormal R0 | Pass |  |
| both 1440 | S1 body | Back to all engineering a | Back to blog | 45.5 291 14 400 22.75 normal R0 | 20 306 14 400 20 normal R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 1440 | S1 button | Back to all engineering a | Back to blog | 16 113 12 400 16 normal R0 | 44 342 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 1440 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 1440 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 1440 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 384.6 909.3 12 400 16 normal R0 | 484.7 841.3 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 1440 | @FOOTER1 body | Relaymark | Relaymark | 78 994.3 12 400 19.5 normal R0 | 58.5 926.3 12 400 19.5 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | H1 | Achieving Sub-12ms Edge R | How we tell an API call f | 90 189 24 800 30 -0.6 R0 | 64 250 24 800 32 -0.6 R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 390 | S1 | Back to all engineering a | Back to blog | 972.5 113 16 400 24 normal P0 Gnormal R0 | 922.5 102 16 400 24 normal P48 16 Gnormal R0 | Pass |  |
| both 390 | S1 body | Back to all engineering a | Back to blog | 91 291 14 400 22.75 normal R0 | 20 330 14 400 20 normal R0 | Outside | 1,4 · Sourced article and copy action replace the fictional author, time and body. |
| both 390 | S1 button | Back to all engineering a | Back to blog | 16 113 12 400 16 normal R0 | 44 366 14 500 20 normal R8 | Outside | 3,4 · Keyboard target and existing accessible controls. |
| both 390 | @HEADER1 | @HEADER Relaymark | @HEADER Relaymark | 65 0 16 400 24 normal R0 | 65 37 16 400 24 normal R0 | Pass |  |
| both 390 | @HEADER1 button | Relaymark | Relaymark | 40 12 16 400 24 normal R8 | 44 47 14 500 20 normal R8 | Outside | 3,4 · Session slot, actual navigation and 44px keyboard controls. |
| both 390 | @FOOTER1 | @FOOTER Relaymark | @FOOTER Relaymark | 768.8 1133.5 12 400 16 normal R0 | 1004.9 1024.5 12 400 16 normal R0 | Outside | 1,3,4 · Actual destinations, hosting note and accessible link spacing. |
| both 390 | @FOOTER1 body | Relaymark | Relaymark | 39 1218.5 12 400 19.5 normal R0 | 39 1109.5 12 400 19.5 normal R0 | Pass |  |

</details>

## 15.14e — Public readiness

At d3bece7 the app had root and global error boundaries, root and bio missing pages and no segment loading files. The demo description, undated sitemap and absent manifest, JSON-LD and security.txt were confirmed. Existing catalog metadata now uses page-first titles with an absolute homepage title. The exact robots allowlist is unchanged. The committed catalog and publication dates come from 1d80195. The contact handler uses the configured mailbox or the abuse page. See [web measurements](web-performance.md) for the production comparison, budgets and fixture instructions.

### Second comparison

The checked-in `scripts/fidelity/measure.mjs` targets app screens. Ran a temporary copy pointing at Docs and Pricing with its package lookup relocated and its comparator unchanged. The same-text rule compares height within 8% and exact font size and weight. Across both themes at 390 and 1440 px the results were:

| Page | Comparable passes before → after | Different/empty before → after | Unpaired before → after | Outside comparable tolerance |
|---|---|---|---|---|
| Docs | 2/2 → 26/26 | 58 → 34 | 16 → 8 | 0 → 0 |
| Pricing | 26/26 → 26/26 | 6 → 6 | 40 → 40 | 0 → 0 |

The broader historical public probe grid includes unlike text. Repeated locally with the earlier reference captures and a scratch runner. **Docs 36/120 → 62/128. Pricing 50/108 → 68/108.** Pair counts can change with structure. Docs changed section typography, navigation and spacing. Pricing changed the plan descriptions and card layout. Neither comparison proves pixel parity.

Remaining broader probes grouped across themes and widths (S is the section in document order):

| Probe | Reason retained |
|---|---|
| Both @HEADER1 button | Keep the focusable brand and phone disclosure with accessible targets. |
| Both @FOOTER1 and body | Real legal and contact navigation wraps differently. Keep readable brand text. |
| Docs @NAV1 and button | The on-page navigation label precedes section anchors, shifting the first paired control. |
| Docs S1, body, button, card | The numbered quickstart includes runnable instructions and a copy control with room for focus. |
| Docs S2 and card | Explain mutually exclusive credentials and the 400 response on narrow screens. |
| Docs S3 and card | Document available API operations in place of speculative SDK content. |
| Docs S4 button and card | Keep the local MCP configuration and its copy action usable. |
| Docs S5, body and card | Real Free limits wrap on mobile. |
| Docs S6 and card | Keep recovery instructions alongside the status codes. |
| Pricing S1 | No purchasable billing interval selector. |
| Pricing S2 and button | Free has an availability label and a working action. |
| Pricing S3 | No popularity claim or purchase flow for Pro. |
| Pricing S4 | Team has no active checkout. |
| Pricing S5, body, card and @TABLE1 | The comparison includes real per-workspace and import limits, with wrapping labels. |
| Pricing S6, body and card | FAQ answers address current quota behavior and unavailable upgrades. |

### Selected copy changes

| Location | Before | After | Reason |
|---|---|---|---|
| Root title | Relaymark \| Links with clarity | Relaymark \| Short links and click analytics | Name the task. |
| Features | Core Infrastructure Capabilities | Tools for sharing and managing links | Describe the user benefit. |
| Security | Controls, with clear boundaries. | How we protect your links | Explain the purpose. |
| Contact | Contact the operator. | Contact Relaymark | Use the product name. |
| Empty links | Go to create form | Create your first link | Say what happens next. |
| Shorten fallback | Failed to shorten URL | We couldn’t create the link. Check the destination and try again. | Give a recovery step. |
| Settings | Planned plans — not final pricing | Future plans and limits | Remove repetition. |
| Admin accessibility label | Runtime flags | Feature controls | Use plain language. |

### Local checks

Baseline 233 passed, one opt-in skip. Final 239 passed, one opt-in skip. Separate fault build 5 passed including the skipped server exception. Five CDP profiles passed. The initial builds stopped on a Next.js security advisory and the unchanged repeat builds exited 0. No dependency was upgraded. Review the advisory before deployment. Frontend gate, lint, TypeScript and 109 unit tests passed. See [app report](design-fidelity-app-report.md) for existing test edits. The console check covers catalog pages with fixtures, not live external integrations.
