const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),ts=require('typescript');
module.exports=function(){
 const context={exports:{},process:{env:{}},AbortSignal,structuredClone,require:name=>{if(name==='./bio-validation.json')return require('../lib/bio-validation.json');throw new Error(name)},fetch:()=>{throw new Error('Unexpected network')}};
 vm.runInNewContext(ts.transpileModule(fs.readFileSync(path.join(__dirname,'../lib/bio.ts'),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,esModuleInterop:true}}).outputText,context);return context.exports;
};
