const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),ts=require('typescript');
const React=require('react'),{renderToStaticMarkup}=require('react-dom/server');
function load(file){
 const source=fs.readFileSync(path.join(__dirname,'..',file),'utf8');
 const context={exports:{},require:(name)=>{
  if(name.endsWith('marketing/Site'))return {Site:({children})=>React.createElement('main',null,children)};
  if(name.endsWith('marketing/metadata'))return {privateMetadata:()=>({})};
  if(name==='./Brand')return load('components/Brand.tsx');
  if(name.endsWith('SystemPage'))return load('components/SystemPage.tsx');
  if(name.endsWith('design-font'))return {designFont:{variable:'bundled-local-font'}};
  if(name==='next/link')return ({href,children})=>React.createElement('a',{href},children);
  if(name.endsWith('ui/button'))return {Button:({asChild,children,...props})=>asChild?React.cloneElement(children,props):React.createElement('button',props,children)};
  if(name.endsWith('.css'))return {};
  return require(name);
 }};
 vm.runInNewContext(ts.transpileModule(source,{compilerOptions:{module:ts.ModuleKind.CommonJS,jsx:ts.JsxEmit.ReactJSX}}).outputText,context);return context.exports;
}
for(const file of ['app/error.tsx','app/global-error.tsx'])test(`${file} never renders private error fields and preserves retry`,()=>{
 const reset=()=>{};const error=Object.assign(new Error('PRIVATE_MESSAGE'),{stack:'PRIVATE_STACK',digest:'PRIVATE_DIGEST'});
 const element=React.createElement(load(file).default,{error,reset});const html=renderToStaticMarkup(element);
 assert.doesNotMatch(html,/PRIVATE_MESSAGE|PRIVATE_STACK|PRIVATE_DIGEST/);assert.match(html,/Something went wrong/);assert.match(html,/data-brand-mark/);assert.match(html,/Try again/);assert.match(html,/data-design="v2"/);assert.match(html,/bundled-local-font/);
 if(file.includes('global')){assert.match(html,/<html lang="en">/);assert.match(html,/<body>/)}
 else assert.equal(load(file).default({error,reset}).props.retry,reset);
});
test('only the not-found page emits the marker, and it is tied to its DOM lifetime',()=>{
 const html=renderToStaticMarkup(React.createElement(load('app/not-found.tsx').default));assert.match(html,/data-relaymark-not-found/);assert.match(html,/Page not found/);
 for(const file of ['app/error.tsx','app/global-error.tsx'])assert.doesNotMatch(renderToStaticMarkup(React.createElement(load(file).default,{reset:()=>{},error:new Error()})),/data-relaymark-not-found/);
});
