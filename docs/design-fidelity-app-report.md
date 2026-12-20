# Signed-in screens · 15.14c

Branch `step-15-14c-app-screens`. [ADR 0065](adr/0065-app-fidelity-measurement.md) records the measurement and loaded-list decisions.

## Local comparison

[Reproduction instructions](../scripts/fidelity/README.md) cover the scratch reference, production Next server and fixture identity provider. The tool visits 1440 and 390 px in light and dark. It records role, ordinal, text, height, document top, type size, weight, line height, tracking, padding, gap, radius and colors in local JSON. Matching text after whitespace normalization is required. Singles have no opposite element. Different or empty text contributes to pairs but stays out of both pass and failure counts.

| Screen | Pairs | Different or empty text | Comparable | Within | Outside | Single |
|---|---:|---:|---:|---:|---:|---:|
| Dashboard | 16 | 16 | 0 | 0 | 0 | 66 |
| Links | 16 | 16 | 0 | 0 | 0 | 6 |
| Detail | 16 | 16 | 0 | 0 | 0 | 54 |
| Analytics | 16 | 16 | 0 | 0 | 0 | 50 |
| Bio | 16 | 16 | 0 | 0 | 0 | 30 |
| MCP | 28 | 28 | 0 | 0 | 0 | 70 |
| Settings | 0 | 0 | 0 | 0 | 0 | 74 |
| Usage | 4 | 4 | 0 | 0 | 0 | 56 |
| Onboarding | 4 | 4 | 0 | 0 | 0 | 4 |
| Account | 20 | 16 | 4 | 4 | 0 | 46 |
| Keys | 20 | 16 | 4 | 4 | 0 | 14 |
| Members | 20 | 16 | 4 | 4 | 0 | 38 |
| Audit | 20 | 16 | 4 | 4 | 0 | 14 |
| Queue | 12 | 12 | 0 | 0 | 0 | 26 |
| Flags | 12 | 12 | 0 | 0 | 0 | 54 |
| Login | 4 | 0 | 4 | 4 | 0 | 12 |
| Signup | 4 | 0 | 4 | 4 | 0 | 12 |
| Overall | 228 | 204 | 24 | 24 | 0 | 626 |

Only three distinct titles account for the 24 comparable probes. The shared settings title covers four pages across four combinations. Login and signup each contribute a separate title across four combinations. No other screen has a passing or failing text-matched pair.

### Additional layout observations

First h1 at 1440 px, light theme. Values are height / document top / font size / weight. These readings include unlike text for inspection only. Demo notices and real reliability controls shift headings down. The prototype's simulator and fake control rows shift other headings in the opposite direction. The unchanged analytics and detail headings retain larger type. Onboarding and the selected Usage section start below h1 level.

| Screen | Reference | Relaymark |
|---|---|---|
| Account | 28 / 88 / 20px / 700 | 28 / 125 / 20px / 700 |
| Analytics | 28 / 162 / 20px / 700 | 36 / 140.5 / 30px / 600 |
| Audit | 28 / 88 / 20px / 700 | 28 / 125 / 20px / 700 |
| Bio | 28 / 88 / 20px / 700 | 28 / 132.5 / 20px / 700 |
| Dashboard | 28 / 183 / 18px / 700 | 28 / 153.5 / 18px / 700 |
| Detail | 32 / 227 / 24px / 700 | 36 / 140.5 / 30px / 600 |
| Flags | 32 / 151.5 / 24px / 700 | 32 / 132.5 / 24px / 700 |
| Keys | 28 / 88 / 20px / 700 | 28 / 125 / 20px / 700 |
| Links | 28 / 162 / 20px / 700 | 28 / 153.5 / 20px / 700 |
| Login | 32 / 201 / 24px / 700 | 32 / 167 / 24px / 700 |
| MCP | 28 / 162 / 20px / 700 | 28 / 132.5 / 20px / 700 |
| Members | 28 / 88 / 20px / 700 | 28 / 125 / 20px / 700 |
| Queue | 32 / 151.5 / 24px / 700 | 32 / 132.5 / 24px / 700 |
| Settings | — | 28 / 132.5 / 20px / 700 |
| Signup | 32 / 201 / 24px / 700 | 32 / 167 / 24px / 700 |
| Usage | 28 / 88 / 20px / 700 | — |

