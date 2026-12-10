const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs');
const catalog=require('../lib/plan-catalog.json');
const e=require('./load-entitlements.cjs')();
test('meter clamps percentage and shows deterministic UTC reset',()=>{
 assert.equal(e.meterPercent(8,5),100);assert.equal(e.meterPercent(null,5),0);assert.equal(e.meterPercent(1,5),20);
 assert.equal(e.resetText(null),'No scheduled reset');assert.match(e.resetText('2026-12-04T00:00:00Z'),/2026-12-04 00:00:00 UTC/);
});
test('sample data is independent memory and planned plans are not active',()=>{
 const sample=e.sampleUsage();sample.meters[0].used=999;assert.equal(e.sampleUsage().meters[0].used,3);
 assert.equal(sample.plans.filter(p=>p.status==='active').length,1);assert.equal(sample.declared.every(p=>p.enforced===(p.name==='link_in_bio_pages')),true);
});
test('pricing imports the checked artifact instead of copying defaults',()=>{
 const source=fs.readFileSync('lib/content/public-pages.ts','utf8');
 assert.match(source,/\$\{freeDefaults.daily\}/);assert.match(source,/\$\{freeDefaults.total\}/);
 assert.equal(catalog.plans[0].id,'free');
});
test('plan messages never echo an untrusted limit name',()=>{
 assert.match(e.planMessage('api_keys'),/active API keys/);assert.doesNotMatch(e.planMessage('secret-sentinel'),/secret-sentinel/);
});
test('declarations distinguish enforcement and keep safe fallback',()=>{assert.equal(e.declarationLabel({enforced:true,status:'active'}),'Enforced');assert.equal(e.declarationLabel({enforced:false,status:'planned'}),'planned, not enforced');assert.equal(e.declarationLabel({enforced:false,status:'unknown'}),'planned, not enforced')});
