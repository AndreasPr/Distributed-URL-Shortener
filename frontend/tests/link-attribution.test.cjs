const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),ts=require('typescript'),path=require('node:path');
function load(file){const c={exports:{},URL,URLSearchParams,require:name=>load(path.resolve(path.dirname(file),name+'.ts'))};vm.runInNewContext(ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,c);return c.exports}
const labels=load(path.resolve(__dirname,'../lib/link-attribution.ts')),filters=load(path.resolve(__dirname,'../lib/link-management.ts'));
test('origin labels explicitly distinguish self-report and missing history',()=>{
 for(const [value,label] of [['human','Human'],['api','API'],['agent','Agent (self-reported)'],[null,'Unknown'],[undefined,'Unknown'],['robot','Unknown']])assert.equal(labels.originLabel(value),label);
});
test('attribution query composes with filters and pagination',()=>{
 for(const via of ['human','api','agent','unknown']){
  const query=filters.linkQuery({created_via:via,q:'literal %',tag:'news',status:'archived',limit:10,offset:20}),params=new URLSearchParams(query);
  assert.equal(params.get('created_via'),via);assert.equal(params.get('offset'),'20');assert.equal(params.get('q'),'literal %');assert.equal(params.get('tag'),'news');assert.equal(params.get('status'),'archived');assert.equal(filters.readLinkFilters(params).created_via,via);
 }
 assert.equal(filters.readLinkFilters(new URLSearchParams('created_via=robot')).created_via,undefined);
});
test('MCP config snippet matches documented placeholders and contains no credential',()=>{
 const source=fs.readFileSync(path.resolve(__dirname,'../app/app/mcp/page.tsx'),'utf8');
 const config=source.match(/clientConfig = `([\s\S]*?)`;/)[1];
 assert.ok(fs.readFileSync(path.resolve(__dirname,'../../docs/mcp.md'),'utf8').includes(config));
 assert.equal(JSON.parse(config).mcpServers['url-shortener'].env.MCP_API_KEY,undefined);
});