A passing pair must have the same computed font size and weight and height within 8%. Repeated settings titles are repeated probes. This sample does not establish pixel parity, a color match, equal document offsets or zero layout shift. The app and reference use different landmarks and copy. Cards built with divs are not automatically semantic sections. No mismatched text was promoted into a passing pair.

## First-load JavaScript

Fresh Chromium contexts with the same in-memory fixture session, 1440×900, light theme, production build, direct navigation through network idle. Sum resource timing encodedBodySize and decodedBodySize for JS URLs, including speculative loads that completed by the cutoff. No login page assets from the previous context. This is a local observation, not a bundle budget or a hosted measurement.

| Page | Encoded before → after (bytes) | Decoded before → after (bytes) |
|---|---:|---:|
| /dashboard | 307,441 → 308,485 (+1,044) | 1,018,340 → 1,022,540 (+4,200) |
| /app/keys | 291,514 → 294,569 (+3,055) | 971,998 → 979,951 (+7,953) |

## Screen decisions and limitations

Reasons follow the brief. 1 means unverifiable content, 2 missing capability, 3 accessibility or security and 4 a real contract.

| Element | Reason | Implementation |
|---|---|---|
| Sidebar brand | 1 | No invented edge version or enterprise identity beside Relaymark. |
| Workspace switcher | 4 | The existing shared selector and owner-only new-workspace dialog stay in the topbar, including on mobile, to avoid mounting two selectors and fetching membership twice. |
| Sidebar plan panel | 2 | Free plan limits replaces a simulated monthly redirect meter. No metering request is made for the sidebar. |
| Sidebar navigation | 4 | Separate Dashboard and Links. Retain the existing signed-in Health and Design destinations. Workspace audit distinguishes the sidebar entry from the Audit settings tab. |
| Demo destinations | 4 | No real member, audit or account editor in the in-memory sample. The existing API key sign-in explanation remains. |
| Admin links | 3 | Only the existing human platform-admin signal exposes review and flags outside the labeled demo. |
| Billing | 2 | No purchase destination or invoices. Existing planned tiers in Usage remain disabled. |
| Webhooks | 2 | No subscription, delivery log or replay endpoint. |
| Customers | 2 | No customer directory or support tools. |
| Palette | 4 | Real routes, permitted creation and loaded codes only. Clear codes on list teardown or workspace changes. No remote search. |
| Navigation prefetch | 4 | Disable speculative sidebar and full-list navigation so simply opening the dashboard does not request the new destination pages. |
| Topbar and drawer | 3 | Wrapping controls, keyboard dialog focus and touch targets take priority over fixed-height mobile chrome. |
| Service banner | 4 | Keep cold-start and control notices in the document flow. The sample banner also changes vertical offsets. |
| Monthly clicks | 4 | “Clicks on listed links” sums click_count from the loaded list, with no monthly window. |
| Active links | 4 | “Links shown” counts loaded rows. Archive filters do not guarantee redirect availability. |
| Anycast latency | 1 | “Links expiring soon” counts real expiries strictly after now through seven days inclusive. |
| Agent invocations | 4 | “Agent-created links (loaded)” counts only created_via equal to agent. Show the loaded count and Sample on demo cards. No usage request. Human, API and unknown rows contribute zero. |
| Percentage comparisons | 1 | Omit the simulated previous period and trend arrows. |
| Traffic chart | 4 | Top links by clicks ranks up to five loaded links. The helper identifies the loaded count. No workspace history request. |
| Recent table | 4 | Five recent rows by default. Preserve dashboard filters, filtered pagination, refresh, import and the full list at /links. Metrics can cover more rows than the preview. |
| Table actions | 4 | Keep existing tag, origin, password, expiry, archive, edit, delete and local QR behavior. No fabricated multi-row operation. |
| Creation | 4 | Header and empty state use one dialog with ShortenForm. Palette creation from other screens opens the dashboard dialog. Preserve the standalone /demo sandbox and its separate anonymous sample exercise. |
| UTM | 4 | The existing disclosure edits the form draft in place and keeps replacement confirmation. |
| Edit | 3 | Keep existing password removal, permission and confirmation controls separate from creation. |
| QR | 3 | Existing local encoder and download validation remain. No hosted QR tracking. |
| CSV | 4 | Existing validation, quota hints, preview and commit steps are authoritative. |
| Onboarding | 4 | Dashboard checklist persists only for the active tab and workspace. No compulsory workspace setup or key issuance. |
| Detail | 4 | Keep /links/[code] unchanged, including bounded lookup and real short code. |
| Analytics | 4 | Keep per-link timestamp analytics unchanged. No simulated live geography or anycast latency. |
| Bio | 4 | Use real editable fields, publication controls and preview. The editor distinguishes a failed load from an empty page and offers retry. |
| MCP | 2 | Show the actual tool manifest and attribution. No live gateway telemetry, hosted agent connection or per-agent permissions. |
| Appearance | 4 | Reference settings index redirects to keys. The app keeps its real theme preference page, counted as singles. |
| Usage | 4 | /settings#usage reads the existing tenant response. Display the four attribution counts only when supplied. MCP retains its existing tenant counts. Demo keeps the single Appearance navigation link and sample meters. |
| Account | 3 | Preserve session controls, data export and typed deletion. No fake connected providers or SSO. |
| Keys | 3 | Retain one-time secret display, permitted scopes and revocation. |
| Members | 4 | Real viewer role, pending invitations, owner confirmations and last-owner checks replace simulated seats and email delivery. |
| Audit | 4 | Existing permitted events and UTC times replace invented history. The comparison fixture uses empty members and audit arrays. |
| Login | 3 | Real provider buttons and configured email login replace simulated auth and error toggles. |
| Signup | 3 | Dedicated signup route and configured CAPTCHA remain. Compare against the signup mode of the reference login page. |
| Review | 4 | Keep actual allow/block decisions, restricted access, plain destination text and pagination. |
| Flags | 4 | Keep locked controls, effective state, confirmation with reason and real event history. |
| State simulator | 4 | Loading placeholders, errors, retries and empty actions are driven by the real client. No fabricated errors or success switches. |

