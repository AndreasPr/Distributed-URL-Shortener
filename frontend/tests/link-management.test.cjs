const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),ts=require('typescript');
function load(file){const c={exports:{},URL,URLSearchParams,require:name=>name==='./bio'?require('./load-bio.cjs')():load('../lib/link-management.ts')};vm.runInNewContext(ts.transpileModule(fs.readFileSync(require.resolve(file),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,c);return c.exports}
const m=load('../lib/link-management.ts');
test('tag normalization and title/expiry guards match API rules',()=>{
 assert.equal(JSON.stringify(m.parseTags(' News,news,release-2 ')),JSON.stringify(['news','release-2']));
 for(const tags of ['bad tag','a,','_bad',Array.from({length:11},(_,i)=>`tag${i}`).join(',')])assert.throws(()=>m.parseTags(tags));
 for(const patch of [{},{title:'a\nb'},{title:'a'.repeat(121)},{expires_at:'2000-01-01T00:00:00Z'},{expires_at:'2039-01-01T00:00:00'},{long_url:'https://example.com'}])assert.throws(()=>m.validatePatch(patch));
 assert.equal(m.validatePatch({title:'  New  ',expires_at:null}).title,'New');
});
test('query parameters round-trip literal search safely without adding defaults',()=>{
 const filters={q:'%_!\\東京',tag:'news',status:'archived'};const query=m.linkQuery(filters);assert.equal(new URLSearchParams(query).get('q'),filters.q);assert.equal(JSON.stringify(m.readLinkFilters(new URLSearchParams(query))),JSON.stringify(filters));assert.equal(m.linkQuery({status:'active',offset:0}),'');
});
test('demo edit/search/archive retains history and never fetches',async()=>{
 const {DemoAPIClient}=load('../lib/demo-api.ts'),client=new DemoAPIClient();
 const before=await client.getAnalytics('sample01');await client.updateUrl('sample01',{title:' New % title ',tags:[' NEWS ','news'],archived:true});
 assert.equal((await client.getUrlStatus('sample01')).status,'archived');assert.equal((await client.searchUrls({q:'%',tag:'news',status:'archived'}))[0].short_code,'sample01');assert.equal((await client.listUrls()).some(r=>r.short_code==='sample01'),false);
 await client.updateUrl('sample01',{archived:false,expires_at:null});assert.equal((await client.getAnalytics('sample01')).total_clicks,before.total_clicks);
 const result=await client.getUrl('sample01');result.tags.push('mutated');assert.equal((await client.getUrl('sample01')).tags.length,1);
 const first=await client.searchUrls({limit:2}),second=await client.searchUrls({limit:2,offset:2});assert.notEqual(first[0].short_code,second[0].short_code);
 await client.deleteUrl('sample01');await assert.rejects(client.getUrl('sample01'),e=>e.status===404);await assert.rejects(client.updateUrl('sample01',{title:'No'}),e=>e.status===404);
});
