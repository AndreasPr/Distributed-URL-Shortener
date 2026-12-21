'use client';
import { OriginBadge } from "./OriginBadge";
import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { toast } from 'sonner';
import { apiClient, type Analytics, type UrlStatus, type URLEntry } from '../lib/api';
import { useDemoMode } from '../lib/auth/demo-route';
import { designFont } from '../lib/design-font';
import { EditLinkDialog, ArchiveLinkDialog } from './EditLinkDialog';
import { QrDialog } from './QrDialog';
import { shortLink } from '../lib/short-link';
import { formatDate } from '../lib/link-dates';
import { useWorkspaceIdentity } from './WorkspaceIdentity';
import { AnalyticsResults } from './AnalyticsResults';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Dialog, DialogContent, DialogTitle, DialogDescription, DialogTrigger } from './ui/dialog';
export default function LinkDetail({code}: {code: string}) {
  const demo = useDemoMode(), router = useRouter(), shared = useWorkspaceIdentity();
  const [result,setResult] = useState<{status:UrlStatus; analytics:Analytics; link:URLEntry} | null>(null);
  const [error,setError] = useState(''), [missing,setMissing] = useState(false), [loading,setLoading] = useState(true), [attempt,setAttempt] = useState(0);
  const [confirm,setConfirm] = useState(false), [busy,setBusy] = useState(false), [deleteError,setDeleteError] = useState('');
  useEffect(() => {
    let active = true;
    Promise.all([apiClient.getUrlStatus(code),apiClient.getAnalytics(code),apiClient.getUrl(code)]).then(([status,analytics,link]) => { if(active) setResult({status,analytics,link}); }).catch(cause => {
      if(active) { setMissing(cause?.status===404); setError(cause instanceof Error ? cause.message : 'Could not load link.'); }
    }).finally(() => { if(active) setLoading(false); });
    return () => { active=false; };
  },[code,attempt]);
  const retry = () => { setLoading(true);setError('');setMissing(false);setAttempt(value => value+1); };
  async function remove() {
    setBusy(true);setDeleteError('');
    try { await apiClient.deleteUrl(code);setConfirm(false);toast.success('Link deleted.');router.push(demo ? '/demo/dashboard' : '/dashboard'); }
    catch(cause) { setDeleteError(cause instanceof Error ? cause.message : 'Could not delete link.'); }
    finally { setBusy(false); }
  }
  async function copy() { try { await navigator.clipboard.writeText(demo ? code : shortLink(code));toast.success('Copied.'); } catch { toast.error('Copy unavailable; select the link to copy it manually.'); } }
  return <main data-design="v2" className={`${designFont.variable}${demo ? " p-4 sm:p-8" : ""}`}><div className="space-y-6">
    <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-2 text-xs"><Link className="inline-flex min-h-11 items-center text-xs font-medium text-slate-600 dark:text-slate-400" href={demo ? "/demo/links" : "/links"}>← Short Links</Link><span aria-hidden="true">/</span><span className="font-mono font-semibold break-all">{code}</span></nav>
    {(loading || missing || !result) && <h1>Link detail</h1>}
    {loading ? <p role="status">Loading link…</p> : missing ? <section><h2 className="text-xl">Link not found</h2><p>This link is unavailable in your workspace.</p></section> : error ? <div role="alert"><p>{error}</p><Button onClick={retry}>Retry</Button></div> : result && <>
      <div className="p-6 rounded-xl border border-slate-200 dark:border-white/10 bg-white dark:bg-[#0f111a] shadow-xs space-y-2 text-xs">
        <div className="flex flex-wrap items-center gap-2"><h1 aria-label="Link detail" className="min-w-0 break-all text-xl sm:text-2xl font-bold font-mono tracking-tight text-blue-600 dark:text-blue-400">{demo ? code : shortLink(code)}</h1><Button size="sm" variant="outline" onClick={copy}>Copy</Button></div>
        {demo && <p>This is not a working redirect link.</p>}
        <h2 className="text-xl break-words">{result.link.title || code}</h2><div className="flex flex-wrap gap-2">{result.link.tags?.map(tag=><Badge key={tag} variant="secondary">{tag}</Badge>)}</div>
        {result.status.status==='archived' && <p>Archived: redirects are paused. This link still counts toward your workspace cap; delete to free capacity.</p>}
        {result.link.password_protected && <Badge variant="secondary">Password protected</Badge>}
        <OriginBadge link={result.link}/><p>Status: <Badge variant="secondary">{result.status.status}</Badge></p>
        <p>Expiry: {result.status.expires_at ? formatDate(result.status.expires_at) : 'No expiry'}</p>
        <p>Safety review: {result.status.verdict ?? 'Not available'}</p>
        <><p className="break-all">Destination: {result.link.long_url}</p><p>Created: {formatDate(result.link.created_at)}</p></>
        {result.status.status==='blocked' && <p>This link is blocked by abuse review. <Link className="underline" href="/abuse">About abuse reporting</Link></p>}
      </div>
      <div className="flex items-center gap-4 border-b border-divider text-xs font-semibold">
        <a className="inline-flex min-h-11 items-center border-b-2 border-primary text-primary" href="#performance">Performance &amp; Analytics</a>
        <QrDialog code={code} passwordProtected={result.link.password_protected} />
      </div>
      <div id="performance"><AnalyticsResults data={result.analytics} /></div>
      {(demo || (shared?.identity && shared.identity.role!=='viewer')) && <div className="flex flex-wrap gap-2"><EditLinkDialog link={result.link} onSaved={retry}/><ArchiveLinkDialog link={result.link} onSaved={retry}/></div>}
      {(demo || (shared?.identity && shared.identity.role!=='viewer')) && <Dialog open={confirm} onOpenChange={open => { if(!busy) setConfirm(open); }}>
        <DialogTrigger asChild><Button variant="outline" onClick={() => setDeleteError('')}>Delete link</Button></DialogTrigger>
        <DialogContent data-design="v2" className={designFont.variable}><DialogTitle>Delete link?</DialogTitle><DialogDescription>It will stop redirecting. This cannot be undone here.</DialogDescription>
          {deleteError && <p role="alert">{deleteError}</p>}
          <Button variant="outline" disabled={busy} onClick={() => setConfirm(false)}>Cancel</Button><Button disabled={busy} onClick={remove}>{busy ? 'Deleting…' : 'Confirm delete'}</Button>
        </DialogContent>
      </Dialog>}
    </>}
  </div></main>;
}
