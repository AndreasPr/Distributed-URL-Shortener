const {test}=require('node:test'),assert=require('node:assert/strict');
const bio=require('./load-bio.cjs')();const fixtures=require('../lib/bio-validation.json');
test('bio path matcher is segment aware',()=>{for(const path of ['/bio','/bio/','/bio/x','/bio/x/'])assert.equal(bio.isPublicBioPath(path),true);for(const path of ['/biography','/app/bio','/bio-anything','/warn/x'])assert.equal(bio.isPublicBioPath(path),false)});
test('bio handles and plain text match shared backend fixtures',()=>{for(const [value,valid] of fixtures.handles)assert.equal(bio.validBioHandle(value),valid,value);for(const [value,valid] of fixtures.texts)assert.equal(bio.validBioText(value,280),valid,value)});
test('local /s rewrite equals Vercel and bio headers have narrow paths',async()=>{const config=require('../next.config.js'),vercel=require('../vercel.json');assert.deepEqual(await config.rewrites(),vercel.rewrites);assert.equal((await config.headers())[0].source,'/bio/:path*')});
