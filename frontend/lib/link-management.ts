import type { AttributionFilter } from './link-attribution';
export type LinkSearch = {created_via?: AttributionFilter;q?: string; tag?: string; status?: 'active' | 'archived' | 'all'; limit?: number; offset?: number};
export type LinkPatch = {title?: string | null; tags?: string[]; archived?: boolean; expires_at?: string | null};
export function normalizeTag(value: string): string {
  const tag=value.trim().toLowerCase();
  if(!/^[a-z0-9][a-z0-9_-]{0,31}$/.test(tag)) throw new Error('Tags must be 1–32 letters, digits, hyphens or underscores.');
  return tag;
}
export function parseTags(value: string | string[]): string[] {
  const parts=typeof value==='string' ? (value.trim() ? value.split(',') : []) : value;
  const tags=[...new Set(parts.map(normalizeTag))].sort();
  if(tags.length>10)throw new Error('Use at most 10 tags.');return tags;
}
export function validatePatch(patch: LinkPatch): LinkPatch {
  if(!Object.keys(patch).length || Object.keys(patch).some(key=>!['title','tags','archived','expires_at'].includes(key)))throw new Error('Send only editable fields.');
  const result={...patch};
  if('title' in patch) {
    if(patch.title!==null && typeof patch.title!=='string')throw new Error('Invalid title.');
    if(patch.title && (/[\x00-\x1f\x7f-\x9f]/.test(patch.title)||patch.title.trim().length>120))throw new Error('Title must be at most 120 characters without control characters.');
    result.title=patch.title?.trim()||null;
  }
  if('tags' in patch){if(!Array.isArray(patch.tags))throw new Error('Tags must be a list.');result.tags=parseTags(patch.tags)}
  if('archived' in patch && typeof patch.archived!=='boolean')throw new Error('Invalid archive state.');
  if('expires_at' in patch && patch.expires_at!==null){
    if(typeof patch.expires_at!=='string'||!/^\d{4}-\d{2}-\d{2}T.*(?:Z|[+-]\d{2}:\d{2})$/i.test(patch.expires_at)||!Number.isFinite(Date.parse(patch.expires_at))||Date.parse(patch.expires_at)<=Date.now())throw new Error('Expiry must be a future timestamp with timezone.');
  }
  return result;
}
export function readLinkFilters(params: URLSearchParams): LinkSearch {
  const status=params.get('status'),via=params.get('created_via');return {...(isAttributionFilter(via)?{created_via:via}:{}),q:params.get('q')||'',tag:params.get('tag')||'',status:status==='archived'||status==='all'?status:'active'};
}
export function linkQuery(filters: LinkSearch): string {
  const query=new URLSearchParams();
  if(isAttributionFilter(filters.created_via))query.set("created_via",filters.created_via);
  if(filters.q)query.set('q',filters.q);if(filters.tag)query.set('tag',filters.tag);
  if(filters.status&&filters.status!=='active')query.set('status',filters.status);
  if(filters.limit!==undefined)query.set('limit',String(filters.limit));if(filters.offset)query.set('offset',String(filters.offset));return query.toString();
}

export function isAttributionFilter(value: unknown): value is AttributionFilter {
  return typeof value === 'string' && ['human','api','agent','unknown'].includes(value);
}
