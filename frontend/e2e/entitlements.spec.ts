import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import {sampleUsage} from '../lib/entitlements';
const api='http://127.0.0.1:3199';
async function login(page:Page,viewer=false){
 await page.route('https://challenges.cloudflare.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}'}));
 if(viewer)await page.route(api+'/me',async r=>{const response=await r.fetch();await r.fulfill({response,json:{...await response.json(),role:'viewer'}})});
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
for(const theme of ['light','dark'])test(`usage meters and planned tiers ${theme}`,async({page})=>{
 await page.addInitScript(theme=>localStorage.setItem('relaymark-theme',theme),theme);
 const data=sampleUsage();data.meters[0].used=data.meters[0].limit;
 await page.route(api+'/workspaces/*/usage',r=>r.fulfill({json:data}));await login(page,true);await page.goto('/settings#usage');
 const section=page.getByRole('region',{name:'Workspace usage'});
 await expect(section.getByRole('progressbar')).toHaveCount(7);await expect(section.getByRole('progressbar',{name:'daily links'})).toHaveAttribute('aria-valuenow',String(data.meters[0].limit));
 await expect(section).toContainText('2026-12-04 00:00:00 UTC');
 for(const name of ['pro','team','developer'])await expect(section.getByText(`${name} — Planned`,{exact:true})).toBeVisible();
 for(const button of await section.getByRole('button',{name:'Billing is not available yet'}).all())await expect(button).toBeDisabled();
 await page.setViewportSize({width:320,height:900});await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
});
test('demo usage is marked sample and sends no API requests',async({page})=>{
 const requests:string[]=[];page.on('request',r=>{if(r.url().startsWith(api))requests.push(r.url())});await page.goto('/demo/settings');await expect(page.getByRole('heading',{name:'Workspace usage — Sample'})).toBeVisible();await expect(page.locator('#usage').getByRole('progressbar')).toHaveCount(7);await expect(page.getByRole('progressbar',{name:'Links used'})).toHaveCount(1);expect(requests).toEqual([]);
});
for(const target of ['shorten','bulk','members','keys'])test(`plan limit explained in ${target}`,async({page})=>{
 const path=target==='shorten'?'/shorten':target==='bulk'?'/urls/bulk/validate':target==='keys'?'/api-keys':'/workspaces/*/members';
 await page.route(api+path,async r=>{if(r.request().method()==='POST')await r.fulfill({status:402,json:{detail:{code:'plan_limit_reached',limit:target==='keys'?'api_keys':target==='shorten'?'workspace_links':target==='bulk'?'bulk_rows':'members',plan:'free',message:'fixed'}}});else if(target==='members')await r.fulfill({json:{members:[],pending_invites:[]}});else await r.fallback()});
 await login(page);
 if(target==='shorten'){await page.getByRole('button',{name:'New Short Link',exact:true}).click();await page.getByLabel('Destination Target URL',{exact:true}).fill('https://example.com');await page.getByRole('button',{name:'Create Short Link',exact:true}).click();}
 if(target==='bulk'){await page.getByRole('button',{name:'Import CSV'}).click();await page.getByLabel('Choose UTF-8 CSV (up to 256 KB)').setInputFiles({name:'links.csv',mimeType:'text/csv',buffer:Buffer.from('long_url\nhttps://example.com\n')});await page.getByRole('button',{name:'Check with server'}).click();}
 if(target==='members'){await page.goto('/app/settings/members');await page.getByRole('button',{name:'Invite Member',exact:true}).click();await page.getByLabel('Email',{exact:true}).fill('new@example.test');await page.getByRole('button',{name:'Record invitation'}).click();}
 if(target==='keys'){await page.goto('/app/keys');await page.getByRole('button',{name:'Generate New Key',exact:true}).click();await page.getByLabel('Key name').fill('Example');await page.getByRole('dialog').getByRole('button',{name:'Create key',exact:true}).click();}
 await expect(page.getByRole('alert').filter({hasText:'Plan limit reached'})).toBeVisible();await expect(page.getByRole('link',{name:'View workspace usage'})).toHaveAttribute('href','/settings#usage');
});

for (const theme of ["light", "dark"]) test(`sidebar reuses the workspace link meter in ${theme}`, async ({page}) => {
  await page.addInitScript(value => localStorage.setItem("relaymark-theme", value), theme);
  const data = sampleUsage();
  const meter = data.meters.find(item => item.name === "workspace_links")!;
  meter.used = 19;
  meter.limit = 80;
  let requests = 0;
  await page.route(api+"/workspaces/*/usage", route => {
    requests++;
    return route.fulfill({json:data});
  });
  await login(page);
  const bar = page.getByRole("progressbar",{name:"Links used"});
  await expect(bar).toBeVisible();
  await expect(page.getByRole("link",{name:"Browse All Links (19)"})).toBeVisible();
  await page.getByRole("link",{name:"View all links"}).click();
  await expect(page).toHaveURL(/\/links$/);
  await expect(bar).toBeVisible();
  await page.getByRole("navigation",{name:"Main navigation"}).getByRole("link",{name:"Settings",exact:true}).click();
  await expect(page).toHaveURL(/\/settings$/);
  await expect(page.locator("#usage")).toContainText("19 / 80");
  await expect(bar).toBeVisible();
  await expect(bar).toHaveAttribute("aria-valuemin","0");
  await expect(bar).toHaveAttribute("aria-valuemax","80");
  await expect(bar).toHaveAttribute("aria-valuenow","19");
  await expect(bar).toHaveAttribute("aria-valuetext","19 of 80 links");
  await expect(page.locator(".console-sidebar").getByText("24%",{exact:true})).toBeVisible();
  expect(requests).toBe(1);
  meter.used=31;
  await page.getByLabel("Workspace",{exact:true}).click();
  await page.getByRole("menuitem",{name:/Team/}).click();
  await expect(bar).toHaveAttribute("aria-valuenow","31");
  await expect(page.locator("#usage")).toContainText("31 / 80");
  expect(requests).toBe(2);
  meter.used = null;
  await page.reload();
  await expect(page.locator("#usage")).toContainText("Unavailable / 80");
  await expect(bar).toHaveCount(0);
});
