import {test,type Page} from '@playwright/test';
const logs=new WeakMap<Page,unknown[]>();
export function recordRequestEvidence() {
test.beforeEach(async({page})=>{
 const rows:unknown[]=[];logs.set(page,rows);
 page.on('request',r=>{let frame='';try{frame=r.frame().url()}catch{}rows.push({event:'request',url:r.url(),time:new Date().toISOString(),page:page.url(),frame,type:r.resourceType()})});
 page.on('framenavigated',f=>{if(f===page.mainFrame())rows.push({event:'navigation',time:new Date().toISOString(),page:page.url()})});
});
test.afterEach(async({page},info)=>{
 if(info.status!==info.expectedStatus){
  await info.attach('request-evidence',{body:JSON.stringify(logs.get(page) ?? [],null,2),contentType:'application/json'});
  if(page && !page.isClosed())await info.attach('layout-evidence',{body:JSON.stringify(await page.evaluate(()=>({url:location.href,width:innerWidth,scroll:document.documentElement.scrollWidth,fonts:document.fonts.status,overflow:[...document.querySelectorAll('body *')].map(e=>({tag:e.tagName,classes:e.className,left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})).filter(e=>e.right>innerWidth||e.left<0)})).catch(()=>null),null,2),contentType:'application/json'});
 }
});

}
