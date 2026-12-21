# Design-reference port plan

Inspected 2026-11-19. Planning only: no production frontend/backend changes. The prototype was already staged on the requested branch. No prototype packages were installed or executed. Paths below are relative to `docs/design-reference/src` unless stated otherwise.

## Console port status, Run 3

Bio, Analytics, MCP, API keys, Members and Account now use the reference page blocks with real application actions. Settings and MCP share the console's active-workspace usage read with the sidebar. See [the console comparison](design-fidelity-final-report.md) for the six page mappings, visual differences and verification. Earlier planning rows describe the original inventory.

## Build and scanning boundary

Backend Docker excludes docs plus an explicit design-reference rule. Frontend Docker builds from frontend/; the Vercel project must retain Root Directory frontend (see hosting runbook). Root .vercelignore also excludes the prototype for root uploads. Next, ESLint, tsc, Node tests and Playwright run inside frontend and cannot discover this sibling directory through their current entry points. Make lint/typecheck target app/ and eval/; pytest testpaths is tests. Explicit Black/isort/Flake8/mypy/pytest exclusions defend recursive discovery. No global pre-commit exclusion or Gitleaks allowlist was added. Do not import prototype files into frontend or change the Vercel root. Cloud dashboard configuration was not inspected live.

## Public fidelity (15.14a onward)

The prototype specifies section order, grids, spacing, typography, visuals, states, interactions and themes. Preserve every slot when replacing fictional details. List every deviation and its reason in the step report. Only (1) unverifiable or false statements, (2) unsupported backend features, (3) accessibility, CSP or security and (4) real application contracts permit differences. Use tested facts, visible Sample labels, real Free limits and Planned tiers without prices or checkout. Keep evidence on Security and Changelog. See [public comparison](design-fidelity-public-report.md). The 15.12c entry below describes the earlier implementation.

## Routes and pages

Statuses: **exists-restyle** keeps an existing contract; **exists-differs** has partial/semantically different behavior; **new-UI-only** needs no new backend for the stated restricted scope; **new-needs-backend** is not implementable by styling; **out-of-scope** must not be promised. Prototype routes are not a migration instruction.

