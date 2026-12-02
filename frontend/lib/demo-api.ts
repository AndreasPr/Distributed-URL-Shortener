import { parseTags, normalizeTag, validatePatch, type LinkSearch, type LinkPatch } from './link-management';
import type { URLClient, URLEntry, FlaggedURL, Analytics, UrlStatus } from './api'

// Per-tab module memory only: no storage, network, real keys or real destinations.
export class DemoAPIClient implements URLClient {
  private deleted = new Map<string, URLEntry>()
  private sequence = 30
  private rows: URLEntry[] = Array.from({ length: 30 }, (_, i) => ({
    short_code: `sample${String(i + 1).padStart(2, '0')}`,
    long_url: `https://example.com/${['articles', 'guides', 'events', 'projects', 'news'][i % 5]}/${i + 1}`,
    title: null, tags: [], archived_at: null, expires_at: null, created_at: '2026-01-01T12:00:00Z', click_count: (i * 17 + 12) % 100,
  }))
  private flagged: FlaggedURL[] = this.rows.slice(0, 3).map((row, i) => ({
    ...row, verdict: i === 2 ? 'malicious' : 'suspicious', score: 0.6 + i * 0.15,
    reasons: [['credential_path'], ['excessive_subdomains'], ['brand_in_subdomain']][i],
    source: 'sample', model: null,
  }))
  private reviews = new Map<string, 'allow' | 'block'>()
  setApiKey(_key: string): void { /* Demo never stores credentials. */ }
  async shorten(longUrl: string, customAlias?: string, expiresAt?: string) {
    let url: URL
    try { url = new URL(longUrl) } catch { throw new Error('Enter a valid HTTP or HTTPS URL.') }
    if (!['http:', 'https:'].includes(url.protocol) || !url.hostname || url.username || url.password || longUrl.length > 2048)
      throw new Error('Use an HTTP or HTTPS URL without credentials, at most 2048 characters.')
    if (customAlias && (!/^[A-Za-z0-9_-]{3,32}$/.test(customAlias) || ['api', 'health', 'metrics', 'docs', 'admin'].includes(customAlias.toLowerCase())))
      throw new Error('Alias must be 3–32 letters, digits, hyphens or underscores, and not reserved.')
    if (expiresAt && (!Number.isFinite(Date.parse(expiresAt)) || Date.parse(expiresAt) <= Date.now())) throw new Error('Expiry must be in the future.')
    const code = customAlias || `demo${++this.sequence}`
    if (this.rows.some(row => row.short_code === code)) throw new Error('Alias is already taken in this tab.')
    const row = { title: null, tags: [], archived_at: null, expires_at: expiresAt || null, short_code: code, long_url: url.href, created_at: new Date().toISOString(), click_count: 0 }
    this.rows.unshift(row)
    return { ...row }
  }
  async listUrls(limit = 20) { return this.searchUrls({limit}); }
  async searchUrls({q='',tag='',status='active',limit=20,offset=0}: LinkSearch = {}) {
    if(!Number.isInteger(limit)||limit<1||limit>100)throw new Error('Limit must be 1–100.');
    if(!Number.isInteger(offset)||offset<0||q.length>100||!['active','archived','all'].includes(status))throw new Error('Invalid search.');
    const normalized=tag ? normalizeTag(tag) : '';
    return this.rows.filter(row=>(status==='all'||!!row.archived_at===(status==='archived')) && (!normalized||row.tags?.includes(normalized)) && [row.short_code,row.long_url,row.title||''].some(value=>value.toLowerCase().includes(q.toLowerCase())))
      .slice(offset,offset+limit).map(row=>({...row,tags:[...(row.tags||[])]}));
  }
  async getUrl(code: string) {
    const row=this.rows.find(row=>row.short_code===code);
    if(!row)throw Object.assign(new Error('This link is gone or not in your workspace.'),{status:404});
    return {...row,tags:[...(row.tags||[])]};
  }
  async updateUrl(code: string, patch: LinkPatch) {
    const clean=validatePatch(patch);await this.getUrl(code);
    const row=this.rows.find(row=>row.short_code===code)!;
    if('title' in clean)row.title=clean.title;
    if('tags' in clean)row.tags=parseTags(clean.tags!);
    if('expires_at' in clean)row.expires_at=clean.expires_at!;
    if('archived' in clean)row.archived_at=clean.archived ? row.archived_at||new Date().toISOString() : null;
    return this.getUrl(code);
  }
  async getAnalytics(code: string): Promise<Analytics> {
    const row = this.rows.find(row => row.short_code === code)
    if (!row) throw new Error('Sample code not found. Try sample01.')
    return { short_code: code, total_clicks: row.click_count, timestamps: Array.from({ length: row.click_count }, (_, i) => new Date(Date.UTC(2026, 0, 2, 12, i)).toISOString()) }
  }
  async deleteUrl(code: string) {
    const row = this.rows.find(row => row.short_code === code)
    if (row) this.deleted.set(code, row)
    this.rows = this.rows.filter(row => row.short_code !== code)
    this.flagged = this.flagged.filter(row => row.short_code !== code)
  }
  async listFlagged(offset = 0) { return this.flagged.filter(row => !this.reviews.has(row.short_code)).slice(offset, offset + 50).map(row => ({ ...row, reasons: [...row.reasons] })) }
  async reviewFlagged(code: string, decision: 'allow' | 'block') {
    if (!this.flagged.some(row => row.short_code === code)) throw new Error('Sample code not found.')
    this.reviews.set(code, decision)
  }
  async getHealth() { return { status: 'sample healthy', db: 'sample healthy', redis: 'sample healthy' } }
  async getControls() { return {signups_enabled:true, link_creation_enabled:true, llm_enabled:false, read_only_mode:false} }
  async getUrlStatus(code: string): Promise<UrlStatus> {
    const row = this.rows.find(row => row.short_code === code) || this.deleted.get(code)
    if (!row) throw Object.assign(new Error('Sample code not found.'), {status:404})
    const verdict = this.flagged.find(row => row.short_code === code)?.verdict ?? 'clean'
    const blocked = this.reviews.get(code) === 'block' || (verdict === 'malicious' && this.reviews.get(code) !== 'allow')
    return {short_code:code, status:this.deleted.has(code) ? 'deleted' : row.archived_at ? 'archived' : row.expires_at && Date.parse(row.expires_at) <= Date.now() ? 'expired' : blocked ? 'blocked' : 'active', expires_at:row.expires_at, verdict}
  }
}
