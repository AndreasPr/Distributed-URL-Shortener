# Console destinations and screen comparison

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