| Prototype page | Existing destination | Status | Backend / constraint |
|---|---|---|---|
| `pages/AboutPage.tsx` | /about | implemented 15.14b | Preserve layout with supported capabilities |
| `pages/BlogPage.tsx` | /blog and /blog/[slug] | implemented 15.14b | Three repository-sourced articles |
| `pages/ChangelogPage.tsx` | /changelog | implemented 15.14b | Preserve layout with supported capabilities |
| `pages/ContactPage.tsx` | /contact | implemented 15.14b | Configured mailbox only |
| `pages/DesignSystemPage.tsx` | /design | exists-restyle | Use existing Relaymark components, no parallel token engine |
| `pages/DevelopersPage.tsx` | /developers | implemented 15.14b | Preserve layout with supported capabilities |
| `pages/DocsPage.tsx` | /docs | implemented 15.14b | Preserve layout with supported capabilities |
| `pages/FeaturesPage.tsx` | /features | implemented 15.14a | Preserve layout with supported capabilities |
| `pages/LandingPage.tsx` | / | implemented 15.14a | Session, demo and gated quick links |
| `pages/LinkInBioPublicPage.tsx` | `/bio/[handle]` | exists-differs | Real moderated, noindex public page; initials only; existing short-link safety |
| `pages/PricingPage.tsx` | /pricing | implemented 15.14a | Free defaults and planned tiers only |
| `pages/QrCodesPage.tsx` | /qr-codes and link dialogs | implemented 15.14b | Browser-only static QR; no scan analytics or plan counters |
| `pages/ReportPage.tsx` | /report/[code] | implemented 15.14b | Code and category with Turnstile |
| `pages/SecurityPage.tsx` | /security | implemented 15.14b | No unverified compliance guarantees |
| `pages/StatusPage.tsx` | /health | implemented 15.14b | Sign-in required, no historical availability feed |
| `pages/UseCasesPage.tsx` | /use-cases | implemented 15.14b | Preserve layout with supported capabilities |
| `pages/admin/AdminCustomersPage.tsx` | none | out-of-scope | No customer CRM/list/support-note API; do not expose user data |
| `pages/admin/AdminFlaggedPage.tsx` | /flagged | implemented 15.14c | GET /admin/flagged; POST /admin/flagged/{code}/review; reports/disable/suspend endpoints in trust.py |
| `pages/admin/AdminFlagsPage.tsx` | /app/admin/flags | implemented 15.14c | Platform-admin controls, reason and confirmation. Sample data in demo. |
| `pages/admin/AdminOverviewPage.tsx` | future admin overview | new-needs-backend | /admin/usage and /admin/activity/{code} partial only; no cluster/customer aggregates |
| `pages/app/AnalyticsPage.tsx` | /analytics | exists-differs (implemented 15.12f) | Timestamp-only GET /analytics/{short_code}, latest-100 selector, local calendar chart/table; no visitor dimensions |
| `pages/app/BioPage.tsx` | `/app/bio` | implemented 15.14c | Workspace editor, real quotas and audited publication; Sample demo preview |
| `pages/app/DashboardPage.tsx` | /dashboard, /demo/dashboard | implemented 15.14c | Loaded-link statistics and top five, latest five rows, existing checklist. |
| `pages/app/LinkDetailPage.tsx` | /links/[code], /demo/links/[code] | exists-differs (read-only detail implemented 15.12f) | Status/clicks plus latest-100 destination lookup; absent destination labelled. Edit/rules/password still need new contracts and are out of this step. |
| `pages/app/LinksPage.tsx` | /links, /demo/links | implemented 15.14c | Shared list, real filters, tags, archive, edit, CSV and QR. Exact /links requires sign-in. |
| `pages/app/McpPage.tsx` | /app/mcp; /demo/app/mcp | implemented 15.14c | Generated tools, private stdio setup and real creation-origin counts; no hosted registration, per-agent permissions or click attribution |
| `pages/app/settings/AccountPage.tsx` | /account | implemented 15.14c | Trusted shared /me; profile, export, confirmed global sign-out and existing typed DELETE gate; no fabricated fields |
| `pages/app/settings/AuditPage.tsx` | /app/settings/audit | implemented 15.14c | Existing workspace audit, owner/admin; labels and latest-100 limit, no fabricated history |
| `pages/app/settings/BillingPage.tsx` | none | out-of-scope | No paid plans, invoices or payment provider |
| `pages/app/settings/KeysPage.tsx` | /app/keys, /api-keys | implemented 15.14c | Real list/create/revoke; UTC metadata, role explanation and workspace-local one-time secret dialog |
| `pages/app/settings/MembersPage.tsx` | /app/settings/members, /app/members | implemented 15.14c | Real members, owner confirmations, pending invitations only; nullable role-gated identity fields |
| `pages/app/settings/SettingsLayout.tsx` | SettingsNav on /settings, /account, /app/keys and /app/settings/{members,audit} | implemented 15.14c | Appearance/Account/API keys/Members/Audit; demo Appearance only; existing auth guards retained |
| `pages/app/settings/UsagePage.tsx` | /settings#usage | implemented 15.14c | Tenant GET /workspaces/{id}/usage, independent of platform-admin usage. |
| `pages/app/settings/WebhooksPage.tsx` | none | new-needs-backend | No webhook subscriptions/delivery logs/retry API |
| `pages/auth/LoginPage.tsx` | /login, /signup | implemented 15.14c | Supabase SSR and PKCE with the configured email and CAPTCHA gates. |
| `pages/auth/OnboardingPage.tsx` | /dashboard | implemented 15.14c | In-memory workspace checklist, no extra route. |
| `pages/legal/AupPage.tsx` | /aup | implemented 15.14b | Existing prohibited uses and moderation |
| `pages/legal/CookiesPage.tsx` | /cookies | implemented 15.14b | Session storage and theme |
| `pages/legal/DpaPage.tsx` | none | out-of-scope | No signed DPA or compliance commitment |
| `pages/legal/LegalDocumentLayout.tsx` | shared layout | implemented 15.14b | Draft banner, policy navigation and contents |
| `pages/legal/PrivacyPage.tsx` | /privacy | implemented 15.14b | Template and retention |
| `pages/legal/RefundsPage.tsx` | none | out-of-scope | No payments or refund service |
| `pages/legal/SubprocessorsPage.tsx` | /subprocessors | implemented 15.14b | Hosted and optional providers |
| `pages/legal/TermsPage.tsx` | /terms | implemented 15.14b | Template and usage rules |
| `pages/system/BlockedLinkPage.tsx` | /warn/[code] and /unlock/[code] | implemented 15.14b | Retain warning recheck, password gate and HTTP 451 |
| `pages/system/EmailVerificationPage.tsx` | verification UI | exists-differs | /me email_verified from trusted backend; not metadata |
| `pages/system/ExpiredLinkPage.tsx` | redirect error UI | exists-differs | Existing HTTP 410 on expired links |
| `pages/system/MaintenancePage.tsx` | ReliabilityBanner | exists-differs | GET /status and /health; preserve cold-start retry window |
| `pages/system/NotFoundPage.tsx` | Next not-found | implemented 15.14b | Real 404 and page marker |
| `pages/system/RateLimitedPage.tsx` | existing rate-limit feedback | exists-differs | 429 and Retry-After; do not simulate success |
| `pages/system/ServerErrorPage.tsx` | error boundary | exists-differs (implemented 15.12i) | Preserve real error status, no stack traces |

