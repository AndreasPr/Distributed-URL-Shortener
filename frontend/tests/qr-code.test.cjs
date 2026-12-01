const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),ts=require('typescript');
const jsQR=require('jsqr');
const context={exports:{},require,URL};
vm.runInNewContext(ts.transpileModule(fs.readFileSync(require.resolve('../lib/qr-code.ts'),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020}}).outputText,context);
const q=context.exports,url='https://example.com/s/a-B_9';
test('deterministic matrix has square QR size and fixed four-module quiet zone',()=>{
 const m=q.buildMatrix(url);assert.deepEqual(m,q.buildMatrix(url));assert.equal((m.length-8-21)%4,0);
 m.forEach((row,y)=>{assert.equal(row.length,m.length);row.forEach((v,x)=>{if(x<4||y<4||x>=m.length-4||y>=m.length-4)assert.equal(v,false)})});
 let seen; q.buildMatrix(url,'H',(value,level)=>{seen=[value,level];return [[true]]});assert.deepEqual(seen,[url,'H']);
});
for(const level of ['L','M','Q','H']) test(`real independent decoder recovers exact URL at ${level}`,()=>{
 for(const value of [url,'https://demo.invalid/example','https://example.com/a?x=%22%3Cscript%3E#fragment']) {
 const m=q.buildMatrix(value,level),scale=6,n=m.length*scale,pixels=new Uint8ClampedArray(n*n*4);
 for(let y=0;y<n;y++)for(let x=0;x<n;x++){const i=(y*n+x)*4,c=m[Math.floor(y/scale)][Math.floor(x/scale)]?0:255;pixels.set([c,c,c,255],i)}
 assert.equal(jsQR(pixels,n,n)?.data,value);
 }
});
test('SVG is fixed well-formed primitive markup with no executable or external content',()=>{
 const svg=q.renderSvg(q.buildMatrix(url));assert.match(svg,/^<svg xmlns="http:\/\/www.w3.org\/2000\/svg"[^>]*><rect[^>]*\/><g[^>]*>(<rect[^>]*\/>)+<\/g><\/svg>$/);
 assert.doesNotMatch(svg,/<script|href=|onload|foreignObject|example.com/);assert.throws(()=>q.renderSvg(q.buildMatrix(url),'" onload="bad'));
});
test('contrast and polarity use WCAG luminance',()=>{
 assert.equal(q.contrastRatio('#000000','#ffffff'),21);assert.equal(q.contrastRatio('#ffffff','#ffffff'),1);assert.ok(q.contrastRatio('#eeeeee','#ffffff')<1.2);
 assert.equal(q.validColors('#ffffff','#000000'),false);assert.equal(q.validColors('#000000','#ffffff'),true);
});
test('filenames remove unsafe characters and mark samples',()=>{
 assert.equal(q.qrFilename('../a<script>-_9','svg'),'relaymark-qr-ascript-_9.svg');assert.equal(q.qrFilename('one','png',true),'sample-relaymark-qr-one.png');
});
test('input and correction guards fail closed',()=>{
 for(const bad of ['', 'javascript:alert(1)','data:text/plain,test','https://user:pass@example.com','https://example.com/'+ 'x'.repeat(2048),'not-a-url',' https://example.com'])assert.throws(()=>q.buildMatrix(bad));
 assert.throws(()=>q.buildMatrix(url,'Z'));
});
test('PNG uses integer cells, opaque background, requested size and no network image',()=>{
 for(const size of [256,512,1024]) {
 const calls=[],ctx={fillRect:(...args)=>calls.push(args)},canvas={getContext:()=>ctx};q.drawPng(canvas,q.buildMatrix(url),size);
 assert.equal(canvas.width,size);assert.equal(canvas.height,size);assert.deepEqual(calls[0],[0,0,size,size]);assert.ok(calls.flat().every(Number.isInteger));
 }
 assert.throws(()=>q.drawPng({getContext:()=>null},q.buildMatrix(url),512));
});
