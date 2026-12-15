import { freeDefaults } from "../entitlements";
export const repository =
  "https://github.com/AndreasPr/Distributed-URL-Shortener";
export const siteOrigin = "https://distributed-url-shortener-two.vercel.app";
export const evidenceUrl = (file: string) =>
  `${repository}/blob/master/${file}`;
function page(path: string, title: string, text: string, evidence: string) {
  return { path, title, lead: { text, evidence } };
}
export const publicPages = [
  page(
    "/",
    "Short links and QR codes you can trust. Simple for everyone, powerful for developers.",
    "A short-link service with workspaces, API keys, click analytics and abuse review. Use the hosted app, or explore sample data in a one-click browser demo.",
    "docs/claims.md",
  ),
  page(
    "/features",
    "Core Infrastructure Capabilities",
    "Link management, workspace permissions and review tools built around the same API.",
    "docs/security.md",
  ),
  page(
    "/docs",
    "Quickstart",
    "Use the repository documentation for API behavior, authentication and operating limits.",
    "docs/api-changes.md",
  ),
  page(
    "/developers",
    "Build link workflows with the API and MCP",
    "Use an API key owned by an active, verified user. Keep the key private and request only the scopes your integration needs.",
    "docs/security.md",
  ),
  page(
    "/use-cases",
    "A smaller link, a clearer workflow.",
    "Use the existing link, workspace and API controls for everyday sharing and automation.",
    "docs/design.md",
  ),
  page(
    "/about",
    "About Relaymark",
    "We make it easier to share a link, keep track of where it goes and decide when it should stop working.",
    "README.md",
  ),
  page(
    "/changelog",
    "What’s new in Relaymark",
    "Recent improvements to links, automation and workspaces.",
    "docs/adr/README.md",
  ),
  page(
    "/security",
    "Controls, with clear boundaries.",
    "Authentication, tenant permissions and abuse controls reduce risk. They do not establish a guarantee that every destination is safe.",
    "docs/threat-model.md",
  ),
  page(
    "/contact",
    "Contact the operator.",
    "Tell us about a suspicious link or ask about your data. Choose the channel that fits your request.",
    "frontend/app/abuse/page.tsx",
  ),
  page(
    "/pricing",
    "Plans for individuals, businesses, & developers",
    `Documented defaults: ${freeDefaults.daily} links per user per day and ${freeDefaults.total} links per workspace; ${freeDefaults.bio_pages} bio page with up to ${freeDefaults.bio_links} links; the operator can change these.`,
    "app/core/config.py",
  ),

  page(
    "/privacy",
    "Privacy notice",
    "What we store and how to request deletion.",
    "docs/threat-model.md",
  ),
  page(
    "/terms",
    "Terms of use",
    "Rules for using Relaymark links.",
    "docs/trust-controls.md",
  ),
  page(
    "/abuse",
    "Abuse and privacy contact",
    "Report a suspicious short link.",
    "docs/trust-controls.md",
  ),
  page(
    "/aup",
    "Acceptable use",
    "Prohibited uses and how we handle abuse.",
    "docs/trust-controls.md",
  ),
  page(
    "/cookies",
    "Cookies and local storage",
    "How sessions and preferences work.",
    "frontend/lib/auth/browser.ts",
  ),
  page(
    "/subprocessors",
    "Subprocessors",
    "Services involved in hosting and security.",
    "docs/hosting-runbook.md",
  ),
  page(
    "/qr-codes",
    "Custom QR codes",
    "Create static QR codes in your browser and download SVG or PNG.",
    "frontend/lib/qr-code.ts",
  ),
  page(
    "/blog",
    "Engineering notes",
    "How we build and operate Relaymark.",
    "docs/adr/README.md",
  ),
  page(
    "/blog/shared-limits",
    "Why quick links share a global limit",
    "How we bound anonymous creation when visitors share a proxy.",
    "docs/adr/0064-anonymous-quick-shorten.md",
  ),
  page(
    "/blog/agent-labels",
    "How we tell an API call from an agent request",
    "What a client header can tell us about a short link.",
    "docs/adr/0063-link-attribution.md",
  ),
  page(
    "/blog/pausing-writes",
    "How we pause writes without breaking redirects",
    "How we handle restrictions while the database is unavailable.",
    "docs/adr/0061-runtime-feature-flags.md",
  ),
];
export const publicPaths = publicPages.map((p) => p.path);
export function contentFor(path: string) {
  const result = publicPages.find((p) => p.path === path);
  if (!result) throw new Error("Unknown public page");
  return result;
}