### Exact route inventory (including redirects and layout routes)

| Prototype path | Element / redirect |
|---|---|
| `/login` | `LoginPage` |
| `/onboarding` | `OnboardingPage` |
| `/` | `MarketingLayout` |
| `/` (index) | `LandingPage` |
| `/pricing` | `PricingPage` |
| `/features` | `FeaturesPage` |
| `/docs` | `DocsPage` |
| `/changelog` | `ChangelogPage` |
| `/status` | `StatusPage` |
| `/about` | `AboutPage` |
| `/contact` | `ContactPage` |
| `/blog` | `BlogPage` |
| `/security` | `SecurityPage` |
| `/report` | `ReportPage` |
| `/qr-codes` | `QrCodesPage` |
| `/link-in-bio` | `LinkInBioPublicPage` |
| `/bio/:handle` | `LinkInBioPublicPage` |
| `/use-cases` | `UseCasesPage` |
| `/developers` | `DevelopersPage` |
| `/legal/terms` | `TermsPage` |
| `/legal/privacy` | `PrivacyPage` |
| `/legal/aup` | `AupPage` |
| `/legal/cookies` | `CookiesPage` |
| `/legal/refunds` | `RefundsPage` |
| `/legal/dpa` | `DpaPage` |
| `/legal/subprocessors` | `SubprocessorsPage` |
| `/design-system` | `DesignSystemPage` |
| `/app` | `AppLayout` |
| `/app/` (index) | `DashboardPage` |
| `/app/links` | `LinksPage` |
| `/app/links/:id` | `LinkDetailPage` |
| `/app/bio` | `BioPage` |
| `/app/analytics` | `AnalyticsPage` |
| `/app/mcp` | `McpPage` |
| `/app/keys` | `Navigate` → `/app/settings/keys` |
| `/app/webhooks` | `Navigate` → `/app/settings/webhooks` |
| `/app/billing` | `Navigate` → `/app/settings/billing` |
| `/app/members` | `Navigate` → `/app/settings/members` |
| `/app/usage` | `Navigate` → `/app/settings/usage` |
| `/app/settings` | `SettingsLayout` |
| `/app/settings/` (index) | `Navigate` → `/app/settings/keys` |
| `/app/settings/keys` | `KeysPage` |
| `/app/settings/webhooks` | `WebhooksPage` |
| `/app/settings/members` | `MembersPage` |
| `/app/settings/billing` | `BillingPage` |
| `/app/settings/usage` | `UsagePage` |
| `/app/settings/account` | `AccountPage` |
| `/app/settings/audit` | `AuditPage` |
| `/app/design-system` | `DesignSystemPage` |
| `/admin` | `AdminLayout` |
| `/admin/` (index) | `AdminOverviewPage` |
| `/admin/flagged` | `AdminFlaggedPage` |
| `/admin/customers` | `AdminCustomersPage` |
| `/admin/flags` | `AdminFlagsPage` |
| `/admin/preview` | `AdminPreview` |
| `/404` | `NotFoundPage` |
| `/500` | `ServerErrorPage` |
| `/429` | `RateLimitedPage` |
| `/maintenance` | `MaintenancePage` |
| `/expired-link` | `ExpiredLinkPage` |
| `/blocked-link` | `BlockedLinkPage` |
| `/email-verification-needed` | `EmailVerificationPage` |
| `/verify-email` | `EmailVerificationPage` |
| `*` | `NotFoundPage` |

## Components, layouts, contexts and datasets

Every reusable source is inventoried below. No component is approved for wholesale copying. Existing production counterparts live in frontend/components/, frontend/components/ui/, frontend/lib/ and frontend/app/layout.tsx.

