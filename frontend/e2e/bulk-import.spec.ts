import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
const origin='http://127.0.0.1:3199';
async function login(page:Page,viewer=false){
 await page.route('https://challenges.cloudflare.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "test"},remove:()=>{}}'}));
 await page.route(`${origin}/me`,async r=>{const response=await r.fetch();await r.fulfill({response,json:{...await response.json(),role:viewer?'viewer':'owner'}})});
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
const upload=async(page:Page,text='long_url,title\r\nhttps://example.com,Example\r\n')=>page.getByLabel('Choose UTF-8 CSV (up to 256 KB)').setInputFiles({name:'links.csv',mimeType:'text/csv',buffer:Buffer.from(text)});
const preview={max_rows:100,remaining_daily:20,remaining_workspace:170,rows:[{row:1,status:'valid'}]};
test('UTM preview preserves existing values and submits explicit replacement',async({page})=>{
 await page.goto('/demo');await page.getByLabel('Long URL',{exact:true}).fill('https://example.com/a?utm_source=old#fragment');await page.getByText('Add UTM parameters',{exact:true}).click();await page.getByLabel('UTM source',{exact:true}).fill('new');await expect(page.getByLabel('Final URL preview')).toHaveValue(/utm_source=old/);await page.getByLabel('Replace existing UTM values',{exact:false}).check();await expect(page.getByLabel('Final URL preview')).toHaveValue(/utm_source=new/);await page.getByRole('button',{name:'Shorten',exact:true}).click();await expect(page.getByText('Created in this tab only.',{exact:false})).toBeVisible();
});
for(const theme of ['light','dark'])test(`import steps, single-flight, download and axe ${theme}`,async({page})=>{
 await page.addInitScript(t=>localStorage.setItem('relaymark-theme',t),theme);await page.setViewportSize({width:360,height:900});await login(page);
 await page.route(`${origin}/urls/bulk/validate`,r=>r.fulfill({json:preview}));let commits=0;
 await page.route(`${origin}/urls/bulk`,async r=>{commits++;await new Promise(resolve=>setTimeout(resolve,250));await r.fulfill({json:{rows:[{row:1,status:'created',short_code:'imported'}]}})});
 const axe=async()=>expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
 await axe();await page.getByRole('button',{name:'Import CSV'}).click();await axe();
 const template=page.waitForEvent('download');await page.getByRole('button',{name:'Download template'}).click();expect((await template).suggestedFilename()).toBe('links-template.csv');
 await upload(page);await axe();await page.getByRole('button',{name:'Check with server'}).click();await expect(page.getByRole('button',{name:'Confirm import'})).toBeEnabled();await axe();
 await page.getByRole('button',{name:'Confirm import'}).dblclick();await expect(page.getByText('Created 1 links',{exact:false})).toBeVisible();expect(commits).toBe(1);await axe();
 const result=page.waitForEvent('download');await page.getByRole('button',{name:'Download results CSV'}).click();expect((await result).suggestedFilename()).toBe('import-results.csv');expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 await page.getByRole('button',{name:'Close import'}).click();await expect(page.getByRole('button',{name:'Import CSV'})).toBeFocused();
});
test('client errors, server errors, allowance and 429 are explicit',async({page})=>{
 await login(page);await page.getByRole('button',{name:'Import CSV'}).click();await upload(page,'long_url,expires_at\nhttps://example.com,2039-01-01\n');await expect(page.getByRole('button',{name:'Check with server'})).toBeDisabled();await expect(page.getByRole('table')).toContainText('timezone');
 await upload(page);await page.route(`${origin}/urls/bulk/validate`,r=>r.fulfill({json:{...preview,rows:[{row:1,status:'invalid',error:{code:'alias_taken',message:'This alias is already allocated.'}}]}}));await page.getByRole('button',{name:'Check with server'}).click();await expect(page.getByRole('table')).toContainText('already allocated');await expect(page.getByRole('button',{name:'Confirm import'})).toBeDisabled();
 await page.route(`${origin}/urls/bulk/validate`,r=>r.fulfill({json:{...preview,remaining_daily:0}}));await page.getByRole('button',{name:'Check with server'}).click();await expect(page.getByRole('button',{name:'Confirm import'})).toBeDisabled();await expect(page.getByText('Remaining today: 0',{exact:false})).toBeVisible();
 await page.route(`${origin}/urls/bulk/validate`,r=>r.fulfill({status:429,headers:{'Retry-After':'20','Access-Control-Expose-Headers':'Retry-After'},json:{detail:'Rate limit exceeded'}}));await page.getByRole('button',{name:'Check with server'}).click();await expect(page.getByRole('alert').last()).toContainText('20');
});
test('viewer cannot import and demo import makes no API calls',async({page})=>{
 await login(page,true);await expect(page.getByRole('button',{name:'Import CSV'})).toHaveCount(0);await page.goto('/demo/dashboard');let calls=0;await page.route(`${origin}/urls/bulk**`,r=>{calls++;return r.abort()});await page.getByRole('button',{name:'Import CSV'}).click();await upload(page);await page.getByRole('button',{name:'Check with server'}).click();await page.getByRole('button',{name:'Confirm import'}).click();await expect(page.getByText('Created 1 links in this tab only.')).toBeVisible();expect(calls).toBe(0);
});
test('creation switch disables confirmation with the existing pause message',async({page})=>{
 await login(page);await page.route(`${origin}/urls/bulk/validate`,r=>r.fulfill({json:preview}));await page.getByRole('button',{name:'Import CSV'}).click();await upload(page);await page.getByRole('button',{name:'Check with server'}).click();await expect(page.getByRole('button',{name:'Confirm import'})).toBeEnabled();
 let commits=0;await page.route(`${origin}/urls/bulk`,r=>{commits++;return r.abort()});await page.route(`${origin}/status`,r=>r.fulfill({json:{signups_enabled:true,link_creation_enabled:false,llm_enabled:false,read_only_mode:false}}));await page.getByRole('button',{name:'Confirm import'}).click();await expect(page.getByRole('button',{name:'Confirm import'})).toBeDisabled();await expect(page.getByRole('dialog').getByRole('status')).toContainText('Changes are temporarily paused. Existing links remain available.');expect(commits).toBe(0);
});
