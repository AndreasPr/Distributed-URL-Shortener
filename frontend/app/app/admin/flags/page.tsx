'use client';
import {useEffect,useState,useRef} from 'react';
import {apiClient} from '../../../../lib/api';
import {flagLocked,validFlagReason,sampleFlags,type FlagsResponse,type RuntimeFlag} from '../../../../lib/flags';
import {useDemoMode} from '../../../../lib/auth/demo-route';
import {designFont} from '../../../../lib/design-font';
import {useWorkspaceIdentity} from '../../../../components/WorkspaceIdentity';
import {Button} from '../../../../components/ui/button';
import {Dialog,DialogContent,DialogTitle,DialogDescription} from '../../../../components/ui/dialog';
export default function FlagsPage(){
 const demo=useDemoMode(), shared=useWorkspaceIdentity();
 const permitted=demo||shared?.identity?.platform_admin===true;
 return <main data-moderation="" data-design="v2" className={`${designFont.variable} mx-auto max-w-5xl space-y-5 p-4 sm:p-8`}>
  <h1 className="text-3xl font-semibold">Feature controls</h1>
  <p>{demo?'Sample — fixed data; changes affect only this page until it is closed.':'These controls apply to everyone. Changes take effect when each service refreshes its settings.'}</p>
  {!demo&&!shared?.identity?<p role="status">{shared?.error||'Checking permissions…'}</p>:!permitted?<p role="alert">This page is for platform administrators (403).</p>:<Controls demo={demo}/>}
 </main>;
}
function Controls({demo}:{demo:boolean}){
 const trigger=useRef<HTMLButtonElement|null>(null);
 const [data,setData]=useState<FlagsResponse|null>(null),[error,setError]=useState(''),[attempt,setAttempt]=useState(0);
 const [selected,setSelected]=useState<RuntimeFlag|null>(null),[reason,setReason]=useState(''),[busy,setBusy]=useState(false),[message,setMessage]=useState('');
 useEffect(()=>{let active=true;(demo?Promise.resolve(sampleFlags()):apiClient.getFlags()).then(value=>{if(active)setData(value)}).catch(cause=>{if(active)setError(cause instanceof Error?cause.message:'Controls unavailable.')});return()=>{active=false};},[demo,attempt]);
 async function confirm(){
  if(!selected||busy||!validFlagReason(reason)||flagLocked(selected))return;
  setBusy(true);setError('');
  try{
   if(demo){setData(previous=>previous?{...previous,flags:previous.flags.map(flag=>flag.name===selected.name?{...flag,database_enabled:!flag.database_enabled,effective:flag.environment_enabled&&!flag.database_enabled}:flag)}:previous);setMessage('Sample updated locally.');}
   else{const result=await apiClient.setFlag(selected.name,!selected.database_enabled,reason);setData(result);setMessage(result.changed?'Feature control updated.':'No change was needed; no audit event was written.');}
   setSelected(null);setReason('');
  }catch(cause){setError(cause instanceof Error?cause.message:'Controls unavailable.');}
  finally{setBusy(false);}
 }
 return <>
 {error&&<div role="alert"><p>{error}</p><Button className="min-h-11" onClick={()=>{setError('');setAttempt(v=>v+1)}}>Retry controls</Button></div>}
 {!data&&!error&&<p className="screen-loading" role="status">Loading controls…</p>}
 {data&&<><section aria-label="Feature controls" className="grid gap-4 lg:grid-cols-2">{data.flags.map(flag=><article key={flag.name} className="min-w-0 rounded-xl border bg-card p-5 space-y-2 shadow-xs">
 <h2 className="text-lg font-semibold break-words">{flag.name}</h2><p>{flag.description}</p>
 <p>Environment ceiling: {flag.environment_enabled?'enabled':'disabled'} · Effective: {flag.effective?'enabled':'disabled'}</p>
 <p className="break-all text-sm">Last change: {flag.updated_at?`${new Date(flag.updated_at).toISOString()} · ${flag.actor_label||'unknown actor'}`:'No runtime change recorded'}</p>
 {flagLocked(flag)&&<p>Locked by the environment. Only the deployment can enable this feature.</p>}
 <Button className="min-h-11 min-w-11" role="switch" aria-checked={flag.database_enabled} aria-label={`Toggle ${flag.name}`} disabled={flagLocked(flag)||busy} onClick={event=>{trigger.current=event.currentTarget;setReason('');setError('');setSelected(flag)}}>{flag.database_enabled?'Enabled':'Disabled'}</Button>
 </article>)}</section>
 <section className="rounded-lg border p-4"><h2 className="text-lg font-semibold">READ_ONLY_MODE: {data.read_only_mode?'on':'off'}</h2><p>Read-only information. This emergency control is set in the deployment and works independently of these controls.</p></section>
 <section aria-label="Latest flag events" className="space-y-3"><h2 className="text-xl font-semibold">Latest 20 events</h2>{!data.events.length&&<p>No runtime changes recorded.</p>}{data.events.map(event=><article className="rounded-lg border p-3 break-words" key={event.id}><p>{event.flag}: {String(event.old_value)} → {String(event.new_value)}</p><p>{event.reason}</p><p className="break-all text-sm">{event.created_at} · {event.actor_label}</p></article>)}</section></>}
 <p role="status">{message}</p>
 <Dialog open={!!selected} onOpenChange={open=>{if(!open&&!busy){setSelected(null);setReason('')}}}><DialogContent onCloseAutoFocus={event=>{event.preventDefault();trigger.current?.focus()}} data-design="v2" className={`${designFont.variable} max-h-[85vh] overflow-y-auto`}><DialogTitle>Confirm feature change</DialogTitle><DialogDescription>Change {selected?.name} to {selected?.database_enabled?'disabled':'enabled'}. The reason is stored in the private audit history. Do not include secrets.</DialogDescription>
 <label htmlFor="flag-reason">Reason (1–200 characters)</label><textarea id="flag-reason" className="min-h-24 w-full rounded border bg-background p-2" maxLength={200} value={reason} onChange={event=>setReason(event.target.value)} disabled={busy}/>
 {error&&<p role="alert">{error}</p>}
 <Button className="min-h-11" disabled={!validFlagReason(reason)||busy} onClick={()=>void confirm()}>Confirm change</Button><Button className="min-h-11" variant="outline" disabled={busy} onClick={()=>{setSelected(null);setReason('')}}>Cancel</Button>
 </DialogContent></Dialog>
 </>;
}