| Prototype source | Status | Port destination / constraint |
|---|---|---|
| `components/.DS_Store` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/common/PageStateSimulator.tsx` | new-UI-only | Development /design only; never override actual request errors |
| `components/links/CreateEditLinkModal.tsx` | implemented 15.14c | Shared create form and separate edit protections |
| `components/links/CsvImportModal.tsx` | implemented 15.14c | Validated CSV import with confirmation |
| `components/links/QrCodeModal.tsx` | implemented: QrDialog | Real local encoder, SVG/PNG exports, fixed quiet zone, demo.invalid samples; prototype grid not reused |
| `components/links/UtmBuilderModal.tsx` | implemented 15.14c | UTM disclosure inside the create dialog |
| `components/navigation/CommandPalette.tsx` | implemented 15.14c | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/navigation/MarketingFooter.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/navigation/MarketingHeader.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/navigation/Sidebar.tsx` | implemented 15.14c | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/navigation/Topbar.tsx` | implemented 15.14c | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/navigation/WorkspaceSwitcher.tsx` | implemented 15.14c | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `components/showcase/AdminPreview.tsx` | new-UI-only | Optional /design examples only, never fake admin/marketing metrics in live UI |
| `components/showcase/AppShellSlot.tsx` | new-UI-only | Optional /design examples only, never fake admin/marketing metrics in live UI |
| `components/showcase/ComponentShowcase.tsx` | new-UI-only | Optional /design examples only, never fake admin/marketing metrics in live UI |
| `components/showcase/MarketingPreview.tsx` | new-UI-only | Optional /design examples only, never fake admin/marketing metrics in live UI |
| `design-system/Badge.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Button.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Card.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/CodeBlock.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Dialog.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/EmptyState.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Icons.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Input.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/PricingCard.tsx` | out-of-scope | Paid tiers not offered; replace with factual free-limit explanation |
| `design-system/Select.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Skeleton.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/StatCard.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Table.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Tabs.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/Toast.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/index.ts` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `design-system/tokens.ts` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `layouts/AdminLayout.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `layouts/AppLayout.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `layouts/MarketingLayout.tsx` | exists-restyle | Existing Relaymark UI primitives/shell; retain keyboard, focus, ARIA and theme behavior |
| `context/AppDataContext.tsx` | exists-differs | Never port localStorage keys/customer/flag persistence; use real api.ts or route-scoped demo client. Local invoices, webhook logs, pendingInvites and generated key secrets are mock datasets too. |
| `context/ThemeContext.tsx` | exists-differs | Use existing next-themes; do not replace auth storage. |
| `context/ToastContext.tsx` | exists-differs | Use existing Sonner integration. |
| `context/WorkspaceContext.tsx` | exists-differs | Use real /workspaces and X-Workspace-ID; viewer role and tenant 404 rules must remain. |

### Mock exports

All exports are in `mock/index.ts`; schemas in `mock/types.ts`. They are fabricated, not API response fixtures or evidence.

| Dataset | Status / replacement |
|---|---|
| `mockCurrentUser` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockWorkspaces` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockShortLinks` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockAnalytics` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockApiKeys` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockWebhooks` | implemented: fixed themes and workspace-scoped bio contract |
| `mockMcpServerConfig` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockBillingPlans` | out-of-scope: simulated commerce/infrastructure/control data |
| `mockBioThemes` | implemented: fixed themes and workspace-scoped bio contract |
| `mockInitialBioProfile` | implemented: fixed themes and workspace-scoped bio contract |
| `mockAdminClusterNodes` | out-of-scope: simulated commerce/infrastructure/control data |
| `mockAuditLogs` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockFaqs` | new-UI-only: replace with factual editorial content |
| `mockBlogPosts` | new-UI-only: replace with factual editorial content |
| `mockChangelog` | new-UI-only: replace with factual editorial content |
| `mockStatusComponents` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockStatusIncidents` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockAdminOverviewMetrics` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockFlaggedLinks` | exists-differs: use real authenticated APIs; synthetic values only under /demo |
| `mockCustomers` | out-of-scope: simulated commerce/infrastructure/control data |
| `mockInitialSystemFlags` | out-of-scope: simulated commerce/infrastructure/control data |

`main.tsx`, `App.tsx`, `index.css`, `index.html`, `vite.config.ts`, `tsconfig.json`, `metadata.json`, and package.json are prototype scaffolding, **out-of-scope** for copying: retain Next App Router, nonce CSP, metadata and existing build scripts. package.json is dependency inventory only; obsolete scripts invoking the removed server were deleted.

## Implied feature gaps (future, not approved scope)

| Feature | Backend/table/limit needs | Abuse and cost implications |
|---|---|---|
| Editing titles/tags/destinations, archive, bulk CSV | New PATCH contract, metadata columns/tag model; bulk admission counts each item against existing daily/workspace caps; archive is not current soft-delete | Destination changes need validation, reclassification, eviction and audit; CSV formula injection, file/row limits; DB/worker load |
| Custom domains | Verified domain ownership model, domain mapping, certificate/routing lifecycle; keep globally unique codes | Domain takeover, phishing; external infrastructure may cost money: defer |
| Password links and targeting by country/device/percentage | New hashed-secret schema, unlock flow, policy rules and deterministic redirect selection | Brute force, tracking and cache correctness; no plaintext passwords; extra DB/cache work |
| Geographic/device/agent/unique analytics and retention filters | Event schema/aggregate endpoints, minimization/retention policy, historical migration | Fingerprinting and bot attribution uncertainty; extra storage; never infer these from existing click totals |
| Webhooks and retries | Tenant subscriptions, delivery/outbox tables and signature verification, capped retries and disable controls | SSRF, replay, credential leaks, amplification and outbound bandwidth; no automatic implementation |
| Link-in-bio, public handles, uploaded avatars | Profile/ordered-link tables, handle moderation, per-plan link/asset caps, published endpoint | Impersonation, tracking, malicious destinations; storage/CDN costs; no external avatars by default |
| Billing/invoices/upgrades/refunds | Payment contracts, subscription/invoice tables and entitlements absent | Paid services excluded; remove purchase controls, not simulated successful checkout |
| CRM, workspace bans, admin flag editor | Global authorization and audited control APIs absent; user suspension is narrower than workspace ban | Tenant data exposure and accidental global shutdown; no client-side authority |
| Member invitation acceptance, cancellation and mail (future) | Pending invite exists; no accept/cancel endpoint or sending implementation; each needs a separate design | Spam, account enumeration; current no-email promise retained |
| QR and UTM helpers | Static QR implemented in 15.13a; UTM helper remains future | No remote service, persistence, QR counters or separate scan analytics; see design-qr-verification.md |

