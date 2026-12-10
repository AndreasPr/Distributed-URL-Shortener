import catalog from './plan-catalog.json';
import type {WorkspaceUsage} from './api';
export const freeDefaults = catalog.plans[0];
export const planCatalog = catalog;
export function meterPercent(used:number|null, limit:number):number { return used===null||limit<=0 ? 0 : Math.min(100,Math.max(0,100*used/limit)); }
export function resetText(value:string|null):string { return value ? `Resets ${new Date(value).toISOString().replace('T',' ').replace('.000Z',' UTC')}` : 'No scheduled reset'; }
export function planMessage(limit:unknown):string {
 const labels:Record<string,string>={members:'members',api_keys:'active API keys',daily_links:'daily links',workspace_links:'workspace links',bulk_rows:'bulk rows',bio_pages:'bio pages',bio_links:'bio links'};
 return `Plan limit reached (${typeof limit==='string' ? labels[limit]||'workspace allowance' : 'workspace allowance'}). Remove an existing item or review your usage.`;
}
export function sampleUsage():WorkspaceUsage {
 const p=freeDefaults;
 return {plan:{id:'free',status:'active'},plans:catalog.plans.map(p=>({id:p.id,status:p.status as 'active'|'planned'})),declared:catalog.declared.map(p=>({...p,status:p.status as 'active'|'planned'})),meters:[
  {name:'daily_links',used:3,limit:p.daily,unit:'links per caller / API-key owner across workspaces',period:'UTC day',resets_at:'2026-12-04T00:00:00Z',enforced:true},
  {name:'workspace_links',used:30,limit:p.total,unit:'non-deleted links (archived included)',period:'stock',resets_at:null,enforced:true},
  {name:'members',used:1,limit:p.members,unit:'members including reserved pending invitations',period:'stock',resets_at:null,enforced:true},
  {name:'api_keys',used:0,limit:p.api_keys,unit:'active API keys',period:'stock',resets_at:null,enforced:true},
  {name:'bulk_rows',used:0,limit:p.bulk_rows,unit:'rows per import (not cumulative)',period:'request',resets_at:null,enforced:true},
  {name:'bio_pages',used:1,limit:p.bio_pages,unit:'pages',period:'stock',resets_at:null,enforced:true},
  {name:'bio_links',used:1,limit:p.bio_links,unit:'links per page',period:'stock',resets_at:null,enforced:true},
 ]};
}

export function declarationLabel(value:{enforced:boolean;status:string}):string { return value.enforced===true?'Enforced':'planned, not enforced'; }
