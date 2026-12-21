import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import tools from '../lib/mcp-manifest.json';
const api='http://127.0.0.1:3199';
const origins=['human','api','agent',null] as const;
const labels=['Human','API','Agent (self-reported)','Unknown'];
const rows=origins.map((created_via,i)=>({short_code:`origin${i}`,long_url:'https://example.com',created_at:'2026-01-01T12:00:00Z',expires_at:null,click_count:0,created_via,agent_label:created_via==='agent'?'Example agent':null}));
async function fixture(page:Page,viewer=false){
 await page.route('https://challenges.cloudflare.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}'}));
 if(viewer)await page.route(api+'/me',async r=>{const response=await r.fetch();await r.fulfill({response,json:{...await response.json(),role:'viewer'}})});
 await page.route(api+'/urls*',r=>{
  const url=new URL(r.request().url()),via=url.searchParams.get('created_via');
  return r.fulfill({json:rows.filter(row=>!via||(row.created_via||'unknown')===via)});
 });
 await page.route(api+'/urls/origin*',r=>{const code=new URL(r.request().url()).pathname.split('/')[2];return r.fulfill({json:rows.find(row=>row.short_code===code)});});
 await page.route(api+'/urls/*/status',r=>r.fulfill({json:{short_code:'origin2',status:'active',expires_at:null,verdict:'clean'}}));
 await page.route(api+'/analytics/*',r=>r.fulfill({json:{short_code:'origin2',total_clicks:0,timestamps:[]}}));
 await page.route(api+'/workspaces/*/usage',r=>r.fulfill({json:{attribution:{human:10,api:4,agent:3,unknown:2},plan:{id:'free',status:'active'},meters:[],plans:[],declared:[]}}));
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
 const mobile = page.getByRole('button',{name:'Open navigation menu'});
 if (page.viewportSize()!.width < 1024) {await expect(page.getByLabel('Breadcrumb')).toContainText('Personal');await mobile.click();}
 await expect(page.getByRole('button',{name:'Workspace',exact:true})).toBeEnabled();
 if (page.viewportSize()!.width < 1024) {await page.keyboard.press('Escape');await expect(mobile).toBeFocused();}
 await expect(page.getByRole('link',{name:'origin2',exact:true})).toBeVisible();
}
test('badges, all filters, detail and immutable viewer presentation',async({page})=>{
 await fixture(page,true);
 const links=page.getByRole('region',{name:'Recent links'});
 for(const label of labels)await expect(links.getByText(label,{exact:true})).toBeVisible();
 await expect(links.getByText('Example agent',{exact:true})).toBeVisible();
 await expect(links.getByRole('button',{name:'Import CSV'})).toHaveCount(0);
 for(let i=0;i<origins.length;i++){
  const via=origins[i]||'unknown';
  const request=page.waitForRequest(r=>new URL(r.url()).pathname==='/urls'&&new URL(r.url()).searchParams.get('created_via')===via);
  await page.getByLabel('Created via',{exact:true}).selectOption(via);await request;
  await expect(links.getByRole('link',{name:`origin${i}`,exact:true})).toBeVisible();await expect(links.locator('tbody tr')).toHaveCount(1);
 }
 await page.getByRole('button',{name:'Clear filters',exact:true}).click();await expect(links.locator('tbody tr')).toHaveCount(4);
 await links.getByRole('link',{name:'origin2',exact:true}).click();await expect(page.getByRole('heading',{name:'Link detail',exact:true})).toBeVisible();await expect(page.getByText('Agent (self-reported)',{exact:true})).toBeVisible();await expect(page.getByText('Example agent',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Delete link',exact:true})).toHaveCount(0);
 await page.unrouteAll({behavior:'wait'});
});
test('MCP viewer manifest, private config copy, real counts and unavailable capabilities',async({page,context})=>{
 let reads=0;page.on("request",r=>{if(r.method()==="GET"&&r.url().endsWith("/usage"))reads++});
 await fixture(page,true);await context.grantPermissions(['clipboard-read','clipboard-write']);
 await page.getByRole('navigation',{name:'Main navigation'}).getByRole('link',{name:'AI Agent MCP',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Model Context Protocol (MCP) Server',exact:true})).toBeVisible();
 for(const tool of tools)await expect(page.getByRole('heading',{name:tool.name,exact:true})).toBeVisible();
 const counts=page.getByRole('region',{name:'Creation attribution'});await expect(counts.locator('dd')).toHaveText(['10','4','3','2']);
 expect(reads).toBe(1);
 await expect(page.getByText('Not built yet',{exact:true})).toHaveCount(1);
 await expect(page.getByText(/There is no browser simulator/)).toBeVisible();
 await page.getByRole('button',{name:'Copy code',exact:true}).click();
 const config=JSON.parse(await page.evaluate(()=>navigator.clipboard.readText()));expect(config.mcpServers['url-shortener'].env.MCP_ALLOW_WRITE).toBe('false');expect(config.mcpServers['url-shortener'].env.MCP_API_KEY).toBeUndefined();
 await page.unrouteAll({behavior:'wait'});
});
for(const theme of ['light','dark'])test(`table badges and MCP phone width and axe ${theme}`,async({page})=>{
 await page.addInitScript(t=>localStorage.setItem('relaymark-theme',t),theme);await page.setViewportSize({width:320,height:900});await fixture(page,true);
 for(const path of ['/dashboard','/app/mcp']){
  await page.goto(path);
  if(path==='/dashboard')await expect(page.getByRole('link',{name:'origin2',exact:true})).toBeVisible();
  else await expect(page.getByRole('region',{name:'Creation attribution'}).locator('dd')).toHaveCount(4);
  await page.evaluate(()=>document.fonts.ready);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
  expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
 }
 await page.unrouteAll({behavior:'wait'});
});
test('demo MCP and attribution filters are Sample and entirely local',async({page})=>{
 const calls:string[]=[];page.on('request',r=>{if(r.url().startsWith(api))calls.push(r.url())});
 await page.goto('/demo/app/mcp');await expect(page.getByRole('heading',{name:'Model Context Protocol (MCP) Server — Sample'})).toBeVisible();await expect(page.getByRole('region',{name:'Creation attribution'}).locator('dd')).toHaveText(['8','8','7','7']);
 await page.getByRole('navigation',{name:'Main navigation'}).getByRole('link',{name:'Links',exact:true}).click();
 await page.getByLabel('Created via',{exact:true}).selectOption('agent');const links=page.getByRole('region',{name:'Recent links'});await expect(links.locator('tbody tr')).toHaveCount(7);await expect(links.getByText('Agent (self-reported)',{exact:true})).toHaveCount(7);
 expect(calls).toEqual([]);
});
test('missing counts are unavailable, never invented zeroes',async({page})=>{
 await fixture(page);await page.route(api+'/workspaces/*/usage',r=>r.fulfill({status:503,json:{detail:'Unavailable'}}));await page.goto('/app/mcp');await expect(page.locator('main').getByRole('alert')).toContainText('Attribution counts unavailable');await expect(page.locator('main dd')).toHaveCount(0);
});
