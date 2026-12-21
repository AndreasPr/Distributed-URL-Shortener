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
import {Smartphone,Plus,Trash2,Copy,Check,ExternalLink,Palette,Settings} from 'lucide-react';
import {Badge} from './ui/badge';
import {Card,CardHeader,CardTitle,CardContent} from './ui/card';

const empty=():BioInput=>({handle:'',display_name:'',bio:'',theme:'minimal-slate',published:false,links:[]});
export default function BioEditor(){
 const identity=useWorkspaceIdentity()?.identity;const demo=isDemoRoute();const workspace=demo?'sample':identity?.workspace_id;
 const canEdit=demo||identity?.role==='admin'||identity?.role==='owner';
 const currentWorkspace=useRef(workspace);
 const [retry,setRetry]=useState(0);const [loadFailed,setLoadFailed]=useState(false);
 const [form,setForm]=useState<BioInput>(empty);const [saved,setSaved]=useState<BioPage|null>(null);const [loading,setLoading]=useState(true);const [loadedFor,setLoadedFor]=useState<string|null>(null);const [error,setError]=useState('');const [busy,setBusy]=useState(false);const [confirm,setConfirm]=useState<'publish'|'unpublish'|'delete'|null>(null);const [notice,setNotice]=useState('');
 useEffect(()=>{currentWorkspace.current=workspace;if(!workspace)return;let active=true;apiClient.getBio(workspace).then(result=>{if(active){setLoadFailed(false);setSaved(result.page);setForm(result.page?{handle:result.page.handle,display_name:result.page.display_name,bio:result.page.bio,theme:result.page.theme,published:result.page.published,links:result.page.links.map(l=>({title:l.title,short_code:l.short_code,active:l.active}))}:empty());setLoading(false);setLoadedFor(workspace)}}).catch(e=>{if(active){setLoadFailed(true);setSaved(null);setForm(empty());setError(e instanceof Error?e.message:'Unable to load bio page');setLoading(false);setLoadedFor(workspace)}});return()=>{active=false}},[workspace,retry]);
 async function save(action:'save'|'publish'|'unpublish'|'delete'){
  if(!workspace||!canEdit||busy)return;setCopied(false);setBusy(true);setError('');setNotice('');
  try{const result=await apiClient.saveBio(workspace,{...form,published:action==='publish'?true:action==='unpublish'?false:form.published,delete:action==='delete'});if(currentWorkspace.current!==workspace)return;setSaved(result.page);setForm(result.page?{handle:result.page.handle,display_name:result.page.display_name,bio:result.page.bio,theme:result.page.theme,published:result.page.published,links:result.page.links.map(l=>({title:l.title,short_code:l.short_code,active:l.active}))}:empty());setNotice(action==='delete'?'Page deleted.':'Page saved.');setConfirm(null)}catch(e){setError(e instanceof Error?e.message:'Unable to save bio page')}finally{setBusy(false)}
 }
 const valid=validBioHandle(form.handle)&&validBioText(form.display_name,60,1)&&validBioText(form.bio,280)&&form.links.every(l=>validBioText(l.title,60,1));
  const [copied, setCopied] = useState(false);
  const published =
    !demo && loadedFor === workspace && saved?.published && !saved.disabled
      ? "/bio/" + encodeURIComponent(saved.handle)
      : null;
  return (
    <main data-design="v2" className={designFont.variable}>
      <div className="space-y-6 animate-in fade-in duration-150">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-2">
              <span>Link-in-Bio Profile Studio</span>
              {saved && loadedFor === workspace && (
                <Badge variant="secondary">
                  {saved.disabled
                    ? "Disabled"
                    : saved.published
                      ? "Published"
                      : "Draft"}
                </Badge>
              )}
            </h1>
            <p className="text-xs text-muted-foreground">
              Configure your mobile landing page, theme and curated buttons.
            </p>
          </div>
          {published && (
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(
                      new URL(published, location.origin).href,
                    );
                    setCopied(true);
                  } catch {
                    setError(
                      "Copy unavailable. Open the public page to copy its address.",
                    );
                  }
                }}
              >
                {copied ? (
                  <Check className="w-3.5 h-3.5 text-emerald-500" />
                ) : (
                  <Copy className="w-3.5 h-3.5" />
                )}
                {copied ? "Copied Bio URL" : "Copy Bio URL"}
              </Button>
              <Button asChild size="sm">
                <a href={published} target="_blank" rel="noreferrer">
                  <ExternalLink className="w-3.5 h-3.5" />
                  View Public Page
                </a>
              </Button>
            </div>
          )}
        </div>
        {demo && (
          <p>Sample — changes stay in memory and do not publish a real page.</p>
        )}{" "}
        {!canEdit && (
          <p>
            This page is read-only. Only workspace admins and owners can save
            changes.
          </p>
        )}
        {error && (
          <p role="alert">
            {error}{" "}
            <a
              href={demo ? "/demo/settings" : "/settings"}
              className="underline"
            >
              Review usage
            </a>
            {loadFailed && (
              <Button
                variant="outline"
                onClick={() => {
                  setError("");
                  setLoading(true);
                  setRetry((v) => v + 1);
                }}
              >
                Retry
              </Button>
            )}
          </p>
        )}
        {notice && <p role="status">{notice}</p>}{" "}
        {loading || loadedFor !== workspace ? (
          <p className="screen-loading" role="status">
            Loading bio page…
          </p>
        ) : loadFailed ? null : (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <div className="lg:col-span-7 space-y-6 min-w-0">
              <fieldset
                disabled={!canEdit || busy}
                className="min-w-0 space-y-6 text-xs"
              >
                <Card className="rounded-lg">
                  <CardHeader>
                    <CardTitle className="text-sm flex items-center gap-2">
                      <Settings className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                      <span>Profile Identity &amp; Copy</span>
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {" "}
                      <label className="block">
                        Handle
                        <Input
                          value={form.handle}
                          onChange={(e) =>
                            setForm({ ...form, handle: e.target.value })
                          }
                        />
                      </label>
                      <label className="block">
                        Display name
                        <Input
                          value={form.display_name}
                          maxLength={60}
                          onChange={(e) =>
                            setForm({ ...form, display_name: e.target.value })
                          }
                        />
                      </label>
                    </div>
                    <div>
                      <label
                        htmlFor="bio-summary"
                        className="text-xs font-semibold text-slate-700 dark:text-slate-300 block mb-1.5"
                      >
                        Bio Summary
                      </label>
                      <textarea
                        id="bio-summary"
                        value={form.bio}
                        maxLength={280}
                        onChange={(e) =>
                          setForm({ ...form, bio: e.target.value })
                        }
                        rows={2}
                        className="w-full p-2.5 text-xs rounded-lg border border-slate-300 dark:border-white/10 bg-white dark:bg-[#0f111a] text-slate-900 dark:text-slate-100 placeholder-slate-400 focus:border-blue-600 focus:ring-1 focus:ring-blue-600 outline-none"
                        placeholder="Tell visitors who you are and what you do..."
                      />
                    </div>
                    <div className="space-y-2 pt-1 border-t border-slate-100 dark:border-white/5">
                      <p className="text-xs font-semibold text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                        <Palette className="w-3.5 h-3.5 text-blue-500" />
                        Color Theme &amp; Palette
                      </p>
                      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
                        {bioThemes.map((theme) => (
                          <button
                            key={theme}
                            aria-pressed={form.theme === theme}
                            type="button"
                            onClick={() => setForm({ ...form, theme })}
                            className={`p-2.5 rounded-lg border text-xs text-left transition-all cursor-pointer flex items-center justify-between ${
                              form.theme === theme
                                ? "border-blue-600 ring-2 ring-blue-500/20 bg-blue-50/50 dark:bg-blue-950/20"
                                : "border-slate-200 dark:border-white/10 hover:border-slate-300 bg-white dark:bg-[#0f111a]"
                            }`}
                          >
                            <span className="font-medium text-slate-900 dark:text-slate-100 break-words">
                              {theme}
                            </span>
                            {form.theme === theme && (
                              <Check className="size-4 shrink-0" />
                            )}
                          </button>
                        ))}
                      </div>
                    </div>
                  </CardContent>
                </Card>
                <Card className="rounded-lg">
                  <CardHeader>
                    <div className="flex items-center justify-between gap-2 flex-wrap">
                      <CardTitle className="text-sm">
                        Profile Buttons ({form.links.length})
                      </CardTitle>
                      <Button
                        type="button"
                        variant="outline"
                        onClick={() =>
                          setForm({
                            ...form,
                            links: [
                              ...form.links,
                              { title: "", long_url: "", active: true },
                            ],
                          })
                        }
                      >
                        <Plus className="w-3.5 h-3.5" />
                        Add link
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="space-y-2 pt-1">
                      {form.links.map((link, i) => (
                        <fieldset
                          key={i}
                          className="min-w-0 space-y-2 p-3 rounded-lg border border-slate-200 dark:border-white/10 bg-slate-50/70 dark:bg-white/[0.02] text-xs"
                        >
                          <legend>Link {i + 1}</legend>
                          <label className="block">
                            Title {i + 1}
                            <Input
                              value={link.title}
                              onChange={(e) =>
                                setForm({
                                  ...form,
                                  links: form.links.map((l, n) =>
                                    n === i
                                      ? { ...l, title: e.target.value }
                                      : l,
                                  ),
                                })
                              }
                            />
                          </label>
                          {link.short_code ? (
                            <p>
                              Status:{" "}
                              {saved?.links.find(
                                (l) => l.short_code === link.short_code,
                              )?.status || "active"}{" "}
                              · Clicks:{" "}
                              {saved?.links.find(
                                (l) => l.short_code === link.short_code,
                              )?.clicks || 0}
                            </p>
                          ) : (
                            <label className="block">
                              Destination {i + 1}
                              <Input
                                type="url"
                                value={link.long_url || ""}
                                onChange={(e) =>
                                  setForm({
                                    ...form,
                                    links: form.links.map((l, n) =>
                                      n === i
                                        ? { ...l, long_url: e.target.value }
                                        : l,
                                    ),
                                  })
                                }
                              />
                            </label>
                          )}
                          <div className="flex flex-wrap gap-2">
                            <Button
                              type="button"
                              variant="outline"
                              disabled={i === 0}
                              onClick={() => {
                                const links = [...form.links];
                                [links[i - 1], links[i]] = [
                                  links[i],
                                  links[i - 1],
                                ];
                                setForm({ ...form, links });
                              }}
                            >
                              Move link {i + 1} up
                            </Button>
                            <Button
                              type="button"
                              variant="outline"
                              disabled={i === form.links.length - 1}
                              onClick={() => {
                                const links = [...form.links];
                                [links[i + 1], links[i]] = [
                                  links[i],
                                  links[i + 1],
                                ];
                                setForm({ ...form, links });
                              }}
                            >
                              Move link {i + 1} down
                            </Button>
                            <Button
                              type="button"
                              variant="outline"
                              onClick={() =>
                                setForm({
                                  ...form,
                                  links: form.links.filter((_, n) => n !== i),
                                })
                              }
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                              Remove link {i + 1}
                            </Button>
                          </div>
                        </fieldset>
                      ))}
                      <p>
                        Changing a destination requires removing the old row and
                        adding a new link. Removed links are archived on save.
                      </p>
                    </div>
                  </CardContent>
                </Card>
              </fieldset>
              {canEdit && (
                <div className="flex flex-wrap gap-2">
                  <Button
                    disabled={busy || !valid}
                    onClick={() => void save("save")}
                  >
                    Save
                  </Button>
                  <Button
                    disabled={busy || !valid}
                    onClick={() =>
                      setConfirm(form.published ? "unpublish" : "publish")
                    }
                  >
                    {form.published ? "Unpublish" : "Publish"}
                  </Button>
                  {saved && (
                    <Button
                      variant="destructive"
                      disabled={busy}
                      onClick={() => setConfirm("delete")}
                    >
                      Delete page
                    </Button>
                  )}
                </div>
              )}
              {saved?.disabled && (
                <p>This page is disabled by a platform operator.</p>
              )}
              <Card>
                <CardContent className="space-y-3 text-xs">
                  {" "}
                  <h2 className="text-xl">Approximate daily views</h2>
                  <p>
                    Bots are not filtered. Missing counts indicate unavailable
                    counters.
                  </p>
                  <ul className="grid sm:grid-cols-2 gap-2 font-mono">
                    {saved?.views.map((v) => (
                      <li key={v.date}>
                        {v.date}: {v.views ?? "Unavailable"}
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            </div>
            <div className="lg:col-span-5 flex flex-col items-center space-y-4 min-w-0">
              <div className="flex items-center justify-between w-full max-w-[320px]">
                <span className="text-xs font-semibold text-muted-foreground uppercase tracking-wider flex items-center gap-1.5">
                  <Smartphone className="w-3.5 h-3.5" />
                  <span>Live Mobile Mockup</span>
                </span>
                <span className="text-xs font-mono text-muted-foreground truncate max-w-[140px]">
                  /{form.handle}
                </span>
              </div>
              <BioRenderer
                preview
                sample={demo}
                data={{
                  ...form,
                  display_name: form.display_name || "Your name",
                  links: form.links
                    .filter((l) => l.active)
                    .map((l, i) => ({
                      title: l.title || "Link title",
                      short_code: l.short_code || `preview-${i}`,
                    })),
                }}
              />
            </div>{" "}
          </div>
        )}
  <Dialog open={confirm!==null} onOpenChange={open=>{if(!open&&!busy)setConfirm(null)}}><DialogContent data-design="v2" className={designFont.variable}><DialogTitle>{confirm==='delete'?'Delete bio page?':confirm==='publish'?'Publish bio page?':'Unpublish bio page?'}</DialogTitle><DialogDescription>{confirm==='delete'?'The page is removed and its short links are archived.':confirm==='publish'?'Anyone with the handle can view this unverified profile.':'The public page will become unavailable.'}</DialogDescription><Button disabled={busy} onClick={()=>confirm&&void save(confirm)}>Confirm</Button><Button variant="outline" disabled={busy} onClick={()=>setConfirm(null)}>Cancel</Button></DialogContent></Dialog>
 </div></main>
 );
}
