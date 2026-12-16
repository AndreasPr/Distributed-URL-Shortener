'use client'
import { useDemoMode } from '../../lib/auth/demo-route'
import { useCallback, useEffect, useRef, useState } from 'react'
import { apiClient, APIError, type FlaggedURL } from '../../lib/api'
import { designFont } from '../../lib/design-font'
import { useWorkspaceIdentity } from '../../components/WorkspaceIdentity'
import { Card } from '../../components/ui/card'
import { Badge } from '../../components/ui/badge'
import { Button } from '../../components/ui/button'
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog'
const forbidden = 'This page is for platform administrators'
export default function FlaggedPage() {
  const demo = useDemoMode(), shared = useWorkspaceIdentity()
  const permitted = demo || shared?.identity?.platform_admin === true
  return <main data-moderation="" data-design="v2" className={`${designFont.variable} mx-auto max-w-6xl space-y-5 p-4 sm:p-8`}>
    <h1 className="text-3xl font-semibold">Flagged URLs</h1>
    <p>{demo ? 'Sample review queue; decisions stay in this tab until reload.' : 'A verified platform-admin session is required to review flagged links.'} Destinations are shown as text to avoid accidental visits.</p>
    {!demo && !shared?.identity ? <p role="status">{shared?.error || 'Checking permissions…'}</p> : !permitted ? <p>{forbidden}</p> : <Queue />}
  </main>
}
function Queue() {
  const [rows, setRows] = useState<FlaggedURL[]>([]), [offset, setOffset] = useState(0)
  const [loading, setLoading] = useState(true), [error, setError] = useState(''), [denied, setDenied] = useState(false)
  const [busy, setBusy] = useState<Set<string>>(new Set())
  const [selection, setSelection] = useState<{code: string; decision: 'allow'|'block'} | null>(null)
  const [actionError, setActionError] = useState('')
  const generation = useRef(0), sequence = useRef(0)
  const trigger = useRef<HTMLButtonElement | null>(null), heading = useRef<HTMLHeadingElement>(null)
  const load = useCallback(async (stepBack = false) => {
    const ticket = ++sequence.current, lifecycle = generation.current
    try {
      const result = await apiClient.listFlagged(offset)
      if (lifecycle !== generation.current || ticket !== sequence.current) return
      if (stepBack && !result.length && offset > 0) { setLoading(true); setOffset(value => Math.max(0, value - 50)); return }
      setRows(result); setError('')
    } catch (cause) {
      if (lifecycle !== generation.current || ticket !== sequence.current) return
      if (cause instanceof APIError && cause.status === 403) { setDenied(true); setRows([]) }
      else setError(cause instanceof Error ? cause.message : 'Unable to load review queue')
    } finally { if (lifecycle === generation.current && ticket === sequence.current) setLoading(false) }
  }, [offset])
  useEffect(() => {
    const lifecycle = generation, ticket = lifecycle.current
    void Promise.resolve().then(() => { if (ticket === lifecycle.current) void load() })
    return () => { lifecycle.current++ }
  }, [load])
  async function review() {
    if (!selection || busy.has(selection.code)) return
    const {code, decision} = selection, lifecycle = generation.current
    setBusy(previous => new Set(previous).add(code)); setSelection(null); setActionError('')
    try { await apiClient.reviewFlagged(code, decision); if (lifecycle === generation.current) await load(true) }
    catch (cause) {
      if (lifecycle !== generation.current) return
      if (cause instanceof APIError && cause.status === 403) {setDenied(true);setRows([])}
      else setActionError(cause instanceof Error ? cause.message : 'Review failed')
    } finally { if (lifecycle === generation.current) setBusy(previous => {const next = new Set(previous);next.delete(code);return next}) }
  }
  if (denied) return <p>{forbidden}</p>
  return <section className="space-y-4" aria-label="Review queue">
    <h2 ref={heading} tabIndex={-1} className="sr-only">Unreviewed links</h2>
    <Button className="min-h-11" variant="outline" disabled={loading} onClick={() => {setLoading(true);void load()}}>Refresh</Button>
    {error && <p role="alert">{error}</p>}{actionError && <p role="alert">{actionError}</p>}
    {loading && <p className="screen-loading" role="status">Loading…</p>}
    {!loading && !error && !rows.length && <p>No unreviewed links on this page.</p>}
    {!error && rows.map(row => <Card key={row.short_code} className="space-y-3 p-4">
      <h3 className="break-all text-lg font-semibold">{row.short_code}</h3><Badge variant={row.verdict === 'malicious' ? 'destructive' : 'secondary'}>{row.verdict}</Badge>{row.created_via==="anonymous" && <Badge variant="secondary">Anonymous</Badge>}
      <p className="break-all">{row.long_url}</p><p>Risk score: {row.score.toFixed(2)} · Source: {row.source}</p>
      {row.model && <p className="break-all">Model: {row.model}</p>}
      <ul className="list-disc pl-5">{row.reasons.map(reason => <li key={reason}>{reason.replaceAll('_', ' ')}</li>)}</ul>
      <div className="flex flex-wrap gap-3">{(['allow','block'] as const).map(decision => <Button key={decision} className="min-h-11" variant="outline" disabled={busy.has(row.short_code)} onClick={event => {trigger.current=event.currentTarget;setSelection({code:row.short_code,decision})}}>{decision === 'allow' ? 'Allow' : 'Block'}</Button>)}{busy.has(row.short_code) && <span role="status">Saving decision…</span>}</div>
    </Card>)}
    <div className="flex flex-wrap items-center gap-3">
      <Button className="min-h-11" variant="outline" disabled={loading || offset === 0} onClick={() => {setLoading(true);setRows([]);setOffset(value => Math.max(0,value-50))}}>Previous</Button>
      <span>Page {offset/50+1}</span>
      <Button className="min-h-11" variant="outline" disabled={loading || rows.length < 50} onClick={() => {setLoading(true);setRows([]);setOffset(value => value+50)}}>Next</Button>
    </div>
    <Dialog open={!!selection} onOpenChange={open => {if(!open)setSelection(null)}}>
      <DialogContent data-design="v2" className={`${designFont.variable} [&>button]:min-h-11 [&>button]:min-w-11`} onCloseAutoFocus={event => {event.preventDefault();(trigger.current?.isConnected && !trigger.current.disabled ? trigger.current : heading.current)?.focus()}}>
        <DialogTitle className="pr-10">{selection?.decision === 'allow' ? 'Allow link?' : 'Block link?'}</DialogTitle>
        <DialogDescription className="break-words">{selection?.code}: {selection?.decision === 'allow' ? 'The link redirects normally again. Existing expiry and deletion rules still apply.' : 'The link returns HTTP 451 and cannot be followed.'}</DialogDescription>
        <div className="flex flex-wrap gap-3"><Button className="min-h-11" variant="outline" onClick={() => setSelection(null)}>Cancel</Button><Button className="min-h-11" onClick={review}>Confirm {selection?.decision}</Button></div>
      </DialogContent>
    </Dialog>
  </section>
}