Free plan is currently 20 links/user/day and 200/workspace by configurable defaults, not the prototype tiers. Preserve verified human or verified-owner-key creation, scopes and last-owner protections. New features must have their own ADR/tests before expanding the backend.

## Existing features that must survive

Keep /demo strictly in-memory and route-scoped; no real requests or key requirement there. Preserve Supabase cookie sessions, OAuth account selection, PKCE callback, local-auth option, safe next paths, signup/recovery CAPTCHA, email verification, profile changes and global logout. Retain /signup, /forgot-password, /reset-password and /auth/callback even though the prototype lacks equivalent flows.

Keep Turnstile /report/[code], /abuse contact, /warn/[code] continuation, malicious451/expired410/deleted404 enforcement, platform-admin /flagged, denylist/report history/user suspension; do not replace them with fake client state. Keep real workspace switching, viewer role, key creation/copy-once/revocation, workspace audit, /me/export and delayed-purge deletion. Retain /terms and /privacy template labels, /health, /design, metadata/security headers, /s/:code redirect proxy and real short base URL. Preserve cold-start banner, kill switches, quota enforcement and 402/403/404/429/5xx messages. Mock workspace roles omit viewer despite invite UI offering it: do not copy that type.

## Misleading claims and assets to remove before any port

Replace unsupported statements in place, keeping the visual slots. Remove edge-network/global-anycast/Redis-cluster claims, 12ms or other invented latency/uptime numbers, fake customers/testimonials/logos, fictional domains and personal social/contact links. Evidence may only come from docs/claims.md, performance/chaos/evaluation results with their limitations. Hosted topology is one Render process with Redis Streams and managed dependencies, not the prototype cluster.

Replace Unsplash avatars/photos with owned/licensed local assets or initials; remove the sample PGP key and fake security-report workflow in pages/SecurityPage.tsx (its disclosure examples are not proof of a reporting service). Do not publish invented DPA/refund guarantees or claims about data residency/certifications. External links and image/font references are untrusted content, not permission to contact them. Retained mock values remain solely in this excluded reference, never in production or evidence.

## Proposed small PR sequence

1. Tokens/typography and selected primitives on /design only. Run frontend lint, tsc, unit tests and shell Playwright light/dark axe checks.
2. Public landing/content and local licensed assets. Run demo.spec.ts, metadata checks and build artifact privacy scan; manually review factual claims.
3. Sidebar/topbar/command palette responsive restyle. Run shell.spec.ts and auth.spec.ts; keyboard/focus/mobile checks.
4. Links list/create UI using existing contracts only. Run demo + auth + trust browser tests; backend URL/tenancy/plan tests if contracts touched.
5. Analytics/status presentation using actual fields. Run API client unit tests and reliability.spec.ts; show unavailable rather than fabricated metrics.
6. Account/keys/workspace/member/audit UI in separate small PRs. Run auth.spec.ts and backend authorization matrix/tenant-isolation/last-owner tests; preserve copy-once and export/deletion.
7. Review/report/warning and legal templates. Run trust.spec.ts, CAPTCHA and cross-tenant platform-admin tests, axe on public pages.
8. Static QR completed in 15.13a: browser encoder, SVG/PNG exports, independent decoder and no-request/accessibility tests. UTM helpers remain future and need scope approval. No QR entitlements or scan-specific analytics; remaining backend features get a separate design decision.

Each PR: npm run lint, tsc --noEmit, npm test, npm run build and affected Playwright tests. Backend changes additionally require make check and PostgreSQL integration tests. Never replace passing real-provider-contract fixtures with mocks copied from the prototype.

## Risks and review gates

