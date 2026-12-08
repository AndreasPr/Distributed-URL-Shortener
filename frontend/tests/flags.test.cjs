const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');const vm=require('node:vm');const ts=require('typescript');const path=require('node:path');
const context={exports:{}};
vm.runInNewContext(ts.transpileModule(fs.readFileSync(path.join(__dirname,'../lib/flags.ts'),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,context);
const {validFlagReason,flagLocked,sampleFlags}=context.exports;
test('reason is required, bounded, and never persisted',()=>{for(const v of ['', ' ', 'x'.repeat(201)])assert.equal(validFlagReason(v),false);assert.equal(validFlagReason('Incident'),true);assert.equal(validFlagReason('x'.repeat(200)),true);});
test('environment ceiling locks sample flag; each sample is independent',()=>{const one=sampleFlags(),two=sampleFlags();assert.equal(one.flags.length,5);assert.equal(flagLocked(one.flags.find(v=>v.name==='llm')),true);assert.equal(flagLocked(one.flags[0]),false);one.flags[0].effective=false;assert.equal(two.flags[0].effective,true);assert.equal(one.events.length,0);});
