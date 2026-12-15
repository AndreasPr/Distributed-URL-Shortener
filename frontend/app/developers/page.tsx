import { KeyRound, Layers, Terminal, Lock, BookOpen } from "lucide-react";
import { Site } from "../../components/marketing/Site";
import { publicMetadata } from "../../components/marketing/metadata";
export const metadata = publicMetadata("/developers");
import { Intro } from "../../components/marketing/Intro";
import { Example, Action, curl, mcp } from "../../components/marketing/Parts";
import { Panels } from "../../components/marketing/Interactions";
import tools from "../../lib/mcp-manifest.json";
import { freeDefaults } from "../../lib/entitlements";
const samples = [
  curl,
  mcp,
  `const response = await fetch(process.env.API_ORIGIN + "/shorten", {
  method: "POST",
  headers: {"Content-Type":"application/json","X-API-Key":process.env.API_KEY},
  body: JSON.stringify({long_url:"https://example.org/guide"})
});
console.log(response.status);`,
  `import os, json, urllib.request
request = urllib.request.Request(os.environ["API_ORIGIN"] + "/shorten",
    data=json.dumps({"long_url":"https://example.org/guide"}).encode(),
    headers={"Content-Type":"application/json","X-API-Key":os.environ["API_KEY"]})
with urllib.request.urlopen(request) as response:
    print(response.status)`,
];
export default function Page() {
  return (
    <Site path="/developers">
      <div className="w-full space-y-16 py-12 px-4 sm:px-6 max-w-7xl mx-auto">
        <Intro path="/developers" label="Developer tools" wide>
          <div className="flex flex-wrap justify-center items-center gap-3 pt-2">
            <Action href="/docs" arrow={false}>
              <BookOpen size={16} />
              Read API documentation
            </Action>
            <Action href="/app/keys" arrow={false} outline>
              <KeyRound size={16} />
              Manage API keys
            </Action>
          </div>
        </Intro>
        <div className="panel max-w-4xl mx-auto p-4">
          <Panels
            label="Request examples"
            names={["cURL", "MCP", "Node.js", "Python"]}
            panels={samples.map((code, i) => (
              <Example
                key={i}
                code={code}
                title={i === 1 ? "MCP tool call" : "Create a link"}
              />
            ))}
          />
        </div>
        <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
          {[
            [
              "Key scopes",
              "Read covers links and analytics. Use write for creation. Admin scope does not grant platform moderation.",
            ],
            [
              "Bulk creation",
              `POST /urls/bulk/validate then POST /urls/bulk with up to ${freeDefaults.bulk_rows} rows. Example body: {"rows":[{"long_url":"https://example.org"}]}`,
            ],
            [
              "Attribution",
              "A key with X-Relaymark-Client: mcp records agent. X-Relaymark-Agent-Label is optional and self-reported. Other key requests record api.",
            ],
            [
              "Separate credentials",
              "Use a server environment for API_KEY and API_ORIGIN. Do not bundle secrets into browser code.",
            ],
          ].map(([title, text], index) => {
            const Icon = [KeyRound, Layers, Terminal, Lock][index];
            return (
              <div key={title} className="panel p-5 space-y-2">
                <Icon aria-hidden className="size-9 p-2 rounded-lg bg-muted" />
                <h2 className="font-bold text-sm">{title}</h2>
                <p className="text-xs leading-relaxed">{text}</p>
              </div>
            );
          })}
        </div>
        <section className="panel p-6 space-y-6">
          <h2 className="text-xl font-bold tracking-tight">
            Connect your AI assistant to Relaymark tools
          </h2>
          <p className="text-xs sm:text-sm">
            Writes need MCP_ALLOW_WRITE=true. The list describes the client.
            Moderation needs a platform admin session. GitHub and Slack
            integrations are optional.
          </p>
          <div className="grid sm:grid-cols-3 gap-4 text-xs">
            {tools.map((t) => (
              <div key={t.name} className="rounded-lg border p-3">
                <strong className="font-mono">{t.name}</strong>
                <p>
                  Key scope: {t.required_scope} · {t.writes ? "Write" : "Read"}
                </p>
              </div>
            ))}
          </div>
        </section>
        <div className="text-center space-y-4">
          <h2 className="font-bold text-xl">Build your first integration</h2>
          <Action href="/docs">Read the guide</Action>
        </div>
      </div>
    </Site>
  );
}
