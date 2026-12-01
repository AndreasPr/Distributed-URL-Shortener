const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ts = require('typescript');
function load(env, fetch) {
  const source = fs.readFileSync(require('node:path').join(__dirname, '../lib/short-link.ts'), 'utf8');
  const code = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS }}).outputText;
  const context = { exports: {}, process: { env }, fetch, URL, Response, Headers, AbortSignal };
  vm.runInNewContext(code, context); return context.exports;
}
test('copy base uses /s when explicitly configured, otherwise direct API', () => {
  assert.equal(load({NEXT_PUBLIC_SHORT_BASE_URL:'https://web.example/s/'}).shortLink('abc'), 'https://web.example/s/abc');
  assert.equal(load({NEXT_PUBLIC_API_URL:'https://api.example'}).shortLink('abc'), 'https://api.example/abc');
});
test('proxy preserves exact 307 and Location without following or credentials', async () => {
  let seen;
  const api = load({API_ORIGIN:'https://api.example', NODE_ENV:'production'}, async (url, options) => {
    seen = {url, options}; return new Response(null, {status:307, headers:{Location:'https://example.com/path?x=1'}});
  });
  const result = await api.proxyShort('abc');
  assert.equal(result.status, 307);
  assert.equal(result.headers.get('Location'), 'https://example.com/path?x=1');
  assert.equal(seen.options.redirect, 'manual');
  assert.equal(seen.options.headers, undefined);
  assert.equal(seen.url, 'https://api.example/abc');
});
test('missing origin and invalid code fail closed; errors never leak', async () => {
  assert.equal((await load({}).proxyShort('abc')).status,503);
  assert.equal((await load({}).proxyShort('../health')).status,404);
});
for (const status of [404,410,451,503]) test(`proxy ${status} negotiates HTML without reflection and preserves headers`,async()=>{
 const code='DO_NOT_REFLECT';
 const api=load({API_ORIGIN:'https://api.example',NODE_ENV:'production'},async()=>new Response('UPSTREAM_PRIVATE_DETAIL',{status,headers:{'Retry-After':'42',Location:'https://example.com/kept'}}));
 const html=await api.proxyShort(code,new Request('https://web.example/s/test',{headers:{Accept:'application/json, text/html;q=0.9'}}));
 assert.equal(html.status,status);assert.equal(html.headers.get('Cache-Control'),'no-store');assert.equal(html.headers.get('Retry-After'),'42');assert.equal(html.headers.get('Location'),'https://example.com/kept');
 assert.match(html.headers.get('Content-Type'),/text\/html/);
 const body=await html.text();assert.match(body,/<html lang="en">/);assert.match(body,/<h1>/);assert.doesNotMatch(body,/DO_NOT_REFLECT|UPSTREAM_PRIVATE_DETAIL|<script|<style|style=/);
 for(const request of [undefined,new Request('https://web.example/s/test',{headers:{Accept:'application/json'}})]) {const response=await api.proxyShort(code,request);assert.equal(response.status,status);assert.equal(await response.text(),'');assert.equal(response.headers.get('Retry-After'),'42');}
});
test('HTML invalid codes and origin failures retain safe 404/503; redirects remain empty',async()=>{
 const request=new Request('https://web.example/s/test',{headers:{Accept:'text/html'}});
 const invalid=await load({}).proxyShort('<script>',request);assert.equal(invalid.status,404);assert.match(await invalid.text(),/Link not found/);
 const unavailable=await load({}).proxyShort('abc',request);assert.equal(unavailable.status,503);assert.match(await unavailable.text(),/Temporarily unavailable/);
 const response=await load({API_ORIGIN:'https://api.example'},async()=>new Response(null,{status:307,headers:{Location:'https://example.com/a?b=1'}})).proxyShort('abc',request);
 assert.equal(response.status,307);assert.equal(await response.text(),'');assert.equal(response.headers.get('Location'),'https://example.com/a?b=1');
});
