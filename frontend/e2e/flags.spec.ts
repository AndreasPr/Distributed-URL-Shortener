import {test,expect,type Page} from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import {sampleFlags} from '../lib/flags';
const api='http://127.0.0.1:3199';
async function login(page:Page,admin=true){
 await page.route('https://challenges.cloudflare.com/**',r=>r.fulfill({contentType:'application/javascript',body:'window.turnstile={render:(el,o)=>{o.callback("fixture");return "id"},remove:()=>{}}'}));
 await page.route(api+'/me',async r=>{const response=await r.fetch();await r.fulfill({response,json:{...await response.json(),platform_admin:admin}})});
 await page.goto('/login');await page.getByLabel('Email',{exact:true}).fill('owner@example.test');await page.getByLabel('Password',{exact:true}).fill('test-password-only');await page.getByRole('button',{name:'Sign in',exact:true}).click();await expect(page).toHaveURL(/dashboard$/);
}
for(const theme of ['light','dark'])test(`flags admin confirmation and accessibility ${theme}`,async({page})=>{
 await page.addInitScript(theme=>localStorage.setItem('relaymark-theme',theme),theme);
 const data=sampleFlags();let patches=0;
 await page.route(api+'/admin/flags',r=>r.fulfill({json:data}));
 await page.route(api+'/admin/flags/signups',async r=>{patches++;expect(r.request().postDataJSON()).toEqual({enabled:false,reason:'Incident response'});await r.fulfill({json:{...data,changed:false}})});
 await login(page);await page.getByRole('navigation',{name:'Main navigation'}).getByRole('link',{name:'Feature controls'}).click();
 await expect(page.getByRole('switch',{name:'Toggle llm'})).toBeDisabled();await expect(page.getByText('Locked by the environment.',{exact:false})).toBeVisible();
 await page.setViewportSize({width:360,height:900});await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
 expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
 const toggle=page.getByRole('switch',{name:'Toggle signups'});await toggle.click();
 const dialog=page.getByRole('dialog');await expect(dialog.getByRole('button',{name:'Confirm change'})).toBeDisabled();await page.getByLabel('Reason (1–200 characters)').fill(' ');await expect(dialog.getByRole('button',{name:'Confirm change'})).toBeDisabled();
 await page.getByLabel('Reason (1–200 characters)').fill('Incident response');
 expect((await new AxeBuilder({page}).withTags(['wcag2a','wcag2aa','wcag21aa']).analyze()).violations).toEqual([]);
 await dialog.getByRole('button',{name:'Confirm change'}).click();await expect(page.getByText('No change was needed; no audit event was written.')).toBeVisible();expect(patches).toBe(1);
 await toggle.click();await page.keyboard.press('Escape');await expect(dialog).toHaveCount(0);await expect(toggle).toBeFocused();
});
test('non-admin has no flags navigation and sees denial without flags fetch',async({page})=>{
 let calls=0;await page.route(api+'/admin/flags',r=>{calls++;return r.fulfill({status:403,json:{detail:'Forbidden'}})});
 await login(page,false);await expect(page.getByRole('link',{name:'Feature controls'})).toHaveCount(0);
 await page.goto('/app/admin/flags');await expect(page.getByRole('alert').filter({hasText:'platform administrators'})).toBeVisible();expect(calls).toBe(0);
 await page.getByRole('button',{name:'Open command palette'}).click();await expect(page.getByRole('option',{name:'Feature controls'})).toHaveCount(0);
});
test('flags server failure and retry, loading and forbidden response',async({page})=>{
 let status=503;await page.route(api+'/admin/flags',async r=>{await new Promise(resolve=>setTimeout(resolve,250));await r.fulfill({status,json:{detail:'Unavailable'}})});
 await login(page);await page.goto('/app/admin/flags');await expect(page.getByText('Loading controls…')).toBeVisible();await expect(page.getByRole('main').getByRole('alert')).toBeVisible();status=403;await page.getByRole('button',{name:'Retry controls'}).click();await expect(page.getByRole('main').getByRole('alert')).toContainText('permission');
});
test('demo controls are sample, local only, no backend requests',async({page})=>{
 const requests:string[]=[];page.on('request',r=>{if(r.url().startsWith(api))requests.push(r.url())});
 await page.goto('/demo/app/admin/flags');await expect(page.getByText('Sample — fixed data; changes affect only this page until it is closed.')).toBeVisible();await page.getByRole('switch',{name:'Toggle signups'}).click();await page.getByLabel('Reason (1–200 characters)').fill('Sample');await page.getByRole('button',{name:'Confirm change'}).click();await expect(page.getByRole('switch',{name:'Toggle signups'})).toHaveAttribute('aria-checked','false');expect(requests).toEqual([]);
});
test('creation, bulk and password-specific controls show effective state',async({page})=>{
 await page.route(api+'/status',r=>r.fulfill({json:{signups_enabled:true,link_creation_enabled:false,llm_enabled:false,read_only_mode:false,bulk_import_enabled:false,password_links_enabled:false}}));
 await login(page);await page.getByRole('button',{name:'New Short Link',exact:true}).click();await page.getByRole('button',{name:/Show Advanced Options/}).click();await expect(page.getByRole('button',{name:'Create Short Link',exact:true})).toBeDisabled();await expect(page.getByText('Setting or changing link passwords is temporarily disabled. Removal and unlock still work.').first()).toBeVisible();await page.keyboard.press('Escape');
 await page.getByRole('button',{name:'Import CSV'}).click();await expect(page.getByRole('dialog')).toContainText('Bulk import is temporarily disabled.');
});

for(const protectedLink of [false,true])test(`password restriction preserves removal protected=${protectedLink}`,async({page})=>{
 const link={short_code:'flag-password',long_url:'https://example.com',created_at:'2026-01-01T00:00:00Z',expires_at:null,click_count:0,password_protected:protectedLink};let removed=false;
 await page.route(api+'/urls*',r=>r.fulfill({json:[link]}));
 await page.route(api+'/urls/flag-password',async r=>{if(r.request().method()==='PATCH'){expect(r.request().postDataJSON().password).toBeNull();removed=true;}await r.fulfill({json:link})});
 await page.route(api+'/status',r=>r.fulfill({json:{signups_enabled:true,link_creation_enabled:true,llm_enabled:true,read_only_mode:false,password_links_enabled:false,bulk_import_enabled:true}}));
 await login(page);await page.getByRole('button',{name:'Edit flag-password',exact:true}).click();
 const dialog=page.getByRole('dialog');await expect(dialog.getByRole('option',{name:protectedLink?'Change password':'Set password',exact:true})).toHaveJSProperty('disabled',true);
 await expect(dialog).toContainText('Removal and unlock still work.');
 if(protectedLink){await page.getByLabel('Password action').selectOption('remove');await page.getByRole('checkbox',{name:'Remove protection: this link will redirect directly again.'}).check();await dialog.getByRole('button',{name:'Save changes'}).click();await expect(dialog).toHaveCount(0);expect(removed).toBe(true);}
});
