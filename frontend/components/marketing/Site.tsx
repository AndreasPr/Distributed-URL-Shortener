import Link from "next/link";
import { designFont } from "../../lib/design-font";
import { MarketingHeader } from "./Header";
import { Mark } from "./Mark";
import "./marketing.css";

const columns = {
  Platform: [
    ["QR Code Studio", "/qr-codes"],
    ["Link-in-Bio Profiles", "/#bio"],
    ["Real-World Use Cases", "/use-cases"],
    ["Developers & MCP", "/developers"],
    ["Pricing & Quotas", "/pricing"],
    ["API Docs & Quickstart", "/docs"],
  ],
  Resources: [
    ["Blog", "/blog"],
    ["Features", "/features"],
    ["MCP Agent Setup", "/features#mcp"],
    ["Click Analytics", "/features#analytics"],
    ["Explore the demo", "/demo"],
    ["Changelog", "/changelog"],
  ],
  "Trust & Company": [
    ["About", "/about"],
    ["Contact", "/contact"],
    ["Security", "/security"],
  ],
  "Legal & Privacy": [
    ["Acceptable use", "/aup"],
    ["Cookies", "/cookies"],
    ["Subprocessors", "/subprocessors"],
    ["Terms", "/terms"],
    ["Privacy", "/privacy"],
    ["Report Abuse", "/abuse"],
  ],
};
function MarketingFooter() {
  return (
    <footer className="border-t border-divider bg-background py-12 px-4 sm:px-6 text-xs text-muted-foreground">
      <div className="max-w-7xl mx-auto grid grid-cols-2 lg:grid-cols-5 gap-8">
        <div className="space-y-3 col-span-2 lg:col-span-1">
          <div className="brand-name text-foreground">
            <Mark small />
            Relaymark
          </div>
          <p className="leading-relaxed">
            Manage short links, QR codes and bio pages in a workspace or through
            the API and MCP server.
          </p>
          <p className="text-[11px] text-success font-medium">
            ● Free plan available
          </p>
        </div>
        {Object.entries(columns).map(([heading, items]) => (
          <div key={heading}>
            <p className="font-semibold text-foreground uppercase tracking-wider text-[11px] mb-2">
              {heading}
            </p>
            <ul className="space-y-1.5">
              {items.map(([label, url]) => (
                <li key={url}>
                  <Link href={url} className="hover:text-primary">
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="max-w-7xl mx-auto mt-8 pt-6 border-t flex flex-wrap justify-between gap-3 text-[11px]">
        <span>© Relaymark</span>
        <span className="font-mono text-warning">
          Free-tier hosting · The server may sleep between visits. Quotas apply.
        </span>
        <div className="flex gap-3">
          <Link href="/terms">Terms</Link>
          <Link href="/privacy">Privacy</Link>
          <Link href="/abuse">Abuse</Link>
        </div>
      </div>
    </footer>
  );
}
export function Site({
  path,
  children,
}: {
  path: string;
  children: React.ReactNode;
}) {
  return (
    <div
      data-public-page={path}
      data-design="v2"
      className={designFont.variable + " marketing min-h-screen flex flex-col"}
    >
      <a
        href="#public-content"
        className="sr-only focus:not-sr-only focus:fixed left-4 top-4 z-50 bg-primary text-primary-foreground p-3"
      >
        Skip to content
      </a>
      <MarketingHeader />
      <main
        data-design={path === "/health" ? "v2" : undefined}
        id="public-content"
        tabIndex={-1}
        className="flex-1 flex flex-col"
      >
        {children}
      </main>
      <MarketingFooter />
    </div>
  );
}
