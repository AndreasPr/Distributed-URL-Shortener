'use client';
import {useEffect,useState,useRef} from 'react';
import {apiClient,isDemoRoute} from '../lib/api';
import {type BioInput,type BioPage,bioThemes,validBioText,validBioHandle} from '../lib/bio';
import {useWorkspaceIdentity} from './WorkspaceIdentity';
import {BioRenderer} from './PublicBio';
import {Button} from './ui/button';
import {Input} from './ui/input';
import {Dialog,DialogContent,DialogTitle,DialogDescription} from './ui/dialog';
import {designFont} from '../lib/design-font';

const empty=():BioInput=>({handle:'',display_name:'',bio:'',theme:'minimal-slate',published:false,links:[]});
export default function BioEditor(){
 const identity=useWorkspaceIdentity()?.identity;const demo=isDemoRoute();const workspace=demo?'sample':identity?.workspace_id;
 const canEdit=demo||identity?.role==='admin'||identity?.role==='owner';
 const currentWorkspace=useRef(workspace);
 const [retry,setRetry]=useState(0);const [loadFailed,setLoadFailed]=useState(false);
 const [form,setForm]=useState<BioInput>(empty);const [saved,setSaved]=useState<BioPage|null>(null);const [loading,setLoading]=useState(true);const [loadedFor,setLoadedFor]=useState<string|null>(null);const [error,setError]=useState('');const [busy,setBusy]=useState(false);const [confirm,setConfirm]=useState<'publish'|'unpublish'|'delete'|null>(null);const [notice,setNotice]=useState('');
 useEffect(()=>{currentWorkspace.current=workspace;if(!workspace)return;let active=true;apiClient.getBio(workspace).then(result=>{if(active){setLoadFailed(false);setSaved(result.page);setForm(result.page?{handle:result.page.handle,display_name:result.page.display_name,bio:result.page.bio,theme:result.page.theme,published:result.page.published,links:result.page.links.map(l=>({title:l.title,short_code:l.short_code,active:l.active}))}:empty());setLoading(false);setLoadedFor(workspace)}}).catch(e=>{if(active){setLoadFailed(true);setSaved(null);setForm(empty());setError(e instanceof Error?e.message:'Unable to load bio page');setLoading(false);setLoadedFor(workspace)}});return()=>{active=false}},[workspace,retry]);
 async function save(action:'save'|'publish'|'unpublish'|'delete'){
  if(!workspace||!canEdit||busy)return;setBusy(true);setError('');setNotice('');
  try{const result=await apiClient.saveBio(workspace,{...form,published:action==='publish'?true:action==='unpublish'?false:form.published,delete:action==='delete'});if(currentWorkspace.current!==workspace)return;setSaved(result.page);setForm(result.page?{handle:result.page.handle,display_name:result.page.display_name,bio:result.page.bio,theme:result.page.theme,published:result.page.published,links:result.page.links.map(l=>({title:l.title,short_code:l.short_code,active:l.active}))}:empty());setNotice(action==='delete'?'Page deleted.':'Page saved.');setConfirm(null)}catch(e){setError(e instanceof Error?e.message:'Unable to save bio page')}finally{setBusy(false)}
 }
 const valid=validBioHandle(form.handle)&&validBioText(form.display_name,60,1)&&validBioText(form.bio,280)&&form.links.every(l=>validBioText(l.title,60,1));
 return <main data-design="v2" className={`${designFont.variable} mx-auto max-w-5xl space-y-6 p-4`}>
  <h1 className="text-3xl font-bold">Bio page</h1>{demo&&<p>Sample — changes stay in memory and do not publish a real page.</p>}
  {!canEdit&&<p>This page is read-only. Only workspace admins and owners can save changes.</p>}
  {error&&<p role="alert">{error} <a href={demo?'/demo/settings':'/settings'} className="underline">Review usage</a>{loadFailed&&<Button variant="outline" onClick={()=>{setError("");setLoading(true);setRetry(v=>v+1)}}>Retry</Button>}</p>}{notice&&<p role="status">{notice}</p>}
  {(loading||loadedFor!==workspace)?<p className="screen-loading" role="status">Loading bio page…</p>:loadFailed?null:<div className="grid min-w-0 gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
   <div className="min-w-0 space-y-4"><fieldset disabled={!canEdit||busy} className="min-w-0 space-y-4 rounded-xl border bg-card p-4">
    <label className="block">Handle<Input value={form.handle} onChange={e=>setForm({...form,handle:e.target.value})}/></label>
    <label className="block">Display name<Input value={form.display_name} maxLength={60} onChange={e=>setForm({...form,display_name:e.target.value})}/></label>
    <label className="block">Bio<Input value={form.bio} maxLength={280} onChange={e=>setForm({...form,bio:e.target.value})}/></label>
    <label className="block">Theme<select className="block min-h-11 w-full rounded border bg-background p-2" value={form.theme} onChange={e=>setForm({...form,theme:e.target.value})}>{bioThemes.map(t=><option key={t}>{t}</option>)}</select></label>
    {form.links.map((link,i)=><fieldset key={i} className="space-y-2 rounded border p-3"><legend>Link {i+1}</legend>
     <label className="block">Title {i+1}<Input value={link.title} onChange={e=>setForm({...form,links:form.links.map((l,n)=>n===i?{...l,title:e.target.value}:l)})}/></label>
     {link.short_code?<p>Status: {saved?.links.find(l=>l.short_code===link.short_code)?.status||'active'} · Clicks: {saved?.links.find(l=>l.short_code===link.short_code)?.clicks||0}</p>:<label className="block">Destination {i+1}<Input type="url" value={link.long_url||''} onChange={e=>setForm({...form,links:form.links.map((l,n)=>n===i?{...l,long_url:e.target.value}:l)})}/></label>}
     <div className="flex flex-wrap gap-2"><Button type="button" variant="outline" disabled={i===0} onClick={()=>{const links=[...form.links];[links[i-1],links[i]]=[links[i],links[i-1]];setForm({...form,links})}}>Move link {i+1} up</Button><Button type="button" variant="outline" disabled={i===form.links.length-1} onClick={()=>{const links=[...form.links];[links[i+1],links[i]]=[links[i],links[i+1]];setForm({...form,links})}}>Move link {i+1} down</Button><Button type="button" variant="outline" onClick={()=>setForm({...form,links:form.links.filter((_,n)=>n!==i)})}>Remove link {i+1}</Button></div>
    </fieldset>)}
    <p>Changing a destination requires removing the old row and adding a new link. Removed links are archived on save.</p>
    <Button type="button" variant="outline" onClick={()=>setForm({...form,links:[...form.links,{title:'',long_url:'',active:true}]})}>Add link</Button>
   </fieldset>
   {canEdit&&<div className="flex flex-wrap gap-2"><Button disabled={busy||!valid} onClick={()=>void save('save')}>Save</Button><Button disabled={busy||!valid} onClick={()=>setConfirm(form.published?'unpublish':'publish')}>{form.published?'Unpublish':'Publish'}</Button>{saved&&<Button variant="destructive" disabled={busy} onClick={()=>setConfirm('delete')}>Delete page</Button>}</div>}
   {saved?.disabled&&<p>This page is disabled by a platform operator.</p>}
   <h2 className="text-xl">Approximate daily views</h2><p>Bots are not filtered. Missing counts indicate unavailable counters.</p><ul>{saved?.views.map(v=><li key={v.date}>{v.date}: {v.views??'Unavailable'}</li>)}</ul>
   </div><div className="min-w-0 self-start rounded-xl border bg-card p-4 lg:sticky lg:top-32"><h2 className="mb-3 text-xl">Live preview</h2><BioRenderer preview sample={demo} data={{...form,display_name:form.display_name||'Your name',links:form.links.filter(l=>l.active).map((l,i)=>({title:l.title||'Link title',short_code:l.short_code||`preview-${i}`}))}}/></div>
  </div>}
  <Dialog open={confirm!==null} onOpenChange={open=>{if(!open&&!busy)setConfirm(null)}}><DialogContent data-design="v2" className={designFont.variable}><DialogTitle>{confirm==='delete'?'Delete bio page?':confirm==='publish'?'Publish bio page?':'Unpublish bio page?'}</DialogTitle><DialogDescription>{confirm==='delete'?'The page is removed and its short links are archived.':confirm==='publish'?'Anyone with the handle can view this unverified profile.':'The public page will become unavailable.'}</DialogDescription><Button disabled={busy} onClick={()=>confirm&&void save(confirm)}>Confirm</Button><Button variant="outline" disabled={busy} onClick={()=>setConfirm(null)}>Cancel</Button></DialogContent></Dialog>
 </main>
}
