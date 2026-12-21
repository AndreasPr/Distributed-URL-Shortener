'use client';
import {PublishUsage} from './SidebarUsage';
import {useEffect,useState,useContext} from 'react';
import {apiClient,type WorkspaceUsage as Usage} from '../lib/api';
import {useWorkspaceIdentity} from './WorkspaceIdentity';
import {useDemoMode} from '../lib/auth/demo-route';
import {meterPercent,resetText,declarationLabel} from '../lib/entitlements';
import {originLabel} from '../lib/link-attribution';
import {Button} from './ui/button';
export function WorkspaceUsage(){
 const demo=useDemoMode(),shared=useWorkspaceIdentity(),workspace=shared?.identity?.workspace_id;
 const [loaded,setData]=useState<{workspace:string;result:Usage}|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0);
 useEffect(()=>{let active=true;if(!demo&&!workspace)return;
  apiClient.getWorkspaceUsage(workspace||'sample').then(result=>{if(active){setData({workspace:workspace||"sample",result});setError('');}}).catch(()=>{if(active){setData(null);setError('Workspace usage unavailable.');}});
  return()=>{active=false};
 },[demo,workspace,attempt]);
 const data=loaded?.workspace===(workspace||"sample")?loaded.result:null;
 const publish=useContext(PublishUsage);
 useEffect(()=>{
  const meter=data?.meters.find(item=>item.name==="workspace_links");
  if(!publish || !meter)return;
  publish({workspace:workspace||"sample",meter});
  return ()=>publish(null);
 },[data,publish,workspace]);
 // Never display the previous workspace's meters while switching.
 return <section id="usage" aria-label="Workspace usage" className="space-y-4">
 <h2 className="text-xl font-semibold">Workspace usage {demo&&<span>— Sample</span>}</h2>
 {error?<div role="alert">{error}<Button variant="outline" onClick={()=>setAttempt(v=>v+1)}>Retry usage</Button></div>:!data?<p className="screen-loading" role="status">Loading usage…</p>:<>
 <p>Plan: {data.plan.id} ({data.plan.status}). Daily limits apply to the caller across workspaces; keys use their owner’s allowance.</p>
 <div className="grid gap-4 sm:grid-cols-2">{data.meters.map(m=><article key={m.name} className="min-w-0 space-y-2 rounded-xl border bg-card p-4">
 <h3 className="font-semibold">{m.name.replaceAll('_',' ')}</h3><p>{m.used??'Unavailable'} / {m.limit} {m.unit}</p>
 {m.used!==null&&<div role="progressbar" aria-label={m.name.replaceAll('_',' ')} aria-valuemin={0} aria-valuemax={m.limit} aria-valuenow={Math.min(m.used,m.limit)} aria-valuetext={`${m.used} of ${m.limit}`} className="h-3 overflow-hidden rounded bg-muted"><div className="h-full bg-primary" style={{width:`${meterPercent(m.used,m.limit)}%`}} /></div>}
 <p className="text-sm">{m.period} · {resetText(m.resets_at)}</p></article>)}</div>
 {data.attribution&&<>
 <h3 className="font-semibold">Workspace link origins</h3>
 <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
 {(['human','api','agent','unknown'] as const).map(via=><div className="rounded-lg bg-muted p-4" key={via}><dt>{originLabel(via)}</dt><dd className="text-2xl font-semibold tabular-nums">{data.attribution?.[via]}</dd></div>)}
 </dl></>}
 <h3 className="font-semibold">Future plans and limits</h3><div className="flex flex-wrap gap-3">{data.plans.filter(p=>p.status==='planned').map(p=><div key={p.id} className="rounded border p-3"><p className="capitalize">{p.id} — Planned</p><Button disabled>Billing is not available yet</Button></div>)}</div>
 <ul>{data.declared.map(p=><li key={p.name}>{p.name.replaceAll('_',' ')} — {declarationLabel(p)}</li>)}</ul>
 </>}
 </section>;
}
