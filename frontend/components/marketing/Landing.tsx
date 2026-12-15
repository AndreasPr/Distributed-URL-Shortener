import Link from "next/link";
import {
  ArrowRight,
  Shield,
  BarChart3,
  CheckCircle2,
  Terminal,
  QrCode,
  Link2,
  Smartphone,
  Compass,
  FileSpreadsheet,
} from "lucide-react";
import QuickShorten from "../QuickShorten";
import { Card } from "../ui/card";
import { contentFor } from "../../lib/content/public-pages";
import { freeDefaults as free } from "../../lib/entitlements";
import { DemoAPIClient } from "../../lib/demo-api";
import { sampleBio } from "../../lib/bio";
import { buildMatrix } from "../../lib/qr-code";
import { buildUTM } from "../../lib/utm";
import { Action, Label, Example, mcp, FAQ } from "./Parts";
import { Panels } from "./Interactions";
import { Plans } from "./Plans";

function FeatureRow({ children }: { children: React.ReactNode }) {
  return (
    <div className="p-6 sm:p-8 rounded-2xl border bg-card shadow-sm">
      {children}
    </div>
  );
}
export async function Landing({ nonce }: { nonce: string }) {
  const bio = sampleBio();
  const row = await new DemoAPIClient().getUrl("sample01");
  const matrix = buildMatrix("https://sample.invalid/" + row.short_code);
  const campaign = buildUTM(row.long_url, {
    utm_source: "newsletter",
    utm_medium: "email",
    utm_campaign: "black_friday_2026",
  });
  return (
    <div className="w-full space-y-20 sm:space-y-28 py-10 px-4 sm:px-6 max-w-7xl mx-auto">
      <section className="text-center max-w-4xl mx-auto space-y-6 pt-4 sm:pt-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-white/5 text-xs text-slate-700 dark:text-slate-300">
          <span className="w-2 h-2 rounded-full bg-emerald-500" />
          <span>Simple Short Links, Custom QR Codes & Link-in-Bio</span>
        </div>
        <h1 className="text-3xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-slate-900 dark:text-slate-100 leading-tight">
          {contentFor("/").title}
        </h1>
        <p className="text-base sm:text-lg text-slate-600 dark:text-slate-400 leading-relaxed max-w-2xl mx-auto">
          Create short links, design QR codes and bring your best work together
          on a bio page. See which links get clicks, or automate link creation with the API and MCP
          server.
        </p>
        <QuickShorten nonce={nonce} />
        <div className="flex justify-center flex-wrap gap-3 mt-8">
          <Action href="/signup" large>
            Get started for free
          </Action>
          <Action href="/demo" outline large>
            Explore the demo
          </Action>
        </div>
        <div className="flex flex-wrap items-center justify-center gap-4 text-xs text-muted-foreground pt-2">
          <Link
            href="/qr-codes"
            className="hover:text-blue-700 dark:hover:text-blue-400 transition-colors flex items-center gap-1.5"
          >
            <QrCode className="w-3.5 h-3.5 text-blue-500" />
            <span>Custom QR Codes</span>
          </Link>
          <span>·</span>
          <Link
            href="/#bio"
            className="hover:text-blue-700 dark:hover:text-blue-400 transition-colors flex items-center gap-1.5"
          >
            <Smartphone className="w-3.5 h-3.5 text-indigo-500" />
            <span>Link-in-Bio Pages</span>
          </Link>
          <span>·</span>
          <Link
            href="/use-cases"
            className="hover:text-blue-700 dark:hover:text-blue-400 transition-colors flex items-center gap-1.5"
          >
            <Compass className="w-3.5 h-3.5 text-emerald-500" />
            <span>Use Cases</span>
          </Link>
          <span>·</span>
          <Link
            href="/developers"
            className="hover:text-blue-700 dark:hover:text-blue-400 transition-colors flex items-center gap-1.5"
          >
            <Terminal className="w-3.5 h-3.5 text-amber-500" />
            <span>Developer Hub & MCP</span>
          </Link>
        </div>
      </section>
      <section className="space-y-8 max-w-5xl mx-auto">
        <div className="text-center space-y-2">
          <Label neutral>BUILT FOR EVERY WORKFLOW</Label>
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Tailored tools for how you share
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 max-w-xl mx-auto">
            Share your work, connect printed materials to the web, or add links
            to an automated workflow.
          </p>
        </div>
        <Panels
          label="Audience"
          names={[
            "For Creators",
            "Small Business",
            "Marketers",
            "Developers & AI",
          ]}
          panels={[
            <FeatureRow key="creators">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                <div className="space-y-4">
                  <span className="text-xs font-mono font-bold text-indigo-600 dark:text-indigo-400 uppercase">
                    Audience Showcase · Creators
                  </span>
                  <h3 className="text-2xl font-bold text-slate-900 dark:text-white">
                    One clean bio link for all your content and socials.
                  </h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                    Put your portfolio, shop and newsletter behind one address.
                    Choose a theme, set the order and publish a page that works
                    on mobile.
                  </p>
                  <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>
                        Choose a handle under <strong>/bio/</strong>
                      </span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>Choose from five color themes</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>See click counts for the links you share</span>
                    </li>
                  </ul>
                  <div className="pt-2">
                    <Action href="/demo/app/bio" outline>
                      Explore Link-in-Bio Editor
                    </Action>
                  </div>
                </div>
                <div className="max-w-xs mx-auto w-full p-4 rounded-3xl border-4 border-slate-800 bg-slate-900 text-white shadow-xl space-y-3 text-center">
                  <div
                    aria-hidden
                    className="size-16 mx-auto rounded-full border-2 border-white/20 grid place-items-center bg-indigo-600 font-bold"
                  >
                    SC
                  </div>
                  <div>
                    <h4 className="font-bold text-sm">{bio.display_name}</h4>
                    <p className="text-[11px] text-slate-300">{bio.bio}</p>
                  </div>
                  <div className="space-y-2 pt-2">
                    {[
                      bio.links[0].title,
                      "Weekly newsletter",
                      "Latest podcast episode",
                    ].map((title, i) => (
                      <div
                        key={title}
                        className="p-2.5 rounded-xl bg-slate-800/80 border border-slate-700 text-xs font-medium hover:bg-slate-700 transition-colors"
                      >
                        {["📸", "☕", "🎙️"][i]} {title}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </FeatureRow>,
            <FeatureRow key="business">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                <div className="space-y-4">
                  <span className="text-xs font-mono font-bold text-blue-700 dark:text-blue-400 uppercase">
                    Audience Showcase · Small Business
                  </span>
                  <h3 className="text-2xl font-bold text-slate-900 dark:text-white">
                    High-resolution QR codes for print, storefronts, and menus.
                  </h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                    Turn a short link into a QR code for a menu or sign. Choose
                    colors, preview the result and export the right format for
                    your printer.
                  </p>
                  <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>Use the same short link online and in print</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>
                        Vector SVG download with zero pixelation at any scale
                      </span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>Choose foreground and background colors</span>
                    </li>
                  </ul>
                  <div className="pt-2">
                    <Action href="/demo/dashboard" outline>
                      Try the QR tools
                    </Action>
                  </div>
                </div>
                <div className="p-6 rounded-2xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-[#07090e] text-center space-y-4 max-w-xs mx-auto">
                  <div className="p-4 rounded-xl bg-white dark:bg-white inline-block shadow-sm">
                    <svg
                      className="size-36 max-w-full"
                      aria-hidden="true"
                      viewBox={`0 0 ${matrix.length} ${matrix.length}`}
                      shapeRendering="crispEdges"
                    >
                      {matrix.map((row, y) =>
                        row.map(
                          (cell, x) =>
                            cell && (
                              <rect key={x} x={x} y={y} width={1} height={1} />
                            ),
                        ),
                      )}
                    </svg>
                  </div>
                  <div className="font-mono text-xs text-muted-foreground">
                    Sample · {row.short_code}
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Preview only. This code uses a reserved sample address.
                  </p>
                </div>
              </div>
            </FeatureRow>,
            <FeatureRow key="marketers">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                <div className="space-y-4">
                  <span className="text-xs font-mono font-bold text-emerald-800 dark:text-emerald-400 uppercase">
                    Audience Showcase · Marketers
                  </span>
                  <h3 className="text-2xl font-bold text-slate-900 dark:text-white">
                    Built-in UTM campaign tagging and bulk CSV import.
                  </h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                    Add campaign parameters before you shorten a URL. For a
                    whole campaign, check a CSV for errors before creating the
                    links together.
                  </p>
                  <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>Add source, medium and campaign tags</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>
                        Validate up to {free.bulk_rows} rows per CSV import
                      </span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>Check clicks for each campaign link</span>
                    </li>
                  </ul>
                  <div className="pt-2">
                    <Action href="/use-cases" outline>
                      Read Marketing Use Cases
                    </Action>
                  </div>
                </div>
                <div className="p-5 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-[#07090e] space-y-3 text-xs">
                  <div className="flex items-center justify-between border-b border-slate-200 dark:border-white/5 pb-2">
                    <span className="font-bold text-slate-900 dark:text-white">
                      Campaign Attribution
                    </span>
                    <Label>Sample</Label>
                  </div>
                  <div className="space-y-1.5 font-mono text-[11px]">
                    <div className="flex justify-between p-1.5 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/5">
                      <span className="text-muted-foreground">utm_source:</span>
                      <span className="text-blue-700 dark:text-blue-300 font-bold">
                        newsletter
                      </span>
                    </div>
                    <div className="flex justify-between p-1.5 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/5">
                      <span className="text-muted-foreground">utm_medium:</span>
                      <span className="text-emerald-800 dark:text-emerald-300 font-bold">
                        email
                      </span>
                    </div>
                    <div className="flex justify-between p-1.5 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-white/5">
                      <span className="text-muted-foreground">
                        utm_campaign:
                      </span>
                      <span className="text-amber-800 dark:text-amber-300 font-bold">
                        black_friday_2026
                      </span>
                    </div>
                  </div>
                  <div className="p-2 rounded bg-blue-50 dark:bg-blue-950/30 text-[11px] text-blue-800 dark:text-blue-300 font-mono break-all">
                    {campaign.url}
                  </div>
                </div>
              </div>
            </FeatureRow>,
            <FeatureRow key="developers">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
                <div className="space-y-4">
                  <span className="text-xs font-mono font-bold text-amber-800 dark:text-amber-400 uppercase">
                    Audience Showcase · Developers
                  </span>
                  <h3 className="text-2xl font-bold text-slate-900 dark:text-white">
                    Create short links from your software or an AI assistant.
                  </h3>
                  <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                    Use the REST API directly, or connect an MCP client to the
                    local server. Give each integration a scoped key and revoke
                    it when you’re done.
                  </p>
                  <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>Scoped keys for reading and writing links</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>MCP tools over standard input and output</span>
                    </li>
                    <li className="flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                      <span>
                        Separate human, API and self-reported agent activity
                      </span>
                    </li>
                  </ul>
                  <div className="pt-2">
                    <Action href="/developers" outline>
                      Open Developer Hub
                    </Action>
                  </div>
                </div>
                <div className="space-y-2">
                  <p className="text-xs font-mono text-muted-foreground">
                    Sample · cURL
                  </p>
                  <Example />
                </div>
              </div>
            </FeatureRow>,
          ]}
        />
      </section>
      <section className="p-8 sm:p-12 rounded-3xl border border-slate-200 dark:border-white/10 bg-slate-900 text-white space-y-8 max-w-5xl mx-auto shadow-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6 border-b border-slate-800 pb-6">
          <div className="space-y-2 max-w-xl">
            <span className="text-xs font-mono font-bold uppercase tracking-wider text-amber-400">
              Developer & Agent Infrastructure
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Building something? Use the API or the MCP server for AI agents.
            </h2>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
              Create links from scripts, validate imports and connect your
              assistant to a local MCP server. Set API_ORIGIN to your API
              address and replace the key placeholder.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <Action href="/developers" arrow={false}>
              Developer Hub
            </Action>
            <Action href="/docs" outline arrow={false}>
              API Docs
            </Action>
          </div>
        </div>
        <Panels
          code
          label="Code examples"
          names={["cURL REST API", "Model Context Protocol (MCP)"]}
          panels={[
            <Example key="api" />,
            <Example
              key="mcp"
              title="Call create_short_url with MCP_ALLOW_WRITE enabled"
              code={mcp}
            />,
          ]}
        />
      </section>
      <section className="space-y-8">
        <div className="text-center max-w-xl mx-auto space-y-2">
          <Label neutral>ALL-IN-ONE LINK PLATFORM</Label>
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Everything you need in one place
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Manage a single short link or prepare a campaign with a hundred destinations in one CSV file.
          </p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          <Card className="panel gap-0 py-0 ring-0">
            <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
              <div className="w-8 h-8 rounded-lg bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800/40 flex items-center justify-center text-blue-700 dark:text-blue-400 mb-2">
                <Link2 className="w-4 h-4" />
              </div>
              <h3 className="text-base font-semibold leading-none tracking-tight">
                Short Links & Custom Slugs
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Choose a memorable alias, set an expiry date or add a password
                before sharing.
              </p>
            </div>
          </Card>
          <Card id="qr" className="panel gap-0 py-0 ring-0">
            <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
              <div className="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800/40 flex items-center justify-center text-indigo-600 dark:text-indigo-400 mb-2">
                <QrCode className="w-4 h-4" />
              </div>
              <h3 className="text-base font-semibold leading-none tracking-tight">
                Custom QR Codes
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Choose your colors and export a PNG for sharing or an SVG for
                print.
              </p>
            </div>
          </Card>
          <Card id="bio" className="panel gap-0 py-0 ring-0">
            <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
              <div className="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/40 flex items-center justify-center text-emerald-800 dark:text-emerald-400 mb-2">
                <Smartphone className="w-4 h-4" />
              </div>
              <h3 className="text-base font-semibold leading-none tracking-tight">
                Link-in-Bio Pages
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Publish one mobile-friendly page with links to your latest work
                and social profiles.
              </p>
            </div>
          </Card>
          <Card className="panel gap-0 py-0 ring-0">
            <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
              <div className="w-8 h-8 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/40 flex items-center justify-center text-amber-800 dark:text-amber-400 mb-2">
                <FileSpreadsheet className="w-4 h-4" />
              </div>
              <h3 className="text-base font-semibold leading-none tracking-tight">
                UTM Builder & Bulk CSV
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Add campaign parameters and check a CSV before creating links in
                bulk.
              </p>
            </div>
          </Card>
          <Card className="panel gap-0 py-0 ring-0">
            <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
              <div className="w-8 h-8 rounded-lg bg-purple-50 dark:bg-purple-950/40 border border-purple-200 dark:border-purple-800/40 flex items-center justify-center text-purple-600 dark:text-purple-400 mb-2">
                <BarChart3 className="w-4 h-4" />
              </div>
              <h3 className="text-base font-semibold leading-none tracking-tight">
                Click Analytics
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Check how often a link was opened and when. Counts update as
                clicks are processed.
              </p>
            </div>
          </Card>
          <Card className="panel gap-0 py-0 ring-0">
            <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
              <div className="w-8 h-8 rounded-lg bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/40 flex items-center justify-center text-rose-600 dark:text-rose-400 mb-2">
                <Shield className="w-4 h-4" />
              </div>
              <h3 className="text-base font-semibold leading-none tracking-tight">
                Abuse Review
              </h3>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Report suspicious links for review. Visitors see a warning
                before opening a suspicious destination.
              </p>
            </div>
          </Card>
        </div>
      </section>
      <section className="space-y-8">
        <div className="text-center max-w-xl mx-auto space-y-2">
          <h2 className="text-2xl sm:text-3xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Simple, Transparent Pricing
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400">
            Start with a free workspace. Compare its limits with what’s being
            planned for creators, developers and teams.
          </p>
        </div>
        <Plans />
        <div className="text-center pt-2">
          <Link
            href="/pricing"
            className="text-xs font-semibold text-blue-700 dark:text-blue-400 hover:underline inline-flex items-center gap-1"
          >
            <span>Compare Free and planned tiers</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>
      </section>
      <FAQ />
      <section className="p-8 sm:p-12 rounded-3xl border border-slate-200 dark:border-white/10 bg-slate-100/70 dark:bg-[#0f111a] text-center space-y-4 max-w-4xl mx-auto">
        <h2 className="text-2xl sm:text-3xl font-extrabold text-slate-900 dark:text-slate-100">
          Ready to create your first short link or QR code?
        </h2>
        <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 max-w-lg mx-auto leading-relaxed">
          Start with a free workspace, choose an address, and share your first link on a printed menu or
          online.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <Action href="/signup" large>
            Get started for free
          </Action>
          <Action href="/pricing" outline large arrow={false}>
            Compare plans
          </Action>
        </div>
      </section>
    </div>
  );
}