No dependency lock or license/provenance file is supplied for the prototype. React Router, Vite, Express, dotenv, Google GenAI, motion and lucide are not automatically approved production dependencies. Check package and asset licenses/provenance before reuse; use existing components instead of installing this manifest. No license clearance or vulnerability-free claim is made. Generated code can contain accessibility gaps (focus trap/return, Escape, keyboard tables, live-region ambiguity, contrast, reduced motion), encoding artifacts and broken links. Tests and manual review are required.

Replacing Next with BrowserRouter breaks proxy/session/SSR/metadata/CSP assumptions. Importing AppDataContext leaks fabricated localStorage authority into live auth/tenancy; localStorage must never hold session tokens or real key secrets. Mock analytics, billing and admin controls must not appear as real state. Font/CDN/image requests can violate CSP/privacy and cause offline failures. Keep Gitleaks enabled for this directory and never add a broad allowlist to accommodate sample credentials.

## Step 15.12b status (2026-11-19)

The palette is global as of [15.14d](adr/0066-single-palette-and-brand-mark.md). Both `/design` and `/demo/design` use the v2 gallery. Component geometry and local typography still use scoped styles. EmptyState, StatCard and CodeBlock remain available without importing the prototype.

## Step 15.14b public routes

The marketing shell now covers the public inventory and the separate abuse, warning, reporting, unlock and missing-page states. The existing protected health check uses the same chrome after login. The sitemap and robots rules share the exact indexable inventory, excluding private and per-code pages. Changelog entries use selected real merge dates through #105. [Comparison and test report](design-fidelity-public-report.md).

## Step 15.12c status (2026-11-20)

**Implemented public UI:** `/`, `/features`, `/docs`, `/developers`, `/use-cases`, `/about`, `/changelog`, `/security`, `/contact`, `/pricing` (labelled Free plan limits). These map to the corresponding reference pages above but use original typed, evidence-backed copy and existing primitives, not imports. V2 scope and bundled local font apply through PublicPage. Shared shell/footer bypass is exact-route-only; no private/demo/legal page source or API client changed.

Changelog uses selected actual merge PRs #70, #72–77, #79–83 and their original step labels; no release/deployment dates are inferred. API docs link to repository notes because hosted reachability was not checked. Contact uses the existing server-only mailbox setting, no form. Plan caps are documented defaults, not live usage. No SDK, payment, CRM, blog, customer, DPA, refund or subprocessor page was added. See [public-page verification](design-public-pages-verification.md) and ADR 0049. Later chrome/private-page work remains proposed.

## Step 15.12d status (2026-11-21)

**Implemented shell chrome:** the real sidebar, topbar, mobile drawer and command palette opt into v2 and the bundled local font; the content parent inherits the global palette without a component wrapper. Desktop collapse is memory-only. Review queue navigation consumes the shared `/me` platform-admin flag; demo uses the same chrome and keeps its sample review queue and in-memory data. Create link resolves to the dashboard form in both modes. Account and Free plan limits are real palette destinations, not simulated actions.

**Implemented public mobile navigation:** below sm, PublicHeader is an accessible disclosure with Escape/focus return. Desktop links and legacy auth/legal/report headers are preserved. No page-content, backend, dependency or API-client change. See [shell verification](design-shell-verification.md) and [ADR 0050](adr/0050-shared-shell-identity.md). Page contents and remaining migration steps stay proposed.

## Step 15.12e status (2026-11-21)

**Implemented links/dashboard:** the dashboard's own main opts into v2, including the demo dashboard, while the shell content parent and other pages remain unchanged. The six-column/phone-stacked list supports copy and confirmed deletion; viewer controls use shared identity. Create keeps alias/expiry, onboarding signals and API errors, then refreshes the list. Statistics use only the shown workspace list (up to 20), not global health totals. The sole backend response addition is nullable UTC `expires_at` on GET /urls. No row-status fanout or prototype-only controls were added. Analytics still calls listUrls unchanged. See [verification](design-links-verification.md); detail/review status presentation remains step 15.12f.

## Step 15.12f status (2026-11-23)

**Implemented exists-restyle:** `/analytics` and `/health` (and demo equivalents) opt their own main into v2. Analytics uses latest-100 selection, manual/query code, local calendar windows, one chart plus table, and timestamp-only statistics. Health shows dependency words, aggregate worker readiness and public controls, including degraded 503 responses; no global totals or simulated uptime.

**Implemented exists-differs:** `/links/[code]` and `/demo/links/[code]` combine existing status/analytics/list contracts, with explicit missing-destination text beyond the latest 100, text-only destinations, copy and confirmed deletion for non-viewers. Dashboard short links navigate to detail. No edit/rules/password/visitor dimensions were ported. The only backend changes remove public global counts and constrain list limits. See [verification](design-analytics-detail-verification.md) and [ADR 0052](adr/0052-analytics-detail-health-contracts.md). Remaining review/account/legal migrations stay proposed.


## Step 15.12g status (2026-11-27)