## Existing tests changed

- `shell.spec.ts` — “mobile drawer closes on navigation and restores focus on Escape” expects /demo/links. “shell scopes, keyboard and axe” checks Dashboard as current on /dashboard. New coverage checks Links as current on /links.
- `auth.spec.ts` opens the create modal before checking 429 feedback.
- `entitlements.spec.ts` opens it for the creation quota test.
- `flags.spec.ts` opens it for disabled creation and password messages, then closes it before CSV import.
- `links.spec.ts` checks the empty-state button opens the form and dismisses the demo result before deletion.
- `password-links.spec.ts` opens the dialog for submission, demo limitations and phone accessibility, then closes it before editing.

The original desktop images predate the password notice and UTM disclosure. Fresh production renders from the unmodified baseline and the changed branch confirmed the content already existed before the shell change. After compensating for the shift, the form/footer region had no differences over two levels per RGB channel except one dark phone border pixel differing by three. The checked-in screenshots use the same viewport sizes, names, mask and tolerance.

| Updated file under frontend/e2e/public.spec.ts-snapshots | Difference |
|---|---|
| demo-light-1280.png | White 256 px sidebar, Dashboard and Links separated, smaller brand, plan link, compact topbar. Form moves 8 px right and 8 px up. |
| demo-dark-1280.png | Dark sidebar and header surfaces, same navigation and form shift. |
| demo-light-390.png | Light compact header, mobile create button and 8 px upward shift. Drawer remains closed. |
| demo-dark-390.png | Dark compact header, mobile create button and 8 px upward shift. Drawer remains closed. |

## Verification

| Check | Observed result | Exit |
|---|---|---:|
| Baseline production build and Playwright | Unchanged build after advisory, 219 passed, 1 skipped | 0 |
| Final production build | Next.js 16.4.3 advisory first blocked the command. The same source built with the reminder still present. | 1 then 0 |
| Production Playwright | 229 passed (1.4m), 1 skipped | 0 |
| Injected system-error fixture, separate production build | 1 passed (3.2s) | 0 |
| Local comparison | 17 screens, 4 combinations each | 0 |
| node --check scripts/fidelity/measure.mjs | No diagnostics | 0 |
| make frontend-check | Clean installation, ESLint, 107 tests and nonincremental TypeScript | 0 |
| npm run lint | eslint . --max-warnings=0 | 0 |
| npx tsc --noEmit | No diagnostics | 0 |
| npm test | 107 passed, 0 failed, 0 skipped | 0 |
| git diff --check | No whitespace errors | 0 |

