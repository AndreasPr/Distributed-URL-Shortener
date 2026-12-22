'use client';
import {serviceSnapshot,subscribeService} from '../lib/reliability';
import { PasswordField } from './PasswordField';
import { passwordError } from '../lib/link-password';
import { useDemoMode } from '../lib/auth/demo-route';
import { useWorkspaceIdentity } from './WorkspaceIdentity';
import { useId, useState, useSyncExternalStore } from 'react';
import { toast } from 'sonner';
import { apiClient, type URLEntry } from '../lib/api';
import { parseTags, validatePatch, type LinkPatch } from '../lib/link-management';
import { designFont } from '../lib/design-font';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Dialog, DialogContent, DialogTitle, DialogDescription, DialogTrigger } from './ui/dialog';
function localDate(value:string|null) {
 if(!value)return '';const date=new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value)?value:value+'Z');
 if(!Number.isFinite(date.getTime()))return '';return new Date(date.getTime()-date.getTimezoneOffset()*60000).toISOString().slice(0,16);
}
export function EditLinkDialog({link,onSaved,icon}:{icon?:React.ReactNode;link:URLEntry;onSaved:()=>void}) {
 const [open,setOpen]=useState(false);
 const demo=useDemoMode(), shared=useWorkspaceIdentity();
 if(!demo && (!shared?.identity || shared.identity.role==='viewer'))return null;
 return <Dialog open={open} onOpenChange={setOpen}><DialogTrigger asChild><Button variant={icon?"ghost":"outline"} title={icon?"Edit":undefined} className={icon?"p-1.5 rounded hover:bg-slate-100 dark:hover:bg-white/10 text-muted-foreground hover:text-slate-900 dark:hover:text-white transition-colors":"min-h-11"} aria-label={`Edit ${link.short_code}`}>{icon ?? "Edit"}</Button></DialogTrigger>{open&&<EditContents link={link} onSaved={onSaved} close={()=>setOpen(false)}/>}</Dialog>;
}
function EditContents({link,onSaved,close}:{link:URLEntry;onSaved:()=>void;close:()=>void}) {
 const id=useId(),[title,setTitle]=useState(link.title||''),[tags,setTags]=useState(link.tags||[]),[draft,setDraft]=useState(''),[expiry,setExpiry]=useState(localDate(link.expires_at));
 const [error,setError]=useState(''),[busy,setBusy]=useState(false);
 const demo=useDemoMode();
 const controls=useSyncExternalStore(subscribeService,serviceSnapshot,serviceSnapshot).controls;
 const passwordOff=!demo&&controls?.password_links_enabled===false;
 const [password,setPassword]=useState(''),[action,setAction]=useState<'keep'|'set'|'remove'>('keep'),[confirmed,setConfirmed]=useState(false);
 function addTags(){try{setTags(parseTags([...tags,...parseTags(draft)]));setDraft('');setError('')}catch(e){setError((e as Error).message)}}
 async function save(e:React.FormEvent) {
  e.preventDefault();setError('');
  try {
   if(action==='set'&&passwordOff)throw new Error("Setting or changing link passwords is temporarily disabled. Removal and unlock still work.");
   const patch:LinkPatch & {password?:string|null}={title,tags:parseTags([...tags,...parseTags(draft)])};
   if(expiry!==localDate(link.expires_at))patch.expires_at=expiry?new Date(expiry).toISOString():null;
   validatePatch(patch);
   if(action!=='keep'){if(!confirmed)throw new Error('Confirm the password change.');if(action==='set' && passwordError(password))throw new Error(passwordError(password));patch.password=action==='remove'?null:password;}
   setBusy(true);await apiClient.updateUrl(link.short_code,patch);toast.success('Link updated.');onSaved();close();
  }catch(e){const cause=e as Error&{status?:number};if(cause.status===404){setError('This link is gone or not yours. The list has been refreshed.');toast.error('This link is gone or not yours. The list has been refreshed.');onSaved()}else setError(cause.message||'Could not update link.')}finally{setBusy(false);setPassword('');setConfirmed(false)}
 }
 return <DialogContent data-design="v2" className={`${designFont.variable} max-h-[90dvh] overflow-y-auto`}><DialogTitle>Edit link</DialogTitle><DialogDescription>Update metadata or expiry for {link.short_code}. Destination editing is not available.</DialogDescription>
 <form onSubmit={save} className="space-y-4"><label className="block" htmlFor={`${id}-title`}>Title<Input id={`${id}-title`} value={title} maxLength={120} onChange={e=>setTitle(e.target.value)} disabled={busy}/></label>
 <div><label htmlFor={`${id}-tags`}>Tags (up to 10, comma-separated)</label><Input id={`${id}-tags`} value={draft} onChange={e=>setDraft(e.target.value)} disabled={busy} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();addTags()}}}/><Button type="button" className="min-h-11 mt-2" variant="outline" disabled={busy} onClick={addTags}>Add tags</Button><div className="flex flex-wrap gap-2 mt-2">{tags.map(tag=><Button key={tag} type="button" variant="outline" className="min-h-11" disabled={busy} aria-label={`Remove tag ${tag}`} onClick={()=>setTags(tags.filter(t=>t!==tag))}>{tag} ×</Button>)}</div></div>
 <label className="block" htmlFor={`${id}-expiry`}>Expiry (your local time)<Input id={`${id}-expiry`} type="datetime-local" value={expiry} onChange={e=>setExpiry(e.target.value)} disabled={busy}/></label><Button type="button" variant="outline" className="min-h-11" disabled={busy} onClick={()=>setExpiry('')}>Clear expiry</Button>
 {!demo && <fieldset className="space-y-3"><legend>Password protection</legend>{passwordOff&&<p role="status">Setting or changing link passwords is temporarily disabled. Removal and unlock still work.</p>}<p>{link.password_protected?'This link is password protected.':'This link is not password protected.'}</p><label className="block">Password action<select className="block min-h-11 w-full rounded border bg-background" value={action} onChange={e=>{setAction(e.target.value as typeof action);setConfirmed(false);setPassword('')}}><option value="keep">Keep unchanged</option><option value="set" disabled={passwordOff}>{link.password_protected?'Change password':'Set password'}</option>{link.password_protected&&<option value="remove">Remove password</option>}</select></label>{action==='set'&&<PasswordField value={password} onChange={setPassword} label="New link password" newPassword required/>}{action!=='keep'&&<label className="flex min-h-11 items-center gap-2"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>{action==='remove'?'Remove protection: this link will redirect directly again.':'Confirm setting this password. Anyone with it can open the link.'}</label>}</fieldset>}
 {error&&<p role="alert">{error}</p>}<div className="flex gap-2"><Button type="button" variant="outline" className="min-h-11" disabled={busy} onClick={close}>Cancel</Button><Button className="min-h-11" disabled={busy}>{busy?'Saving…':'Save changes'}</Button></div></form></DialogContent>;
}
export function ArchiveLinkDialog({link,onSaved,icon}:{icon?:React.ReactNode;link:URLEntry;onSaved:()=>void}) {
 const [open,setOpen]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');const archived=!!link.archived_at,verb=archived?'Restore':'Archive';
 async function save(){setBusy(true);setError('');try{await apiClient.updateUrl(link.short_code,{archived:!archived});toast.success(archived?'Link restored.':'Link archived.');onSaved();setOpen(false)}catch(e){const cause=e as Error&{status?:number};setError(cause.status===404?'This link is gone or not yours. Refresh the list.':cause.message);if(cause.status===404)onSaved()}finally{setBusy(false)}}
 return <Dialog open={open} onOpenChange={value=>{if(!busy){setOpen(value);setError('')}}}><DialogTrigger asChild><Button variant={icon?"ghost":"outline"} title={icon?verb:undefined} className={icon?"p-1.5 rounded hover:bg-slate-100 dark:hover:bg-white/10 text-muted-foreground hover:text-slate-900 dark:hover:text-white transition-colors":"min-h-11"} aria-label={`${verb} ${link.short_code}`}>{icon ?? verb}</Button></DialogTrigger><DialogContent data-design="v2" className={designFont.variable}><DialogTitle>{verb} link?</DialogTitle><DialogDescription>{archived?'Restoring resumes redirects unless the link is expired or blocked.':'Archived links stop redirecting and keep click history.'} Archived links still count toward your workspace cap; delete to free capacity.</DialogDescription>{error&&<p role="alert">{error}</p>}<Button variant="outline" className="min-h-11" disabled={busy} onClick={()=>setOpen(false)}>Cancel</Button><Button className="min-h-11" disabled={busy} onClick={save}>{busy?'Saving…':`Confirm ${verb.toLowerCase()}`}</Button></DialogContent></Dialog>;
}
