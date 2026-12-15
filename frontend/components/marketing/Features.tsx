import { tenMinuteBins } from "../../lib/marketing";
import {
  Code2,
  BarChart3,
  Webhook,
  Bot,
  Shield,
  Activity,
  Zap,
  Globe,
} from "lucide-react";
import { DemoAPIClient } from "../../lib/demo-api";
import { Card } from "../ui/card";
import { Action, Label, Example, mcp, SectionHeader } from "./Parts";

export async function Features() {
  const sample = new DemoAPIClient();
  const reports = await Promise.all(
    ["sample01", "sample02", "sample03", "sample04"].map((code) =>
      sample.getAnalytics(code),
    ),
  );
  return (
    <div className="w-full space-y-20 py-12 px-4 sm:px-6 max-w-7xl mx-auto">
      <SectionHeader path="/features" label="PLATFORM ARCHITECTURE">
        Six ways to create links, understand clicks and keep your workspace and the people who follow your links
        safe.
      </SectionHeader>
      <section
        id="api"
        className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center pt-4"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800/40 flex items-center justify-center text-blue-700 dark:text-blue-400">
              <Code2 className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-blue-700 dark:text-blue-400 uppercase tracking-wider">
              Section 01 · Developer API
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Create links with the REST API
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Give a script a scoped API key from a verified account. Set
            API_ORIGIN to the API address and replace the key placeholder before
            running this example.
          </p>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              <span>Create one link with POST /shorten</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              <span>
                Check a batch with POST /urls/bulk/validate before submitting it
              </span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              <span>Import valid rows together with POST /urls/bulk</span>
            </li>
          </ul>
          <div className="pt-2">
            <Action href="/docs" outline>
              Read the API guide
            </Action>
          </div>
        </div>
        <div>
          <Example />
        </div>
      </section>
      <section
        id="analytics"
        className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center pt-8 border-t border-slate-200 dark:border-white/10"
      >
        <div className="order-2 lg:order-1">
          <div className="grid grid-cols-2 gap-4">
            {reports.map(({ short_code, total_clicks, timestamps }, i) => {
              const Icon = [Zap, Globe, Bot, Activity][i];
              return (
                <Card key={short_code} className="panel ring-0 p-5 gap-0">
                  <div className="flex justify-between items-center text-xs text-muted-foreground">
                    <span>Sample · {short_code}</span>
                    <Icon className="size-4 text-primary" aria-hidden />
                  </div>
                  <p className="mt-3 text-2xl font-bold font-mono tabular-nums tracking-tight">
                    {total_clicks}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Clicks recorded
                  </p>
                  <svg
                    aria-hidden="true"
                    viewBox="0 0 120 24"
                    className="mt-2 w-full text-primary"
                  >
                    {tenMinuteBins(timestamps).map((count, bin) => {
                      return (
                        <rect
                          key={bin}
                          x={bin * 20}
                          y={24 - count * 2}
                          width={16}
                          height={count * 2}
                          rx={2}
                          fill="currentColor"
                        />
                      );
                    })}
                  </svg>
                </Card>
              );
            })}
          </div>
        </div>
        <div className="space-y-4 order-1 lg:order-2">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/40 flex items-center justify-center text-emerald-800 dark:text-emerald-400">
              <BarChart3 className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-emerald-800 dark:text-emerald-400 uppercase tracking-wider">
              Section 02 · Click Telemetry
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            See how each link performs
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Read click totals and timestamps for each short code. The sample
            charts group clicks into ten-minute intervals. New clicks can take
            time to appear.
          </p>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
              <span>View a link’s click history in the dashboard</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-600" />
              <span>Fetch results with GET /analytics/&#123;code&#125;</span>
            </li>
          </ul>
        </div>
      </section>
      <section
        id="events"
        className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center pt-8 border-t border-slate-200 dark:border-white/10"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800/40 flex items-center justify-center text-indigo-600 dark:text-indigo-400">
              <Webhook className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 uppercase tracking-wider">
              Section 03 · Event processing
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Click analytics in the background
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            After a redirect, a worker processes click events. Open analytics to
            see the results or read them from the API. Outbound webhooks are not
            available.
          </p>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-indigo-600" />
              <span>
                Redis Streams carries click events on the hosted service
              </span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-indigo-600" />
              <span>Workers can resume pending work after a restart</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-indigo-600" />
              <span>
                Repeated delivery of the same event does not add a second click
              </span>
            </li>
          </ul>
        </div>
        <div>
          <Example
            title="Sample · Click analytics"
            code={JSON.stringify(reports[0], null, 2)}
          />
        </div>
      </section>
      <section
        id="mcp"
        className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center pt-8 border-t border-slate-200 dark:border-white/10"
      >
        <div className="order-2 lg:order-1">
          <Example title="MCP · Example tool call" code={mcp} />
        </div>
        <div className="space-y-4 order-1 lg:order-2">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-800/40 flex items-center justify-center text-blue-700 dark:text-blue-400">
              <Bot className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-blue-700 dark:text-blue-400 uppercase tracking-wider">
              Section 04 · Autonomous Agents
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Native Model Context Protocol (MCP) Server
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Connect an MCP client to the local server with a scoped API key.
            Reads and writes use the same workspace permissions as the API.
            Writes require MCP_ALLOW_WRITE.
          </p>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              <span>create_short_url creates a link with write access</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              <span>get_analytics reads clicks for a short code</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
              <span>get_url_status checks the status of a link</span>
            </li>
          </ul>
          <div className="pt-2">
            <Action href="/developers" outline>
              Read MCP Guide
            </Action>
          </div>
        </div>
      </section>
      <section
        id="security"
        className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center pt-8 border-t border-slate-200 dark:border-white/10"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/40 flex items-center justify-center text-rose-600 dark:text-rose-400">
              <Shield className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-rose-600 dark:text-rose-400 uppercase tracking-wider">
              Section 05 · Security & Governance
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Control access and report abuse
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Choose who can manage links, add passwords and report suspicious
            destinations. Platform administrators review reports and can block
            harmful links.
          </p>
          <ul className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-600" />
              <span>Heuristics screen destinations for signs of phishing</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-600" />
              <span>Password protection uses scrypt hashing</span>
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-rose-600" />
              <span>Public reports require a security check</span>
            </li>
          </ul>
          <div className="pt-2">
            <Action href="/security" outline>
              Security practices
            </Action>
          </div>
        </div>
        <Card className="panel gap-0 py-0 ring-0">
          <div className="flex flex-col space-y-1.5 p-5 md:p-6 border-b border-slate-100 dark:border-white/5">
            <h3 className="text-base font-semibold leading-none tracking-tight">
              Link protection
            </h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              Checks apply at different stages of a link’s lifetime.
            </p>
          </div>
          <div className="p-5 md:p-6 space-y-3">
            <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800/30 flex items-center justify-between text-xs">
              <span className="font-semibold text-emerald-900 dark:text-emerald-200">
                Suspicious link
              </span>
              <Label>Warning</Label>
            </div>
            <div className="p-3 rounded-lg bg-blue-50 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-800/30 flex items-center justify-between text-xs">
              <span className="font-semibold text-blue-900 dark:text-blue-200">
                Malicious link
              </span>
              <Label>Blocked</Label>
            </div>
            <div className="p-3 rounded-lg bg-purple-50 dark:bg-purple-950/30 border border-purple-200 dark:border-purple-800/30 flex items-center justify-between text-xs">
              <span className="font-semibold text-purple-900 dark:text-purple-200">
                Rate limiting
              </span>
              <Label>Redis bucket</Label>
            </div>
          </div>
        </Card>
      </section>
      <section
        id="observability"
        className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-center pt-8 border-t border-slate-200 dark:border-white/10"
      >
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800/40 flex items-center justify-center text-amber-800 dark:text-amber-400">
              <Activity className="w-4 h-4" />
            </div>
            <span className="text-xs font-semibold text-amber-800 dark:text-amber-400 uppercase tracking-wider">
              Section 06 · Observability
            </span>
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Understand service health
          </h2>
          <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
            Check service readiness and explore the sample health dashboard.
            Operators can monitor requests, redirect latency and worker backlog.
            The hosted service has no uptime guarantee.
          </p>
          <div className="pt-2 flex items-center gap-3">
            <Action href="/demo/health">Explore sample health</Action>
            <Action href="/changelog" outline arrow={false}>
              Changelog
            </Action>
          </div>
        </div>
        <div className="p-5 rounded-lg border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-[#0f111a] font-mono text-xs text-slate-700 dark:text-slate-300 space-y-2">
          <div className="flex items-center justify-between text-[11px] text-muted-foreground pb-2 border-b border-slate-200 dark:border-white/5">
            <span>SIGNAL</span>
            <span>UNIT</span>
          </div>
          <div className="flex justify-between">
            <span>Request volume</span>
            <span className="text-emerald-800 dark:text-emerald-400 font-bold">
              Requests
            </span>
          </div>
          <div className="flex justify-between">
            <span>Redirect p95</span>
            <span className="text-emerald-800 dark:text-emerald-400 font-bold">
              Seconds
            </span>
          </div>
          <div className="flex justify-between">
            <span>Worker backlog</span>
            <span className="text-blue-700 dark:text-blue-400 font-bold">
              Events
            </span>
          </div>
          <div className="flex justify-between">
            <span>Cache hits</span>
            <span className="font-bold">Lookups</span>
          </div>
          <div className="flex justify-between">
            <span>HTTP errors</span>
            <span className="text-emerald-800 dark:text-emerald-400 font-bold">
              Responses
            </span>
          </div>
        </div>
      </section>
    </div>
  );
}