The initial browser run had 12 failures (207 passed, one skipped). It exposed duplicate Audit names, stale inline selectors, a demo navigation change, and the approved shell and screenshot updates. Qualification runs then passed 225 and 229 tests as coverage grew. One subsequent run timed out waiting for network idle in the viewer key test (228 passed). The trace showed speculative navigation requests. Prefetch was disabled for sidebar and View all links destinations. This does not establish the sole cause of the timeout. A separate run caught the dark phone axe check during a title transition (228 passed). The new test now asserts the expected title and completed drawer transition before scanning. No Playwright retries, changed timeouts or relaxed assertions. An early make frontend-check exited 2 when the global token scope test caught the shell CSS. The shell now owns its own stylesheet.

The security advisory remains unresolved. No dependency change or backend check was made. The error fixture exists only in a disposable copy. The browser tests use the local identity provider, not live accounts. The fixture server emitted intermittent broken-pipe diagnostics. Console assertions apply to the named sample journey.

The new `frontend/e2e/app-fidelity.spec.ts` covers mixed, absent and empty agent counts, expiries, click sums, ranking, one list request and only health alongside it after excluding auth, identity and existing status polling. It also checks protection, switching, code selection, hash navigation, mobile creation, UTM preview, axe and console errors in both themes, and held loads, denial and recovery for Links, Bio, MCP and Usage. Existing suites cover the other real dialogs, admin visibility, viewer permissions, failures and sample workflows. This does not prove every possible state on every screen, every 44 px target, every browser, or hosted identity and deployment behavior.

## Supporting changes outside the brief

[ADR 0065](adr/0065-app-fidelity-measurement.md) and its [index entry](adr/README.md) document the two approved decisions. No backend, migration, API contract or dependency changes.

## 15.14d — Palette and heading follow-up

The comparison above records the original 15.14c measurements. [ADR 0066](adr/0066-single-palette-and-brand-mark.md) supersedes the palette scoping rule. The global defaults now reach unwrapped pages, portals, both demo entry points and system pages. Marketing and the workspace frame no longer override the primary color. The desktop and mobile demo snapshots cover the new square, blue controls and neutral surfaces.

- Analytics uses a 20 px, 700 heading and 24 px section spacing. Its range picker keeps the accessible native select styled as a selected control for the real 7, 30 and 90 day windows (reason 4). No unsupported live range or latency badge appears (reason 1).
- Link detail uses the requested 20 px, 700 heading even though the historical desktop probe measured a 24 px code. The breadcrumb links to the real or sample list. The underlined analytics control and QR dialog preserve the existing interactions without introducing a separate QR destination (reason 4).
- The dark developer panel uses light terminal text in both themes. The light warning text on that panel measured 2.6:1 in axe (reason 3). Status colors elsewhere remain semantic. User-selected bio and printed QR colors stay independent (reason 4).
- The public bio 404 uses its own static mark to preserve the session-free boundary (reason 4). The mark in a branded Studio frame sits below the QR quiet zone. The same SVG is used for both color schemes.

Browser verification uses the local production build, fixture identity and both themes. The heading checks measure computed size and weight. They do not establish pixel parity or remeasure the old document offsets.

## 15.14e — Recovery and loading

The protected `/app/[...missing]` catch-all uses the nested missing page. The sidebar and palette remain available. Unknown public paths keep the existing public marker. No proxy or route-auth changes. Auth and workspace screens use segment boundaries with reset and Home. The existing root and global boundaries share the branded SystemPage. The reliability banner remains the source of actual API state where providers survive. The global boundary replaces the layout and cannot read that state.

The marketing shell loads WorkspaceFrame separately. The signed-in layout reserves workspace controls, and the CSV trigger stays disabled until it can accept clicks. The bio editor preview uses a subordinate heading while the standalone bio retains its H1. Real streamed screens are held behind a local test gate for axe and layout checks in both themes. See [performance and fixture procedure](web-performance.md) for limitations.

### Existing tests changed

| File in frontend/e2e | Reason |
|---|---|
| app-fidelity.spec.ts | Match the new default title on the app shell. |
| demo.spec.ts | Match the same product title in the demo. |
| links.spec.ts | Follow the empty-state action from “Go to create form” to “Create your first link”. |
| public.spec.ts | Check the new page title suffix. |

No baseline image or tolerance changed. New coverage lives in readiness.spec.ts, fixture-readiness.spec.ts and web-performance.spec.ts.

