const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),ts=require('typescript');
function load(file,extra={}){const c={exports:{},URL,TextEncoder,...extra};vm.runInNewContext(ts.transpileModule(fs.readFileSync(require.resolve(file),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,c);return c.exports}
const password=load('../lib/link-password.ts');
test('password counts Unicode characters, preserves spaces and limits bytes',()=>{
 for(const value of ['123456',' '.repeat(6),'🙂'.repeat(128),'\0'.repeat(6)])assert.equal(password.passwordError(value),'');
 for(const value of ['12345','x'.repeat(129),'🙂'.repeat(129),'\ud800'.repeat(6)])assert.ok(password.passwordError(value));
});
test('unlock redirect permits only HTTP(S) without credentials',()=>{
 for(const value of ['javascript:alert(1)','//example.com','https://a:b@example.com','data:text/plain,hello','file:///tmp/test'])assert.throws(()=>password.unlockDestination(value));
 assert.equal(password.unlockDestination('https://example.com/path?q=1#f'),'https://example.com/path?q=1#f');
});
test('short proxy passes only unlock Location, never a destination',async()=>{
 const proxy=load('../lib/short-link.ts',{process:{env:{API_ORIGIN:'https://api.example.test',NODE_ENV:'production'}},Headers,Response,AbortSignal,fetch:async()=>new Response(null,{status:307,headers:{Location:'https://web.example.test/unlock/fixture', 'Cache-Control':'no-store'}})});
 const response=await proxy.proxyShort('fixture');assert.equal(response.status,307);assert.equal(response.headers.get('location'),'https://web.example.test/unlock/fixture');assert.equal(response.headers.get('cache-control'),'no-store');assert.equal(await response.text(),'');
});
