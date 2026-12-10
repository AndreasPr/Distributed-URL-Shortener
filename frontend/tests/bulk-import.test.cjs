const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),ts=require('typescript');
function load(file){const c={exports:{},URL,URLSearchParams,TextDecoder,require:name=>name==='./bio'?require('./load-bio.cjs')():load('../lib/link-management.ts')};vm.runInNewContext(ts.transpileModule(fs.readFileSync(require.resolve(file),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,c);return c.exports}
const u=load('../lib/utm.ts'),csv=load('../lib/csv.ts'),bytes=s=>new TextEncoder().encode(s);
test('UTM preserves path query fragment and existing keys unless explicitly replaced',()=>{
 const result=u.buildUTM('https://example.com/a?secret=x&utm_source=old#part',{utm_source:' new ',utm_campaign:'東京 & launch'});
 assert.equal(new URL(result.url).searchParams.get('utm_source'),'old');assert.equal(result.kept[0],'utm_source');assert.equal(new URL(result.url).hash,'#part');assert.equal(new URL(result.url).searchParams.get('utm_campaign'),'東京 & launch');assert.equal(new URL(u.buildUTM(result.url,{utm_source:'new'},true).url).searchParams.get('utm_source'),'new');
 for(const [url,values] of [['ftp://example.com',{}],['https://example.com',{utm_term:'x'.repeat(101)}],['https://example.com',{utm_term:'a\nb'}],['https://example.com/'+ 'x'.repeat(2048),{}]])assert.throws(()=>u.buildUTM(url,values));
});
test('CSV quotes multiline BOM CRLF unicode and round trip',()=>{
 const data=csv.writeCSV([['long_url','title','tags'],['https://example.com/a?q=a,b','東京 "title"\nline','news;launch']]);
 const parsed=csv.parseCSV(bytes('\uFEFF'+data));assert.equal(parsed.rows[0].title,'東京 "title"\nline');assert.equal(parsed.rows[0].tags.length,2);assert.equal(parsed.errors.length,1);
 assert.equal(csv.parseCSV(bytes('LONG_URL,unknown\r\nhttps://example.com,x\r\n\r\n')).notice,'Unknown columns ignored.');
});
test('CSV bounds encoding headers formulas and exact line errors',()=>{
 for(const data of ['title\na','long_url,long_url\na,b','long_url\n"unclosed','long_url\n'+Array(101).fill('https://example.com').join('\n')])assert.throws(()=>csv.parseCSV(bytes(data)));
 assert.throws(()=>csv.parseCSV(new Uint8Array([255])));assert.throws(()=>csv.parseCSV(new Uint8Array(256*1024+1)));assert.throws(()=>csv.parseCSV(bytes('long_url\na\x00')));
 for(const prefix of ['=','+','-','@','\t','\r'])assert.ok(csv.writeCSV([[prefix+'payload']]).startsWith('"\''));
 assert.equal(csv.parseCSV(bytes('long_url,expires_at\r\nhttps://example.com,2039-01-01\r\n')).errors[0].row,2);
});
test('confirmation requires all rows and both quota budgets',()=>{
 const valid={max_rows:100,remaining_daily:2,remaining_workspace:2,rows:[{status:'valid'},{status:'valid'}]};assert.equal(csv.canConfirm(valid,2),true);for(const change of [{remaining_daily:1},{remaining_workspace:1},{rows:[{status:'invalid'}]}])assert.equal(csv.canConfirm({...valid,...change},2),false);assert.equal(csv.canConfirm(null,2),false);
});
test('demo preview is read-only and failed bulk creates nothing',async()=>{
 const {DemoAPIClient}=load('../lib/demo-api.ts'),client=new DemoAPIClient();const rows=[{long_url:'https://example.com',alias:'newalias',tags:['NEWS']}];
 assert.equal((await client.bulkValidate(rows)).rows[0].status,'valid');assert.equal((await client.listUrls(100)).length,30);await client.bulkCreate(rows);assert.equal((await client.listUrls(100)).length,31);await assert.rejects(client.bulkCreate(rows));assert.equal((await client.listUrls(100)).length,31);
});
test('demo rejects private destinations, duplicates and enforces a shared creation allowance',async()=>{
 const {DemoAPIClient}=load('../lib/demo-api.ts'),client=new DemoAPIClient();
 for(const long_url of ['http://127.0.0.1','http://10.1.2.3','http://169.254.169.254','http://[::1]','http://[::ffff:127.0.0.1]','http://localhost','javascript:alert(1)'])assert.equal((await client.bulkValidate([{long_url}])).rows[0].status,'invalid');
 assert.equal((await client.bulkValidate([{long_url:'https://8.8.8.8'},{long_url:'https://[2606:4700:4700::1111]'}])).rows.every(r=>r.status==='valid'),true);
 await client.shorten('https://example.com');await client.bulkCreate(Array.from({length:19},()=>({long_url:'https://example.com'})));assert.equal((await client.bulkValidate([{long_url:'https://example.com'}])).remaining_daily,0);await assert.rejects(client.bulkCreate([{long_url:'https://example.com'}]));assert.equal((await client.listUrls(100)).length,50);
});
