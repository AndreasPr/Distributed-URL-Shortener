import {sampleBio,type BioPage,type BioInput} from "./bio";
import { sampleFlags } from "./flags";
import {sampleUsage} from "./entitlements";
import type {BulkRow,BulkPreview,RowResult} from "./csv";
import { parseTags, normalizeTag, validatePatch, type LinkSearch, type LinkPatch } from './link-management';
import type { URLClient, URLEntry, FlaggedURL, Analytics, UrlStatus } from './api'

// Local lexical guard only; real imports always use server URLCreate validation.
function publicHost(host:string):boolean {
 if(!host||host==='localhost'||host.endsWith('.localhost')||host.endsWith('.local'))return false;
 if(/^\d+(?:\.\d+){3}$/.test(host)){
  const [a,b,c]=host.split('.').map(Number);
  return !(a===0||a===10||a===127||a>=224||(a===100&&b>=64&&b<=127)||(a===169&&b===254)||(a===172&&b>=16&&b<=31)||(a===192&&(b===168||(b===0&&(c===0||c===2))))||(a===198&&(b===18||b===19||(b===51&&c===100)))||(a===203&&b===0&&c===113));
 }
 if(host.startsWith('[')){
  const text=host.slice(1,-1),parts=text.split('::'),left=parts[0]?parts[0].split(':'):[],right=parts[1]?parts[1].split(':'):[];
  const words=(parts.length===2?[...left,...Array(8-left.length-right.length).fill('0'),...right]:left).map(x=>parseInt(x,16));
  if(words.length!==8)return false;
  if(words.slice(0,5).every(x=>x===0)&&words[5]===65535)return publicHost([words[6]>>8,words[6]&255,words[7]>>8,words[7]&255].join('.'));
  return !((words.slice(0,7).every(x=>x===0)&&words[7]<=1)||(words[0]&0xfe00)===0xfc00||(words[0]&0xffc0)===0xfe80||(words[0]&0xff00)===0xff00||(words[0]===0x2001&&words[1]===0xdb8)||(words[0]===0x100&&words.slice(1,4).every(x=>x===0)));
 }
 return host.split('.').every(label=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label));
}

// Per-tab module memory only: no storage, network, real keys or real destinations.
export class DemoAPIClient implements URLClient {
  async anonymousShorten(){
    return {short_code:"sample",short_url:"https://sample.invalid/sample",expires_at:new Date(Date.now()+7*86400000).toISOString()};
  }
  private bio:BioPage|null=sampleBio();
  async getBio(_id:string) { void _id; return {page:this.bio ? structuredClone(this.bio):null}; }
  async saveBio(_id:string,data:BioInput) { void _id;
    this.bio=data.delete?null:{...data,disabled:false,views:[],links:data.links.map((l,i)=>({title:l.title,short_code:l.short_code||`sample-bio-${i}`,active:l.active,status:'active',clicks:0}))};
    return this.getBio(_id);
  }
  async getPublicBio(_handle:string) { void _handle;if(!this.bio?.published)throw new Error('Page not found');return {...this.bio,links:this.bio.links.filter(l=>l.active)}; }