## Console shell comparison

The starting console repeated the sidebar logo in the header. A native
select, owner-only New workspace action, Account and Create link competed
for space there. Below md the app opened separate dialog navigation.
The marketing action gained “Open” at large widths. The reference uses lg
for the sidebar and puts identity below navigation.

### Measurements

I ran the local scripts/fidelity browser setup with a scratch probe adapter
for authenticated pages, blocked outside assets and used fixture identities.
The reference settings counterpart is its usage screen. The requested
390×844 replaces the tool's usual 390×900. Each of four pages in two
themes contributes seven probes at each width. This comparison pairs shell
controls by function even when labels differ, unlike the general text
comparison. Passing requires height within 8% and equal computed font size
and weight. This measures layout, not pixel equality.

| Probe | Desktop before / after, out of 8 | Phone before / after, out of 8 |
| --- | --- | --- |
| Top bar | 6 / 8 | 0 / 8 |
| Sidebar or open drawer | 8 / 8 | 0 / 8 |
| Workspace control | 0 / 8 | 0 / 8 |
| Brand link | 0 / 8 | 0 / 8 |
| Navigation item | 0 / 8 | 0 / 8 |
| Top theme button | 0 / 8 | 0 / 8 |
| Desktop search or phone menu | 0 / 8 | 0 / 0 |
| Combined out of 56 | 14 / 56 | 0 / 48 |

Overall 14/112 before and 104/112 after. The initial navigation selector
picked the first matching navigation anchor in document order. The final
probe prioritizes the current item, including Links on detail. The old
44px rows fail against either reference row. The new sidebar and drawer
are 256px wide, switcher 223×49, bar 56px high and theme button 38px square.
The eight misses all compare a required 38px menu button to 30px in the
reference. The light sidebar is white and the dark sidebar is #0a0b12.
The signed-in service banner shifts the bar down 37px in these fixtures.
The shorter subline narrows the brand link. Right tools shift with the
missing terminal action. Coordinates and colors are outside the pass count.

### Side-by-side captures

Left to right in each image are the **reference, original and revised**
console. Phone sheets show closed above open. The pink mask hides reference
profile data. All reference content and measurements are local examples.
The page body is context only.

#### Dashboard

![Dashboard 1440×900 light, reference, before and after](design-fidelity-app/console/Dashboard-light-1440.webp)

![Dashboard 1440×900 dark, reference, before and after](design-fidelity-app/console/Dashboard-dark-1440.webp)

![Dashboard 390×844 light, reference, before and after](design-fidelity-app/console/Dashboard-light-390.webp)

![Dashboard 390×844 dark, reference, before and after](design-fidelity-app/console/Dashboard-dark-390.webp)


#### Links

![Links 1440×900 light, reference, before and after](design-fidelity-app/console/Links-light-1440.webp)

![Links 1440×900 dark, reference, before and after](design-fidelity-app/console/Links-dark-1440.webp)

![Links 390×844 light, reference, before and after](design-fidelity-app/console/Links-light-390.webp)

![Links 390×844 dark, reference, before and after](design-fidelity-app/console/Links-dark-390.webp)


#### Detail

![Detail 1440×900 light, reference, before and after](design-fidelity-app/console/Detail-light-1440.webp)

![Detail 1440×900 dark, reference, before and after](design-fidelity-app/console/Detail-dark-1440.webp)

![Detail 390×844 light, reference, before and after](design-fidelity-app/console/Detail-light-390.webp)

![Detail 390×844 dark, reference, before and after](design-fidelity-app/console/Detail-dark-390.webp)


#### Settings

![Settings 1440×900 light, reference, before and after](design-fidelity-app/console/Settings-light-1440.webp)

![Settings 1440×900 dark, reference, before and after](design-fidelity-app/console/Settings-dark-1440.webp)

![Settings 390×844 light, reference, before and after](design-fidelity-app/console/Settings-light-390.webp)

![Settings 390×844 dark, reference, before and after](design-fidelity-app/console/Settings-dark-390.webp)

### Adaptations

