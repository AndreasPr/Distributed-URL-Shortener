'use client';
import {useEffect,useState} from 'react';
import {apiClient,type WorkspaceUsage} from '../../../lib/api';
import {useDemoMode} from '../../../lib/auth/demo-route';
import {useWorkspaceIdentity} from '../../../components/WorkspaceIdentity';
import {designFont} from '../../../lib/design-font';
import {originLabel} from '../../../lib/link-attribution';
import tools from '../../../lib/mcp-manifest.json';
import {CodeBlock} from '../../../components/ui/code-block';
import {Button} from '../../../components/ui/button';
import {Badge} from '../../../components/ui/badge';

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

export default function McpPage(){
 const demo=useDemoMode(),shared=useWorkspaceIdentity(),workspace=shared?.identity?.workspace_id;
 const [loaded,setLoaded]=useState<{workspace:string;data:WorkspaceUsage}|null>(null),[failure,setFailure]=useState(''),[attempt,setAttempt]=useState(0);
 useEffect(()=>{let active=true;if(!demo&&!workspace)return;
  apiClient.getWorkspaceUsage(workspace||'sample').then(data=>{if(active){setLoaded({workspace:workspace||'sample',data});setFailure('');}}).catch(()=>{if(active){setLoaded(null);setFailure('Attribution counts unavailable.');}});
  return()=>{active=false};
 },[demo,workspace,attempt]);
 const data=loaded?.workspace===(workspace||'sample')?loaded.data:null;
 return <main data-design="v2" className={`${designFont.variable} min-w-0 p-4 sm:p-8`}><div className="mx-auto max-w-5xl space-y-6">
 <h1 className="text-3xl font-semibold">MCP tools {demo&&'— Sample'}</h1>
 <p>Run the on-demand stdio server in your own MCP client. This page does not connect an agent or execute tools.</p>
 <section aria-label="Creation attribution" className="space-y-3 rounded-xl border bg-card p-5"><h2 className="text-xl font-semibold">Link creation origins {demo&&'— Sample'}</h2>
 <p>Non-deleted workspace links, including archived links. Informational only: never used for authorization, billing or abuse decisions. Agent labels are self-reported by API-key holders and do not verify an identity. Unknown means no attribution was recorded.</p>
 {failure?<div role="alert">{failure}<Button variant="outline" onClick={()=>{setFailure('');setAttempt(n=>n+1);}}>Retry counts</Button></div>:!data?<p className="screen-loading" role="status">Loading counts…</p>:!data.attribution?<p>Attribution counts unavailable.</p>:<dl className="grid gap-3 sm:grid-cols-2">{(['human','api','agent','unknown'] as const).map(via=><div key={via} className="rounded-lg border bg-card p-4"><dt>{originLabel(via)}</dt><dd className="text-2xl font-semibold">{data.attribution?.[via]}</dd></div>)}</dl>}
 </section>
 <section aria-label="Tool manifest" className="space-y-3"><h2 className="text-xl font-semibold">Available tool definitions</h2>
 <p>Generated from the server’s TOOLS definition. Admin-scope review/activity tools currently require a human platform-admin token at the API, which this API-key-only MCP transport cannot supply. They return an explicit API error; admin scope alone is insufficient. Optional GitHub and Slack integrations are disabled by default.</p>
 <ul className="grid gap-4 lg:grid-cols-2">{tools.map(tool=><li key={tool.name} className="min-w-0 rounded-lg border bg-card p-4"><h3 className="break-all font-mono font-semibold">{tool.name}</h3><p>{tool.description}</p><div className="mt-2 flex flex-wrap gap-2"><Badge variant="secondary">Required scope: {tool.required_scope}</Badge><Badge variant="secondary">{tool.writes?'Write':'Read'}</Badge></div></li>)}</ul>
 </section>
 <p>The API key is a secret. Never paste it into chat, a shared configuration, a screenshot or version control. Set MCP_API_KEY through your client’s private environment. Replace the paths and API origin below; values are placeholders. Writes require MCP_ALLOW_WRITE=true and appropriate API authorization. MCP_AGENT_LABEL is optional, self-reported and must contain no secrets or personal data.</p>
 <CodeBlock title="Private stdio client configuration" code={clientConfig}/>
 <section aria-label="Not available" className="space-y-3"><h2 className="text-xl font-semibold">Not provided today</h2><div className="grid gap-3 sm:grid-cols-3">{['Hosted MCP registration','Per-agent permissions','Agent click analytics'].map(name=><article key={name} className="rounded-lg border p-4"><h3 className="font-semibold">{name}</h3><Badge variant="secondary">Coming soon</Badge><p className="text-sm">Not implemented. No release date promised.</p></article>)}</div></section>
 </div></main>;
}
