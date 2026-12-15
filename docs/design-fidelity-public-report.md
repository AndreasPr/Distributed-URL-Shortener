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