  private deleted = new Map<string, URLEntry>()
  private daily = {day:new Date().toISOString().slice(0,10),count:0}
  async getWorkspaceUsage() {
    const attribution={human:0,api:0,agent:0,unknown:0};
    for(const row of this.rows)attribution[row.created_via||'unknown']++;
    return {...sampleUsage(),attribution};
  }
  private sequence = 30
  private rows: URLEntry[] = Array.from({ length: 30 }, (_, i) => ({
    created_via: (['human','api','agent',null] as const)[i%4],
    agent_label: i%4===2?'Sample assistant':null,
    short_code: `sample${String(i + 1).padStart(2, '0')}`,
    long_url: `https://example.com/${['articles', 'guides', 'events', 'projects', 'news'][i % 5]}/${i + 1}`,
    title: null, tags: [], archived_at: null, expires_at: null, created_at: '2026-01-01T12:00:00Z', click_count: (i * 17 + 12) % 100,
  }))
  private flagged: FlaggedURL[] = this.rows.slice(0, 3).map((row, i) => ({
    ...row, created_via: i === 0 ? 'anonymous' : undefined, verdict: i === 2 ? 'malicious' : 'suspicious', score: 0.6 + i * 0.15,
    reasons: [['credential_path'], ['excessive_subdomains'], ['brand_in_subdomain']][i],
    source: 'sample', model: null,
  }))
  private reviews = new Map<string, 'allow' | 'block'>()
  setApiKey(_key: string): void { /* Demo never stores credentials. */ }
  async shorten(longUrl: string, customAlias?: string, expiresAt?: string, password?: string) {
    if(password !== undefined)throw new Error("Password protection needs a real workspace.")
    let url: URL
    try { url = new URL(longUrl) } catch { throw new Error('Enter a valid HTTP or HTTPS URL.') }
    if (!['http:', 'https:'].includes(url.protocol) || !url.hostname || url.username || url.password || longUrl.length > 2048)
      throw new Error('Use an HTTP or HTTPS URL without credentials, at most 2048 characters.')
    if (customAlias && (!/^[A-Za-z0-9_-]{3,32}$/.test(customAlias) || ['api', 'health', 'metrics', 'docs', 'admin'].includes(customAlias.toLowerCase())))
      throw new Error('Alias must be 3–32 letters, digits, hyphens or underscores, and not reserved.')
    if (expiresAt && (!Number.isFinite(Date.parse(expiresAt)) || Date.parse(expiresAt) <= Date.now())) throw new Error('Expiry must be in the future.')
    const today=new Date().toISOString().slice(0,10);if(this.daily.day!==today)this.daily={day:today,count:0};
    if(this.daily.count>=20||this.rows.length>=200)throw new Error('Demo creation allowance reached.');
    let code=customAlias;
    while(!code){const candidate=`demo${++this.sequence}`;if(!this.rows.some(r=>r.short_code===candidate)&&!this.deleted.has(candidate))code=candidate;}
    if (this.rows.some(row => row.short_code === code)) throw new Error('Alias is already taken in this tab.')
    const row = { created_via:'human' as const, agent_label:null, title: null, tags: [], archived_at: null, expires_at: expiresAt || null, short_code: code, long_url: url.href, created_at: new Date().toISOString(), click_count: 0 }
    this.rows.unshift(row)
    this.daily.count++
    return { ...row }
  }
  async bulkValidate(rows:BulkRow[]):Promise<BulkPreview> {
    if(!rows.length||rows.length>100)throw new Error('Use 1–100 rows.');
    const today=new Date().toISOString().slice(0,10);if(this.daily.day!==today)this.daily={day:today,count:0};
    const seen=new Set<string>();
    const results:RowResult[]=rows.map((row,i)=>{
      let code=Object.keys(row).some(key=>!['long_url','alias','title','tags','expires_at'].includes(key))?'invalid_row':'';
      try{
        const url=new URL(row.long_url),host=url.hostname.toLowerCase().replace(/\.$/,'');
        if(!['http:','https:'].includes(url.protocol)||url.username||url.password||row.long_url.length>2048||/[\x00-\x20\x7f\\]/.test(row.long_url)||!publicHost(host))code='invalid_url';
      }catch{code='invalid_url';}
      if(!code&&row.alias){
        if(['api','health','status','auth','metrics','docs','admin','shorten','urls','analytics','livez','redoc','openapi','me','workspaces','api-keys','warnings','warn','reports','report','abuse','terms','privacy'].includes(row.alias.toLowerCase()))code='alias_reserved';
        else if(!/^[A-Za-z0-9_-]{3,32}$/.test(row.alias))code='invalid_alias';
        else if(seen.has(row.alias))code='alias_duplicate_in_batch';
        else if(this.rows.some(r=>r.short_code===row.alias)||this.deleted.has(row.alias))code='alias_taken';
        seen.add(row.alias);
      }
      for(const [field,value] of Object.entries({title:row.title??null,tags:row.tags??[],expires_at:row.expires_at??null})){if(code)break;try{validatePatch({[field]:value});}catch{code=field==='expires_at'?'invalid_expiry':`invalid_${field}`;}}
      return code?{row:i+1,status:'invalid',error:{code,message:'Correct this row before importing.'}}:{row:i+1,status:'valid'};
    });
    return {max_rows:100,remaining_daily:Math.max(0,20-this.daily.count),remaining_workspace:Math.max(0,200-this.rows.length),rows:results};
  }
  async bulkCreate(rows:BulkRow[]):Promise<{rows:RowResult[]}> {
    const preview=await this.bulkValidate(rows);
    if(preview.rows.some(r=>r.status!=='valid')||rows.some(r=>r.alias&&(this.rows.some(existing=>existing.short_code===r.alias)||this.deleted.has(r.alias)))||rows.length>Math.min(20-this.daily.count,200-this.rows.length))throw new Error('Batch is invalid or exceeds the remaining allowance.');
    // No await during the mutation: one atomic tab-memory operation.
    const reserved=new Set([...this.rows.map(r=>r.short_code),...this.deleted.keys(),...rows.flatMap(r=>r.alias?[r.alias]:[])]);
    const nextCode=()=>{let code='';do{code=`demo${++this.sequence}`}while(reserved.has(code));reserved.add(code);return code;};
    const added=rows.map(row=>({created_via:'human' as const,agent_label:null,short_code:row.alias||nextCode(),long_url:row.long_url,title:row.title?.trim()||null,tags:parseTags(row.tags||[]),expires_at:row.expires_at||null,archived_at:null,created_at:new Date().toISOString(),click_count:0}));
    this.rows.unshift(...added);this.daily.count+=added.length;
    return {rows:added.map((row,i)=>({row:i+1,status:'created',short_code:row.short_code}))};
  }
  async listUrls(limit = 20) { return this.searchUrls({limit}); }
  async searchUrls({q='',tag='',status='active',limit=20,offset=0,created_via}: LinkSearch = {}) {
    if(!Number.isInteger(limit)||limit<1||limit>100)throw new Error('Limit must be 1–100.');
    if(!Number.isInteger(offset)||offset<0||q.length>100||!['active','archived','all'].includes(status))throw new Error('Invalid search.');
    const normalized=tag ? normalizeTag(tag) : '';
    return this.rows.filter(row=>(!created_via||(row.created_via||'unknown')===created_via)&&(status==='all'||!!row.archived_at===(status==='archived')) && (!normalized||row.tags?.includes(normalized)) && [row.short_code,row.long_url,row.title||''].some(value=>value.toLowerCase().includes(q.toLowerCase())))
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
  async getFlags() { return sampleFlags(); }
  async setFlag() { return sampleFlags(); } // Demo page changes only its own component state.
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
