const {test}=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs"),ts=require("typescript"),vm=require("node:vm");
const ctx={exports:{},fetch};
vm.runInNewContext(ts.transpileModule(fs.readFileSync("lib/reliability.ts","utf8"),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022}}).outputText,ctx);
const {showAnonymous,anonymousMessage}=ctx.exports;
test("quick link requires affirmative service controls",()=>{
 const on={anonymous_shorten_enabled:true,link_creation_enabled:true,read_only_mode:false};
 assert.equal(showAnonymous(on),true);
 for(const state of [null,{}, {...on,anonymous_shorten_enabled:false},{...on,link_creation_enabled:false},{...on,read_only_mode:true}])assert.ok(!showAnonymous(state));
});
test("anonymous errors use safe fixed messages",()=>{
 for(const status of [400,404,422,429,503,0])assert.doesNotMatch(anonymousMessage(status,null,"sentinel"),/sentinel/);
 assert.match(anonymousMessage(422,null,"destination_not_allowed"),/not allowed/);
 assert.match(anonymousMessage(429,"45"),/45 seconds/);
});
