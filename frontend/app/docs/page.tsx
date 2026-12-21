import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/docs");
import {
  Rocket,
  KeyRound,
  Terminal,
  Bot,
  Gauge,
  TriangleAlert,
  Info,
} from "lucide-react";
import Link from "next/link";
import { Example, Label, mcp } from "../../components/marketing/Parts";
import { contentFor, evidenceUrl } from "../../lib/content/public-pages";
import { freeDefaults as free } from "../../lib/entitlements";
const topics = [
  [
    "quickstart",
    "Quickstart",
    "Create a workspace key with write access, then send your first link.",
    "API notes",
    "docs/api-changes.md",
  ],
  [
    "authentication",
    "Authentication & Headers",
    "Choose one sign-in method per request. Combining both returns HTTP 400.",
    "Sign-in guide",
    "docs/auth.md",
  ],
  [
    "api-reference",
    "API Reference Sample",
    "Read access covers links and analytics. Creating links requires write access.",
    "API behavior",
    "docs/api-changes.md",
  ],
  [
    "mcp-guide",
    "Model Context Protocol (MCP) Guide",
    "Run the MCP server separately. Supply MCP_API_BASE_URL and MCP_API_KEY privately. Writes are off by default.",
    "MCP setup",
    "docs/mcp.md",
  ],
  [
    "rate-limits",
    "Rate Limits & Quotas",
    `Free defaults to ${free.daily} links per user per day and ${free.total} per workspace. Keys share their owner’s daily allowance. Check Settings for current usage.`,
    "Free limits",
    "/pricing",
  ],
  [
    "error-codes",
    "HTTP Status & Error Codes",
    "Check the response before retrying. If a write times out, check your links before submitting it again.",
    "Troubleshooting",
    "docs/api-changes.md",
  ],
];
export default function Page() {
  return (
    <Site path="/docs">
      <div className="w-full max-w-7xl mx-auto py-10 px-4 sm:px-6 grid lg:grid-cols-4 gap-8">
        <nav
          aria-label="Documentation"
          className="lg:sticky top-20 self-start grid gap-1 text-xs"
        >
          <strong className="uppercase tracking-wider text-xs">
            On this page
          </strong>
          {topics.map(([id, name], index) => {
            const Icon = [
              Rocket,
              KeyRound,
              Terminal,
              Bot,
              Gauge,
              TriangleAlert,
            ][index];
            return (
              <a
                className="flex min-h-11 items-center gap-2.5 rounded-lg px-3 py-2 font-medium hover:bg-muted hover:text-primary"
                key={id}
                href={"#" + id}
              >
                <Icon aria-hidden className="size-4 shrink-0" />
                {name}
              </a>
            );
          })}
          <Link
            href="/developers"
            className="flex items-center border-t px-2 text-primary hover:underline"
          >
            Developer tools
          </Link>
        </nav>
        <div className="lg:col-span-3 min-w-0 space-y-12">
          {topics.map(([id, name, text, label, file], i) => (
            <section
              key={id}
              id={id}
              tabIndex={-1}
              className="space-y-4 border-t pt-6 first:border-none first:pt-0"
            >
              <div className="space-y-2 border-b border-slate-200 dark:border-white/10 pb-3">
                <Label>
                  {i + 1} / {topics.length}
                </Label>
                {i ? (
                  <h2 className="text-xl font-bold tracking-tight">{name}</h2>
                ) : (
                  <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">
                    {contentFor("/docs").title}
                  </h1>
                )}
              </div>
              <p
                className={i === 0 ? "text-sm leading-5" : "text-xs leading-4"}
              >
                {text}
              </p>
              {!i && (
                <>
                  <ol className="grid gap-3 rounded-lg border border-divider bg-card p-4 text-xs">
                    <li>
                      1. Open API keys and copy your new key before closing the
                      dialog.
                    </li>
                    <li>
                      2. Set API_ORIGIN to your API address and supply the key
                      privately.
                    </li>
                    <li>
                      3. Save the short code in the response to look up clicks
                      later.
                    </li>
                  </ol>
                  <Example caption />
                  <Example
                    caption
                    title="Sample response"
                    code={JSON.stringify(
                      {
                        created_via: "api",
                        agent_label: null,
                        short_code: "sample",
                      },
                      null,
                      2,
                    )}
                  />
                  <p className="rounded-lg border border-blue-200 dark:border-blue-900 bg-blue-50 dark:bg-blue-950/30 text-blue-900 dark:text-blue-200 p-4 text-xs leading-relaxed">
                    <Info aria-hidden className="inline size-4 mr-2" />
                    Choose a destination you control. Replace the sample address
                    before running the command. Keep the key out of your shell
                    history.
                  </p>
                </>
              )}
              {i === 1 && (
                <p className="rounded-lg border border-blue-200 dark:border-blue-900 bg-blue-50 dark:bg-blue-950/30 text-blue-900 dark:text-blue-200 p-4 text-xs leading-relaxed">
                  <Info aria-hidden className="inline size-4 mr-2" />
                  For a signed-in user, send Authorization: Bearer with
                  X-Workspace-ID. For an integration, use X-API-Key alone.
                  Revoke a compromised key from API keys and replace it in every
                  integration that used it.
                </p>
              )}
              {i === 3 && (
                <>
                  <Example caption code={mcp} title="MCP tool call" />
                  <p className="text-sm">
                    Enable writes only for a client you trust. Ask for
                    confirmation before using create_short_url.
                  </p>
                </>
              )}
              {i === 4 && (
                <p className="rounded-lg border border-divider bg-card p-4 text-xs leading-4">
                  A preview checks import rows without spending the daily
                  creation allowance. Archived links still take up workspace
                  space.
                </p>
              )}
              {(i === 2 || i === 5) && (
                <dl className="panel text-xs divide-y">
                  {(i === 2
                    ? [
                        "POST /shorten|Create a link",
                        "GET /urls|List workspace links",
                        "GET /analytics/{code}|Read clicks",
                        "DELETE /urls/{code}|Remove a link",
                      ]
                    : [
                        "401|Sign in again or check your key",
                        "402|Check the workspace limit",
                        "403|Check permissions and email verification",
                        "404|Check the code and workspace",
                        "429|Wait for Retry-After",
                      ]
                  ).map((line) => (
                    <div
                      key={line}
                      className="grid sm:grid-cols-2 p-4 gap-2 leading-relaxed"
                    >
                      <dt className="font-mono">{line.split("|")[0]}</dt>
                      <dd>{line.split("|")[1]}</dd>
                    </div>
                  ))}
                </dl>
              )}
              <Link
                className="inline-flex items-center text-sm underline"
                href={file.startsWith("/") ? file : evidenceUrl(file)}
              >
                {label}
              </Link>
            </section>
          ))}
        </div>
      </div>
    </Site>
  );
}
