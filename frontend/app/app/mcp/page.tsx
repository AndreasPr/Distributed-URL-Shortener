"use client";
import { useConsoleUsage } from "../../../components/SidebarUsage";
import { Card, CardHeader, CardTitle, CardContent, CardDescription } from "../../../components/ui/card";
import { Table, TableHeader, TableBody, TableHead, TableRow, TableCell } from "../../../components/ui/table";
import { Bot, Zap, ExternalLink } from "lucide-react";
import { useDemoMode } from "../../../lib/auth/demo-route";
import { designFont } from "../../../lib/design-font";
import { originLabel } from "../../../lib/link-attribution";
import tools from "../../../lib/mcp-manifest.json";
import { CodeBlock } from "../../../components/ui/code-block";
import { Button } from "../../../components/ui/button";
import { Badge } from "../../../components/ui/badge";

const clientConfig = `{
  "mcpServers": {
    "url-shortener": {
      "command": "/ABSOLUTE/PATH/TO/REPO/.venv/bin/python",
      "args": ["-m", "mcp_server.app"],
      "env": {
        "PYTHONPATH": "/ABSOLUTE/PATH/TO/REPO/mcp-server",
        "MCP_API_BASE_URL": "http://localhost:8000",
        "MCP_ALLOW_WRITE": "false",
        "MCP_GITHUB_ENABLED": "false",
        "MCP_SLACK_POST_ENABLED": "false"
      }
    }
  }
}`;

export default function McpPage() {
  const demo = useDemoMode();
  const { data, failed, retry } = useConsoleUsage();
  const failure = failed ? "Attribution counts unavailable." : "";
  return (
    <main data-design="v2" className={designFont.variable}>
      <div className="space-y-6 animate-in fade-in duration-150">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <Bot className="w-5 h-5 text-indigo-500" />
              <span>Model Context Protocol (MCP) Server{demo && " — Sample"}</span>
            </h1>
            <p className="text-xs text-muted-foreground">
              Run the on-demand stdio server in your own MCP client. This page does not connect an agent or execute
              tools.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button asChild size="sm">
              <a href="https://github.com/AndreasPr/Distributed-URL-Shortener" target="_blank" rel="noreferrer">
                GitHub Repo
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </Button>
          </div>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-1 min-w-0">
            <CardHeader>
              <CardTitle className="text-base">Link creation origins {demo && "— Sample"}</CardTitle>
              <CardDescription>Non-deleted workspace links, including archived links.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-xs">
              <section
                aria-label="Creation attribution"
                className="p-3.5 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50 dark:bg-black/20 space-y-2"
              >
                {failure ? (
                  <div role="alert">
                    {failure}
                    <Button variant="outline" onClick={retry}>
                      Retry counts
                    </Button>
                  </div>
                ) : !data ? (
                  <p className="screen-loading" role="status">
                    Loading counts…
                  </p>
                ) : !data.attribution ? (
                  <p>Attribution counts unavailable.</p>
                ) : (
                  <dl className="grid gap-3 sm:grid-cols-2">
                    {(["human", "api", "agent", "unknown"] as const).map((via) => (
                      <div key={via} className="rounded-lg border bg-card p-4">
                        <dt>{originLabel(via)}</dt>
                        <dd className="text-2xl font-semibold">{data.attribution?.[via]}</dd>
                      </div>
                    ))}
                  </dl>
                )}
                <p>
                  Agent labels are self-reported. These counts never determine authorization, billing or abuse
                  decisions.
                </p>
              </section>
              <aside className="space-y-1.5 text-slate-600 dark:text-slate-400">
                <h2 className="font-semibold">Not built yet</h2>
                <p>
                  There is no browser simulator, hosted agent registration, per-agent permissions or agent click
                  analytics.
                </p>
              </aside>
            </CardContent>
          </Card>
          <Card className="lg:col-span-2 min-w-0">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base">Client setup</CardTitle>
                <CardDescription>Add this stanza to your agent’s JSON configuration file</CardDescription>
              </div>
            </CardHeader>
            <CardContent className="space-y-4 text-xs">
              <p>
                The API key is a secret. Never paste it into chat, a shared configuration, a screenshot or version
                control. Set MCP_API_KEY through your client’s private environment. Replace the paths and API origin
                below; values are placeholders. Writes require MCP_ALLOW_WRITE=true and appropriate API authorization.
                MCP_AGENT_LABEL is optional, self-reported and must contain no secrets or personal data.
              </p>{" "}
              <CodeBlock title="Private stdio client configuration" code={clientConfig} />
            </CardContent>
          </Card>
        </div>
        <section aria-label="Tool manifest">
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Zap className="w-4 h-4 text-amber-500" />
                <span>Exposed MCP Tool Manifest</span>
              </CardTitle>
              <CardDescription>
                Generated from the server’s TOOLS definition. Admin-scope review/activity tools currently require a
                human platform-admin token at the API, which this API-key-only MCP transport cannot supply. They return
                an explicit API error; admin scope alone is insufficient. Optional GitHub and Slack integrations are
                disabled by default.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <Table tabIndex={0} aria-label="Tool definitions">
                <TableHeader>
                  <TableRow>
                    <TableHead>Tool Name</TableHead>
                    <TableHead>Schema Description</TableHead>

                    <TableHead>Required scope</TableHead>
                    <TableHead>Access</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tools.map((tool) => (
                    <TableRow key={tool.name}>
                      <TableCell className="font-mono text-xs font-semibold text-indigo-600 dark:text-indigo-400 align-top">
                        <h3>{tool.name}</h3>
                      </TableCell>
                      <TableCell className="text-xs text-slate-600 dark:text-slate-400 align-top max-w-sm whitespace-normal">
                        {tool.description}
                      </TableCell>
                      <TableCell className="align-top">
                        <Badge variant="secondary">Required scope: {tool.required_scope}</Badge>
                      </TableCell>
                      <TableCell className="align-top">
                        <Badge variant="secondary">{tool.writes ? "Write" : "Read"}</Badge>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </section>
      </div>
    </main>
  );
}
