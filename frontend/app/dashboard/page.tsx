'use client'
import Link from 'next/link'
import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { readLinkFilters } from '../../lib/link-management'
import { Button } from '../../components/ui/button'
import { Input } from '../../components/ui/input'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useDemoMode } from '../../lib/auth/demo-route'
import { apiClient, type URLEntry } from '../../lib/api'
import { designFont } from '../../lib/design-font'
import { linkStats } from '../../lib/link-dates'
import { Card } from '../../components/ui/card'
import { StatCard } from '../../components/ui/stat-card'
import { Onboarding } from '../../components/Onboarding'
import ShortenForm from '../../components/ShortenForm'
import URLTable from '../../components/URLTable'
export default function DashboardPage() {
  const demo = useDemoMode()
  const router=useRouter(), pathname=usePathname(), params=useSearchParams()
  const query=`${params}`
  const filters=readLinkFilters(new URLSearchParams(`${query}`))
  const filtered=!!(filters.q||filters.tag||filters.created_via||filters.status!=='active')
  const [hasMore,setHasMore]=useState(false)
  const controller=useRef<AbortController|null>(null)
  function changeFilters(change:Record<string,string>) {
    const next=new URLSearchParams(params.toString());Object.entries(change).forEach(([key,value])=>{if(value&&value!=='active')next.set(key,value);else next.delete(key)});
    router.replace(pathname+(next.toString()?'?'+next.toString():''),{scroll:false})
  }
  const clearFilters=()=>changeFilters({q:'',tag:'',status:'',created_via:''})
  const [status, setStatus] = useState('Checking')
  const [urls, setUrls] = useState<URLEntry[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [now, setNow] = useState(Date.now)
  const request = useRef({ generation: 0 })
  const reload = useCallback(async (offset=0) => {
    controller.current?.abort();const abort=new AbortController();controller.current=abort;
    const generation = ++request.current.generation
    setLoading(true); setError(null)
    try { const rows = await apiClient.searchUrls({...readLinkFilters(new URLSearchParams(`${query}`)),offset},abort.signal); if (generation === request.current.generation) {setUrls(previous=>offset ? [...previous,...rows] : rows);setHasMore(rows.length===20);} }
    catch (error) { if (!abort.signal.aborted && generation === request.current.generation) setError(error instanceof Error ? error.message : 'Could not load links.'); }
    finally { if (generation === request.current.generation) { setLoading(false); setNow(Date.now()); } }
  }, [query])
  useEffect(() => {
    let active = true
    const tracker = request.current
    const debounce=setTimeout(()=>{if(active)void reload()},300)
    apiClient.getHealth().then(health => { if (active) setStatus(health.status) }).catch(() => { if (active) setStatus('Unavailable') })
    const refresh = () => { void reload() }
    window.addEventListener('links-changed', refresh)
    const timer = setInterval(() => setNow(Date.now()), 30000)
    return () => { active = false; tracker.generation++; controller.current?.abort(); clearTimeout(debounce); clearInterval(timer); window.removeEventListener('links-changed', refresh) }
  }, [reload])
  const stats = linkStats(urls, now)
  const subset = 'Across shown links only'
  return <main data-design="v2" className={`${designFont.variable} min-h-screen p-4 sm:p-8`}>
    <div className="mx-auto max-w-6xl space-y-8">
      <h1 className="text-3xl font-semibold">Dashboard</h1>
      <section aria-label="Get started" className="space-y-6"><Onboarding /><Card className="p-4 sm:p-6"><ShortenForm /></Card></section>
      <section aria-label="Link statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {([['Links shown',stats.links],['Clicks across shown links',stats.clicks],['Expiring within 7 days',stats.expiring],['Expired',stats.expired]] as const).map(([title,value]) => <StatCard key={title} title={title} value={loading ? '…' : error ? 'Unavailable' : String(value)} description={subset} />)}
      </section>
      <Card className="p-4 sm:p-6"><h2 className="mb-4 text-xl font-semibold">Recent URLs</h2><div className="mb-4 grid gap-3 sm:grid-cols-3">
        <label htmlFor="link-search">Search links<Input id="link-search" maxLength={100} value={filters.q} onChange={e=>changeFilters({q:e.target.value})}/></label>
        <div><label htmlFor="link-status">Status</label><select id="link-status" className="block min-h-11 w-full rounded border bg-background px-2" value={filters.status} onChange={e=>changeFilters({status:e.target.value})}><option value="active">Active</option><option value="archived">Archived</option><option value="all">All</option></select></div>
        <label htmlFor="link-tag">Tag filter<Input id="link-tag" maxLength={32} value={filters.tag} onChange={e=>changeFilters({tag:e.target.value})}/></label>
        <div><label htmlFor="link-origin">Created via</label><select id="link-origin" className="block min-h-11 w-full rounded border bg-background px-2" value={filters.created_via||''} onChange={e=>changeFilters({created_via:e.target.value})}><option value="">All origins</option><option value="human">Human</option><option value="api">API</option><option value="agent">Agent (self-reported)</option><option value="unknown">Unknown</option></select></div>
      </div><p className="mb-3 text-sm text-muted-foreground">Active means not archived; expired or blocked links may still appear. Archived links still count toward your cap; delete to free capacity.</p>
      {filtered&&<div className="mb-3 flex flex-wrap gap-2">{(['q','tag','status','created_via'] as const).filter(key=>filters[key]&&(key!=='status'||filters.status!=='active')).map(key=><Button key={key} className="min-h-11" variant="outline" onClick={()=>changeFilters({[key]:''})} aria-label={`Remove ${key} filter`}>{key}: {filters[key]} ×</Button>)}<Button variant="outline" onClick={clearFilters}>Clear filters</Button></div>}
      <URLTable entries={urls} loading={loading && !urls.length} error={error} reload={() => { void reload() }} onTag={tag=>changeFilters({tag})} filtered={filtered} clearFilters={clearFilters}/>
      {hasMore&&!error&&<Button className="mt-4 min-h-11" disabled={loading} onClick={()=>void reload(urls.length)}>Load more</Button>}</Card>
      <Card className="p-4"><h2 className="font-semibold">Service status</h2><p>{status}</p><p className="text-sm text-muted-foreground">Status at page load</p><Link href={demo ? '/demo/health' : '/health'} className="underline">View health</Link></Card>
    </div>
  </main>
}