| Difference | Reason |
| --- | --- |
| Console under the 32px brand | 1. No evidence for the sample version or edge API claim. |
| No anycast chip | 1. There is no measured point-of-presence count. |
| No monthly usage block | 2. The workspace response has no monthly redirect figure. |
| Plan or role and loaded links only | 4. Plan is optional. Loaded rows are not a workspace total. No invented badge when absent. |
| Nonmodal Radix workspace menu and stronger label contrast | 3. Keyboard, typeahead, Escape, focus return and axe. |
| Create Workspace only for owners with valid identity | 4. The real dialog needs a unique slug. Other roles can choose memberships only. |
| Profile menu and silhouette | 4 and 3. Preserve Account, Settings, Sign out and local SessionLink without loading a remote photo. |
| No mock profile in demo | 4. Show Sample workspace and Sign in, retaining the existing isolated demo. |
| One shell brand and no collapse | 4. The requested fixed desktop sidebar replaces in-memory collapsed state, toggle icons and narrow mode. No saved preference existed. Page-owned onboarding artwork is unchanged. |
| 38px menu and modal off-canvas panel | 3. Required target, trapped focus, scroll lock, Escape, backdrop and link dismissal, reduced motion. |
| Breadcrumb and shortcut positions | 4. Real page titles and workspace name, no unsupported terminal action. Retain the service banner and real command palette. |
| Navigation titles, order, icons and active styles | 4. Keep real route names, brand colors and admin checks. Detail highlights its parent Links. Analytics makes no real-time claim. |
| Documentation, Free plan limits and Health | 4. Only existing destinations. Settings holds usage, account is in the profile menu. |
| No Cluster Admin, Webhooks & Events or Billing & Invoices | 2. No such console screens. Only real platform admins get review and flag controls outside the sample demo. |
| MCP tools retained | 4. The existing /app/mcp page is real. No separate agent panel or invented integration. |
| Create link | 4. Dashboard and Links page headers plus the existing palette open the same form for eligible roles. |
| Marketing Console at every width | Owner decision. No Open Console selector was present. |

### Changed browser checks

- **account-keys.spec.ts** — permission denial for member, viewer and owner now proves hydration by opening and dismissing the menu. A network-idle wait timed out once. The secret-clear test dispatches the workspace change while the modal is up, preserving its forced switch and header checks.
- **agent-attribution.spec.ts** — shared setup waits for the picker button. Phone accessibility cases open the drawer after the breadcrumb has loaded, then close it.
- **app-fidelity.spec.ts** — protected list, palette and usage hash choose Team from the popup.
- **auth.spec.ts** — cookie login and role denial switch through the popup. Logo navigation retains the original accessible name.
- **members-audit.spec.ts** — admin read-only checks open the menu to prove creation is absent. Members and audit reset, onboarding, owner creation and self-removal now use menu items or the trigger value. Creation checks the final row and plus icon.
- **shell.spec.ts** — review visibility and viewer rollback use the trigger value and sidebar error. Both theme walks replace collapse with fixed width and absence checks, exercise typeahead and axe with the menu open, and reopen the drawer for sign-out. Added tests cover shell brand count, profile, breadcrumb, keyboard creation, responsive thresholds, dismissal and marketing Console at 360, 768 and 1440px.

### Reviewed demo snapshots

The top bar moves the sample form and footer up 8px. The input order,
content and controls remain intact. Only these files under
frontend/e2e/public.spec.ts-snapshots changed, with no tolerance changes.

- demo-light-1280.png — white sidebar with sample picker, shortcuts and bottom Sign in replaces the repeated brand and header actions.
- demo-dark-1280.png — dark fixed sidebar and compact search, breadcrumb and theme tools replace the old dark header.
- demo-light-390.png — closed drawer leaves the menu, sample breadcrumb and theme control in the light bar.
- demo-dark-390.png — dark compact bar removes the logo, search and creation icons from the phone header.

### Verification record

Local production build and fixture identity provider, without developer env
files. Initial mixed settings failed six browser checks. Clean baseline and
final lint and TypeScript exited 0. Both unit runs reported 109 passed.
Next.js 16.4.3 raised SecurityFatalError on first build (exit 1), then built
on retry (exit 0). The advisory remains unresolved. No dependency changes.
Clean baseline Playwright reported 239 passed and one skipped. Intermediate
runs exposed stale selectors, menu contrast and focus, changed snapshots
and the network-idle timeout. Final full run exited 0 with 241 passed and
one skipped. No live deployment or real identity provider was tested.
The skipped system-error.spec.ts passed separately (1 passed, exit 0) with the fault page copied only into the disposable build.