**Implemented account and keys:** each page's main and new Radix dialog portals use v2 tokens and the existing local font. SettingsNav links existing Appearance, Account and API keys routes, with aria-current and wrapping phone layout; demo shows Appearance only and retains the static keys note. Profile, data export, sessions and deletion preserve real contracts, trusted verification, LocalAuth behavior and the 30-day purge wording.

Keys display metadata only outside their one-time secret dialog. Create/revoke are confirmed flows; roles come from shared identity, server 403 is explanatory, and secrets are cleared on dismiss, workspace change or page unmount. Scope mapping is unchanged. No backend, dependency, OAuth/CSP, billing, members, audit, usage or plan feature was added. See [verification](design-account-keys-verification.md) and [ADR 0053](adr/0053-settings-and-key-secret-lifecycle.md).


## Step 15.12h status (2026-11-28)

**Implemented workspace, members and audit:** SettingsNav adds Members and Audit only
outside demo. The new signed-in pages opt their own main and dialog portals into
v2/local fonts. Members have owner-only confirmation controls, pending invites with
an explicit no-email/no-acceptance notice, self-removal recovery and shared identity
refresh. Audit is owner/admin-only, resolves current member names, preserves unknown
actions, uses UTC and a 25/50/100 limit. The sole backend change adds permission-gated
nullable email/display_name to member rows. Existing members() signature is retained.

**Implemented switcher and onboarding:** owner-only workspace creation validates and
suggests slugs, then uses the existing workspace switch path. Lists refresh after
self-removal. The checklist remains tab-memory-only, resets on workspace change and
explains the viewer restriction. Demo routes and client are unchanged; demo SettingsNav
still contains only Appearance. No new dependency, storage, CSP or auth behavior.
See [verification](design-members-audit-verification.md) and
[ADR 0054](adr/0054-member-identity-fields.md). Invite acceptance, cancellation and email
delivery remain future work, not working UI actions.

## Step 15.12i status (2026-11-30)

**Implemented trust, legal and system UI:** real and demo review queues use v2,
per-row pending decisions, named confirmations, real pagination and platform-admin
explanations. Report keeps real Turnstile/token reset and HTTP outcomes; warning
keeps explicit validated continuation, host-only disclosure and readable reasons.
Terms/privacy/abuse share a v2 LegalPage with all existing text and template labels
verbatim. Next 404/error/global-error pages use fixed safe copy and the bundled font.
The short-link proxy negotiates fixed HTML error documents without changing status,
redirects or headers. See [verification](design-trust-system-verification.md) and
[ADR 0055](adr/0055-redirect-error-pages.md), including the approved page-owned 404
marker and initial-request guards. Only four privacy snapshots change.

## Design port complete

The approved port covers design tokens/primitives, public marketing pages, signed-in
shell/navigation, links/dashboard, analytics/detail/health, account/API keys,
workspaces/members/audit/onboarding, review/report/warning, legal templates and
system/error pages. Existing Supabase sessions, auth forms, Turnstile, demo memory
mode, workspace boundaries, data export/deletion and reliability behavior are kept.
Auth forms and legacy public header are retained, not claimed as newly restyled here.

Deliberately left out:

- Prototype-only billing, customers, webhook, SDK, network/latency claims and fake
  assets: need separate scope and evidence; functional additions need backend and
  security/cost design before implementation.
- Denylist, report history and user suspension UI: backend endpoints already exist;
  these require a separately scoped UI, not invented endpoints in this port.
- Invitation acceptance, cancellation and email sending: backend flows are missing
  and must be designed/implemented first. Pending invite recording is all that works.
- Direct API-origin HTML errors: out of scope; the frontend proxy alone negotiates HTML.

“Complete” refers to this approved design port, not every feature in the prototype,
a live deployment verification, or a claim of production readiness.

## Step 15.13b — link management (verification in progress)

Implemented server search/filter/offset, direct detail, title/tags, expiry editing
and archive/restore. This supersedes the historical latest-100 detail limitation.
Backend and PostgreSQL/Redis tests pass; new browser tests are not yet run.
Destination editing is deferred because safe reclassification requires an abuse
pipeline revision contract. Bulk/CSV/UTM/password remain out of scope.
See [verification](design-link-management-verification.md) and
[ADR 0057](adr/0057-link-management.md). Do not claim the full UI is verified yet.

## Step 15.13c: UTM and CSV import

Implemented creation-only UTM helper and browser UTF-8 CSV import with preview,
server validation, quota-aware confirmation and an atomic backend transaction.
The demo supports tab-memory import. No plans, password links, destination edits
or webhooks are added. See [verification](design-bulk-import-verification.md) and
[ADR 0058](adr/0058-bulk-link-creation.md). The historical 15.13b NOT RUN note above
is superseded by its appended verification and this step's baseline: 134 browser
tests passed, one opt-in system-error test skipped. Next advisory remains unresolved.

