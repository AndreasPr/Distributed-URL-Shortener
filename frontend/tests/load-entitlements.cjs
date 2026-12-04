const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),ts=require('typescript');
module.exports=function(){
 const context={exports:{},require:name=>{if(name==='./plan-catalog.json')return require('../lib/plan-catalog.json');throw new Error(name)}};
 const source=fs.readFileSync(path.join(__dirname,'../lib/entitlements.ts'),'utf8');
 vm.runInNewContext(ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022,esModuleInterop:true}}).outputText,context);
 return context.exports;
};