## Step 15.13d — password-protected links (2026-12-03)

Implemented optional real-workspace protection on create/edit, list/detail badges,
QR password note, and public v2 /unlock/[code]. Demo explicitly says a real workspace
is needed and sends no unlock requests. No dependency, storage, CSP or plan change.
Unlike a generic prototype password modal, this flow refuses warning bypasses,
uses Redis fail-closed attempt controls, and holds suspicious protected links for
admin review. Preview/AI summaries/audio remain future and must preserve the same
non-public destination boundary. See [ADR 0059](adr/0059-password-protected-links.md)
and [verification](design-password-links-verification.md).

## Step 15.13e — implemented entitlements and usage

Settings now includes tenant-scoped usage meters; demo Settings uses a labeled
in-memory sample. The Free public page imports checked policy defaults. Pro, Team
and Developer remain planned placeholders with disabled billing controls. Member
and key additions enforce grandfathered stock caps; daily/workspace/bulk/password
behavior is centralized without changing existing creation errors. There is no
billing/Stripe or plan HTTP endpoint: active-only assignment is an operator CLI.
Webhooks, retention extensions, expanded aliases and MCP entitlements
remain explicitly unenforced declarations; existing MCP and abuse/LLM functionality
are not removed. See ADR 0060.

### 15.13f — Real runtime restrictions

The AdminFlagsPage prototype idea is now a backend-backed implementation at
`/app/admin/flags`, with five real gates only, human platform-admin authority,
environment ceilings, private reasons and events, and per-process cached state.
There are no Anycast/instant propagation claims, fake strict-scanning controls,
MCP-disable controls or password-for-every-link setting. Demo is explicitly Sample
and local component state only. See ADR 0061 and the kill-switch verification.


### 15.13g — Public bio pages

One page per workspace and five links on Free (configurable link cap), with real
short-link creation, quotas, outbox, probation and lifecycle checks. The public
page is noindex and uses initials, fixed local themes and plain text. Uploaded
avatars remain out of scope. Page-level reports use /abuse; per-link reports reuse
the Turnstile form. Bio publishing is the sixth runtime gate. Settings labels each
catalog declaration from its own enforcement status. Public Free copy and demo
limits use the generated catalog; no paid-plan control changes.
See [verification](design-link-in-bio-verification.md) and ADR 0062.


## Step 15.13h — informational creation attribution

Private table/detail badges and origin filters distinguish Human, API, Agent
(self-reported) and Unknown. NULL historical rows are not backfilled. Shared
creation logic covers shorten, bulk and bio; scopes, quotas, entitlements, kill
switches and redirect behavior remain unchanged. There is no link-creation CLI.

The MCP page consumes the existing workspace usage endpoint and generated TOOLS
manifest, with a placeholder config snippet and a secret warning. The only demo
router addition is /demo/app/mcp, labeled Sample and in memory. The prototype's
fake package/registration, tool execution and agent telemetry are not ported.
Any earlier idea of attributing MCP-fetched clicks was wrong: the existing MCP
HTTP boundary never follows redirects and its status tool creates no clicks.
No click attribution is built. Origin/label are never decision inputs for access,
billing or abuse. See ADR 0063 and design-agent-attribution-verification.md.

### 15.13i — Quick shorten

Landing card and sample implemented behind service controls. Public creation ships off. The demo is in memory. Only platform moderators see anonymous origins in the queue. See [verification](design-anonymous-shorten-verification.md).

### 15.14c app route inventory

The reference route table above describes the prototype. Relaymark now serves the protected overview at `/dashboard` and the full list at `/links`, with local samples at `/demo/dashboard` and `/demo/links`. Detail still uses `/links/[code]`. Usage is a fragment at `/settings#usage`. See the [app comparison](design-fidelity-app-report.md) for the measured scope.

## Production readiness (15.14e)

- Implemented public metadata, app and auth recovery, in-shell app 404s, 11 route skeletons and local performance budgets. See [ADR 0067](adr/0067-production-readiness.md), [web measurements](web-performance.md) and the [public](design-fidelity-public-report.md) and [app](design-fidelity-app-report.md) reports.
- Keep source dates current in `frontend/lib/content/public-dates.ts`. Renew security.txt before the 30-day gate. Local comparisons do not establish field performance or visual identity.

### Console shell refresh

AppLayout, Sidebar, Topbar and WorkspaceSwitcher now share the fixed
desktop and mobile drawer design in WorkspaceFrame. The workspace and
account menus retain the real application contracts. CommandPalette
keeps its existing actions. Marketing uses Console at every width.
See [ADR 0069](adr/0069-console-shell-exact.md) and the
[measurements](design-fidelity-app-report.md#console-shell-comparison).
